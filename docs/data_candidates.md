# 공개 데이터 후보 비교표 — 로봇 의료기기 시판 후 안전 신호

> 조사일 2026-12-16 · **메타데이터만 확인** (원본 미다운로드, HEAD 요청·데이터 사전·API `count`/`total`만 사용)
> 분석 결과(연도 추이, 상위 범주, 비율)는 보지 않았다. 아래 숫자는 모두 표본 크기·결측률·파일 크기다.
> "미확인" = 공식 문서에서 직접 확인하지 못함. 이 문서는 참고 자료이며, 범위를 바꾸려면 `decision_log.md`에 D 번호로 기록한다.

## 1. 요약 비교표

적합도: ◎ 본 데이터 후보 · ○ 보조(연결·검증·맥락) · △ 참고만 · ✕ 부적합

| ID | 데이터셋 | 라이선스 | 표본 수 (로봇 관련) | 형식·용량 | 적합도 | 한 줄 이유 |
|---|---|---|---|---|---|---|
| U1 | openFDA device/event (MAUDE) | CC0 | 전체 27,115,485 · NAY 149,905 · HAW 43,201 · OLO 21,309 · SCV 2,589 · DXX 86 · PHL 57 | JSON API / 벌크 zip 380개 19.0 GB | ◎ | 제품코드 필터, 현재 사용 중 |
| U2 | openFDA device/recall | CC0 | 전체 60,008 · NAY 248 · HAW 202 · OLO 115 · DXX 4 · PHL 3 | JSON / 277.7 MB | ◎ | `product_code`로 연결 가능 |
| U3 | openFDA device/enforcement | CC0 | 전체 40,769 · 로봇 코드 모두 0 | JSON / 92.0 MB | ✕ | `product_code` 검색 결과 0건 (D-002) |
| U4 | openFDA classification | CC0 | 7,108 (로봇 후보 코드 15개 확인, §3) | JSON / 3.1 MB | ○ | 제품코드 정의·등급 |
| U5 | openFDA 510k / PMA | CC0 | 510k 176,954 (NAY 167, OLO 451, HAW 430, PHL 26) · PMA 57,674 (로봇 코드 0) | JSON / 238.2 MB · 21.2 MB | ○ | 시판 기기·허가 시점 맥락 (사용량 분모는 아님) |
| U6 | openFDA udi (GUDID) | CC0 (GMDN 용어 제외) | 5,182,695 · NAY 586 · OLO 16,253 · HAW 5,249 · PHL 29 | JSON zip 52개 / 1.89 GB | ○ | UDI-DI→제품코드·모델 정규화 |
| U7 | openFDA registrationlisting | CC0 | 339,276 · NAY 2,768 · OLO 1,887 · HAW 715 · PHL 29 | JSON / 83.7 MB | △ | 제조·등록 업체 목록 |
| U8 | FDA MAUDE 벌크 파일 (MDR Data Files) | 미국 정부 공개(명시 라이선스 미확인) | thru2025 약 2,360만 보고 | 파이프 구분 txt zip, 총 수 GB (§2) | ○ | U1과 같은 원천, 원문에 가까움. 용량이 큼 |
| U9 | FDA ASR 파일 (1999–2019) | 미국 정부 공개 | 미확인 | CSV zip, ASR_PPC 17.8 MB | ○ | **2019-06 이전 요약 보고는 MAUDE에 없음** |
| U10 | VMSR 대상 제품코드 목록 | 미국 정부 공개 | 5,381 코드 | txt 68 KB | ○ | **PHL·OLO·OJP·DXX는 대상, NAY·HAW·SCV·QSM은 비대상** (§4) |
| U11 | FDA TPLC | 미확인 | 제품코드 단위 화면 | 웹 화면만, 내보내기 없음 | △ | 수작업 교차검증용 (가설 판정 Q1–Q3의 "원문 검색" 경로 후보) |
| U12 | FDA Recalls DB (cfRES) | 미확인 | 2002-11 이후 | 웹 화면만, 벌크 없음(미확인) | △ | U2와 중복 |
| U13 | AccessGUDID 벌크 | NLM 출처 표기, GMDN·DUNS 제한 | 5,295,312 Device ID | XML/TXT zip 528 MB | △ | U6과 중복 |
| U14 | ClinicalTrials.gov / AACT | 미확인 | "robotic surgery" 1,414건(결과 보고 96) · "exoskeleton" 482건(결과 51) | PostgreSQL 덤프 약 2.1 GB (2025 기준) | △ | 시판 후가 아닌 임상시험 이상반응 |
| I1 | ICIJ IMDD | **ODbL + CC BY-SA 3.0** | 12만 건 이상 (46개국) | CSV zip 36.4 MB (2025-11-03) | △ | FDA 제품코드 없음, ShareAlike 조건, 갱신 사실상 중단 |
| C1 | Health Canada MDI | 미확인 (canada.ca 일반 약관만) | incident 327,430 · device 350,299 · `79NAY` 29 · `80WTV`(robot) 15 | zip 21 MB / REST API | ○ | **FDA 코드와 같은 체계(`79NAY`)**. 해외 비교 가능. 건수 적음 |
| C2 | Health Canada Recalls & Safety Alerts | OGL–Canada | 미확인 (식품·소비재 포함) | CSV 10.8 MB / JSON 16.0 MB | △ | 기기 코드 없음, 텍스트 매칭 필요 |
| C3 | Health Canada MDALL | 미확인 | 미확인 | JSON/XML API | △ | 기기 유형 코드 없음 |
| K1 | MFDS 의료기기 회수·판매중지 (data.go.kr) | 이용허락 제한 없음 | 미확인 | REST API (키 필요) | △ | 로봇 코드 없음, 품목명 텍스트 검색만 |
| K2 | MFDS 유해사례별 후속조치 | 이용허락 제한 없음 | 미확인 | REST API | △ | 행정조치 위주, 제품 필드 불명 |
| K3 | MFDS 품목허가 정보 | 이용허락 제한 없음 | 미확인 | REST API | △ | 매핑용 |
| B1 | UK MHRA 경보·FSN (GOV.UK) | OGL v3 (추정) | 경보 1,482 (의약품 포함) · 텍스트 "da Vinci" 31 | Search API + HTML 파싱 | △ | 기기 유형 필터 없음 |
| B2 | UK Yellow Card (기기) | — | 공개 데이터 없음 (FOI만) | — | ✕ | |
| A1 | TGA DAEN 기기 | 저작권 제한 | 미확인 (2012-07 이후) | 웹 검색, 300개 초과 시 미표시 | △ | GMDN 필터 가능, 일괄 다운로드 미확인 |
| A2 | TGA DRAC(구 SARA) 리콜 | 저작권 제한 | 미확인 | 웹 → Excel 내보내기(미확인) | △ | |
| E1 | EUDAMED Vigilance | — | **미공개** (2028년 이전 의무화 없음) | — | ✕ | |
| E2 | BfArM / Swissmedic / ANSM FSN | 미확인 | 미확인 | HTML·RSS·PDF | ✕ | 구조화된 데이터 없음 |
| J1 | PMDA 不具合 라인리스트 | 무단 복제 금지 | 미확인 (2004년도 이후) | 웹 검색, CSV 미확인 | △ | JMDN 필터 가능, 재배포 제한 |
| R1 | Alemzadeh 2016 MAUDE 로봇수술 코딩 데이터 (doi:10.6084/m9.figshare.3084655.v2) | **미지정** | 논문 기준 10,624건 (2000–2013) | CSV 약 14.6 MB | ○ | 분류 체계·라벨 검증 참조. 2013년에 끝남. 재배포 금지로 취급 |
| R2 | PyMAUDE 아카이브 (doi:10.5281/zenodo.23537517) | **CC0** | 약 2,610만 보고 (1991–2026) | Parquet 6개 테이블 (text만 4.07 GB) | ○ | U1/U8의 고정 스냅샷 + SHA256. 재현성 근거로 유용 |
| R3 | Embodiment Gap 재현 패키지 (doi:10.5281/zenodo.23418262) | CC BY 4.0 | NAY 집계 포함 | zip 2.9 MB | △ | NAY 건수 교차검증용 (결과 데이터이므로 판정 전에는 열지 않는다) |
| R4 | MADE 벤치마크 (doi:10.18653/v1/2026.acl-long.2148) | MIT | 488,273건, IMDRF 라벨 1,154개 | JSONL 약 720 MB | △ | 서술문 분류 학습용. 로봇 한정 아님. 범위 밖 |
| R5 | AE 개수 by 제품코드·분기 (doi:10.5281/zenodo.23963431) | CC BY 4.0 | 2,079행 | CSV 1.2 MB | ✕ | openFDA 집계와 중복, 로봇 코드 포함 여부 미확인 |
| R6 | HF 리콜 파생셋 (masonmarker, wapplewhite4, emperor-mew) | 유료 게이트 / 10% 샘플 / 외부 API | — | — | ✕ | 유료이거나 불완전, U2와 중복 |
| R7 | JIGSAWS · dVRK · UVA-DSA 운동학·영상 | 비상업 / 미지정 / CC BY | — | — | ✕ | 훈련 과제 데이터, 시판 후 안전 신호 아님 |

외골격(PHL) 사고를 다룬 공개 파생 데이터셋은 찾지 못했다. 원천(U1·U2)만 있다.

## 2. 데이터셋별 세부

### U1–U7 openFDA 디바이스 엔드포인트
- **출처:** https://open.fda.gov/apis/device/ · 벌크 목록 https://api.fda.gov/download.json
- **export 날짜:** event 2026-12-11, recall 2026-12-15, enforcement 2026-12-15, classification·510k·PMA·registrationlisting 2026-12-14, udi 2026-12-15
- **라이선스:** CC0. 출처 표기 권장, FDA 보증 암시 금지. GMDN 용어는 CC0 아님(PRD §9).
- **주요 변수(event):** `mdr_report_key`, `date_received`, `date_of_event`, `event_type`, `device[].device_report_product_code`, `device[].brand_name`, `device[].manufacturer_d_name`, `product_problems`, `patient[].patient_problems`, `mdr_text[]`, `report_source_code`, `type_of_report`
- **주요 변수(recall):** `product_code`, `res_event_number`, `event_date_initiated`, `root_cause_description`, `reason_for_recall`, `recall_status`
- **제한:** `limit` ≤ 1000, `skip` ≤ 25000 → `search_after` 필요. 키 없이 1,000회/일.
- **수신일 범위 (`date_received` 최소~최대):**

  | 코드 | 최초 | 최근 |
  |---|---|---|
  | NAY | 2000-12-27 | 2026-11-30 |
  | HAW | 1994-02-01 | 2026-11-30 |
  | OLO | 2008-10-20 | 2026-11-30 |
  | SCV | 2025-12-11 | 2026-11-30 |
  | DXX | 1994-10-18 | 2024-09-09 |
  | PHL | 2015-03-30 | 2026-09-28 |

- **필드 결측률 (`_missing_` 쿼리 기준):**

  | 코드 | n | date_of_event | product_problems | patient_problems | manufacturer | brand | event_type | mdr_text |
  |---|---|---|---|---|---|---|---|---|
  | NAY | 149,905 | 0.8% | 0.8% | 0.0% | 0.0% | 0.0% | 0.0% | 4.4% |
  | HAW | 43,201 | 1.9% | 0.1% | 0.1% | 0.0% | 0.0% | 0.0% | 0.7% |
  | OLO | 21,309 | 1.4% | 0.3% | 0.0% | 0.0% | 0.0% | 0.0% | 2.2% |
  | SCV | 2,589 | 0.8% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | **21.9%** |
  | DXX | 86 | 1.2% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
  | PHL | 57 | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |

  `_missing_`는 필드가 아예 없는 경우만 센다. 빈 문자열이나 "No Known Device Problem" 같은 자리표시 값은 결측에 들어가지 않으므로 실제 정보 결측은 더 클 수 있다.

### U8 MAUDE 벌크 파일
- **출처:** https://www.fda.gov/medical-devices/medical-device-reporting-mdr-how-report-medical-device-problems/mdr-data-files · 파일 https://www.accessdata.fda.gov/MAUDE/ftparea/
- **파일 (압축 크기, Last-Modified):**
  - mdrfoithru2025 717.5 MB (2026-06-11), mdrfoi 125.5 MB (2026-12-09)
  - device2025 90.8 MB / device 108.2 MB
  - foitext2025 637.8 MB / foitext 602.4 MB
  - patientthru2025 137.9 MB
  - foidevproblem 65.7 MB
- **형식:** 파이프(`|`) 구분 텍스트, `MDR_REPORT_KEY`로 결합. 월간 갱신(add/change/thru).
- **변수:** MDRFOI 80여 개(Date Received, Event Type, Summary Report 플래그 등), DEVICE 48개(Device Report Product Code, UDI-DI 등), TEXT 6개, PATIENT 10개
- **FDA가 명시한 한계:**
  - 발생률 계산 불가(과소보고, 미검증 보고, 사용량 정보 없음)
  - 보고가 기기 결함을 입증하지 않음
  - 빈 필드가 있음
  - 일부 FOIDEV 파일은 마지막 열이 유실될 수 있음
- **주의:** FDA 페이지에 "2026년에 MAUDE가 AEMS(Adverse Event Monitoring System)로 이관"이라는 문구가 있다. 2026-12-09에도 MAUDE 파일이 갱신되어 현재는 병행 중으로 보이나, 이후 파일 제공 방식은 미확인.

### U9–U10 요약 보고 (ASR / VMSR)
- **ASR (1997–2019-06):** 별도 CSV(`ASR_1999.zip`~`ASR_2019.zip`)에만 있고 MAUDE에는 없다. 필드에 공백이나 "?"가 있을 수 있고, 보충 보고를 원보고와 함께 세면 중복 집계된다.
- **VMSR (2018-08~):** 보고 1건이 브랜드·모델·문제코드 조합 하나의 **오작동 여러 건**을 담는다. MAUDE에 섞여 공개된다.
  - 대상 코드 목록: `https://www.accessdata.fda.gov/premarket/ftparea/VMSR.zip` (2026-12-14, 68 KB 코드 목록만 확인)

### C1 Health Canada MDI
- **출처:** https://hpr-rps.hres.ca/mdi_landing.php · 추출본 https://hpr-rps.hres.ca/files/extract.zip (21.0 MB, 2026-10-01) · API https://rest.hres.ca/mdi/
- **테이블:**
  - `incident`: `receipt_dt`, `incident_dt`, `incident_type`, `hazard_severity_code`
  - `device`: `trade_name`, `pref_name_code`, `risk_classification`
  - `problem`, `company`
- **품질 고지:** 자발적 문제 보고와 리콜 보고 제외, 과소보고, 언론 보도의 영향, 인과관계 아님
- **주의:** trade_name "vinci" 65건에는 드레이프·내시경 등 부속품이 섞여 있어, `pref_name_code` 기준이 필요하다.

### R2 PyMAUDE
- **출처:** https://zenodo.org/records/23537517 (2026-10-21 스냅샷)
- **테이블 (Parquet):** master 643 MB, device 792 MB, patient 93 MB, device_problem 74 MB, patient_problem 264 MB, text 4.07 GB. manifest에 행 수와 SHA256 포함.
- **고지:** FDA가 MAUDE를 버전 관리 없이 수정하므로, 재현용 스냅샷으로 제공한다.

## 3. 로봇 관련 FDA 제품코드 후보 (classification 기준)

| 코드 | 규정 | 이름 | event | recall | 비고 |
|---|---|---|---|---|---|
| NAY | 876.1500 | System, Surgical, Computer Controlled Instrument | 149,905 | 248 | 현재 범위 |
| QSM | 876.1500 | 위와 같음, Remanufactured | 9 | 0 | NAY 재제조품 |
| SCV | 878.4964 | Modular Electromechanical Surgical System | 2,589 | 1 | 2025-12부터 보고. mdr_text 결측 21.9% |
| QNM / SAB / SAQ / SDD / SIR / SJS | 878.4961–4967 | Electromechanical Surgical System 계열 | 0–4 | 0–1 | 신규 분류, 건수 거의 없음 |
| OLO / HAW | 882.4560 | Orthopedic / Neurological Stereotaxic Instrument | 21,309 / 43,201 | 115 / 202 | 내비게이션 기기와 섞임 (PRD 제외) |
| OJP | 882.4560 | Orthopedic Computer Controlled Surgical System | 3 | 0 | |
| DXX / NDQ | 870.1290 | Catheter Control, Steerable (/Magnetic) | 86 / 9 | 4 / 0 | 혈관중재 로봇 |
| PHL | 890.3480 | Powered Exoskeleton | 57 | 3 | 현재 범위 |

## 4. PRD 규칙과 관련된 품질 이슈 (결과가 아닌 데이터 구조 사실)

1. **VMSR 요약 보고:** PHL·OLO·OJP·DXX는 VMSR 대상 코드다. 이 코드들에서 "보고 1건 = 사건 1건"이 성립하지 않을 수 있다. NAY·HAW·SCV·QSM은 대상 목록에 없다.
2. **ASR:** 2019-06 이전 요약 보고는 MAUDE/openFDA에 없다. 연도별 비교의 앞부분 구간에 영향이 있을 수 있다.
3. **MAUDE→AEMS 이관:** 수집 경로가 바뀔 수 있다. R6(스냅샷 날짜 고정)이 이를 이미 다룬다.
4. **openFDA event와 벌크 파일의 총계 차이:** openFDA event는 27.1M건, 벌크 mdrfoithru2025는 약 23.6M건이다. 기준 시점과 수록 범위가 다를 수 있으므로, 정답 기준(API `count`)은 한 출처로 고정한다.
5. **`_missing_`의 한계:** 자리표시 값은 결측으로 세지지 않는다 (§2 결측률 표).
6. **해외 데이터의 코드 체계:** 캐나다 MDI만 FDA 코드(`79NAY`)를 공유한다. MHRA·TGA·PMDA·MFDS는 GMDN·JMDN·품목명 기반이라 같은 기기 집합을 만들려면 별도 매핑 규칙이 필요하다.

## 5. 출처 (주요)
- openFDA: https://open.fda.gov/apis/device/ , https://api.fda.gov/download.json
- MAUDE 벌크·ASR: https://www.fda.gov/medical-devices/medical-device-reporting-mdr-how-report-medical-device-problems/mdr-data-files
- VMSR: https://www.fda.gov/medical-devices/medical-device-reporting-mdr-how-report-medical-device-problems/voluntary-malfunction-summary-reporting-program
- 510(k) 벌크: https://www.fda.gov/medical-devices/510k-clearances/downloadable-510k-files
- AccessGUDID: https://accessgudid.nlm.nih.gov/download
- AACT: https://aact.ctti-clinicaltrials.org/
- ICIJ IMDD: https://medicaldevices.icij.org/p/download
- Health Canada: https://hpr-rps.hres.ca/mdi_landing.php , https://open.canada.ca/data/en/dataset/d38de914-c94c-429b-8ab1-8776c31643e3
- MHRA: https://www.gov.uk/drug-device-alerts
- TGA: https://apps.tga.gov.au/Prod/devices/daen-entry.aspx
- EUDAMED: https://health.ec.europa.eu/medical-devices-eudamed/overview_en
- MFDS: https://www.data.go.kr/data/15056785/openapi.do , https://www.data.go.kr/data/15073894/openapi.do
- PMDA: https://www.pmda.go.jp/safety/info-services/devices/0090.html
- Alemzadeh 2016: https://doi.org/10.1371/journal.pone.0151470 , https://doi.org/10.6084/m9.figshare.3084655.v2
- PyMAUDE: https://doi.org/10.5281/zenodo.23537517
- MADE: https://huggingface.co/datasets/ragarwal/MADE-Multilabel-Benchmark
