"""화면 표시용 한국어 라벨 (D-031). 집계 파일·내부 값은 영어 원문 그대로 두고, 화면에 그릴 때만 바꾼다.

번역은 FDA 용어의 뜻을 옮긴 참고 번역이며 공식 번역이 아니다. 원문은 B·C 원인 표의 '원문' 열에 남긴다.
사전에 없는 값은 원문 그대로 보인다(`ko`). 앱 데이터의 모든 값이 사전에 있는지는 테스트가 확인한다.
"""

EVENT_TYPE = {
    "Malfunction": "오작동",
    "Injury": "부상",
    "Death": "사망",
    "Other/Unknown": "기타/미상",
}

RECALL_STATUS = {
    "Open, Classified": "진행 중(등급 분류됨)",
    "Completed": "완료(FDA 종료 전)",
    "Terminated": "종료",
}

ROOT_CAUSE = {
    "(원인 없음)": "(원인 없음)",
    "Component change control": "부품 변경 관리",
    "Component design/selection": "부품 설계·선정",
    "Device Design": "기기 설계",
    "Employee error": "작업자 실수",
    "Equipment maintenance": "장비 유지보수",
    "Error in labeling": "표시사항 오류",
    "Labeling Change Control": "표시사항 변경 관리",
    "Labeling design": "표시사항 설계",
    "Labeling False and Misleading": "허위·오인 표시",
    "Manufacturing material removal": "제조 잔여물 제거 미흡",
    "Mixed-up of materials/components": "자재·부품 혼입",
    "No Marketing Application": "판매 허가 신청 없음",
    "Nonconforming Material/Component": "부적합 자재·부품",
    "Other": "기타",
    "Package design/selection": "포장 설계·선정",
    "Packaging change control": "포장 변경 관리",
    "Process change control": "공정 변경 관리",
    "Process control": "공정 관리",
    "Process design": "공정 설계",
    "Software design": "소프트웨어 설계",
    "Software design (manufacturing process)": "소프트웨어 설계(제조 공정)",
    "Software Design Change": "소프트웨어 설계 변경",
    "Under Investigation by firm": "업체 조사 중",
    "Use error": "사용 오류",
}

PROBLEM = {
    # NAY Top 10
    "Break": "파손",
    "Detachment of Device or Device Component": "기기·부품 떨어짐",
    "Difficult to Open or Close": "열고 닫기 어려움",
    "Material Fragmentation": "재료 조각남",
    "Material Frayed": "재료 해짐",
    "Material Split, Cut or Torn": "재료 갈라짐·잘림·찢어짐",
    "Output Problem": "출력 문제",
    "Unintended Movement": "의도하지 않은 움직임",
    "Unintended System Motion": "의도하지 않은 시스템 동작",
    "Visual Prompts will not Clear": "화면 안내 표시가 사라지지 않음",
    # PHL 사례
    "Adverse Event Without Identified Device or Use Problem": "기기·사용 문제가 확인되지 않은 이상사례",
    "Appropriate Device Problem Term/Code Not Available": "맞는 문제 용어·코드 없음",
    "Battery Problem": "배터리 문제",
    "Collapse": "주저앉음",
    "Component Missing": "부품 누락",
    "Crack": "균열",
    "Detachment Of Device Component": "기기 부품 떨어짐",
    "Device Tipped Over": "기기 넘어짐",
    "Fire": "화재",
    "Fracture": "부러짐(파단)",
    "Human-Device Interface Problem": "사람-기기 조작 접점 문제",
    "Improper or Incorrect Procedure or Method": "부적절하거나 잘못된 절차·방법",
    "Insufficient Device Problem Information": "기기 문제 정보 부족",
    "Mechanical Problem": "기계적 문제",
    "Misassembly by Users": "사용자 조립 오류",
    "Noise, Audible": "소음",
    "Nonstandard Device": "비표준 기기",
    "Patient-Device Incompatibility": "환자와 기기가 맞지 않음",
    "Retraction Problem": "수축(접힘) 문제",
    "Self-Activation or Keying": "저절로 작동",
    "Unexpected Therapeutic Results": "예상하지 못한 치료 결과",
    "Unintended Collision": "의도하지 않은 충돌",
    "Unstable": "불안정",
    "Use of Incorrect Control/Treatment Settings": "잘못된 제어·치료 설정 사용",
    # C19 기기 종류별 Top 10 (D-040)
    "Arcing": "아크(전기 불꽃) 발생",
    "Component Falling": "부품 떨어져 낙하",
    "Connection Problem": "연결 문제",
    "Defective Component": "부품 결함",
    "Device Displays Incorrect Message": "기기가 잘못된 메시지 표시",
    "Device Operates Differently Than Expected": "기기가 예상과 다르게 작동",
    "Electrical /Electronic Property Problem": "전기·전자 특성 문제",
    "Energy Output Problem": "에너지 출력 문제",
    "Failure to Deliver Energy": "에너지 전달 실패",
    "Failure to Power Up": "전원이 켜지지 않음",
    "Hole In Material": "재료에 구멍",
    "Image Display Error/Artifact": "영상 표시 오류·잡음",
    "Image Orientation Incorrect": "영상 방향 틀림",
    "Material Integrity Problem": "재료 온전성 문제",
    "Material Separation": "재료 분리",
    "No Apparent Adverse Event": "뚜렷한 이상사례 없음",
    "No Device Output": "기기 출력 없음",
    "No Display/Image": "화면·영상 없음",
    "Physical Resistance/Sticking": "뻑뻑함·걸림",
    "Poor Quality Image": "영상 품질 낮음",
    "Positioning Failure": "위치 잡기 실패",
    "Positioning Problem": "위치 잡기 문제",
    "Replace": "교체",
    "Thermal Decomposition of Device": "기기 열분해",
    "Unknown (for use when the device problem is not known)": "알 수 없음(기기 문제를 모를 때)",
}

DEVICE_NAME = {
    "System, Surgical, Computer Controlled Instrument": "수술용 컴퓨터 제어 기구 시스템",
    "Powered Exoskeleton": "전동 외골격",
}

YES_NO = {"True": "예", "False": "아니오"}

ATTRIBUTION_KO = "데이터 출처: 미국 식품의약국(FDA) openFDA"


def ko(value, table: dict) -> str:
    """사전에 있으면 한국어, 없으면 원문 그대로."""
    return table.get(value, value)


def ko_joined(value: str, table: dict, sep: str) -> str:
    """'A / B'·'A; B'처럼 여러 값을 이은 문자열을 값마다 바꾼다."""
    if not value:
        return value
    return sep.join(ko(v.strip(), table) for v in value.split(sep))
