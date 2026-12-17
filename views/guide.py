"""읽는 법·용어집 페이지 (C20, D-042): 숫자를 읽기 전에 알아 둘 것과 화면에 나오는 낱말.

앱 파일을 읽지 않는 정적 페이지다. 고정 문구 4개는 PRD §5 원문 그대로 보인다.
"""
import streamlit as st

from src.labels_ko import EVENT_TYPE
from src.ui_common import NOTICE_ASR, NOTICE_EVENT_TYPE, NOTICE_PHL, NOTICE_SAFETY, show_footer, show_notice

TITLE = "읽는 법·용어집"
FDA_MDR_URL = ("https://www.fda.gov/medical-devices/mandatory-reporting-requirements-manufacturers-importers-and-"
               "device-user-facilities/manufacturer-and-user-facility-device-experience-database-maude")

SOURCE = f"""
- **이상사례 보고(MAUDE):** 의료기기를 쓰다 생긴 문제를 FDA에 알린 보고다. 제조사·수입자·사용 시설은 법에 따라 보고하고, 의료인·환자는 자발적으로 보고할 수 있다.
- **리콜:** 회사가 문제가 있는 기기를 고치거나 거둬들인 기록이다. FDA 리콜 데이터베이스의 리콜 이벤트 단위로 본다.
- 이 앱은 openFDA(FDA의 공개 API)에서 받은 데이터를 **특정 날짜에 받아 둔 스냅샷**으로 쓴다. 앱이 실행되는 동안 FDA에 다시 묻지 않는다.
- FDA는 MAUDE 보고만으로 사고 발생률을 구하거나, 시간에 따른 비율 변화를 보거나, 기기끼리 발생률을 비교하는 데 쓰지 말라고 안내한다. [FDA MAUDE 안내]({FDA_MDR_URL})
"""

RULES = [
    ("R1", "같은 보고 번호(`mdr_report_key`)의 후속 보고는 1건으로 센다."),
    ("R2", "연도는 FDA가 보고를 **접수한 날**(`date_received`) 기준이다. 사건이 일어난 날이 아니다. 마지막 해는 1년이 다 차지 않은 부분 연도라 `*`를 붙인다."),
    ("R3", "제조사 이름은 표시용으로만 대문자로 바꾸고 쉼표·마침표·공백과 접미사(INC, LLC, LTD)를 정리한다."),
    ("R4", "한 보고에 기기가 여럿이면, 고른 제품코드의 기기가 들어 있는 보고만 센다. 문제 유형·보고 유형은 보고 단위로 센다."),
    ("R5", "리콜 수는 고유 리콜 이벤트 번호(`res_event_number`) 수다. 한 리콜에 제품이 여럿이어도 1건이다."),
    ("R6", "화면과 Excel에 데이터를 받은 날짜(스냅샷)를 적는다."),
    ("R7", "여러 사건을 한 보고에 묶은 요약 보고도 1건으로 센다(사건 수로 곱하지 않는다)."),
]

GLOSSARY = [
    ("FDA", "미국 식품의약국. 미국에서 의약품·의료기기를 관리하는 기관"),
    ("openFDA", "FDA가 공개 데이터를 프로그램으로 받을 수 있게 연 API"),
    ("MAUDE", "FDA의 의료기기 이상사례 보고 데이터베이스(Manufacturer and User Facility Device Experience)"),
    ("제품코드", "FDA가 기기 종류마다 붙인 세 글자 코드. NAY = 수술용 컴퓨터 제어 기구 시스템(수술 로봇), PHL = 동력 외골격"),
    ("보고 유형(event_type)",
     f"보고자가 고른 분류: {', '.join(f'{v}({k})' for k, v in EVENT_TYPE.items())}. 기기가 원인이라는 뜻이 아니다"),
    ("문제 유형(product problem)", "보고서에 적힌 기기 문제 코드. 한 보고에 여러 개가 적힐 수 있다"),
    ("후속 보고(follow-up)", "같은 사건에 대해 나중에 더 낸 보고. 이 앱은 원래 보고와 합쳐 1건으로 센다(R1)"),
    ("요약 보고(ASR·VMSR)", "여러 사건을 한 보고에 묶어 내는 방식. 이 앱은 1건으로 센다(R7)"),
    ("리콜 이벤트", "FDA가 한 번의 리콜에 붙인 번호 단위. 같은 리콜에 제품이 여럿일 수 있다(R5)"),
    ("리콜 원인(root cause)", "FDA가 리콜에 기록한 원인 분류. 한 리콜에 여러 원인이 있을 수 있다"),
    ("접수일·발생일", "접수일은 FDA가 보고를 받은 날, 발생일은 보고자가 적은 사건 날짜. 연도 집계는 접수일 기준(R2)"),
    ("부분 연도", "스냅샷 날짜까지만 들어 있는 마지막 해. 다른 해와 건수를 그대로 비교하면 안 된다"),
    ("스냅샷", "데이터를 받아 둔 시점. 그 뒤에 접수된 보고는 들어 있지 않다(R6)"),
    ("기기 종류(기기 그룹)", "보고서의 브랜드명(brand_name)을 정해 둔 글자 규칙으로 묶은 것(대문자·공백 정리, "
                         "DA VINCI → DAVINCI). 어디에도 맞지 않으면 '미분류'. 제조사 구분이 아니며, 묶음 결과를 본 뒤 규칙을 고치지 않았다"),
    ("기기 종류 필터", "현황·보고 탐색에서 기기 종류 하나를 고르면 그 종류의 보고만으로 다시 센다. 리콜 구역과 원문 묶음은 "
                    "보고의 브랜드명과 연결되지 않거나 전체 기준으로 만든 것이라 '전체' 기준으로 남는다"),
    ("리콜의 기기 종류", "리콜 제품 설명(원문)의 글자에서 찾은 기기 종류. 찾지 못하면 '연결 없음'. 같은 종류의 보고 수를 "
                      "나란히 둘 뿐 리콜과 보고 사이의 원인·시간 관계를 뜻하지 않는다. NAY에만 있다"),
    ("원문 묶음", "설명 원문 앞 200자를 정규화(대문자, 숫자 → 0, 기호 제거)한 문구가 같은 보고끼리 묶은 것. "
                "같은 묶음이라도 같은 사건이나 같은 원인을 뜻하지 않는다"),
    ("발생 → 접수 기간", "보고자가 적은 사건 발생일부터 FDA 접수일까지의 달력 일수. 입력 오류로 보이는 값도 고치지 않고 센다. "
                      "보고 기한을 지켰는지를 뜻하지 않는다"),
    ("기종 라벨(국내 보유 현황)", "심평원 신고 모델명의 모델 번호에 붙인 참고 이름. 공식 분류가 아니며 원문 모델명을 함께 보인다"),
    ("참고 번역", "이해를 돕는 한국어 번역. FDA 공식 번역이 아니며 원문을 함께 보인다"),
]


def main() -> None:
    st.title(TITLE)
    show_notice()

    st.subheader("이 데이터는 무엇인가")
    st.markdown(SOURCE)

    st.subheader("숫자를 읽기 전에 꼭 알아 둘 것")
    st.markdown("\n".join(f"- {n}" for n in [NOTICE_SAFETY, NOTICE_EVENT_TYPE, NOTICE_ASR, NOTICE_PHL]))
    st.markdown("- 많이 팔리고 많이 쓰인 기기일수록 보고도 많을 수 있다. 보고 방식이 바뀌면 건수가 갑자기 늘 수도 있다.")

    st.subheader("화면의 숫자는 이렇게 셌다")
    st.caption("규칙은 데이터를 집계하기 전에 정해 두었고, 결과를 본 뒤 고치지 않았다")
    st.markdown("\n".join(f"- **{rule}** {text}" for rule, text in RULES))

    st.subheader("용어집")
    st.markdown("| 용어 | 뜻 |\n|---|---|\n" + "\n".join(f"| {term} | {meaning} |" for term, meaning in GLOSSARY))

    st.page_link("views/status.py", label="현황 보러 가기", icon=":material/bar_chart:")
    show_footer()


main()
