# 상세 명세 — 핵심 기능의 데이터와 모델 정의

> 작성 2026-12-16 · 근거 PRD **F1.4** (`docs/prd.md`, D-012, D-015–D-017) · 기록 D-013–D-017
> **버전 v1.4** (2026-12-16, D-017) — 변경 요약: S3 확정(4범주), PRD F1.4 기능 A–D와 화면 요소 대응. 이전 v1.3: 기대값 출처를 독립 스크립트로 고정(PRD F1.3 §2), baseline 종료 규칙·`no_answer`·3분류 판정을 PRD §2로 일원화하고 이 문서는 구현 열만 둔다. v1.2(D-015)·v1.1(D-014) 이력은 decision_log.
>
> **이 문서의 역할과 우선순위**
> - PRD 지침서 §2의 `dev-spec-*.md`에 해당한다. 산출물 스키마·계산식의 원본이다. PRD F1.4 머리의 우선순위 블록이 이 문서를 가리킨다.
> - **PRD §2(질문·판정)·§6(R1–R7)과 어긋나면 PRD가 우선한다.** 이 문서는 그 규칙을 구현 수준으로 풀어 쓴 것이며, 어긋남을 발견하면 새 D 번호로 하나를 고친다.
> - 이 문서에서 새로 정한 값은 `[제안값]`으로 표시하고 §9에 모았다. 바꾸려면 D 번호로 기록한다.
> - 표기: [요구] PRD 확정 요구 · [제안값] 이 문서에서 정한 값 · [실측] 관측값(스크립트 병기) · [판단] · [미확인]

## 0. "모델"의 뜻 (먼저 범위를 고정)

| 구분 | 내용 | 절 |
|---|---|---|
| **데이터 모델** | 원본 → 정제 → 앱용 집계까지 각 테이블의 키·필드·관계·불변식 | §2–§4 |
| **집계 모델** | 화면 요소와 가설 질문 Q1–Q3의 답을 만드는 결정적(deterministic) 계산식 | §5 |
| **판정 기록 모델** | PRD §2 가설 판정을 기록·판정하는 스키마와 식 | §6 |

**쓰지 않는 모델:** 발생률·위험도 계산, 인과관계 판단, 제조사 비교 [요구, PRD §1]. 통계 검정(p값) [요구, 지침서 §4 금지 표현]. 예측·분류 ML 모델, 서술문(`mdr_text`) NLP [판단 — PRD §4 범위와 3일 일정 밖]. 같은 입력이면 항상 같은 출력이 나오며 무작위성·학습 파라미터가 없다(T9 표본 추출의 고정 시드만 예외).

### 0.1 출력별 세는 단위와 따라붙는 한계

각 출력은 아래 단위만 센다. 화면에서 이 출력을 보여 줄 때 오른쪽 한계 문구(PRD §5-6)가 같은 화면에 있어야 한다.

| 출력 | 세는 단위 | 세지 않는 것 | 따라붙는 한계 (PRD §5-6) |
|---|---|---|---|
| A1·A2 연도별 보고 수 | 보고(`mdr_report_key`) | 사건·환자·기기 수, 사용량 | 보고 수 ≠ 발생률, 2025 급증(D-004), 2019-06 이전 ASR 없음, 마지막 해는 부분 연도 |
| A2 범주 | 보고자가 고른 `event_type` | 인과관계 | event_type은 인과관계가 아님 |
| A3 문제 유형 | 그 문제 값을 가진 보고 | 문제 발생 횟수 | 자리표시 값("No Known Device Problem" 등)도 원문대로 셈. 한 보고에 여러 값 |
| A4·A5 리콜 | 리콜 이벤트(`res_event_number`) | 제품 수량, 리콜 등급 | 등급 필드 없음(PRD §4) |
| A6 PHL 사례 | 보고 | 사건 수 | PHL은 VMSR 대상: 보고 1건이 여러 사건 |

## 1. 핵심 기능 → 필요한 데이터·모델 추적표

화면 요소 대응 (PRD F1.4 §5): S-01 코드 선택·S-06 주석 = 공통 틀, S-02 = 기능 A, S-03 = 기능 B, S-04 = 기능 C, S-05 = 기능 D.

| 화면 요소 (PRD §5) | 질문 | 입력 테이블 | 집계 모델 | 앱 파일 |
|---|---|---|---|---|
| S-01 제품코드 선택 (NAY/PHL) | — | `devices`(선택) | — | `meta.json` |
| S-02 NAY 연도별 보고 수 (event_type 누적, 연도별 합계 숫자 표시) | Q1 | `events` | A1, A2 | `nay_yearly.csv` |
| S-03 NAY 상위 문제 유형 Top 10 | Q2 | `events`, `event_problems` | A3 | `nay_top_problems.csv` |
| S-04 관련 리콜 표 (NAY·PHL) + NAY 원인별 리콜 이벤트 수 표 (PRD §5-4, D-015) | Q3 | `recalls`, `recall_products` | A4, A5 | `recalls_table.csv`, `nay_recall_causes.csv` |
| S-05 PHL 사례 목록 | — | `events`, `event_problems` | A6 | `phl_cases.csv` |
| S-06 고정 문구 + 스냅샷 날짜 + 요약 보고 건수 + 출처 표기(PRD §9) | — | `manifest`, `events` | A7 | `meta.json` |
| 가설 판정 (PRD §2) | Q1–Q3 | 앱 파일 + 비교 경로 | A1-Q1, A3, A5, J1 | `results/judgment.csv` |

전체 추적 행렬(규칙·요소 × 데이터·식·테스트)은 §8.2에 있다.

**화면에 보이는 값 [요구, PRD §5, D-015]:** S-02는 연도별 범주 막대와 연도 합계 `n(y)` 숫자. S-03은 `rank`·`problem`·`n_reports`. S-04는 `recalls_table.csv` 전 열과, NAY일 때 `nay_recall_causes.csv` 전 행(`n_recall_events` 내림차순 → 원인 사전순). S-05는 `phl_cases.csv` 전 열. A1-Q1·A3-Q2·A5의 **답 자체를 따로 강조하는 요소는 만들지 않는다.**

## 2. 원천 데이터 (L0)

| 원천 | 엔드포인트 | 검색 필드 | 범위 코드 | 라이선스 |
|---|---|---|---|---|
| MAUDE 이상사례 | `device/event` | `device.device_report_product_code` | NAY, PHL | CC0 |
| 리콜 | `device/recall` | `product_code` | NAY, PHL | CC0 |
| 분류 | `device/classification` | `product_code` | NAY, PHL | CC0 |

- **스냅샷 날짜는 값으로 적지 않는다.** 원본은 `data/raw/manifest.json`의 `"<endpoint>/<code>".last_updated`이고, 커밋되는 사본은 `tests/fixtures/manifest_snapshot.json`(§8.1)이다. Day 1 조회값은 decision_log 하단에 있다.
- 수집: `scripts/fetch_openfda.py` (search_after, API 키 필수 — PRD §9). 참고용 코드(QSM·OJP·OLO·HAW)도 원본은 받지만 L1 이후로 넘기지 않는다 [요구, D-001].
- 저장: `data/raw/<endpoint>/<code>/page_NNNNN.jsonl.gz` (한 줄 = 레코드 1건, 원본 그대로). 커밋하지 않는다(`.gitignore`).
- manifest 항목: `{total, records, pages, last_updated, fetched_at, done}`. 수집 완료 조건 = `records == total` 그리고 `done == true` (plan C1).
- 쓰지 않는 원천: enforcement(D-002), 510k·UDI·해외 데이터(D-009), GMDN 용어(CC0 아님).

## 3. 정제 데이터 모델 (L1, `data/processed/*.parquet`)

- **커밋하지 않는다** [제안값 S6]. NAY 15만 건 규모라 저장소에 두지 않고, 새 클론의 테스트는 §8.1의 ①② 층만으로 통과하게 한다.
- 필드 존재·자료형·날짜 형식의 근거 [실측]: `python -I scripts/exploration/05_fields.py PHL` (2026-12-16 실행, PHL event 57건·recall 3건·classification 1건, 키·자료형·형식 패턴만 출력). NAY는 C1 이후 같은 스크립트로 확인한다.

### 3.0 형 변환 규칙 [제안값 S9]

| 필드 | 원본 형식 [실측, 05_fields] | 변환 | 실패 시 |
|---|---|---|---|
| event `date_received` | `YYYYMMDD` | `date` | **파이프라인 중단(예외)**. R2 연도 기준이라 결측을 허용하지 않는다 |
| event `date_of_event`, `date_changed` | `YYYYMMDD` | `date` | `null`, `meta.date_parse_failures[필드]` += 1 |
| recall `event_date_initiated` | `YYYY-MM-DD` | `date` | `null`, 같은 카운터 |
| `noe_summarized` | 문자열 | `int` | 빈 문자열·비숫자 → `null` |
| `device_sequence_number` | 문자열 | `int`로 바꿔 **숫자** 비교 | 비숫자 → 정렬 맨 뒤 |
| `summary_report_flag` | `Y`/`N` | `bool` | 그 밖의 값 → `null` |

### 3.1 관계도

```mermaid
erDiagram
    events ||--o{ event_problems : "mdr_report_key, product_code"
    recalls ||--|{ recall_products : "res_event_number, product_code"
    devices |o..o{ events : "product_code (선택 표)"
    devices |o..o{ recalls : "product_code (선택 표)"
    events {
        string mdr_report_key PK
        string product_code PK
    }
    event_problems {
        string mdr_report_key FK
        string product_code FK
        string problem
    }
    recall_products {
        string product_res_number PK
        string res_event_number FK
        string product_code
    }
    recalls {
        string res_event_number PK
        string product_code PK
    }
    devices {
        string product_code PK
    }
```

- `devices`는 머리글 표시용 선택 표라 점선으로 그렸다. 없어도 다른 표와 집계가 성립한다.
- `events`↔`recalls`는 직접 연결하지 않는다. 둘은 `product_code`로만 같은 화면에 놓인다(R5). 보고와 리콜을 1:1로 잇는 키는 원천에 없다.

### 3.2 `events` — 1행 = (보고 1건, 일치 제품코드)

PK = (`mdr_report_key`, `product_code`) [제안값 S10]. 한 보고에 NAY와 PHL device가 함께 있으면 두 코드에 각각 1행으로 들어가고, 각 코드의 집계에서 1건씩 센다(R4: "제품코드가 일치하는 device가 있는 보고"). PHL에서는 그런 보고가 0건이다 [실측, 05_fields]. NAY는 C1 이후 확인한다.

| 필드 | 자료형 | 원천 | 규칙 |
|---|---|---|---|
| `mdr_report_key` | str | `mdr_report_key` | R1 중복 제거 키 |
| `product_code` | str | `device[].device_report_product_code` | R4: 이 값이 일치하는 device가 하나라도 있는 보고만. 일치는 앞뒤 공백 제거 + 대문자로 비교(D-019). 값 ∈ {NAY, PHL} |
| `date_received` | date, not null | `date_received` | R2 연도 기준. 결측 비율은 아직 [미확인](NAY는 C1 이후 05_fields로 확인). §3.0에 따라 파싱 실패 시 멈추므로 결측이 있으면 C2에서 드러난다 |
| `year_received` | int | `date_received` | R2 |
| `date_of_event` | date, nullable | `date_of_event` | 참고용, 집계에 쓰지 않음 |
| `event_type` | str, nullable | `event_type` | 원문 그대로. 화면 범주는 A2 |
| `summary_report_flag` | bool, nullable | `summary_report_flag` | R7 |
| `noe_summarized` | int, nullable | `noe_summarized` | R7: 저장만, 집계에 곱하지 않음 |
| `brand_name` | str | 일치 device의 `brand_name` | 일치 device가 여럿이면 `device_sequence_number`(숫자)가 가장 작은 것 [제안값 S2] |
| `manufacturer_raw` | str | 일치 device의 `manufacturer_d_name` | 원문, 같은 device |
| `manufacturer_norm` | str | `manufacturer_raw` | R3 (아래) |
| `n_devices_matched` | int | `device[]` | R4 확인용 (≥1) |
| `date_changed` | date, nullable | `date_changed` | R1 대표 레코드 선택용 |

**R1 대표 레코드 [제안값 S1]:** 같은 `mdr_report_key` 레코드가 여럿이면 `date_changed`가 가장 늦은 것, 같거나 null이면 수집 순서(페이지 번호, 줄 번호)상 마지막 것. 버린 레코드 수 → `meta.r1_dropped[code]`. PHL은 57/57 고유 [실측, 05_fields].

**R3 정규화 [제안값 S11]** (표시용, 비교·집계에 쓰지 않음): ① 대문자화 ② `.` `,` 제거 ③ 연속 공백을 하나로, 앞뒤 공백 제거 ④ 끝부분 접미사를 표준형으로: 마지막 단어 `INCORPORATED`→`INC`, `LIMITED`→`LTD`, 마지막 단어 `LLC` 또는 마지막 세 단어 `L L C`→`LLC`. 접미사를 지우지 않고 표준형으로 남긴다.

**불변식:**
- (`mdr_report_key`, `product_code`) 고유, `product_code ∈ {NAY, PHL}`, `n_devices_matched ≥ 1`
- `date_received` 결측 0 (§3.0에 따라 실패하면 파이프라인이 멈추므로 성립)
- 원본 행 수(R1 전) = `manifest["event/<code>"].total` (±0)

### 3.3 `event_problems` — 1행 = (보고, 제품코드, 문제 유형)

| 필드 | 자료형 | 원천 | 규칙 |
|---|---|---|---|
| `mdr_report_key`, `product_code` | str, FK → events | | |
| `problem` | str | `product_problems[]` (보고 단위 리스트) | 원문 그대로, 제외·병합하지 않음 [요구, PRD §2 Q2]. 앞뒤 공백만 제거. 제거 후 빈 문자열이면 행을 만들지 않고 `meta.problems_missing`에 포함 |

- 한 보고 안에서 같은 값이 반복되면 1행으로 줄인다(R4: 보고 단위로 센다). PK = (`mdr_report_key`, `product_code`, `problem`).
- 필드가 없거나 빈 리스트인 보고는 행이 없다 → `meta.problems_missing[code]`.
- `patient_problems`, `mdr_text`는 범위 밖이라 저장하지 않는다.

### 3.4 리콜 — `recall_products`(계산용)와 `recalls`(표시용)

원본 recall 레코드는 제품(`product_res_number`) 단위다. **Q3 계산은 묶기 전 표(`recall_products`)에서 하고, 표시는 묶은 표(`recalls`)로 한다** [제안값 S5, PRD §2 Q3 정의에 맞춤].

**`recall_products`** — 1행 = 원본 레코드 1건. PK = `product_res_number`.
열: `product_res_number`, `res_event_number`, `product_code`, `event_date_initiated`, `root_cause_description`(앞뒤 공백 제거), `reason_for_recall`, `recall_status`.
불변식: 행 수 = `manifest["recall/<code>"].total`.

**`recalls`** — 1행 = (`res_event_number`, `product_code`). 한 이벤트가 NAY와 PHL 제품을 함께 가지면 코드마다 1행(S10과 같은 원칙).

| 필드 | 묶을 때 규칙 |
|---|---|
| `res_event_number`, `product_code` | PK |
| `event_date_initiated` | 최솟값 |
| `root_cause_display` | 고유 값을 사전순으로 `" / "` 연결. **표시 전용, 계산에 쓰지 않는다.** 고유 값이 2개 이상인 이벤트 수 → `meta.recall_cause_conflicts[code]` |
| `reason_for_recall` | `product_res_number` 오름차순 첫 행의 값 |
| `reason_summary` | `reason_for_recall`이 200자를 넘으면 앞 200자 + "…", 아니면 그대로 |
| `recall_status` | `product_res_number` 오름차순 첫 행의 값. 고유 값이 2개 이상인 이벤트 수 → `meta.recall_status_conflicts[code]` |
| `n_products` | 묶은 행 수 |

- 리콜 등급(Class I/II/III)은 recall 엔드포인트에 필드가 없어 쓰지 않는다 [요구, PRD §4].
- 불변식: `recalls` 행 수 = 코드별 `uniq(recall_products.res_event_number)`.

### 3.5 `devices` — 1행 = 제품코드 (선택 표)

`product_code`(PK), `device_name`, `device_class`, `regulation_number`, `summary_malfunction_reporting`(VMSR 대상 여부 확인용). 화면 머리글 표시용이며, 시간이 부족하면 뺀다(plan B표 아래 제외 순서 2번).

## 4. 앱용 집계 데이터 모델 (L2, `data/app/`) [제안값 S6]

앱은 실행 중 API를 부르지 않고 이 파일만 읽는다 [요구, PRD §4]. 파일이 작아 **커밋한다**(새 클론에서 앱·테스트가 네트워크 없이 동작).

| 파일 | 1행 | 열 | 모델 |
|---|---|---|---|
| `nay_yearly.csv` | (연도, 범주) | `year`, `event_category`, `n_reports`, `is_partial_year` | A1, A2 |
| `nay_top_problems.csv` | 문제 유형 (상위 10 + 10위 동점) | `rank`, `problem`, `n_reports` | A3 |
| `nay_recall_causes.csv` | 원인 | `root_cause_description`, `n_recall_events` | A5 |
| `recalls_table.csv` | (리콜 이벤트, 코드) | `product_code`, `res_event_number`, `event_date_initiated`, `root_cause_display`, `reason_summary`, `recall_status` | A4 |
| `phl_cases.csv` | PHL 보고 | `date_received`, `brand_name`, `manufacturer_norm`, `event_type`, `problems`(`; `로 연결, 사전순), `summary_report_flag` | A6 |
| `meta.json` | — | 아래 | A7 |

`meta.json` 키: `snapshot` {`"<endpoint>/<code>"`: {`last_updated`, `fetched_at`}}, `y_last`, `totals` {코드별 원본 행 수·R1 후 건수}, `summary_reports` {코드별 R1 후 `events`에서 `summary_report_flag = true` 건수}, `r1_dropped`, `problems_missing`, `date_parse_failures`, `recall_cause_conflicts`, `recall_status_conflicts`, `attribution`(PRD §9 출처 문구 원문), `devices` {코드별 이름·등급, 선택}.

비율(문제 유형 점유율 등)은 만들지 않는다. 발생률로 오독될 수 있고 PRD §5에 없다.

## 5. 집계 모델 (계산식)

기호: E = `events`, P = `event_problems`, RP = `recall_products`, R = `recalls`. `|·|`는 행 수, `uniq(·)`는 고유 값 수. 아래 첨자는 `product_code`.

**기준 날짜 [제안값 S12]:**
- `Y_last` = `manifest["event/NAY"].last_updated`의 연도. 이 해가 부분 연도다.
- 화면 표기: S-02 아래에는 `event/NAY`의 `last_updated`, S-04에는 해당 코드 `recall/<code>`의 `last_updated`, S-05에는 `event/PHL`의 `last_updated`. 값이 `null`(리콜 0건 등)이면 "해당 없음(리콜 0건)"으로 표시한다.
- 테스트 기대값을 얻는 count 쿼리(T13)의 `meta.last_updated`는 manifest의 같은 엔드포인트 값과 같아야 한다. 다르면 그 기대값을 쓰지 않고 다시 수집·조회한다.

| ID | 출력 | 정의 |
|---|---|---|
| **A1** | NAY 연도별 보고 수 | `n(y) = |{e ∈ E_NAY : e.year_received = y}|`, `y ∈ [y_min, Y_last]`, `y_min = min(E_NAY.year_received)`. 보고가 없는 해는 `n(y) = 0`으로 채운다. 요약 보고도 1건(R7). `is_partial_year = (y = Y_last)` |
| **A2** | event_type 범주 | `Malfunction`, `Injury`, `Death`는 그대로. 그 밖의 값과 결측은 `Other/Unknown` [S3, D-017 확정]. 불변식: 연도별 범주 합 = `n(y)` |
| **A1-Q1** | Q1 답 | 정의역 `y ∈ [y_min + 1, Y_last − 1]`(완전한 연도만, PRD §2). `Δ(y) = n(y) − n(y−1)`, `y* = argmax Δ(y)`, 동점이면 이른 해 [제안값 S4]. 출력 = (`y*`, `Δ(y*)`, 비율 `Δ(y*)/n(y*−1)`). `n(y*−1) = 0`이면 비율은 "정의 불가" |
| **A3** | NAY Top 10 문제 유형 (Q2는 상위 3) | `c(p) = |{e ∈ E_NAY : (e, p) ∈ P}|` (보고 수, R4). 정렬: `c` 내림차순 → `problem` 사전순. `rank`는 경쟁 순위(같은 `c`는 같은 번호, 다음 번호는 건너뜀: 1,2,3,3,5). `rank ≤ 10`인 값을 모두 포함한다(10위 동점 포함). 빈 문자열 `problem`은 §3.3에서 행을 만들지 않으므로 세지 않는다 |
| **A3-Q2** | Q2 답 | 상위 3의 경계값 `c₃` = 3번째 값의 `c`. `확정 = {p : c(p) > c₃}`, `경계 = {p : c(p) = c₃}`. 동점이 없으면 답 = 상위 3개 |
| **A4** | 리콜 표 | `R`에서 선택 코드의 행, `event_date_initiated` 내림차순 → `res_event_number` 오름차순 |
| **A5** | NAY 리콜 원인 (Q3 답) | `k(c) = uniq({rp.res_event_number : rp ∈ RP_NAY, rp.root_cause_description = c})` — **묶기 전 제품 단위 표에서** 센다. 원인이 둘인 이벤트는 두 원인에 각각 1로 들어간다. Q3 답 = `argmax k(c)`와 `k`, 동점이면 모두 [제안값 S4]. `root_cause_description`이 null·빈 문자열이면 `c = "(원인 없음)"` 한 범주로 세고 표에도 그 이름으로 보이며, Q3 답이 이 범주이면 그대로 답으로 둔다(제외하지 않음, PRD §2) |
| **A6** | PHL 사례 목록 | `E_PHL` 전체, `date_received` 내림차순 → `mdr_report_key` 오름차순. 통계(A1–A3)는 계산하지 않는다 [요구, PRD §5] |
| **A7** | 화면 주석 값 | §4 `meta.json`의 스냅샷 날짜(R6), 코드별 요약 보고 건수(R7), 원본·R1 후 건수, 출처 문구 |
| **J1** | 가설 판정 | §6 |

**기대값 (plan C6, T13) [요구, PRD §2, D-016]:** A1-Q1·A3-Q2·A5의 답은 `scripts/expected_answers.py`가 `data/raw/`를 직접 읽어 계산한다. 이 스크립트는 `src/`를 import하지 않고 R1·R2·R4·R5 정의를 따로 구현한다(같은 코드로 기대값과 L2를 만들면 순환 검증이 되므로). 결과와 `last_updated`를 `tests/fixtures/expected_answers.json`에 고정한다.

**`count` 교차 확인:** 같은 답을 openFDA `count` 쿼리로도 구해 조회 URL과 함께 같은 파일의 `count_check`에 적는다. 검색 필드 `device.device_report_product_code`로 R4의 포함 조건은 적용되지만, `count`는 R1(중복 제거)을 적용하지 못하고 Q3에서는 이벤트가 아니라 제품 레코드를 셀 수 있다. 그래서 건수 차이는 기록만 하고, Q1의 해·Q2의 3개 집합·Q3의 원인이 같은지를 단언한다(PRD §2 일치 기준과 같음).

**교차 확인 실패 분기 [요구, PRD §2, D-016]:** 독립 스크립트 답 ≠ `count` 답이면 ① 독립 스크립트를 `count`의 단위(`--count-units`: R1 미적용 레코드, Q3는 제품 레코드)로 다시 돌린다 ② 그 결과가 `count`와 같으면 `discrepancies`에 `unit_difference`로 적고 기대값은 그대로 둔다 ③ 다르면 `bug`로 적고 C6을 멈춘다. 분류는 이 기계적 규칙만으로 하며 결과를 본 뒤 A 정의를 바꾸지 않는다.

## 6. 가설 판정 기록 모델 (J1, `results/judgment.csv`) [제안값 S8]

PRD §2 측정 방법을 기록하는 스키마. 1행 = (질문, 경로) 1회 실행. **이 절의 규칙은 C9(판정 실행) 전에 커밋되어야 한다.**

| 열 | 값 |
|---|---|
| `question` | Q1 / Q2 / Q3 |
| `path` | `baseline` / `dashboard`. baseline의 구체 경로는 PRD §11 미결 1에서 확정한 것을 쓰고, 그 D 번호를 `path_ref`에 적는다 |
| `match` | 이 행의 답이 기대값과 일치하는지 (아래 일치 규칙). `no_answer`·시간 초과면 `false` |
| `no_answer` | 절차 마지막 단계까지 후보가 없어 멈췄는지 (PRD §2 종료 규칙) |
| `path_ref` | 비교 경로를 확정한 D 번호 |
| `order` | 1 = 비교 경로 먼저 (PRD §2) |
| `seconds` | 질문을 읽은 뒤 답을 적을 때까지 (스톱워치). 상한 초과면 상한값 |
| `timed_out` | 상한 초과 여부 |
| `answer` | 처음 보인 후보를 적은 원문 (`no_answer`·시간 초과면 빈 값). Q2는 정확히 3개 |
| `answer_key` | 일치 판정용 정규형 (아래) |
| `count_note` | 건수 (일치 조건 아님) |
| `run_at` | 실행 시각 |
| `outcome` | dashboard 행에만: `pass` / `baseline_no_answer` / `fail` (PRD §2 판정) |
| `reason` | `fail`이면 `dashboard_mismatch` / `not_faster` / `baseline_different_answer` |

**일치 규칙 (행마다, 즉 경로별로 따로 적용):** 기대값은 `tests/fixtures/expected_answers.json`(C9 전 커밋)의 A1-Q1·A3-Q2·A5 값이다.
- 정규화 `norm(s)` = 유니코드 casefold → 앞뒤 공백 제거 → 연속 공백을 하나로. 의미가 비슷한 표기를 같은 것으로 보는 대응(동의어·번역)은 하지 않는다.
- Q1: `answer_key` = 연도(정수). 같으면 일치.
- Q2: `answer_key` = `norm`한 3개 항목의 집합 `X`. A3-Q2에 경계 동점이 없으면 `X`가 상위 3 집합과 같아야 일치. 경계 동점이 있으면 `확정 ⊆ X ⊆ 확정 ∪ 경계`이면 일치(동점 해소 순서를 어느 경로도 재현할 필요가 없으므로). dashboard·baseline 모두 같은 규칙.
- Q3: `answer_key` = `norm`한 원인. A5 동점이면 동점 원인 중 하나와 같으면 일치.

**종료 조건 [요구, PRD §2]:** 처음 보인 후보를 적으면 멈춘다. 절차 끝까지 후보가 없으면 `no_answer = true`. 600초를 넘으면 `seconds = 600`, `timed_out = true`. 두 경우 모두 `match = false`.

**판정 [요구, PRD §2 — 정의는 PRD에만 둔다]:** 질문 q마다 `d` = dashboard 행, `b` = baseline 행.
`outcome(q)` = `fail` if `¬match(d) ∨ seconds(d) ≥ seconds(b)`; else `pass` if `match(b)`; else `baseline_no_answer` if `no_answer(b) ∨ timed_out(b)`; else `fail`(`baseline_different_answer`).
전체 = `지지` if 모두 `pass`; `기존 경로 미응답` if `fail` 없음 ∧ `baseline_no_answer` ≥ 1; 그 외 `기각`. 결과 문장의 주장 상한과 Q1 / Q2·Q3 분리 보고는 PRD §2. 이 판정의 방법 등급 상한은 구조적으로 C다.

## 7. 데이터 품질 검사 (테스트 목록)

층: **①** 합성 데이터만 필요 · **②** 커밋된 fixture·L2 파일 필요 · **③** `data/raw/` 필요 (`@pytest.mark.raw`, 원본이 없으면 skip). ①②는 새 클론에서 네트워크 없이 돈다.

| # | 검사 | 대상 | 층 | 카드 |
|---|---|---|---|---|
| T1 | `manifest_snapshot`의 `total` = `meta.totals`의 원본 행 수 (±0). **커밋된 기록끼리의 일관성 검사**이며 다시 계산하지 않는다(재계산은 T1r) | L0·L2 | ② | C4 |
| T1r | 원본 행 수 = manifest `total` (±0) | L0 | ③ | C1·C4 |
| T2 | R1 — 같은 키 2건 → 1건, 늦은 `date_changed` 유지, 동률이면 수집 순서 마지막 | events | ① | C2 |
| T3 | R2 — 연도 = `date_received` 연도, `date_received` 파싱 실패 시 예외 | events | ① | C2 |
| T4 | R3 — `"Acme Robotics, Inc."`·`"ACME ROBOTICS INCORPORATED"` → 같은 값, `"Foo, L.L.C."`·`"Foo L. L. C."`·`"FOO LLC"` → `FOO LLC`, `"Bar Limited"` → `BAR LTD` | events | ① | C2 |
| T5 | R4 — device 2개 중 1개만 일치해도 포함, 0개면 제외, NAY·PHL 둘 다 있으면 두 행 | events | ① | C2 |
| T5b | R4 — 한 보고 안 같은 문제 값 2번 → `event_problems` 1행 | event_problems | ① | C2 |
| T6 | R5 — 같은 `res_event_number` 제품 3건 → `recalls` 1행, 묶기 규칙(최솟값 날짜, 200자 요약, 충돌 카운터) | recalls | ① | C3 |
| T7 | R7 — 요약 보고(`noe_summarized`=50)도 1건 | A1 | ① | C4 |
| T8 | A2 범주 합 = A1 연도 합 | L2 | ② | C4 |
| T9 | 원문 대조 10건: fixture 원문(필요 필드만)을 변환한 결과 = fixture 기대 L1 행 | L1 | ② | C4 |
| T9r | 같은 10건 키로 실제 L1 행 = 원본 레코드 필드 | L1 | ③ | C4 |
| T10 | AppTest: §1 "화면에 보이는 값"의 요소별 값 = L2 값(S-02 합계 숫자, S-03 표, S-04 리콜 표·NAY 원인별 표, S-05 표), 고정 문구 4개·스냅샷 날짜·요약 보고 건수·출처 문구 표시, NAY↔PHL 전환(PHL에서 S-02·S-03·원인별 표 없음), Q 답 강조 요소 없음 | 앱 | ② | C7 |
| T11 | 빈 결과: 리콜 0건·`last_updated` null 코드도 화면이 깨지지 않고 "해당 없음" 표시 | 앱 | ① | C7 |
| T12 | 날짜 형식별 파싱: `YYYYMMDD`, `YYYY-MM-DD`, 잘못된 값 → §3.0 정책대로 | L1 | ① | C2·C3 |
| T13 | L2에서 계산한 Q1·Q2·Q3 답 = `expected_answers.json`의 독립 스크립트 값 (§5) | L2 | ② | C6 |
| T14 | A1-Q1: Δ 최대 해, 동점 → 이른 해, 부분 연도 제외, 0건 연도 채움, `n(y−1)=0` 비율 "정의 불가" | A1 | ① | C4 |
| T15 | A3: 정렬·사전순 동점 해소·경쟁 순위 번호(1,2,3,3,5)·10위 동점 포함·Q2 경계 집합 | A3 | ① | C4 |
| T16 | A5: 원인이 둘인 이벤트가 두 원인에 각각 1, 동점 모두 반환, null 원인 → "(원인 없음)" 범주 | A5 | ① | C4 |
| T17 | A4·A6 정렬 순서 | A4·A6 | ① | C4 |
| T18 | J1: 정규화, Q2 경계 동점 일치(두 경로 모두)·3개 아님 → 불일치, 시간 초과·`no_answer` → `match=false`, baseline 미응답 + dashboard 일치·더 빠름 → `baseline_no_answer`(지지 아님), baseline 다른 답 → `fail`, 전체 3분류 | J1 | ① | C6 |
| T19 | 교차 확인 분기: 합성 원본에서 `--count-units` 결과 = `count` 값 → `unit_difference`, 다르면 `bug` 예외. 기대값 스크립트가 `src/`를 import하지 않음(모듈 검사) | 스크립트 | ① | C6 |

T9·T9r 표본 [제안값 S7]: `events`(NAY ∪ PHL)에서 시드 `20261216`으로 10건. 기대 L1 행은 `src/` 코드가 아니라 원문에서 필드를 직접 읽어 만든 뒤 사람이 한 번 확인해 고정한다(변환 코드로 기대값을 만들면 순환 검증이 되므로).

## 8. 재현성과 추적

### 8.1 커밋 정책과 PRD §8-1

| 경로 | 커밋 | 내용 |
|---|---|---|
| `data/raw/` | 안 함 | 원본 (`.gitignore`) |
| `data/processed/` | 안 함 | L1 parquet (`.gitignore`) |
| `data/app/` | 함 | L2 (§4) |
| `tests/fixtures/manifest_snapshot.json` | 함 | C1 직후 manifest 사본 |
| `tests/fixtures/raw_sample_10.jsonl` | 함 | T9 원문 10건 (§3 필드만, `mdr_text`·연락처 제외) |
| `tests/fixtures/expected_l1_10.json` | 함 | T9 기대 L1 행 |
| `tests/fixtures/expected_answers.json` | 함 | T13 기대값 + 조회 URL + `last_updated` |

PRD §8-1의 세 조건은 ①② 층으로 충족한다: "무작위 10건 원문 대조" = T9, "수집 총계 = manifest `total`(±0)" = T1, "새 클론에서 네트워크 없이 통과" = ③ 층은 원본이 없으면 skip. ③ 층(T1r·T9r)은 원본이 있는 작업 환경에서 추가로 돈다.

### 8.2 추적 행렬 (빈 칸 0)

| PRD 항목 | 데이터 | 계산식 | 테스트 |
|---|---|---|---|
| §5-1 코드 선택 | `meta.json`, `devices` | — | T10 |
| §5-2 연도별 보고 수 | `events` | A1, A2 | T8, T14, T10 |
| §5-3 문제 유형 Top 10 | `event_problems` | A3 | T15, T10 |
| §5-4 리콜 표 | `recalls`, `recall_products` | A4, A5 | T6, T16, T17, T10 |
| §5-5 PHL 사례 목록 | `events`, `event_problems` | A6 | T17, T10 |
| §5-6 고정 문구·주석 | `meta.json` | A7 | T10, T11 |
| §9 출처 표기 | `meta.attribution` | A7 | T10 |
| R1 중복 제거 | `events` | §3.2 S1 | T2 |
| R2 연도 기준·부분 연도 | `events` | A1, A1-Q1 | T3, T12, T14 |
| R3 제조사명 | `events.manufacturer_norm` | §3.2 S11 | T4 |
| R4 device 필터·보고 단위 | `events`, `event_problems` | A3 | T5, T5b |
| R5 리콜 연결·고유 수 | `recall_products`, `recalls` | A5 | T6, T16 |
| R6 스냅샷 날짜 | `manifest_snapshot`, `meta.snapshot` | §5 기준 날짜 | T1, T10, T11. README 표기는 자동 테스트가 아니라 C9 체크리스트 항목으로 확인 |
| R7 요약 보고 | `events.summary_report_flag` | A1, A7 | T7, T10 |
| §2 Q1–Q3 답 | L2 | A1-Q1, A3-Q2, A5 | T13, T14–T16, T19 |
| §2 판정 | `results/judgment.csv` | J1 | T18 |
| §8-1 원문 대조·총계 | fixtures | — | T9, T1 (T9r, T1r) |

## 9. 이 문서에서 새로 정한 값 (제안값 목록)

모두 D-013–D-017로 기록했다. 바꾸려면 새 D 번호.

| # | 제안값 | 근거 |
|---|---|---|
| S1 | R1 대표 레코드 = 가장 늦은 `date_changed`, 동률이면 수집 순서 마지막 | follow-up 보고가 최신 정보를 담음 |
| S2 | 일치 device가 여럿이면 `device_sequence_number`(숫자)가 가장 작은 것의 브랜드·제조사 | 결정적 선택 |
| S3 | A2 네 번째 범주 `Other/Unknown` — **확정 (D-017)** | 그래프 합 = 보고 수 유지. PRD F1.4 §5 기능 A에 반영. NAY `event_type` 값을 보기 전에 정함 |
| S4 | Q1 동점 → 이른 해, Q3 동점 → 모두 | 결정적 답 |
| S5 | 리콜: 계산은 제품 단위 표, 표시는 이벤트 단위 표(§3.4 묶기 규칙) | PRD Q3 정의를 지키면서 표 1행 = 이벤트 1건 |
| S6 | L1 커밋 안 함, L2(CSV + JSON) 커밋 | 새 클론에서 네트워크 없이 실행 (PRD §8-1) |
| S7 | 원문 대조 fixture 10건(필요 필드만) + 독립적으로 만든 기대 L1 행, 시드 `20261216` | 원본 전체 커밋 금지와 오프라인·비순환 테스트를 함께 만족 |
| S8 | `results/judgment.csv` 스키마(`match` 열 포함), 일치 정규화, Q2 경계 동점 규칙. `no_answer`·`outcome`·`reason` 열. 시간 상한 600초·종료 규칙·판정은 D-015·D-016으로 PRD §2 [요구]가 됨 | PRD §2 측정을 기계적으로 판정 |
| S9 | 필드별 날짜 형식·형 변환·실패 정책(§3.0) | [실측] 05_fields: event `YYYYMMDD`, recall `YYYY-MM-DD`, 숫자 필드가 문자열 |
| S10 | `events`·`recalls` PK에 `product_code` 포함(다중 코드 시 코드마다 1행) | R4 문장을 그대로 적용 |
| S11 | R3 접미사를 지우지 않고 표준형(`INC`/`LLC`/`LTD`)으로 | 표시용이라 원래 형태에 가깝게 |
| S12 | 기준 날짜: `Y_last` = `event/NAY` `last_updated` 연도, 화면 표기 날짜는 출력별 엔드포인트, count 기대값은 같은 `last_updated`에서만 | 엔드포인트마다 갱신일이 다름 |

## 10. 미확인

- NAY 원본에서 §3 필드·자료형·날짜 형식이 PHL과 같은지. C1 이후 `05_fields.py NAY`로 확인(건수와 키만).
- NAY에서 `mdr_report_key` 중복 수, 여러 제품코드를 가진 보고 수.
- NAY `event_type` 값 목록(A2 매핑 대상). 값 목록만 보고 건수는 보지 않는다.
- NAY recall에서 한 `res_event_number` 안에 원인이 여럿인 이벤트가 있는지(S5가 실제 답에 영향을 주는지).
- TPLC·cfMAUDE·cfRES의 문제 유형·원인 표기가 openFDA 원문과 같은지(J1 정규화로 충분한지).
- `count=product_problems.exact`, `count=root_cause_description.exact` 쿼리가 T13 단언을 뒷받침하는지(API 미호출).
