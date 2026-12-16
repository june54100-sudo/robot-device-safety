# 세션 규칙
- 계획은 `docs/prd.md`(Day 1 이후 수정 금지), 결정은 `docs/decision_log.md`에 기록.
- 남은 작업 순서·원칙은 `docs/plan.md`. 세션 시작 시 B표에서 다음 카드를 확인하고, 끝나면 상태를 갱신한다.
- PRD 작성·개선 작업에는 `docs/prd-guideline.md`를 적용한다 (이 프로젝트의 적용 차이는 D-010·D-011).
- 원본 데이터(`data/raw/`)는 직접 출력하지 않는다. 스크립트로 요약만 본다.
- 테스트: `pytest -q --tb=short`.
- 요청 1개 = 세션 1개. 끝나면 `/clear` 후 새 세션을 제안한다.
- 응답은 한국어로.
