"""
fetch_all_agendas.py

Pulls every "Introduction to the Unified Agenda" document published in
the Federal Register, going back as far as the API allows (~2011).

Important quirk: these documents have inconsistent type classification
in the Federal Register — most are "Proposed Rule", but the 2025 edition
is "Notice". So we DON'T filter by type; we use a strict phrase search on
"Introduction to the Unified Agenda" and then filter by title prefix.

Two further quirks (added Dec 2026):
  1. The Federal Register intro is often published weeks AFTER the agenda goes
     live on reginfo.gov (2026: reginfo July 3, Federal Register Aug 14). The
     tracker's lateness math should use the reginfo date, so EDITION_OVERRIDES
     below can replace publication_date. The FR date is kept as
     fr_publication_date.
  2. The 2026 edition is titled "...-2026" with no Spring/Fall, so the
     frontend should read the new `edition` field instead of guessing a
     season from the month.

Saves results to data/agenda_history.json for use by the website.
"""

import json
import time
from pathlib import Path

import requests

BASE_URL = "https://www.federalregister.gov/api/v1/documents.json"

PARAMS = {
    # Quotes force the API to do an exact-phrase match rather than loose OR.
    "conditions[term]": '"Introduction to the Unified Agenda"',
    "per_page": 1000,
    "order": "oldest",
}

HEADERS = {
    "User-Agent": "unified-agenda-tracker (https://github.com/abulix/unified-agenda-tracker)",
}
SLEEP_SECONDS = 1.0

TITLE_PREFIX = "Introduction to the Unified Agenda"

# Keyed by Federal Register document_number. Add a line whenever an edition
# goes live on reginfo.gov well before its FR introduction appears.
EDITION_OVERRIDES = {
    "2025-18323": {"publication_date": "2025-09-04"},  # Spring 2025, reginfo.gov release
    "2026-16603": {"publication_date": "2026-07-03"},  # 2026, reginfo.gov release
}


def fetch_all_pages():
    all_docs = []
    url = BASE_URL
    params = PARAMS
    page_num = 1

    while url:
        print(f"Fetching page {page_num}...")
        response = requests.get(url, params=params, headers=HEADERS, timeout=30)
        response.raise_for_status()
        data = response.json()

        results = data.get("results", [])
        all_docs.extend(results)
        print(f"  Got {len(results)} documents (running total: {len(all_docs)})")

        url = data.get("next_page_url")
        params = None
        page_num += 1

        if url:
            time.sleep(SLEEP_SECONDS)

    return all_docs


def filter_introductions(docs):
    """Keep only docs whose title starts with the canonical prefix."""
    return [d for d in docs if d.get("title", "").startswith(TITLE_PREFIX)]


def edition_from_title(title):
    """'...Actions-Spring 2025' -> 'Spring 2025'; '...Actions-2026' -> '2026'.
    Older titles carry no suffix; return None so the frontend can fall back."""
    if "Actions-" in title:
        return title.rsplit("Actions-", 1)[1].strip() or None
    return None


def slim_down(docs):
    out = []
    for d in docs:
        fr_date = d.get("publication_date")
        rec = {
            "publication_date": fr_date,
            "fr_publication_date": fr_date,
            "title": d.get("title"),
            "edition": edition_from_title(d.get("title", "")),
            "type": d.get("type"),
            "document_number": d.get("document_number"),
            "html_url": d.get("html_url"),
        }
        rec.update(EDITION_OVERRIDES.get(d.get("document_number"), {}))
        out.append(rec)
    return out


def main():
    print("Querying Federal Register API for Unified Agenda introductions...\n")

    all_docs = fetch_all_pages()
    print(f"\nFetched {len(all_docs)} total documents matching the phrase search.")

    introductions = filter_introductions(all_docs)
    print(f"Of those, {len(introductions)} are 'Introduction to the Unified Agenda' docs.\n")

    slimmed = slim_down(introductions)
    slimmed.sort(key=lambda d: d["publication_date"])

    output_dir = Path("data")
    output_dir.mkdir(exist_ok=True)
    output_path = output_dir / "agenda_history.json"

    with output_path.open("w", encoding="utf-8") as f:
        json.dump(slimmed, f, indent=2)

    print(f"Wrote {len(slimmed)} editions to {output_path}\n")

    print("All editions found:")
    for d in slimmed:
        type_str = (d.get("type") or "?")[:14]
        flag = "  (date overridden)" if d["publication_date"] != d["fr_publication_date"] else ""
        print(f"  {d['publication_date']}  ({type_str:14s}) {d['title'][:70]}{flag}")


if __name__ == "__main__":
    main()
