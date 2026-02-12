from __future__ import annotations

from typing import Any, Dict, Optional

import requests

OPENALEX_BASE = "https://api.openalex.org/works/"


def fetch_openalex_metadata(doi: str, email: Optional[str] = None) -> Optional[Dict[str, Any]]:
    headers = {
        "User-Agent": "JellyScholar/0.1.0 (mailto:{})".format(email or "")
    }
    url = OPENALEX_BASE + "https://doi.org/" + doi
    response = requests.get(url, headers=headers, timeout=30)
    if response.status_code == 404:
        return None
    response.raise_for_status()
    return response.json()
