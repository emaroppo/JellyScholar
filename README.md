# JellyScholar

Extract DOI from academic PDFs using pdf2doi, fetch metadata from Crossref, and emit Jellyfin-compatible OPF files.

## Setup

```bash
pip install -r requirements.txt
```

## Usage

Process a folder of PDFs:

```bash
python -m jellyscholar /path/to/pdfs --output /path/to/opf --email you@example.com
```

Process a single PDF:

```bash
python -m jellyscholar /path/to/file.pdf --output /path/to/opf --email you@example.com
```

Notes:
- Use `--recursive` to scan subfolders.
- Use `--overwrite` to regenerate existing OPF files.
