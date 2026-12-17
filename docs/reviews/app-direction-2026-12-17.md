# 앱 발전 방향과 BM 확장 검토

> 작성 2026-12-17 · 상태: **채택** (D-042) · 근거: 웹 조사(조회 2026-12-17), D-018·D-027·D-034·D-035
> 전제: 유료화가 목표가 아니다. "앱처럼 여러 기능이 있는 무료 도구"를 목표로 하고, BM은 열어 둘 선택지로만 본다.

## 1. 비슷한 도구 조사

| 도구 | 하는 일 | 우리에게 주는 시사점 |
|---|---|---|
| MAUDE-Dash (오픈소스, 2025 프리프린트) | MAUDE를 DuckDB로 적재. 연도별 보고 수, event_type 분포, 주요 제조사, 문제 코드, 원문 반복 문구를 대화형으로 탐색 | **지금 우리 화면과 거의 같다.** 차트를 더 늘리는 것만으로는 차별점이 없다 |
| Innolitics MAUDE Alerts (무료) | 검색 조건을 저장해 두면 새 보고가 있을 때 이메일 | 알림은 이미 무료로 있다 |
| MedTech Watch (월 49달러) | 경쟁사·제품코드 추적, MAUDE·리콜·510(k) 주간 이메일 | 추적 범위 경쟁은 불리하다 |
| Flinn | 검색 조건, DB별 결과 수, 검토 결정·사유, 원문 링크를 Excel로 | 검색 다음 단계(검토 기록)가 가치 |
| Redica Post-Market Intelligence | 관련 사건 묶기, 반복 추적, 여러 감시 데이터 통합, CAPA 연결 | 사건을 "묶어서" 보여 주는 것이 핵심 기능 |
| Basil Systems Safety Signaling (2025-10) | 리콜·경고 서한 하나를 고르면 관련 보고·문서를 LLM으로 연결 | **리콜에서 출발해 관련 보고로 가는 흐름** |
| FDA TPLC | 제품코드 단위로 허가·보고·리콜 모음. 리콜은 월 1회 병합 | 공식 도구는 연도별 집계·문제 유형 표가 없다(C6 확인) |
| Health Canada MDI | 캐나다 의료기기 사고 공개 검색 | 두 번째 국가 데이터 후보(G3) |
| FDA AEMS | 2026년 중 MAUDE 데이터가 AEMS로 옮겨 간다고 FDA가 공지 | 수집 경로가 바뀔 수 있다(리스크) |
| 식약처·한국의료기기안전정보원 | 이상사례 규정·표준코드, 2026 "의료기기 안전성 정보 활용 사례 경진대회" 공지(2026-06-04 게시) | 한국어로 FDA 로봇 기기 데이터를 보여 주는 도구는 찾지 못했다 |

### 정리: 우리만 가진 것
1. **한국어** — 라벨 한국어화(C15)까지 됐다. 한국어 도구는 찾지 못했다.
2. **로봇 의료기기 특화** — 수술 로봇(NAY) + 외골격(PHL), 기기 그룹 규칙(D-030).
3. **재현성과 근거** — 사전 등록 규칙 R1–R7, 스냅샷 고정, 원문 대조 테스트, 규칙을 집계 전에 등록하는 방식. 다른 도구 설명에는 이런 공개가 없다.
4. **보고와 리콜을 같은 화면에** — Basil처럼 "리콜 → 관련 보고" 흐름을 만들 재료가 이미 있다.

## 2. 방향 (추천)

> **"로봇 의료기기 안전정보를 한국어로, 근거와 함께 탐색하는 무료 앱"**

차트를 늘리기보다 **탐색 흐름**(고르기 → 좁히기 → 원문 보기 → 내보내기)을 앱처럼 만든다. 건수만 보이고 비율·위험도는 보이지 않는다는 원칙은 그대로 둔다.

### 바꿔야 할 원칙
지금 원칙 "화면 1개"(PRD §4, D-027·D-035)는 MVP 판정을 위한 것이었다. 여러 페이지 앱으로 가려면 **새 D 번호로 이 원칙을 풀어야 한다.** 나머지 원칙(건수만, 비율·위험도 없음, 규칙은 집계 전 등록, 실시간 API 없음)은 유지한다.

## 3. 기능 로드맵

### 1단계: 이미 받은 데이터로 앱 구조 만들기 (새 수집 없음)

| 페이지·기능 | 내용 | 참고한 도구 |
|---|---|---|
| 홈 | 스냅샷 날짜, 데이터 범위, 고정 경고 문구, 각 페이지로 가는 안내 | — |
| 현황 (지금 화면) | 기존 구역 1–8 그대로 | 기존 |
| 보고 탐색 | 연도 범위·기기 그룹·event_type·문제 유형 필터 → 보고 목록 → 원문 상세와 MAUDE 링크 | MAUDE-Dash, Flinn |
| 리콜 상세 | 리콜 하나를 고르면 상세 정보 + 같은 기기 그룹의 리콜 전후 보고 추이(**건수만, 인과 주장 없음**) | Basil |
| 읽는 법·용어집 | 보고 수 ≠ 발생률, event_type 뜻, 요약 보고, 쉬운 설명서(`kids-guide.md`) 내용 | FDA 면책 문구 |
| 공유 링크 | 필터 상태를 URL에 담아 같은 화면을 공유(로그인 없음) | — |
| 내보내기 | 기존 Excel(C17)에 "검토 기록" 빈 열(관련 있음/제외/추가 확인 + 사유) 추가 | Flinn |

### 2단계: 데이터 넓히기 (새 수집 필요 → 원칙 변경 D 번호)

| 기능 | 내용 | 주의 |
|---|---|---|
| 제품코드 추가 | 로봇 관련 코드를 설정 파일로 추가(예: 정형외과 로봇 OLO·HAW) | 내비게이션 기기와 섞여 있어 코드별 필터 규칙을 집계 전에 등록해야 한다(D-001) |
| 변경 보기 | 두 스냅샷을 비교해 "지난번 이후 새로 들어온 보고·리콜" 페이지 | follow-up 보고, "수정됨"의 정의를 먼저 정한다 |
| 캐나다 MDI | 두 번째 국가. 국가별 건수만 나란히 표시 | 국가 간 비율 비교는 하지 않는다 |
| AEMS 대응 | MAUDE → AEMS 이관을 확인하고 수집 경로를 바꾼다 | FDA 공지를 추적 |

### 3단계: 더 나아가기 (선택)

| 기능 | 내용 | 주의 |
|---|---|---|
| 원문 한국어 요약 | C18 문구 묶음별로 사전 생성한 한국어 요약 + 원문 인용 | 생성형 AI 오류. 원문을 항상 함께 보여 준다 |
| 관심 목록 | 기기 그룹·문제 유형을 저장 | 로그인 없이 하려면 브라우저 저장소 또는 URL |
| 모바일 화면 | 좁은 화면 배치 | Streamlit 한계 확인 |

### 하지 않는 것
- 발생률·위험도 점수, 제조사 간 비교(NAY 보고 약 99%가 한 회사), 실시간 API 호출, 알림 이메일(무료 도구가 이미 있다)

## 4. BM 확장 생각

D-034로 유료 BM v2는 보류 중이다(G1: 국내 대상 기업 6곳). 돈을 받지 않는 전제에서 열어 둘 길은 다음과 같다.

| 길 | 내용 | 지금 할 수 있는 것 | 확인 필요 |
|---|---|---|---|
| ① 포트폴리오·공모전 | 2026 "의료기기 안전성 정보 활용 사례 경진대회" 같은 공모 | 앱 + README + 재현성 기록을 제출물로 정리 | 다음 회차 일정·요건 [미확인] |
| ② 오픈소스 공개 | 저장소 공개(이미 공개), 다른 제품코드로 쉽게 바꿔 쓰는 설정 | 설치·설정 문서 | 라이선스 결정 |
| ③ 교육 자료 | RA/QA 교육, 대학 수업용 "MAUDE 데이터 바르게 읽기" 실습 | `kids-guide.md` + 규칙 R1–R7 + F2 분해 결과를 교재로 | 수요 [미확인] |
| ④ 연구 협업 | 2016 Alemzadeh 연구 이후 기간의 수술 로봇 보고 기술 분석, 2025 급증 분해(F2) | F2 결과를 짧은 보고서로 | 학술 지도자 필요 |
| ⑤ 유료 B2B (보류) | 월간 검토팩(D-018) | 재개 조건: 식약처 API로 G1을 다시 세서 10곳 이상(D-034) | 고객 수 |

**확장의 열쇠는 범위다.** G1이 미달한 이유는 대상이 "국내 수술로봇 + NAY"로 좁기 때문이다. 2단계의 제품코드 추가가 기능 확장인 동시에 대상 고객을 넓히는 유일한 수단이다. 유료화를 다시 검토한다면 그때 G1을 넓어진 범위로 다시 센다.

## 5. 추천 다음 순서
1. C19(기기 그룹 필터) 마무리
2. D 번호: "화면 1개" 원칙을 "여러 페이지, 원칙 나머지 유지"로 변경
3. 1단계 카드: 홈·읽는 법 → 보고 탐색 → 리콜 상세 → 공유 링크 → Excel 검토 열
4. 1단계 배포 후 2단계 제품코드 추가 여부 결정

## 출처 (조회 2026-12-17)
- MAUDE-Dash 프리프린트: https://sciety.org/articles/activity/10.21203/rs.3.rs-8398968/v1 , https://surgicalneurologyint.com/api/articles/by-slug/manufacturer-and-user-facility-device-experience-maude-dash-an-open-source-interactive-dashboard-for-real-time-post-market-surveillance-of-medical-devices
- Innolitics MAUDE Alerts: https://innolitics.com/portfolio/maude-alerts/
- MedTech Watch 가격: https://medtech.watch/pricing
- Flinn: https://www.flinn.ai/product/workflows/monitor-post-market-safety
- Redica: https://www.redica.com/product/post-market-intelligence
- Basil Systems: https://www.businesswire.com/news/home/20251006297490/en
- FDA TPLC 데이터 설명: https://www.fda.gov/about-fda/cdrh-transparency/total-product-life-cycle-tplc-data-sources-and-disclaimers
- FDA MDR 데이터 파일(AEMS 이관 공지): https://www.fda.gov/medical-devices/medical-device-reporting-mdr-how-report-medical-device-problems/mdr-data-files
- Health Canada MDI: https://hpr-rps.hres.ca/mdi_landing.php
- 한국의료기기안전정보원 공지: https://www.khidi.or.kr/menu?menuId=MENU01488
- Alemzadeh et al. 2016: https://www.ncbi.nlm.nih.gov/pmc/articles/PMC4838256/
