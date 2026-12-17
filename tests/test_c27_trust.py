"""C27 (D-051) 신뢰 정리: 화면에 내부 결정 번호(D-0xx)를 보이지 않는다. 규칙 설명은 용어집·툴팁으로.

두 겹으로 본다.
1. 정적: 화면을 그리는 코드의 문자열 상수(독스트링·주석 제외)에 `D-0`이 없다 — 상태와 무관하게 전부.
2. 실행: 페이지를 실제로 열고 상태를 바꿔 가며, 그려진 모든 요소(라벨·툴팁·표 열 이름 포함)에 `D-0`이 없다.
Excel 리포트의 규칙 시트(src/report_xlsx.py)는 규칙 번호 목록 자체가 내용이라 범위 밖이다.
"""
import ast
import os
import re
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = str(ROOT / "streamlit_app.py")
D_NO = re.compile(r"D-0\d\d")
SCREEN_FILES = sorted([*ROOT.glob("views/*.py"), ROOT / "streamlit_app.py", ROOT / "app.py",
                       ROOT / "src" / "ui_common.py", ROOT / "src" / "share.py", ROOT / "src" / "labels_ko.py",
                       ROOT / "src" / "device_cards.py", ROOT / "src" / "evidence_summary.py",
                       ROOT / "src" / "official_roles.py"])


def string_constants(path: Path) -> list[tuple[int, str]]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    docs = {id(n.body[0].value) for n in ast.walk(tree)
            if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
            and n.body and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
    return [(n.lineno, n.value) for n in ast.walk(tree)
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs]


def test_screen_code_has_no_decision_numbers_in_strings():
    hits = [f"{p.relative_to(ROOT)}:{line}: {s[:60]}" for p in SCREEN_FILES
            for line, s in string_constants(p) if D_NO.search(s)]
    assert hits == [], "\n".join(hits)


def rendered_text(at) -> str:
    """요소 트리 전체의 proto 텍스트. 라벨·help(툴팁)·표 열 설정까지 들어 있다."""
    out, stack = [], [at._tree]
    while stack:
        node = stack.pop()
        proto = getattr(node, "proto", None)
        if proto is not None:
            out.append(str(proto))
        children = getattr(node, "children", None)
        if children:
            stack.extend(children.values())
    return "\n".join(out)


def page(path=None):
    at = AppTest.from_file(SCRIPT, default_timeout=60)
    at.run()
    if path:
        at.switch_page(path)
        at.run()
    assert not at.exception, at.exception
    return at


def state_status_group():
    at = page("views/status.py")
    at.selectbox(key="device_group").set_value("da Vinci Xi").run()
    return at


def state_status_phl():
    at = page("views/status.py")
    at.radio(key="code").set_value("PHL").run()
    return at


def state_status_narratives():
    at = page("views/status.py")
    box = at.selectbox(key="narr_top")
    box.set_value(box.options[0] if isinstance(box.options[0], str) else None).run()
    return at


def state_explore_detail():
    from tests.test_explore import default_table_key
    at = page("views/explore.py")
    at.session_state[default_table_key("NAY")] = {"selection": {"rows": [0], "columns": [], "cells": []}}
    at.run()
    return at


def state_recalls(code, i):
    def make():
        at = page("views/recalls.py")
        if code != "NAY":
            at.radio(key="r_code").set_value(code).run()
        at.session_state[f"r_table_{code}"] = {"selection": {"rows": [i], "columns": [], "cells": []}}
        at.run()
        return at
    return make


STATES = {
    "home": lambda: page(),
    "status": lambda: page("views/status.py"),
    "status_group": state_status_group,
    "status_phl": state_status_phl,
    "status_narratives": state_status_narratives,
    "explore": lambda: page("views/explore.py"),
    "explore_detail": state_explore_detail,
    "recalls_nay": state_recalls("NAY", 0),
    "recalls_phl": state_recalls("PHL", 0),
    "kr": lambda: page("views/kr_holdings.py"),
    "guide": lambda: page("views/guide.py"),
}


@pytest.mark.parametrize("name", list(STATES))
def test_rendered_page_has_no_decision_numbers(name):
    at = STATES[name]()
    assert not at.exception, at.exception
    found = sorted(set(D_NO.findall(rendered_text(at))))
    assert found == [], f"{name}: {found}"


# ── ③ 빈 결과 '필터 초기화' (보고 탐색) ─────────────────────────────────────────
RESET_LABEL = "필터 초기화"


def nay_counts():
    import pandas as pd
    d = pd.read_parquet(ROOT / "data" / "app" / "reports_list.parquet",
                        columns=["product_code", "year_received", "device_group"])
    n = d[d["product_code"] == "NAY"]
    return n, int(n["year_received"].min()), int(n["year_received"].max())


def reset_buttons(at):
    return [b for b in at.button if b.label == RESET_LABEL]


def shown_total(at):
    m = [re.search(r"조건에 맞는 보고 ([\d,]+)건", e.value) for e in at.markdown]
    m = [x for x in m if x]
    return int(m[0].group(1).replace(",", "")) if m else None


def test_default_explore_has_no_reset_button():
    at = page("views/explore.py")
    assert reset_buttons(at) == []


def test_empty_result_offers_reset_that_restores_defaults():
    n, y_min, y_max = nay_counts()
    # 독립 확인: 첫 연도 + da Vinci Xi = 0건
    assert ((n["year_received"] == y_min) & (n["device_group"] == "da Vinci Xi")).sum() == 0
    at = page("views/explore.py")
    at.slider(key="x_years_NAY").set_value((y_min, y_min)).run()
    at.selectbox(key="x_group").set_value("da Vinci Xi").run()
    assert shown_total(at) == 0
    assert any("조건에 맞는 보고가 없습니다" in e.value for e in at.info)
    assert len(reset_buttons(at)) == 1
    reset_buttons(at)[0].click().run()
    assert not at.exception, at.exception
    assert shown_total(at) == len(n)
    assert at.slider(key="x_years_NAY").value == (y_min, y_max)
    assert at.selectbox(key="x_group").value == "전체"
    assert reset_buttons(at) == []
    assert len(at.dataframe) == 1


def test_no_types_offers_reset_too():
    n, _, _ = nay_counts()
    at = page("views/explore.py")
    at.session_state["x_types_NAY"] = []
    at.run()
    assert any("보고 유형을 하나 이상" in e.value for e in at.info)
    assert len(reset_buttons(at)) == 1
    reset_buttons(at)[0].click().run()
    assert shown_total(at) == len(n)


# ── ④ 리콜 목록 범위 표기 ──────────────────────────────────────────────────────
def expected_scope(code):
    import csv
    import json
    with open(ROOT / "data" / "app" / "recalls_table.csv", encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["product_code"] == code]
    meta = json.loads((ROOT / "data" / "app" / "meta.json").read_text(encoding="utf-8"))
    dates = sorted(r["event_date_initiated"] for r in rows)
    return (f"개시일 {dates[0]} – {dates[-1]}", f"{len({r['res_event_number'] for r in rows})}건",
            f"리콜 갱신일 {meta['snapshot'][f'recall/{code}']['last_updated']}", f"제품코드 {code}")


def scope_captions(at):
    return [c.value for c in at.caption if c.value.startswith("범위:")]


@pytest.mark.parametrize("path,key,code", [
    ("views/status.py", "code", "NAY"), ("views/status.py", "code", "PHL"),
    ("views/recalls.py", "r_code", "NAY"), ("views/recalls.py", "r_code", "PHL"),
])
def test_recall_list_shows_scope(path, key, code):
    at = page(path)
    if code != "NAY":
        at.radio(key=key).set_value(code).run()
    caps = scope_captions(at)
    assert len(caps) == 1, caps
    for part in expected_scope(code):
        assert part in caps[0], (part, caps[0])
    assert "상태 무관" in caps[0]
