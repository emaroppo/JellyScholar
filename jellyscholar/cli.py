from __future__ import annotations

import argparse
import re
import shutil
from pathlib import Path
from typing import Iterable, List, Optional

from .crossref import fetch_crossref_metadata
from .openalex import fetch_openalex_metadata
from .doi import extract_doi
from .opf import OpfMetadata, build_opf


def _iter_pdfs(input_dir: Path, recursive: bool) -> Iterable[Path]:
    if recursive:
        yield from input_dir.rglob("*.pdf")
    else:
        yield from input_dir.glob("*.pdf")


def _format_date(date_parts: Optional[List[List[int]]]) -> Optional[str]:
    if not date_parts:
        return None
    parts = date_parts[0]
    if not parts:
        return None
    if len(parts) >= 3:
        return f"{parts[0]:04d}-{parts[1]:02d}-{parts[2]:02d}"
    if len(parts) == 2:
        return f"{parts[0]:04d}-{parts[1]:02d}"
    return f"{parts[0]:04d}"


def _extract_creators(authors: Optional[List[dict]]) -> List[str]:
    creators: List[str] = []
    if not authors:
        return creators
    for author in authors:
        given = (author.get("given") or "").strip()
        family = (author.get("family") or "").strip()
        name = " ".join(part for part in [given, family] if part)
        if name:
            creators.append(name)
    return creators


def _sanitize_folder_name(value: str) -> str:
    cleaned = re.sub(r"[\\/:*?\"<>|]+", " ", value)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned or "Unknown Title"


def _year_from_date(date_value: Optional[str]) -> Optional[str]:
    if not date_value:
        return None
    match = re.match(r"^(\d{4})", date_value)
    if match:
        return match.group(1)
    return None


def _extract_cover(pdf_path: Path, cover_path: Path, overwrite: bool) -> bool:
    if cover_path.exists() and not overwrite:
        return True
    try:
        import fitz  # PyMuPDF
    except Exception as exc:  # pragma: no cover
        raise RuntimeError(
            "pymupdf is not installed or failed to import. Install it with `pip install pymupdf`."
        ) from exc

    with fitz.open(pdf_path) as doc:
        if doc.page_count < 1:
            return False
        page = doc.load_page(0)
        pix = page.get_pixmap(dpi=200)
        cover_path.parent.mkdir(parents=True, exist_ok=True)
        pix.save(str(cover_path))
    return True


def _message_to_opf(doi: str, message: dict) -> OpfMetadata:
    title = ""
    titles = message.get("title") or []
    if titles:
        title = titles[0]
    publisher = message.get("publisher")
    language = message.get("language")
    subjects = message.get("subject") or []
    container_title = None
    container_titles = message.get("container-title") or []
    if container_titles:
        container_title = container_titles[0]

    date = None
    date = _format_date((message.get("published-print") or {}).get("date-parts"))
    if not date:
        date = _format_date((message.get("published-online") or {}).get("date-parts"))
    if not date:
        date = _format_date((message.get("created") or {}).get("date-parts"))

    description = message.get("abstract")

    return OpfMetadata(
        doi=doi,
        title=title or doi,
        creators=_extract_creators(message.get("author")),
        publisher=publisher,
        date=date,
        language=language,
        subjects=subjects,
        description=description,
        container_title=container_title,
    )


def _openalex_to_opf(doi: str, work: dict) -> OpfMetadata:
    title = work.get("title") or doi
    publisher = (work.get("host_venue") or {}).get("publisher")
    language = work.get("language")
    subjects = [c.get("display_name") for c in (work.get("concepts") or []) if c.get("display_name")]
    container_title = (work.get("host_venue") or {}).get("display_name")

    date = work.get("publication_date")

    description = work.get("abstract")

    creators: List[str] = []
    for author in work.get("authorships") or []:
        name = (author.get("author") or {}).get("display_name")
        if name:
            creators.append(name)

    return OpfMetadata(
        doi=doi,
        title=title,
        creators=creators,
        publisher=publisher,
        date=date,
        language=language,
        subjects=subjects,
        description=description,
        container_title=container_title,
    )


def process_pdf(pdf_path: Path, output_dir: Path, email: Optional[str], overwrite: bool) -> Optional[Path]:
    doi = extract_doi(pdf_path)
    if not doi:
        return None

    message = fetch_crossref_metadata(doi, email=email)
    if message:
        meta = _message_to_opf(doi, message)
    else:
        work = fetch_openalex_metadata(doi, email=email)
        if not work:
            return None
        meta = _openalex_to_opf(doi, work)

    opf = build_opf(meta)

    year = _year_from_date(meta.date)
    folder_name = _sanitize_folder_name(meta.title)
    if year:
        folder_name = f"{folder_name} ({year})"

    book_dir = output_dir / folder_name
    book_dir.mkdir(parents=True, exist_ok=True)

    opf_path = book_dir / "metadata.opf"
    pdf_dest = book_dir / f"{_sanitize_folder_name(meta.title)}.pdf"
    cover_path = book_dir / "cover.jpg"

    if (opf_path.exists() or pdf_dest.exists()) and not overwrite:
        return opf_path

    opf_path.write_text(opf, encoding="utf-8")

    if pdf_dest.exists() and overwrite:
        pdf_dest.unlink()
    shutil.move(str(pdf_path), str(pdf_dest))

    _extract_cover(pdf_dest, cover_path, overwrite)

    return opf_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract DOI from PDFs and generate OPF metadata.")
    parser.add_argument("input", help="Input PDF file or folder of PDFs")
    parser.add_argument("--output", help="Output folder for OPF files")
    parser.add_argument("--email", help="Contact email for Crossref etiquette")
    parser.add_argument("--recursive", action="store_true", help="Scan subfolders for PDFs")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing OPF files")

    args = parser.parse_args()

    input_path = Path(args.input).expanduser().resolve()
    if not input_path.exists():
        raise SystemExit(f"Input path not found: {input_path}")

    output_dir = Path(args.output).expanduser().resolve() if args.output else input_path
    output_dir.mkdir(parents=True, exist_ok=True)

    if input_path.is_file() and input_path.suffix.lower() == ".pdf":
        out = process_pdf(input_path, output_dir, args.email, args.overwrite)
        if out:
            print(f"Wrote OPF: {out}")
        else:
            print("No DOI found for the PDF.")
        return

    if not input_path.is_dir():
        raise SystemExit("Input must be a PDF file or a directory of PDFs.")

    pdfs = list(_iter_pdfs(input_path, args.recursive))
    if not pdfs:
        print("No PDF files found.")
        return

    for pdf in pdfs:
        out = process_pdf(pdf, output_dir, args.email, args.overwrite)
        if out:
            print(f"Wrote OPF: {out}")
        else:
            print(f"No DOI found: {pdf}")
