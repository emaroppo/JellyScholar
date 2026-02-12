from __future__ import annotations

from pathlib import Path
from typing import Optional


def extract_doi(pdf_path: Path) -> Optional[str]:
    try:
        from pdf2doi import pdf2doi as pdf2doi_func
    except Exception as exc:  # pragma: no cover
        raise RuntimeError(
            "pdf2doi is not installed or failed to import. Install it with `pip install pdf2doi`."
        ) from exc

    result = pdf2doi_func(str(pdf_path))

    if isinstance(result, str):
        doi = result.strip()
        return doi or None

    if isinstance(result, dict):
        for key in ("identifier", "doi", "DOI", "doi_normalized", "doi_raw"):
            value = result.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()

    return None
