from __future__ import annotations

from typing import Any, Dict, Optional

import requests

CROSSREF_BASE = "https://api.crossref.org/works/"


def fetch_crossref_metadata(doi: str, email: Optional[str] = None) -> Optional[Dict[str, Any]]:
    headers = {
        "User-Agent": "JellyScholar/0.1.0 (mailto:{})".format(email or "")
    }
    url = CROSSREF_BASE + doi
    response = requests.get(url, headers=headers, timeout=30)
    if response.status_code == 404:
        return None
    response.raise_for_status()
    payload = response.json()
    return payload.get("message", {})
