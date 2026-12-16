# Decision Log

| ID | 날짜 | 결정 | 근거 |
|---|---|---|---|
| D-001 | 2026-12-16 | 범위 = NAY(통계) + PHL(사례 목록) | NAY MAUDE 149,905건, PHL 57건, OJP 3건(정형 로봇은 OLO 21k·HAW 43k에 내비게이션과 섞임) |
| D-002 | 2026-12-16 | enforcement 엔드포인트 미사용, recall 엔드포인트로 리콜 연결 | enforcement는 product_code 검색 결과 0건, recall은 NAY 248건 |
| D-003 | 2026-12-16 | 연도 기준 date_received, 중복 제거 mdr_report_key | date_of_event NAY 결측 0.8%; follow-up 보고 존재(2025 NAY 30,948건) |
| D-004 | 2026-12-16 | 2025 NAY 급증(12,872→49,306)은 발생률로 해석하지 않음, 화면에 경고 문구 | 원인 미확인(보고 관행 변화 가능성). 제조사 97%가 Intuitive |
| D-005 | 2026-12-16 | 전체 수집은 search_after + API 키 | skip ≤ 25,000, 키 없음 1,000회/일 |
| D-006 | 2026-12-16 | 전제: 목표 = 포트폴리오 산출물. 완료 기준은 "시연 가능 + 재현 가능 + 한계 공개", 사업 트랙(BM·수요)은 "향후 과제" | 메모리 project-overview("success = portfolio"), plan.md 교훈 5·7 |
| D-007 | 2026-12-16 | 전제: 마감 = Day 3(2026-12-18)로 가정 | plan.md 머리 "일정 가정". 날짜가 바뀌면 plan.md 표만 고친다 |
| D-008 | 2026-12-16 | 전제: 1인 프로젝트. 외부 검토·인터뷰·동료 평가를 필수 경로에 두지 않고, 사전 등록·자기 점검·새 세션 재평가·한계 공개로 대체 | 사용자 진술(2026-12-15), 가설 판정도 본인이 수행 |
| D-009 | 2026-12-16 | 전제: 본 데이터 = openFDA device event·recall·classification(CC0). 다른 후보는 `data_candidates.md`에 참고로만 두고 범위에 넣지 않음 | PRD §9, data_candidates.md(조사일 2026-12-16). GMDN 용어는 CC0 아님 |
| D-010 | 2026-12-16 | 운영 문서는 plan.md 하나로 유지. 지침서 §2의 sessions.md·action-plan.md는 만들지 않고, traceability.md는 필요할 때만 추가 | 사용자 선택. plan.md 교훈 6(기록 부담) |
| D-011 | 2026-12-16 | `docs/prd-guideline.md` 도입. 이번에는 P-0과 기존 PRD↔14절 대조 보고만 하고 PRD 본문은 고치지 않음. P-1 이후 진행 여부는 대조 결과를 보고 따로 정함 | 사용자 선택. PRD는 Day 1 고정, 남은 일정 3일 |
| D-012 | 2026-12-16 | PRD F1.0→F1.1 개정(Day 1 안): ① 주장을 "보고·리콜 현황"·"안전성 판단 불가"로 제한 ② Q1–Q3 답 정의(완전 연도만, 보고 단위, `res_event_number` 고유 수)와 비교 경로·측정·일치 기준 사전 등록 ③ Day 1 탐색에서 Q1–Q3 집계를 이미 봤음을 공개하고 판정 주장을 "n=1 시연 기록"으로 제한 ④ R2 부분 연도, R4 보고 단위 필드, R5 리콜 표 단위 보강, R7 요약 보고 추가 ⑤ API 키 필수 ⑥ 성공 기준 총계를 고정 manifest `total`과 비교 ⑦ 리스크·미결 절 추가. D-011의 "PRD 본문 미수정"을 대체 | 사용자 요청, `reviews/prd-evaluation-2026-12-16.md`(N1–N3, E1·E4·E5), recall 엔드포인트에 등급 필드 없음·event에 `summary_report_flag`·`noe_summarized` 있음(필드명만 확인) |
| D-013 | 2026-12-16 | 핵심 기능의 데이터·모델 정의를 `docs/dev-spec-data-model.md`에 둔다(지침서 §2 dev-spec). "모델" = 데이터 모델 + 결정적 집계 모델만, ML·통계 검정·발생률 모델 없음. PRD 본문·R1–R7은 바꾸지 않음. 문서 안 제안값 S1–S8은 C2–C7에서 따르되, S3(event_type 4번째 범주)은 PRD §5 문구와 달라 C7 전에 확정 | 사용자 요청. 필드명은 PHL 원본 57건에서 키·자료형만 확인(값·분포 미열람) |
| D-014 | 2026-12-16 | 데이터·모델 명세 v1.0→v1.1: 독립 평가(`reviews/dev-spec-data-model-evaluation-2026-12-16.md`) N1–N6·m1–m9·m11 반영. 제안값 S1–S12로 정리(필드별 날짜 형식·실패 정책, Q3는 묶기 전 제품 단위 표에서 계산, PK에 product_code, 테스트 층 ①②③과 T1–T18·추적 행렬, L1 미커밋·fixture 커밋, 판정 일치 정규화·Q2 경계 동점·시간 상한 600초, 기준 날짜 `event/NAY` last_updated). `share_of_reports` 제거. PRD 본문은 바꾸지 않음. S3(event_type 4번째 범주)은 미확정으로 남기고 확정 시점을 C4 전으로 앞당김 | 평가 보고서 4.1. [실측] `scripts/exploration/05_fields.py PHL`: recall 날짜 `YYYY-MM-DD`, `noe_summarized`·`device_sequence_number` 문자열 |
| D-015 | 2026-12-16 | PRD F1.1→F1.2, 명세 v1.1→v1.2: 재평가(`reviews/dev-spec-data-model-reevaluation-2026-12-16.md`) R1–R3·m-a–m-h 반영. ① 판정식을 경로별 일치(`match`)로 다시 쓰고 baseline 600초 초과는 "더 빠름"으로 보되 따로 표시 ② 기대값을 C9 전 커밋, `count` 교차 확인이 어긋나면 정의를 따르고 차이·원인 기록, 설명 불가면 C6 중단 ③ 화면에 연도별 합계 숫자와 NAY 원인별 리콜 이벤트 수 표 추가(PRD §5-2·§5-4 범위 확장), Q 답 강조 요소 금지 ④ A3 경쟁 순위, null 원인 = "(원인 없음)" 범주, 요약 보고 건수는 R1 후, R3 접미사 규칙·T4 보강, T19 추가 ⑤ PRD R2의 "결측 0%" 표현을 실패 시 중단 정책으로 바꿈 ⑥ PRD 머리에서 명세를 가리킴. S3(4번째 범주)은 여전히 미결(C4 전) | 사용자 요청(보완안 반영). 원인 범주·순위 규칙은 데이터 값을 보지 않고 정함 |
| D-016 | 2026-12-16 | PRD F1.2→F1.3, 명세 v1.2→v1.3: 독립 평가(`reviews/prd-evaluation-f1.2-2026-12-16.md`) F1·F3과 분량 점검(`reviews/prd-f1.2-dev-risk-and-redundancy-2026-12-16.md`) P3·P4 반영. ① baseline 절차를 미결 1과 함께 단계 목록으로 C9 전 커밋, 시작 상태 고정, "처음 보인 후보를 적고 멈춤", 끝까지 없으면 `no_answer`, Q2는 정확히 3개 ② 판정을 3분류로: 지지(모두 통과) / 기존 경로 미응답 / 기각. baseline 미응답은 더 이상 지지에 들어가지 않음 ③ 기대값 = `src/`를 쓰지 않는 독립 스크립트 값, `count`는 교차 확인, 불일치 분류는 `count` 단위로 재실행해 기계적으로 ④ 판정 정의는 PRD §2에만, 명세 §6은 구현 열만 ⑤ PRD 중복 삭제(F1.1 요약, 결과 파일명, 리스크 2행, 일정 상세, 근거·작업 문장): 114→106줄 | 사용자 요청. 판정 결과는 아직 측정 전(C9 전) |

데이터 기준: openFDA device/event last_updated 2026-12-09, recall 2026-12-12 (조회일 2026-12-16)
