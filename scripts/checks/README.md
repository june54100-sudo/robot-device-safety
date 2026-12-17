# 공개 URL 회귀 점검 (C39)

배포 뒤 공개 URL에서 6페이지와 Excel 경로를 한 번에 확인한다. 이전 카드별 check19–38을 대신한다.

```powershell
python scripts/checks/expected.py          # data/app이 바뀌었을 때만 (pytest가 최신 여부를 확인)
cd scripts/checks; npm install             # 처음 한 번 (playwright-core, 브라우저는 설치된 Edge 사용)
node public_check.cjs                      # 기본 https://robot-device-safety.vercel.app, 다른 주소는 인자로
```

전 항목 PASS면 종료 코드 0. 새 화면 기능을 배포하면 그 항목을 `public_check.cjs`에 더하고, 기대값은 `expected.py`에서 `data/app`으로 계산한다.
