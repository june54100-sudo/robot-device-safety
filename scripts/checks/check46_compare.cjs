// C46 도입 검토 비교 페이지 점검(D-077). 사용: node check46_compare.cjs [url]
// 기대값: 연결 리콜 Xi 38·SP 9(D-046 기록), 국내 보유 Xi 110·SP 55대(D-050 집계).
const { chromium } = require('playwright-core');
const URL = (process.argv[2] || 'https://robot-device-safety.vercel.app').replace(/\/$/, '');
const { EDGE, OUT } = require('./common.cjs');
const results = [];
const check = (name, ok, info = '') => results.push({ name, ok: !!ok, info });
const FORBIDDEN = /추천합니다|우수|권장|최고|적합|순위:|점수/;
(async () => {
  const r = await fetch(URL + '/compare');
  check('① HTTP 200 /compare', r.status === 200, `status ${r.status}`);
  const x = await fetch(URL + '/compare.xlsx?groups=da+Vinci+SP&groups=da+Vinci+Xi');
  const buf = Buffer.from(await x.arrayBuffer());
  check('① /compare.xlsx 2개 = 200 xlsx', x.status === 200 && buf.subarray(0, 2).toString() === 'PK', `status ${x.status}`);
  const bad1 = await fetch(URL + '/compare.xlsx?groups=da+Vinci+SP');
  const bad4 = await fetch(URL + '/compare.xlsx?groups=da+Vinci+Xi&groups=da+Vinci+Si&groups=da+Vinci+SP&groups=da+Vinci+X');
  check('① 1개·4개 = 400', bad1.status === 400 && bad4.status === 400, `${bad1.status}, ${bad4.status}`);

  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  const page = await browser.newPage({ viewport: { width: 1400, height: 1100 }, locale: 'ko-KR' });
  const body = async () => page.evaluate(() => document.body.innerText);
  await page.goto(URL + '/compare', { waitUntil: 'domcontentloaded', timeout: 90000 });
  await page.getByText('비교할 기종').first().waitFor({ timeout: 90000 });
  await page.waitForTimeout(2500);
  let t = await body();
  check('② 상단 메뉴: 도입 검토 비교', /* C48: 묶음 드롭다운 */ await (async () => { await page.locator('header').getByText('검토', { exact: true }).first().click(); const n = await page.locator('[data-testid="stTopNavDropdownLink"]').filter({ hasText: '도입 검토 비교' }).count(); await page.keyboard.press('Escape'); return n; })() >= 1);
  check('② 고정 문구(추천·순위 아님·분모)', t.includes('추천·순위가 아니다') && t.includes('분모') && t.includes('안전성 판단 불가'));
  check('② 첫 화면 = 표 없음 + 안내', t.includes('2~3개 고르면 표가 나온다') && (await page.locator('[data-testid="stTable"]').count()) === 0);

  const input = page.locator('[data-testid="stMultiSelect"] input').first();
  for (const g of ['da Vinci SP', 'da Vinci Xi']) {
    await input.click();
    await input.fill(g);
    await page.getByRole('option', { name: g, exact: true }).first().click();
    await page.waitForTimeout(1500);
  }
  await page.keyboard.press('Escape');
  await page.locator('[data-testid="stTable"]').first().waitFor({ timeout: 60000 });
  await page.waitForTimeout(1500);
  const heads = await page.locator('[data-testid="stTable"] thead th').allInnerTexts();
  check('③ 열 순서 = Xi, SP (고른 순서 무관)', heads.map(s => s.trim()).filter(s => s && s !== '항목').join('|') === 'da Vinci Xi|da Vinci SP', heads.join('|'));
  const rowText = async (label) => (await page.locator('[data-testid="stTable"] tbody tr', { hasText: label }).first().innerText());
  const rec = await rowText('연결 리콜');
  check('③ 연결 리콜 Xi 38·SP 9', /38건[\s\S]*9건/.test(rec), rec.replace(/\s+/g, ' '));
  const kr = await rowText('국내 보유');
  check('③ 국내 보유 Xi 110대·SP 55대', /110대[\s\S]*55대/.test(kr), kr.replace(/\s+/g, ' '));
  const roleRow = await rowText('사용 목적 원문');  // FDA 원문 인용·참고 번역은 금지 표현 검사에서 뺀다
  t = (await body()).replace(roleRow, '');
  check('③ 행 6개', (await page.locator('[data-testid="stTable"] tbody tr').count()) === 6);
  check('④ 금지 표현 0건', !FORBIDDEN.test(t.replace(/추천·순위가 아니다/g, '')), (t.match(FORBIDDEN) || [''])[0]);
  // C47 (D-078): 사용 목적 원문 행은 맨 아래·짧은 한 줄, 전문은 표 아래 접는 칸
  const lastRow = await page.locator('[data-testid="stTable"] tbody tr').last().innerText();
  check('⑤ 마지막 행 = 사용 목적 원문(K 번호·결정일만)', lastRow.startsWith('사용 목적 원문') && lastRow.includes('전문은 표 아래') && !lastRow.includes('intended to'), lastRow.replace(/\s+/g, ' ').slice(0, 120));
  const exp = page.locator('[data-testid="stExpander"]', { hasText: 'da Vinci SP' }).first();
  await exp.locator('summary').click();
  await page.waitForTimeout(1000);
  const expText = await exp.innerText();
  check('⑤ 접는 칸 SP = 원문 전문·참고 번역·PDF', expText.includes('intended to assist') && expText.includes('참고 번역') && expText.includes('K252675 문서 PDF'), expText.length);
  check('④ 내려받기 버튼', (await page.getByText('비교표 내려받기').count()) >= 1);
  await page.screenshot({ path: OUT + 'deploy_c46_compare.png', fullPage: true });
  await browser.close();
  for (const x of results) console.log(`${x.ok ? 'PASS' : 'FAIL'}  ${x.name}${x.info ? '  (' + x.info + ')' : ''}`);
  const pass = results.filter(x => x.ok).length;
  console.log(`\n${pass}/${results.length} PASS`);
  process.exit(pass === results.length ? 0 : 1);
})().catch(e => { console.error(e); process.exit(2); });
