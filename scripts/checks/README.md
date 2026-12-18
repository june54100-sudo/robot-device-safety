# 공개 URL 회귀 점검 (C39)

배포 뒤 공개 URL에서 6페이지와 Excel 경로를 한 번에 확인한다. 핵심 항목은 `public_check.cjs`, 이전 카드별 세부 항목은 `check*.cjs`(현재 화면 기준으로 고친 판)다.

```powershell
python scripts/checks/expected.py          # data/app이 바뀌었을 때만 (pytest가 최신 여부를 확인)
cd scripts/checks; npm install             # 처음 한 번 (playwright-core, 브라우저는 설치된 Edge 사용)
node public_check.cjs                      # 기본 https://robot-device-safety.vercel.app, 다른 주소는 인자로
```

전 항목 PASS면 종료 코드 0. 새 화면 기능을 배포하면 그 항목을 `public_check.cjs`에 더하고, 기대값은 `expected.py`에서 `data/app`으로 계산한다.

## 전체 회귀 (핵심 + 카드별 상세)

```powershell
node scripts/checks/run_all.cjs                  # public_check → check19–36 차례로, 기본 운영 주소
node scripts/checks/run_all.cjs <url> check21     # 이름 일부로 골라 돌리기
```

- 스크립트마다 `a/b PASS` 줄을 모아 한 줄씩 보인다. 종료 코드가 0이어도 a < b면 실패로 센다.
- 실패한 스크립트는 한 번 더 돌리고 `재실행 통과 (첫 실행 …)`로 표시한다(Streamlit 첫 렌더 지연으로 대기 시간을 넘는 일이 있었다). 재실행도 실패하면 종료 코드 1.
- 브라우저는 로컬 Edge(`EDGE_PATH`로 바꿀 수 있음), 스크린샷·내려받은 파일은 `scripts/checks/out/`(커밋 안 함). 공통 설정은 `common.cjs`.
- 상세 점검의 기대값은 각 스크립트에 적힌 값이다(예: Xi 18,197건). 데이터를 다시 받으면 `public_check`는 `expected.py`로 따라가지만 상세 점검은 숫자를 직접 고쳐야 한다.
- 화면 구조를 바꾸면 해당 상세 점검이 깨질 수 있다. 앱 문제인지 스크립트 전제 문제인지 먼저 가린 뒤 스크립트를 고친다.

| 스크립트 | 카드 | 확인하는 것 |
|---|---|---|
| check19_status | C10–C19 | 현황 구역 1–8·PHL, 고정 문구, 차트, Excel(주소는 `/status`) |
| check21_explore | C21 | 보고 탐색 필터(세부 필터 접는 칸을 먼저 엶)·건수·원문 링크 |
| check22_recalls | C22·C29 | 리콜 선택 → 상세·제품 표·연결 기종 보고 수 |
| check23_share | C23 | 공유 링크로 같은 필터 재현, 잘못된 값은 기본값 |
| check25_problem_labels | C25 | 문제 유형 한국어 라벨(원문 병기) |
| check26_kr_holdings | C26 | 국내 보유 현황 합계·표·필터 |
| check27_trust | C27 | 필터 초기화, 리콜 범위 줄, D 번호 0건 |
| check30_device_card / check30b_dv5_empty | C30 | 기종 카드 510(k) 표·링크, 0건 기종 문구 |
| check33_summary | C33 | 기종 근거 요약 Excel(내려받은 셀 대조) |
| check34_home_guide | C20·C34 | 홈 카드·메뉴·읽는 법 |
| check35_usability | C35 | 모바일 결과 위치·세부 필터, 리콜 연도별 표, 보유 현황 링크, 현황 공유 링크 위치 |
| check36_official_roles | C36 | 기종 카드 공식 역할 원문·참고 번역·출처 |
| check41_ortho | C41·C42 | 정형·신경 로봇 페이지: OLO·HAW 로봇·미분류 건수(ortho_meta.json), 리콜 요약(expected.json), 구역 1–4·코드·플랫폼 선택 |
| check45_structure | C45 | 기기 구조: 고정 문구·출처, 3D 부위 5종·라벨/버튼 선택·드래그 회전, 부위 건수(expected.json) = 보고 탐색 링크 건수 |
| check46_compare | C46·C47 | 도입 검토 비교: 사용 목적 원문 행은 맨 아래 한 줄·전문은 접는 칸(C47), 고정 문구, 첫 화면 표 없음, 기종 2개 선택 → 열 순서 고정·행 6개·연결 리콜(Xi 38·SP 9)·국내 보유(Xi 110·SP 55), 금지 표현 0건(사용 목적 원문 인용 제외), /compare.xlsx 200·개수 틀리면 400 |
| check_review_draft | D-070·C43 | 근거 부록 검토 의견: 새로고침 복원, 조사 범위별 분리, 복원 후 다운로드(PK), 지우기, 저장 실패 안내 |
