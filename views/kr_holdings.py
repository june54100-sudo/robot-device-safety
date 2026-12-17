"""국내 보유 현황 페이지 (C26, D-049·D-050): 심평원 신고 기준 로봇수술기(D219) 보유 현황.

data/app/kr_robot_holdings.csv(원문 한 줄 = 한 행)와 kr_robot_holdings_meta.json만 읽는다.
미국 MAUDE 보고·리콜과 연결하지 않고, 병원 순위·평가를 하지 않는다. 기종 라벨은 참고용(D-050).
"""
import json

import pandas as pd
import streamlit as st

from src import share
from src.kr_holdings import MODEL_LABEL, MODEL_ORDER
from src.ui_common import LOAD_ERROR, app_dir, show_footer, show_notice

TITLE = "국내 수술로봇 보유 현황"
INTRO = "건강보험심사평가원(심평원)에 신고된 로봇수술기(장비 분류 D219)를 의료기관별로 모아 본다."
NOTICE_KR_SCOPE = "심평원 신고 기준이며 전수 목록이 아니다. 다른 분류로 신고된 로봇은 빠질 수 있다."
NOTICE_KR_NO_LINK = "미국 FDA 보고·리콜과 연결하지 않았다. 의료기관 평가나 순위가 아니다."
LABEL_NOTE = ("기종 이름은 모델 번호에 붙인 참고 라벨이며 공식 분류가 아니다. "
              "원문 모델명은 아래 표에 그대로 둔다. 모델 번호가 없는 4대는 '미분류'로 센다")
ALL = "전체"
SHARE_NOTE = "이 주소로 열면 선택한 기종과 시도가 그대로 적용됩니다."


def load() -> tuple[pd.DataFrame, dict]:
    base = app_dir()
    df = pd.read_csv(base / "kr_robot_holdings.csv", dtype=str, keep_default_na=False)
    df["n_devices"] = df["n_devices"].astype(int)
    meta = json.loads((base / "kr_robot_holdings_meta.json").read_text(encoding="utf-8"))
    return df, meta


def count_table(df: pd.DataFrame, key: str, order: list[str] | None = None) -> pd.DataFrame:
    """key별 의료기관 수(고유)와 장비 수 합. 기관 수는 key를 넘어 더하면 중복이 생긴다."""
    g = df.groupby(key).agg(n_institutions=("institution_id", "nunique"), n_devices=("n_devices", "sum")).reset_index()
    if order:
        g[key] = pd.Categorical(g[key], categories=[o for o in order if o in set(g[key])], ordered=True)
        return g.sort_values(key, ignore_index=True).astype({key: str})
    return g.sort_values(["n_devices", key], ascending=[False, True], ignore_index=True)


def filtered(df: pd.DataFrame, model: str, sido: str) -> pd.DataFrame:
    if model != ALL:
        df = df[df["model_code"] == model]
    if sido != ALL:
        df = df[df["sido"] == sido]
    return df


def reset_filters() -> None:
    st.session_state["kr_model"] = ALL
    st.session_state["kr_sido"] = ALL


def main() -> None:
    st.title(TITLE)
    show_notice()
    try:
        df, meta = load()
    except Exception:
        st.error(LOAD_ERROR)
        return

    st.markdown(f'<div class="rds-notice"><strong>{NOTICE_KR_SCOPE}</strong>'
                f'<span class="rds-sub">{NOTICE_KR_NO_LINK}</span></div>', unsafe_allow_html=True)
    st.write(INTRO)
    st.caption(f"기준일 {meta['base_date']} · 출처 {meta['source']}")

    # 공유 링크(C23 방식): 기종·시도를 주소 쿼리에 담아 새로고침·공유해도 같은 필터로 연다. 잘못된 값은 '전체'
    models = [m for m in MODEL_ORDER if m in set(df["model_code"])]
    sidos = sorted(set(df["sido"]))
    share.init("kr_model", share.parse_choice(share.param("model"), models), ALL)
    share.init("kr_sido", share.parse_choice(share.param("sido"), sidos), ALL)
    with st.container(key="card_kr_filters"):
        c1, c2 = st.columns(2)
        model = c1.selectbox("기종(모델 번호)", [ALL] + models, key="kr_model",
                             format_func=lambda m: m if m == ALL else f"{m} · {MODEL_LABEL[m]}")
        sido = c2.selectbox("시도", [ALL] + sidos, key="kr_sido")
        params = share.sync({"model": None if model == ALL else model, "sido": None if sido == ALL else sido})
        view = filtered(df, model, sido)
        if view.empty:
            st.info("해당 없음(조건에 맞는 보유 신고 0건)")
        else:
            st.caption(f"조건에 맞는 신고 {len(view):,}행 · 의료기관 {view['institution_id'].nunique():,}곳 · "
                       f"장비 {int(view['n_devices'].sum()):,}대")
        if params:
            st.button("필터 초기화", key="kr_reset", icon=":material/restart_alt:", on_click=reset_filters)
        share.show_share(params, description=SHARE_NOTE)
    if view.empty:
        show_footer()
        return

    st.subheader("1. 기종별")
    by_model = count_table(view, "model_code", MODEL_ORDER)
    by_model.insert(1, "model_label", by_model["model_code"].map(MODEL_LABEL))
    st.dataframe(by_model, hide_index=True, width="stretch", column_config={
        "model_code": st.column_config.TextColumn("모델 번호"),
        "model_label": st.column_config.TextColumn("참고 라벨"),
        "n_institutions": st.column_config.NumberColumn("의료기관 수", format="localized"),
        "n_devices": st.column_config.NumberColumn("장비 수", format="localized"),
    })
    st.caption(f"{LABEL_NOTE}. 한 의료기관이 여러 기종을 신고할 수 있어 의료기관 수는 기종 사이에 더하지 않는다")

    st.subheader("2. 의료기관 종별")
    by_type = count_table(view, "institution_type")
    st.dataframe(by_type, hide_index=True, width="stretch", column_config={
        "institution_type": st.column_config.TextColumn("요양종별"),
        "n_institutions": st.column_config.NumberColumn("의료기관 수", format="localized"),
        "n_devices": st.column_config.NumberColumn("장비 수", format="localized"),
    })

    st.subheader("3. 시도별")
    by_sido = count_table(view, "sido")
    st.dataframe(by_sido, hide_index=True, width="stretch", column_config={
        "sido": st.column_config.TextColumn("시도"),
        "n_institutions": st.column_config.NumberColumn("의료기관 수", format="localized"),
        "n_devices": st.column_config.NumberColumn("장비 수", format="localized"),
    })

    st.subheader("4. 신고 목록")
    st.caption("의료기관명 가나다순. 순위가 아니다")
    listing = view.sort_values(["institution_name", "model_code"], ignore_index=True)
    st.dataframe(
        listing[["institution_name", "institution_type", "sido", "sigungu", "model_code", "model_raw", "n_devices"]],
        hide_index=True, width="stretch", key="kr_list",
        column_config={
            "institution_name": st.column_config.TextColumn("의료기관", width="medium"),
            "institution_type": st.column_config.TextColumn("종별"),
            "sido": st.column_config.TextColumn("시도"),
            "sigungu": st.column_config.TextColumn("시군구"),
            "model_code": st.column_config.TextColumn("모델 번호"),
            "model_raw": st.column_config.TextColumn("원문 모델명", width="large"),
            "n_devices": st.column_config.NumberColumn("장비 수", format="localized"),
        })
    show_footer()
    st.caption(f"국내 보유 현황 출처: {meta['source']} · {meta['source_url']}")


main()
