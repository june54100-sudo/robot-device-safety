"""Build the C29 openFDA 510(k) snapshot. Run python scripts/fetch_clearances.py."""
from collections import Counter
from datetime import date
import json
from urllib.parse import urlencode

from fetch_openfda import BASE, ROOT, api_key, next_url, request, with_key

CODES = ("NAY", "PHL")
DECISIONS = ("SE", "SEKD", "SESD", "SESE", "SESK", "SESP", "SESU")
OUTPUT = ROOT / "data" / "app" / "clearances_yearly.json"


def fetch(code, key):
    decisions = " OR ".join(f'decision_code:"{value}"' for value in DECISIONS)
    search = f'product_code:"{code}" AND ({decisions})'
    url = BASE + "510k.json?" + urlencode({"search": search, "limit": 100, "sort": "k_number.exact:asc"})
    total = None
    updated = None
    seen = set()
    years = Counter()
    while url:
        page, link = request(with_key(url, key))
        meta = page["meta"]
        if total is None:
            total = meta["results"]["total"]
            updated = meta.get("last_updated")
        if (meta["results"]["total"], meta.get("last_updated")) != (total, updated):
            raise ValueError(f"{code}: API snapshot changed during pagination")
        for row in page["results"]:
            number = row["k_number"]
            if not number or number in seen or row["product_code"] != code or row["decision_code"] not in DECISIONS:
                raise ValueError(f"{code}: invalid or duplicate 510(k) record")
            seen.add(number)
            years[date.fromisoformat(row["decision_date"]).year] += 1
        url = next_url(link)
    if len(seen) != total:
        raise ValueError(f"{code}: collected {len(seen)} unique records, API total {total}")
    return {"search": search, "api_total": total, "last_updated": updated, "years": dict(sorted(years.items()))}


def main():
    key = api_key()
    snapshot = {code: fetch(code, key) for code in CODES}
    temporary = OUTPUT.with_suffix(".tmp")
    temporary.write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")
    temporary.replace(OUTPUT)
    for code, entry in snapshot.items():
        print(f"{code}: {entry['api_total']} records, updated {entry['last_updated']}")


if __name__ == "__main__":
    main()
