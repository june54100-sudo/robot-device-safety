// 공개 URL 체크리스트 C21(보고 탐색). 사용: node check21_explore.cjs [url]
const { chromium } = require('playwright-core');
const URL = (process.argv[2] || 'https://robot-device-safety.vercel.app').replace(/\/$/, '');
const { EDGE, OUT } = require('./common.cjs');
const results = [];
const check = (name, ok, info = '') => { results.push({ name, ok: !!ok, info }); };

(async () => {
  const r = await fetch(URL + '/explore');
  check('① HTTP 200 /explore', r.status === 200, `status ${r.status}`);
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  const page = await browser.newPage({ viewport: { width: 1400, height: 1100 }, locale: 'ko-KR' });
  const body = async () => page.evaluate(() => document.body.innerText);
  const count = () => body().then(t => { const m = t.match(/조건에 맞는 보고 ([\d,]+)건/); return m ? +m[1].replace(/,/g, '') : -1; });
  const waitCount = async (prev) => { for (let i = 0; i < 60; i++) { await page.waitForTimeout(500); const c = await count(); if (c >= 0 && c !== prev) return c; } return count(); };
  await page.goto(URL + '/explore', { waitUntil: 'domcontentloaded', timeout: 90000 });
  await page.getByText(/조건에 맞는 보고/).waitFor({ timeout: 90000 });
  await page.waitForTimeout(3000);
  let t = await body();
  check('② 제목·고정 문구', t.includes('보고 탐색') && t.includes('안전성 판단 불가') && t.includes('보고자가 분류한 값'));
  check('② 상단 메뉴에 보고 탐색', /* C48: 묶음 드롭다운 */ await (async () => { await page.locator('header').getByText('조회', { exact: true }).first().click(); const n = await page.locator('[data-testid="stTopNavDropdownLink"]').filter({ hasText: '보고 탐색' }).count(); await page.keyboard.press('Escape'); return n; })() >= 1);
  let n = await count();
  check('③ 기본 NAY 149,905건', n === 149905, `${n}`);
  check('③ 1,000건 안내', t.includes('1,000건만 보인다'));
  check('③ 목록 표 1개', await page.locator('[data-testid="stDataFrame"]').count() === 1);

  // C35: 세부 필터는 접는 칸 안
  await page.locator('[data-testid="stExpander"]', { hasText: '세부 필터' }).locator('summary').click();
  await page.waitForTimeout(1000);
  // 기기 종류 da Vinci Xi
  await page.locator('[data-testid="stSelectbox"]').filter({ hasText: '기기 종류' }).locator('[role=combobox]').first().click();
  await page.keyboard.type('da Vinci Xi'); await page.keyboard.press('Enter');
  n = await waitCount(n);
  check('④ 기기 종류 Xi = 18,197건(현황 6과 같음)', n === 18197, `${n}`);
  // 문제 유형: 파손(Break)
  await page.locator('[data-testid="stSelectbox"]').filter({ hasText: '문제 유형' }).locator('[role=combobox]').first().click();
  // C25 후 'Break)'는 '(Shaft break)' 등에도 맞아 가나다순 첫 항목이 바뀐다 → 전체 라벨로 입력
  await page.keyboard.type('파손 (Break)'); await page.keyboard.press('Enter');
  n = await waitCount(n);
  check('④ Xi + 파손 건수 > 0 그리고 < 18,197', n > 0 && n < 18197, `${n}`);
  check('④ 선택 값 = 파손 (Break)', (await page.locator('[data-testid="stSelectbox"]').filter({ hasText: '문제 유형' }).locator('input').inputValue()) === '파손 (Break)');

  // 첫 행 클릭 → 상세
  const grid = page.locator('[data-testid="stDataFrame"]');
  await grid.scrollIntoViewIfNeeded();
  const box = await grid.boundingBox();
  await page.mouse.click(box.x + 12, box.y + 35 + 17);  // 첫 데이터 행의 선택 칸
  await page.getByText(/보고 상세 — MDR/).waitFor({ timeout: 30000 }).catch(() => {});
  await page.waitForTimeout(2000);
  t = await body();
  check('⑤ 행 선택 → 상세', /보고 상세 — MDR \d+/.test(t));
  const link = page.getByRole('link', { name: /MAUDE 원문 보기/ });
  const href = (await link.count()) ? await link.getAttribute('href') : '';
  check('⑤ MAUDE 링크(pc=NAY)', /cfmaude\/detail\.cfm\?mdrfoi__id=\d+&pc=NAY$/.test(href), href);
  check('⑤ 원문 앞 300자 안내', t.includes('앞 300자'));
  await page.screenshot({ path: OUT + 'deploy_c21.png', fullPage: true });

  // PHL
  await page.locator('[data-testid="stRadio"] label').filter({ hasText: 'PHL' }).click();
  n = await waitCount(n);
  await page.waitForTimeout(2500);  // 건수가 바뀐 직후엔 이전 화면 요소가 잠시 남는다
  t = await body();
  check('⑥ PHL 57건·기기 종류 필터 없음', n === 57 && !t.includes('기기 종류 (브랜드명'), `${n}`);
  await browser.close();

  for (const x of results) console.log(`${x.ok ? 'PASS' : 'FAIL'}  ${x.name}${x.info ? '  (' + x.info + ')' : ''}`);
  const pass = results.filter(x => x.ok).length;
  console.log(`\n${pass}/${results.length} PASS`);
  process.exit(pass === results.length ? 0 : 1);
})().catch(e => { console.error(e); process.exit(2); });
