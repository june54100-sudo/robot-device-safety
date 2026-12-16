# Decision Log

| ID | 날짜 | 결정 | 근거 |
|---|---|---|---|
| D-001 | 2026-12-16 | 범위 = NAY(통계) + PHL(사례 목록) | NAY MAUDE 149,905건, PHL 57건, OJP 3건(정형 로봇은 OLO 21k·HAW 43k에 내비게이션과 섞임) |
| D-002 | 2026-12-16 | enforcement 엔드포인트 미사용, recall 엔드포인트로 리콜 연결 | enforcement는 product_code 검색 결과 0건, recall은 NAY 248건 |
| D-003 | 2026-12-16 | 연도 기준 date_received, 중복 제거 mdr_report_key | date_of_event NAY 결측 0.8%; follow-up 보고 존재(2025 NAY 30,948건) |
| D-004 | 2026-12-16 | 2025 NAY 급증(12,872→49,306)은 발생률로 해석하지 않음, 화면에 경고 문구 | 원인 미확인(보고 관행 변화 가능성). 제조사 97%가 Intuitive |
| D-005 | 2026-12-16 | 전체 수집은 search_after + API 키 | skip ≤ 25,000, 키 없음 1,000회/일 |

데이터 기준: openFDA device/event last_updated 2026-12-09, recall 2026-12-12 (조회일 2026-12-16)
