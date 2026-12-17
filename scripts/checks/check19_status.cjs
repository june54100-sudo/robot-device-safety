// 공개 URL 체크리스트 (C10–C19, C17b). 사용: node check19_status.cjs [url]
const { chromium } = require('playwright-core');
const fs = require('fs');
const URL = process.argv[2] || 'https://robot-device-safety.vercel.app';
const { EDGE, OUT } = require('./common.cjs');
const results = [];
const check = (name, ok, info = '') => { results.push({ name, ok: !!ok, info }); };
const NAY = ['1. 연도별 보고 추이 (NAY)', '2. 문제 유형 Top 10 (NAY)', '3. 리콜 원인 (NAY)', '4. 문제 유형 × 접수 연도 (NAY)',
  '5. 사건 발생 → FDA 접수 기간 (NAY)', '6. 기기 종류별 보고 수 (NAY)', '7. 리콜 개시 연도별 이벤트 수 (NAY)', '8. 리콜 목록 (NAY)'];
const PHL = ['1. 리콜 목록 (PHL)', '2. PHL 사례 목록'];

(async () => {
  const res = await fetch(URL);
  check('① HTTP 200', res.status === 200, `status ${res.status}`);
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 }, locale: 'ko-KR', acceptDownloads: true });
  await page.goto(URL, { waitUntil: 'domcontentloaded', timeout: 90000 });
  await page.getByText(NAY[7]).waitFor({ timeout: 90000 });
  await page.waitForTimeout(4000);
  const body = async () => page.evaluate(() => document.body.innerText);
  const count = async (sel) => page.locator(sel).count();
  const pick = async (label, typed) => {
    await page.locator('[data-testid="stSelectbox"]').filter({ hasText: label }).locator('[role=combobox]').first().click();
    await page.keyboard.type(typed); await page.keyboard.press('Enter'); await page.waitForTimeout(3500);
  };
  let t = await body();

  check('① 제목', t.includes('로봇 의료기기 보고·리콜 현황'));
  // C16 구역 번호 = 표시 순서
  const pos = NAY.map(s => t.indexOf(s));
  check('② C16 NAY 구역 1–8 모두·순서대로', pos.every(p => p >= 0) && pos.every((p, i) => i === 0 || p > pos[i - 1]), pos.join(','));
  check('② C16 문자 제목(A.–H.) 없음', !/\n[A-H]\. /.test(t));
  for (const s of ['안전성 판단 불가', '보고 수는 발생률이 아니며', 'event_type은 보고자가 분류한 값이며', '2019년 6월 이전 요약 보고(ASR)는 MAUDE에 없다'])
    check(`③ 고정 문구: ${s}`, t.includes(s));
  check('③ 출처 open.fda.gov', t.includes('open.fda.gov'));
  const partial = (t.match(/부분 연도/g) || []).length;
  check('④ 부분 연도 각주 ≥ 3', partial >= 3, `${partial}개`);
  check('⑤ NAY 차트 4개', await count('[data-testid="stVegaLiteChart"]') === 4);
  check('⑤ C15 참고 번역 캡션', t.includes('FDA 공식 번역이 아니다'));
  check('⑤ C10 event_type 선택지 한국어', await page.getByRole('button', { name: '오작동', exact: true }).count() > 0);

  // C17/C17b Excel: 링크 버튼(/report.xlsx) 클릭 → 새 탭 또는 같은 탭에서 다운로드
  const link = page.getByRole('link', { name: /리포트 내보내기 \(Excel\)/ });
  check('⑥ C17b 버튼 = /report.xlsx 링크', await link.count() === 1 && await link.getAttribute('href') === '/report.xlsx');
  const ctx = page.context();
  const dlP = new Promise(res => { page.on('download', res); ctx.on('page', np => np.on('download', res)); });
  await link.click();
  const dl = await Promise.race([dlP, new Promise((_, rej) => setTimeout(() => rej(new Error('download timeout')), 60000))]);
  let size = 0, head = '';
  try { const x = OUT + 'deploy_' + dl.suggestedFilename(); await dl.saveAs(x); size = fs.statSync(x).size; head = fs.readFileSync(x).subarray(0, 2).toString(); } catch (e) {}
  await page.waitForTimeout(1500);
  check('⑥ C17 Excel 다운로드(xlsx, PK 헤더)', head === 'PK' && size > 10000, `${dl.suggestedFilename()} ${size}B`);
  check('⑥ C17 다운로드 후 화면 유지', (await body()).includes(NAY[7]));

  // C18 원문 묶음: 2에서 선택
  const tables0 = await count('[data-testid="stDataFrame"]');
  await pick('원문 묶음 보기', '파손');
  t = await body();
  check('⑦ C18 화면 2 선택 → 묶음 카드', t.includes('의 원문 묶음 — 파손') && t.includes('전체 연도 보고 15,191건'));
  check('⑦ C18 번역·요약 없음 캡션', t.includes('번역·요약 없음'));
  check('⑦ C18 표 1개 추가', await count('[data-testid="stDataFrame"]') === tables0 + 1);
  await page.getByText('의 원문 묶음 — 파손').scrollIntoViewIfNeeded();
  await page.screenshot({ path: OUT + 'deploy_c18.png' });
  // 4에서 문제 유형 + 연도
  await pick('원문 묶음 보기: 문제 유형', '재료 해짐');
  await pick('연도', '2025');
  t = await body();
  check('⑦ C18 화면 4 선택 → 칸 표', t.includes('재료 해짐 · 2025년 보고 5,039건'));

  // C19 기기 종류 필터
  await pick('기기 종류 (브랜드명', 'da Vinci Xi');
  t = await body();
  const capN = (t.match(/기기 종류: da Vinci Xi 보고 18,197건만 집계/g) || []).length;
  check('⑧ C19 재집계 캡션 4개(1·2·4·5)', capN === 4, `${capN}개`);
  const allN = (t.match(/기기 종류 필터와 무관/g) || []).length;
  check('⑧ C19 전체 기준 캡션 4개(3·6·7·8)', allN === 4, `${allN}개`);
  check('⑧ C19 원문 묶음 숨김 안내', t.includes("원문 묶음은 기기 종류 '전체'에서만"));
  check('⑧ C19 Xi 연도 합계(2026* 6,513)', t.includes('6,513'));
  check('⑧ C19 구역 8개·차트 4개 유지', NAY.every(s => t.includes(s)) && await count('[data-testid="stVegaLiteChart"]') === 4);
  await page.screenshot({ path: OUT + 'deploy_c19.png' });
  await pick('기기 종류 (브랜드명', '전체');
  t = await body();
  check('⑧ C19 전체 복귀: 그룹 캡션 0', !t.includes('기기 종류: da Vinci Xi') && !t.includes('필터와 무관'));

  // PHL 전환
  await page.locator('[data-testid="stRadio"] label').filter({ hasText: 'PHL' }).click();
  await page.getByText(PHL[1]).waitFor({ timeout: 60000 });
  await page.waitForTimeout(4000);
  t = await body();
  check('⑨ PHL 구역 1·2', PHL.every(s => t.includes(s)));
  check('⑨ PHL 문구(57건은 통계가 아니다)', t.includes('57건은 통계가 아니다'));
  const left = NAY.filter(s => t.includes(s));
  check('⑨ NAY 구역 잔여 0', left.length === 0, left.join(', '));
  check('⑨ PHL 차트 0', await count('[data-testid="stVegaLiteChart"]') === 0);
  check('⑨ PHL 기기 종류 필터·원문 묶음 없음', !t.includes('기기 종류 (브랜드명') && !t.includes('원문 묶음 보기'));
  check('⑨ PHL 리포트 버튼(링크)', await page.getByRole('link', { name: /리포트 내보내기 \(Excel\)/ }).count() === 1);
  check('⑨ PHL 고정 문구·출처', t.includes('안전성 판단 불가') && t.includes('open.fda.gov'));

  // NAY 복귀
  await page.locator('[data-testid="stRadio"] label').filter({ hasText: 'NAY' }).click();
  await page.getByText(NAY[7]).waitFor({ timeout: 60000 });
  await page.waitForTimeout(4000);
  t = await body();
  check('⑩ NAY 복귀: 구역 8개·PHL 잔여 0', NAY.every(s => t.includes(s)) && !t.includes(PHL[1]));
  check('⑩ NAY 복귀: 차트 4개·필터 전체', await count('[data-testid="stVegaLiteChart"]') === 4 && !t.includes('필터와 무관'));
  await browser.close();

  for (const r of results) console.log(`${r.ok ? 'PASS' : 'FAIL'}  ${r.name}${r.info ? '  (' + r.info + ')' : ''}`);
  const pass = results.filter(r => r.ok).length;
  console.log(`\n${pass}/${results.length} PASS`);
  process.exit(pass === results.length ? 0 : 1);
})().catch(e => { console.error(e); process.exit(2); });
