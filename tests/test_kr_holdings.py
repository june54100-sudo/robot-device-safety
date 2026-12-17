"""C26 (D-049·D-050): 국내 보유 현황. 규칙 표·합계는 원본(data/raw, 커밋 안 함)을 거치지 않고 고정 상수·fixture·앱 파일로 확인."""
import json
import os
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from src import kr_holdings as kr

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = str(ROOT / "streamlit_app.py")
APP_DIR = ROOT / "data" / "app"
SAMPLE = ROOT / "tests" / "fixtures" / "hira_equipment_sample.csv"

# D-050 기대 값 (원본 조사 2025-12-31). 규칙을 바꾸면 D-050 표와 함께 고친다.
EXPECTED_DEVICES = {"SP1098": 55, "IS4000": 110, "IS4200": 33, "IS5000": 9, "IS3000": 4, "IS2000": 2, "CORI": 1, "미분류": 4}
EXPECTED_TYPES = {"상급종합병원": 121, "종합병원": 85, "병원": 8, "의원": 3, "한방병원": 1}
RAW_MODELS = {  # D-050 원본 모델명 12종 → 코드
    "SP1098": "SP1098", "IS4000": "IS4000", "Model IS4000": "IS4000",
    "Model IS4000(380677,380652,381121,372340,951300,372601,480322)": "IS4000",
    "Model IS4000(380677,380652,381121,372340,951300,372601)": "IS4000",
    "IS4200": "IS4200", "Model IS4200": "IS4200", "IS5000": "IS5000",
    "Endoscopic Instrument Control System(380610, 380689, 380614, 380686, 380675, 380990, 380690, 372127, 380993)": "미분류",
    "da Vinci Si Surgical System, Model IS3000 Intuitive Surgical da Vinci Si Endoscopic Instrument Control System and accessories": "IS3000",
    "da Vinci S Surgical System, Model: IS2000, EndoWrist Instruments, InSite Vision System and Endoscope": "IS2000",
    "REAL INTELLIGENCE CORI": "CORI",
}


@pytest.mark.parametrize("raw,code", RAW_MODELS.items())
def test_model_code_rule(raw, code):
    assert kr.model_code(raw) == code


def test_model_code_does_not_guess():
    assert kr.model_code("") == "미분류"
    assert kr.model_code("SOME OTHER ROBOT IS 4000") == "미분류"
    assert kr.model_code(None) == "미분류"


def test_build_keeps_only_d219_rows_and_totals():
    out = kr.build(kr.read_raw(SAMPLE, encoding="utf-8"))
    assert len(out) == 6  # C304 행 제외, 합치지 않음
    assert list(out.columns) == kr.COLUMNS
    assert kr.summary(out) == {"rows": 6, "institutions": 5, "devices": 7}
    assert out.groupby("model_code")["n_devices"].sum().to_dict() == {
        "IS4000": 3, "SP1098": 1, "IS2000": 1, "CORI": 1, "미분류": 1}
    assert out["model_label"][out["model_code"] == "IS4000"].eq("da Vinci Xi").all()


@pytest.fixture(scope="module")
def app_file():
    df = pd.read_csv(APP_DIR / "kr_robot_holdings.csv", dtype=str, keep_default_na=False)
    df["n_devices"] = df["n_devices"].astype(int)
    return df


def test_app_file_matches_source_totals(app_file):
    meta = json.loads((APP_DIR / "kr_robot_holdings_meta.json").read_text(encoding="utf-8"))
    assert (meta["rows"], meta["institutions"], meta["devices"]) == (201, 120, 218)
    assert kr.summary(app_file) == {"rows": 201, "institutions": 120, "devices": 218}
    assert meta["base_date"] == "2025-12-31" and meta["class_code"] == "D219"


def test_app_file_group_sums_equal_total(app_file):
    assert app_file.groupby("model_code")["n_devices"].sum().to_dict() == EXPECTED_DEVICES
    assert app_file.groupby("institution_type")["n_devices"].sum().to_dict() == EXPECTED_TYPES
    assert app_file.groupby("sido")["n_devices"].sum().sum() == 218
    assert (app_file["model_code"] == app_file["model_raw"].map(kr.model_code)).all()
    assert app_file["model_raw"].ne("").all() and app_file["institution_name"].ne("").all()


def open_page(app_dir=None):
    at = AppTest.from_file(SCRIPT, default_timeout=60)
    if app_dir is not None:
        os.environ["RDS_APP_DIR"] = str(app_dir)
    try:
        at.run()
        at.switch_page("views/kr_holdings.py")
        at.run()
    finally:
        os.environ.pop("RDS_APP_DIR", None)
    assert not at.exception, at.exception
    return at


def test_page_fixed_notices_and_no_link_wording():
    at = open_page()
    text = "\n".join(e.value for e in at.markdown)
    assert "심평원 신고 기준이며 전수 목록이 아니다" in text
    assert "미국 FDA 보고·리콜과 연결하지 않았다. 의료기관 평가나 순위가 아니다." in text
    assert "안전성 판단 불가" in at.markdown[0].value  # 공통 경고가 첫 본문
    assert "2025-12-31" in "\n".join(c.value for c in at.caption)
    assert len(at.get("metric")) == 0


def test_page_tables_sum_to_file_totals(app_file):
    at = open_page()
    by_model, by_type, by_sido, listing = (d.value for d in at.dataframe)
    assert by_model["n_devices"].sum() == by_type["n_devices"].sum() == by_sido["n_devices"].sum() == 218
    assert dict(zip(by_model["model_code"], by_model["n_devices"])) == EXPECTED_DEVICES
    assert len(listing) == 201 and listing["n_devices"].sum() == 218
    assert by_type["n_institutions"].sum() == 120  # 종별은 기관이 한 종별에만 속해 합 = 전체


def test_page_filter_by_model_and_sido(app_file):
    at = open_page()
    at.selectbox(key="kr_model").select("IS4000").run()
    assert not at.exception, at.exception
    listing = at.dataframe[-1].value
    exp = app_file[app_file["model_code"] == "IS4000"]
    assert len(listing) == len(exp) and listing["n_devices"].sum() == 110
    at.selectbox(key="kr_sido").select("서울특별시").run()
    exp = exp[exp["sido"] == "서울특별시"]
    assert at.dataframe[-1].value["n_devices"].sum() == exp["n_devices"].sum()


def test_page_missing_files_shows_error_only(tmp_path):
    at = open_page(tmp_path)
    assert [e.value for e in at.error] == ["앱 데이터 파일을 읽지 못해 화면을 그리지 않습니다."]
    assert len(at.dataframe) == 0
