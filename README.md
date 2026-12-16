# 로봇 의료기기 안전 신호 대시보드

## 문제

수술 로봇(NAY)의 보고 추이, 상위 문제 유형, 리콜 원인을 파악하려면 FDA 검색 화면에서 각각 찾아야 한다. 이 대시보드는 openFDA MAUDE(이상사례)와 리콜 데이터를 한 화면에 모으고, 동력 외골격(PHL) 사례도 조회할 수 있게 한다.

## 방법

NAY를 대상으로 전년 대비 보고 수가 가장 많이 늘어난 해(Q1), 상위 문제 유형 3개(Q2), 가장 흔한 리콜 원인(Q3)을 비교한다. 질문별로 FDA TPLC에서 시작해 필요에 따라 MAUDE 또는 cfRES로 이동한 뒤, NAY가 선택된 대시보드에서 같은 질문을 잰다. 각 경로는 열린 화면에서 질문을 읽을 때 시작하며 첫 답 후보를 적거나, 검색 절차가 끝나거나, 600초에 도달하면 멈춘다.

C6에서는 시간 측정 없이 TPLC의 연도별 보고 수·문제 유형 표가 없고 리콜 목록에 상세 링크가 있는 점, MAUDE의 제품코드·접수일 검색과 500건 상한, cfRES의 제품코드·원인 필드를 확인했다. 기존 경로의 질문별 단계는 D-021에, 독립 스크립트로 먼저 고정한 기대값은 테스트 fixture에 있다. [D-021](docs/decision_log.md) · [기대값](tests/fixtures/expected_answers.json)

## 결과

R6 스냅샷의 openFDA 갱신일은 이상사례 2026-12-09, 리콜 2026-12-12, 분류 2026-12-07이다. 두 제품코드 모두 2026-12-16에 수집했다. [스냅샷 메타데이터](data/app/meta.json)

| 질문 | 대시보드에서 확인한 답 | 기존 FDA 경로에서 확인한 내용 |
|---|---|---|
| Q1 | 2025년, 전년 대비 36,434건 증가(+283.05%) | TPLC에 연도별 보고 수가 없었고, MAUDE의 2025년 검색 요청은 검증 페이지를 반환했다. 연도별 검색 미완료. |
| Q2 | Material Split, Cut or Torn 47,270건 · Break 15,191건 · Material Frayed 11,785건 | TPLC에 문제 유형별 집계가 없었고, MAUDE의 NAY 검색 요청은 검증 페이지를 반환했다. 검색 결과 미확인. |
| Q3 | Device Design 24건(고유 리콜 사건) | TPLC 리콜 목록에는 제조사·등급·게시일이 표시됐다. cfRES 검색 요청은 HTTP 400을 반환해 원인 집계에 이르지 못했다. |

대시보드 값은 로컬 Streamlit AppTest에서 차트의 연도별 합계(Q1)와 표의 상위 행(Q2·Q3)을 읽어 얻었다. 세 답과 건수 모두 사전에 고정한 기대값과 일치했다. 앱이 준비된 뒤 데이터 추출 및 계산에 걸린 시간은 Q1 0.011457초, Q2 0.001353초, Q3 0.000869초였다. 이 값은 프로그램 실행 시간이다. [TPLC NAY](https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfTPLC/tplc.cfm?id=NAY) · [MAUDE](https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfmaude/search.cfm) · [cfRES](https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfRES/res.cfm)

## MVP 이후 추가 구역 (D-027)

같은 화면(NAY)에 아래 구역을 더했다. 모두 이미 받은 스냅샷만 쓰고, 건수만 보인다.

| 구역 | 내용 | 규칙 |
|---|---|---|
| A 선택 | 연도별 추이에서 event_type을 골라 보기(기본 4범주 전부) | D-027 |
| E | 문제 유형 Top 10 × 접수 연도 히트맵(색은 로그 척도) | D-028 |
| F | 사건 발생일 → FDA 접수일 기간 구간별 보고 수 | D-029 |
| G | 브랜드명을 규칙으로 묶은 기기 종류별 보고 수 | D-030 |
| H | 리콜 개시 연도 × 현재 상태별 고유 리콜 이벤트 수 | R5 |

추가 구역의 한계:

- **F**: 발생일은 보고자가 적은 값이다. 제조사가 사건을 안 날과 다를 수 있어 보고 기한 준수 여부를 뜻하지 않는다. 입력 오류로 보이는 값도 고치지 않고 센다.
- **G**: 브랜드명 글자만 보고 묶었다. 결과는 D-030 규칙에 따라 달라지고, 미분류 건수를 화면에 함께 보인다.
- **E·H**: 마지막 해는 부분 연도다. 연도별 변화의 원인은 이 데이터로 판단할 수 없다.
- **사전 공개**: 일부 값은 규칙을 등록하기 전에 이미 봤다. 무엇을 봤는지는 각 D 행에 적었다.

## 판정

정식 판정은 보류했다. 이번 확인은 답을 이미 아는 에이전트 1회의 점검으로, FDA 검색은 중간에 막혔고 대시보드 시간은 코드로 데이터를 추출하는 데 걸린 시간이다. PRD의 `no_answer`는 검색 절차를 끝까지 마친 경우에만 적용되므로, 이번 FDA 응답은 측정표에 입력하지 않았다. 판정 보류와 그 사유는 [D-024](docs/decision_log.md)에 기록했고, 정식 측정(사람이 브라우저로 D-021 절차를 질문별 600초 상한으로 수행)은 MVP 이후 과제로 남긴다. [정식 측정표(빈 양식)](results/judgment.csv)

## 한계

작성자 1인이 탐색 단계에서 답을 이미 본 상태의 시연이며, 기존 경로를 먼저 실행하는 순서도 대시보드 시간에 유리하게 작용할 수 있다. 마지막 부분 연도인 2026년은 Q1의 전년 대비 비교에서 제외한다. 리콜 사건과 제품 레코드의 집계 단위 차이는 건수 비교에 영향을 준다.

## 실행

```powershell
uv run --no-project --with-requirements requirements.txt python -m pytest -q
uv run --no-project --with-requirements requirements.txt streamlit run streamlit_app.py
```

C9 준비 시점의 새 로컬 클론에서 테스트 62개가 통과했다. C14 이후 로컬 전체 테스트는 101개 통과. Git에 포함되지 않는 `data/raw/`와 `data/processed/`가 필요한 검사 2개는 건너뛰었다.

- 기획: [docs/prd.md](docs/prd.md)
- 결정 기록: [docs/decision_log.md](docs/decision_log.md)

> 보고 수는 발생률이 아니다.
> Data provided by the U.S. Food and Drug Administration (https://open.fda.gov). FDA의 보증을 뜻하지 않는다.
