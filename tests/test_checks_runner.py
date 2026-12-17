"""C39: scripts/checks의 점검 스크립트가 모두 run_all.cjs에 들어 있는지(새 스크립트를 실행기에 빼먹지 않게)."""
from pathlib import Path

CHECKS = Path(__file__).resolve().parents[1] / "scripts" / "checks"


def test_every_check_script_is_in_runner():
    runner = (CHECKS / "run_all.cjs").read_text(encoding="utf-8")
    scripts = sorted(p.name for p in CHECKS.glob("*.cjs") if p.name not in {"run_all.cjs", "common.cjs"})
    assert "public_check.cjs" in scripts
    missing = [name for name in scripts if f"'{name}'" not in runner]
    assert not missing, missing
