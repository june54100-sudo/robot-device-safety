"""C30 (D-054): NAY 510(k) 건별 목록. Run python scripts/fetch_clearance_list.py."""
from collections import Counter
import csv
from datetime import date
import json
from urllib.parse import urlencode

from fetch_clearances import DECISIONS
from fetch_openfda import BASE, ROOT, api_key, next_url, request, with_key

CODE = "NAY"
COLUMNS = ["k_number", "decision_date", "decision_code", "device_name", "applicant"]
OUTPUT = ROOT / "data" / "app" / "clearances_nay.csv"
YEARLY = ROOT / "data" / "app" / "clearances_yearly.json"


def main():
    key = api_key()
    decisions = " OR ".join(f'decision_code:"{value}"' for value in DECISIONS)
    url = BASE + "510k.json?" + urlencode({"search": f'product_code:"{CODE}" AND ({decisions})', "limit": 100,
                                            "sort": "k_number.exact:asc"})
    total = updated = None
    rows = {}
    while url:
        page, link = request(with_key(url, key))
        meta = page["meta"]
        if total is None:
            total, updated = meta["results"]["total"], meta.get("last_updated")
        if (meta["results"]["total"], meta.get("last_updated")) != (total, updated):
            raise ValueError("API snapshot changed during pagination")
        for r in page["results"]:
            k = r["k_number"]
            if not k or k in rows or r["product_code"] != CODE or r["decision_code"] not in DECISIONS:
                raise ValueError(f"invalid or duplicate record {k}")
            rows[k] = {c: (r.get(c) or "").strip() for c in COLUMNS}
        url = next_url(link)
    if len(rows) != total:
        raise ValueError(f"collected {len(rows)}, API total {total}")
    yearly = json.loads(YEARLY.read_text(encoding="utf-8"))[CODE]
    if yearly["last_updated"] == updated:
        years = Counter(str(date.fromisoformat(r["decision_date"]).year) for r in rows.values())
        if dict(years) != {str(y): n for y, n in yearly["years"].items()}:
            raise ValueError("yearly counts differ from clearances_yearly.json")
        check = "yearly counts = clearances_yearly.json"
    else:
        check = f"API updated {updated} != yearly file {yearly['last_updated']}: yearly check skipped"
    ordered = sorted(rows.values(), key=lambda r: (r["decision_date"], r["k_number"]))
    tmp = OUTPUT.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(ordered)
    tmp.replace(OUTPUT)
    meta_path = OUTPUT.with_name("clearances_nay_meta.json")
    meta_path.write_text(json.dumps({"api_total": total, "last_updated": updated}, indent=2) + "\n", encoding="utf-8")
    print(f"{CODE}: {len(rows)} records (API total {total}), updated {updated}; {check}")


if __name__ == "__main__":
    main()
