"""
fetch_agenda_content.py
Downloads the latest Unified Agenda XML from reginfo.gov (currently the 2026 edition).
Saves raw XML to data/agenda_content_raw.xml (gitignored).

Run:  python fetch_agenda_content.py
"""
import requests
import sys
from pathlib import Path

# pubId is reginfo.gov's internal edition ID, NOT the publication month:
#   Spring 2025 = 202504, 2026 edition (released 2026-07-03) = 202510.
# Find the next one in the StaticContent/<pubId>/ paths on reginfo.gov's
# eAgendaMain page. Update this when a new edition is published.
PUB_ID = "202510"
URL = f"https://www.reginfo.gov/public/do/XMLViewFileAction?f=REGINFO_RIN_DATA_{PUB_ID}.xml"
OUT = Path("data/agenda_content_raw.xml")

HEADERS = {
    "User-Agent": "regulatory-transparency-tracker/0.1 (github.com/abulix/unified-agenda-tracker)",
    "Accept": "application/xml, */*",
    "Accept-Language": "en-US,en;q=0.9",
}

print(f"Fetching Unified Agenda XML (pubId={PUB_ID})...")
print(f"  URL: {URL}")

try:
    resp = requests.get(URL, headers=HEADERS, timeout=60)
    resp.raise_for_status()
except requests.RequestException as e:
    print(f"ERROR: {e}")
    sys.exit(1)

OUT.parent.mkdir(exist_ok=True)
OUT.write_bytes(resp.content)

size_kb = len(resp.content) / 1024
print(f"  Saved {size_kb:,.0f} KB to {OUT}")