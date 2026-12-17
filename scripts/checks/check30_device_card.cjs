// C30 기기 설명 카드 공개 URL 체크리스트. 사용: node check30_device_card.cjs [url]
const { chromium } = require('playwright-core');
const URL = (process.argv[2] || 'https://robot-device-safety.vercel.app').replace(/\/$/, '');
const { EDGE, OUT } = require('./common.cjs');
const results = [];
const check = (name, ok, info = '') => results.push({ name, ok: !!ok, info });
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 }, locale: 'ko-KR' });
  const body = async () => page.evaluate(() => document.body.innerText);
  const settle = async (text) => { await page.getByText(text).first().waitFor({ timeout: 90000 }); await page.waitForTimeout(3000); };
  const exp = (g) => page.locator('[data-testid="stExpander"]').filter({ hasText: `기기 설명 — ${g}` });
  // 현황: 기본은 카드 없음, 공유 링크로 Xi
  await page.goto(URL + '/status', { waitUntil: 'domcontentloaded', timeout: 90000 });
  await settle('8. 리콜 목록');
  check('① 현황 기본(전체) 카드 없음', await page.locator('[data-testid="stExpander"]').filter({ hasText: '기기 설명' }).count() === 0);
  await page.goto(URL + '/status?group=' + encodeURIComponent('da Vinci Xi'), { waitUntil: 'domcontentloaded', timeout: 90000 });
  await settle('8. 리콜 목록');
  check('② 현황 Xi 카드 1개', await exp('da Vinci Xi').count() === 1);
  await exp('da Vinci Xi').locator('summary').click();
  await page.waitForTimeout(1500);
  let t = await exp('da Vinci Xi').innerText();
  check('② Xi 22건·첫 결정일 2016-01-15', t.includes('510(k) 22건') && t.includes('첫 결정일 2016-01-15'));
  check('② 고정 문구', t.includes('안전성 판단이나 이 화면의 보고 수와의 관련을 뜻하지 않는다'));
  const links = await exp('da Vinci Xi').locator('a[href*="cfpmn/pmn.cfm?ID=K"]').count();
  check('② K 번호 링크 22개', links === 22, `${links}`);
  check('② 규정·분류 링크', await exp('da Vinci Xi').locator('a[href*="ecfr.gov"]').count() === 2 &&  // 분류 줄 + C36 공식 역할 원문 인용 출처
    await exp('da Vinci Xi').locator('a[href*="classification.cfm?ID=NAY"]').count() === 1);
  // 보고 탐색: SP, 0건 그룹 da Vinci 5
  await page.goto(URL + '/explore?group=' + encodeURIComponent('da Vinci SP'), { waitUntil: 'domcontentloaded', timeout: 90000 });
  await settle('조건에 맞는 보고');
  check('③ 보고 탐색 SP 카드·표 1개', await exp('da Vinci SP').count() === 1 && await page.locator('[data-testid="stDataFrame"]').count() === 1);
  await exp('da Vinci SP').locator('summary').click();
  await page.waitForTimeout(1500);
  check('③ SP 19건', (await exp('da Vinci SP').innerText()).includes('510(k) 19건'));
  t = await body();
  check('④ D 번호 0건', !/D-0\d\d/.test(t));
  await page.screenshot({ path: OUT + 'deploy_c30.png', fullPage: true });
  await browser.close();
  for (const r of results) console.log(`${r.ok ? 'PASS' : 'FAIL'}  ${r.name}${r.info ? '  (' + r.info + ')' : ''}`);
  const pass = results.filter(r => r.ok).length;
  console.log(`${pass}/${results.length} PASS`);
  process.exit(pass === results.length ? 0 : 1);
})().catch(e => { console.error(e); for (const r of results) console.log(`${r.ok ? 'PASS' : 'FAIL'}  ${r.name}`); process.exit(1); });
