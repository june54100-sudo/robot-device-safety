"""openFDA device 데이터 전체 수집 (search_after 페이징, 이어받기 지원).

저장: data/raw/<endpoint>/<code>/page_00001.jsonl.gz  (한 줄 = 레코드 1건, 원본 그대로)
상태: data/raw/<endpoint>/<code>/_state.json  (다음 URL, 받은 건수, 완료 여부)
요약: data/raw/manifest.json

사용: python scripts/fetch_openfda.py [CODE ...]
API 키: 환경변수 또는 .env 의 OPENFDA_API_KEY (필수 — 없으면 종료, PRD §9)
"""
from __future__ import annotations

import gzip
import http.client
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
BASE = "https://api.fda.gov/device/"
PAGE_WITH_KEY = 1000
PAGE_NO_KEY = 100  # 키 없이 limit>100 이면 403 API_KEY_MISSING
PAUSE = 0.3  # 분당 240회 한도보다 여유 있게

# (endpoint, 검색 필드). 범위(D-001) 코드 + 참고용 제외 코드도 원본은 받아 둔다.
ENDPOINTS = {
    "event": "device.device_report_product_code",
    "recall": "product_code",
    "classification": "product_code",
}
DEFAULT_CODES = ["PHL", "QSM", "OJP", "NAY", "OLO", "HAW"]


def api_key() -> str | None:
    if os.environ.get("OPENFDA_API_KEY"):
        return os.environ["OPENFDA_API_KEY"]
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.startswith("OPENFDA_API_KEY="):
                return line.split("=", 1)[1].strip() or None
    return None


def request(url: str, retries: int = 5):
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(url, timeout=180) as r:
                link = r.headers.get("Link")
                return json.load(r), link
        except urllib.error.HTTPError as e:
            if e.code == 404:  # 검색 결과 없음
                return {"meta": {"results": {"total": 0}}, "results": []}, None
            if e.code in (429, 500, 502, 503, 504) and attempt < retries - 1:
                time.sleep(10 * (attempt + 1))
                continue
            raise
        except (urllib.error.URLError, http.client.HTTPException, ConnectionError, TimeoutError):  # IncompleteRead 포함
            if attempt < retries - 1:
                time.sleep(10 * (attempt + 1))
                continue
            raise


def next_url(link: str | None) -> str | None:
    if not link:
        return None
    m = re.search(r'<([^>]+)>;\s*rel="next"', link)
    return m.group(1) if m else None


def with_key(url: str, key: str | None) -> str:
    if not key or "api_key=" in url:
        return url
    return url + ("&" if "?" in url else "?") + "api_key=" + key


def fetch(endpoint: str, field: str, code: str, key: str | None) -> dict:
    out = RAW / endpoint / code
    out.mkdir(parents=True, exist_ok=True)
    state_f = out / "_state.json"
    state = json.loads(state_f.read_text()) if state_f.exists() else {}
    if state.get("done"):
        return state

    if not state:
        q = urllib.parse.urlencode({"search": f'{field}:"{code}"', "limit": PAGE_WITH_KEY if key else PAGE_NO_KEY}, safe=':')
        state = {"url": f"{BASE}{endpoint}.json?{q}", "pages": 0, "records": 0, "done": False}

    while state["url"]:
        data, link = request(with_key(state["url"], key))
        results = data.get("results", [])
        meta = data.get("meta", {})
        state.setdefault("total", meta.get("results", {}).get("total"))
        state.setdefault("last_updated", meta.get("last_updated"))
        if results:
            state["pages"] += 1
            p = out / f"page_{state['pages']:05d}.jsonl.gz"
            with gzip.open(p, "wt", encoding="utf-8") as f:
                for rec in results:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            state["records"] += len(results)
        nu = next_url(link)
        # 저장되는 URL에는 키를 남기지 않는다
        state["url"] = re.sub(r"[&?]api_key=[^&]+", "", nu) if nu else None
        state_f.write_text(json.dumps(state, indent=1))
        print(f"{endpoint}/{code}: {state['records']}/{state.get('total')}", flush=True)
        time.sleep(PAUSE)

    state["done"] = True
    state["fetched_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    state_f.write_text(json.dumps(state, indent=1))
    return state


def main() -> None:
    codes = sys.argv[1:] or DEFAULT_CODES
    key = api_key()
    if not key:  # PRD §9: 키가 없으면 수집을 시작하지 않는다
        sys.exit("OPENFDA_API_KEY 없음: .env 또는 환경변수에 넣은 뒤 다시 실행하세요 (PRD §9)")
    print("API key: yes", flush=True)
    manifest_f = RAW / "manifest.json"
    manifest = json.loads(manifest_f.read_text()) if manifest_f.exists() else {}
    for code in codes:
        for endpoint, field in ENDPOINTS.items():
            s = fetch(endpoint, field, code, key)
            manifest[f"{endpoint}/{code}"] = {k: s.get(k) for k in
                                              ("total", "records", "pages", "last_updated", "fetched_at", "done")}
            manifest_f.write_text(json.dumps(manifest, indent=1))
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
