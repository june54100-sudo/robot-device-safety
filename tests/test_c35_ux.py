"""C35 (D-061): 화면 사용성 정리 — 위치·접기만 바꾸고 값은 바꾸지 않는다.

- 보고 탐색: 원문 키워드 → 결과 건수 → '세부 필터' 접는 칸 순서(모바일 첫 화면에서 건수가 보이게).
  세부 필터가 하나라도 적용되어 있으면(공유 링크 포함) 접는 칸을 펼친 채로 연다.
- 현황: 공유 링크 접는 칸이 기기 종류 필터 바로 아래, 첫 구역(연도별 추이)보다 위.
"""
from tests.test_share import open_with


def walk(node, out):
    """AppTest 트리를 화면 순서대로 펼친다: (종류, 라벨 또는 값)."""
    for child in getattr(node, "children", {}).values():
        kind = getattr(child, "type", type(child).__name__)
        label = None
        for attr in ("label", "value"):
            try:
                label = label or getattr(child, attr, None)
            except Exception:  # 일부 요소(예: html·데이터프레임)는 값을 읽을 수 없다
                pass
        out.append((kind, label if isinstance(label, str) else ""))
        walk(child, out)
    return out


def position(seq, kind, text):
    return next(i for i, (k, v) in enumerate(seq) if k == kind and text in v)


def test_explore_keyword_count_before_collapsed_detail_filters():
    at = open_with("views/explore.py")
    seq = walk(at.main, [])
    keyword = position(seq, "text_input", "원문 키워드")
    count = position(seq, "markdown", "조건에 맞는 보고")
    detail = position(seq, "expander", "세부 필터")
    table = position(seq, "dataframe", "")
    assert keyword < count < detail < table
    exp = next(e for e in at.expander if e.label.startswith("세부 필터"))
    assert exp.proto.expanded is False and "적용 중" not in exp.label


def test_explore_link_with_detail_filters_opens_expander():
    at = open_with("views/explore.py", **{"from": "2023", "to": "2025", "types": "Injury"})
    exp = next(e for e in at.expander if e.label.startswith("세부 필터"))
    assert exp.proto.expanded is True and exp.label.endswith("2개 적용 중")
    assert at.slider(key="x_years_NAY").value == (2023, 2025)


def test_explore_phl_detail_label_has_no_device_group():
    at = open_with("views/explore.py", code="PHL")
    exp = next(e for e in at.expander if e.label.startswith("세부 필터"))
    assert "기기 종류" not in exp.label


def test_status_share_link_sits_under_group_filter():
    at = open_with("views/status.py")
    seq = walk(at.main, [])
    group = position(seq, "selectbox", "기기 종류")
    link = position(seq, "expander", "이 화면 링크")
    first_section = position(seq, "subheader", "연도별 보고 추이")
    assert group < link < first_section


def test_status_phl_share_link_before_recall_table():
    at = open_with("views/status.py", code="PHL")
    seq = walk(at.main, [])
    assert position(seq, "expander", "이 화면 링크") < position(seq, "dataframe", "")
