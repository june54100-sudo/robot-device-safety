"""C39: 공개 URL 점검 기대값(scripts/checks/expected.json)이 지금 data/app과 같다."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECKS = ROOT / "scripts" / "checks"


def test_expected_json_is_up_to_date():
    spec = importlib.util.spec_from_file_location("checks_expected", CHECKS / "expected.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    saved = json.loads((CHECKS / "expected.json").read_text(encoding="utf-8"))
    assert saved == mod.build(), "data/app이 바뀌었다: python scripts/checks/expected.py 로 다시 만든다"


def test_checker_reads_every_expected_key():
    script = (CHECKS / "public_check.cjs").read_text(encoding="utf-8")
    saved = json.loads((CHECKS / "expected.json").read_text(encoding="utf-8"))
    assert all(f"E.{k}" in script for k in saved), [k for k in saved if f"E.{k}" not in script]
