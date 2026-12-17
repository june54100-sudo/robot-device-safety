// C36 공개 URL 체크: 기종 카드 안 공식 역할 원문. 사용: node check36_official_roles.cjs [url]
const { chromium } = require('playwright-core');
const { EDGE } = require('./common.cjs');
const BASE = (process.argv[2] || 'https://robot-device-safety.vercel.app').replace(/\/$/, '');
const results = [];
const ok = (name, pass, info = '') => { results.push([pass ? 'PASS' : 'FAIL', name, info]); };
async function openCard(page, url, label) {
  await page.goto(url, { waitUntil: 'domcontentloaded' });
  const exp = page.getByText(label, { exact: false }).first();
  await exp.waitFor({ timeout: 60000 });
  await exp.click();
  await page.getByText('공식 역할 원문', { exact: false }).first().waitFor({ timeout: 30000 });
}
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  try {
    await openCard(page, `${BASE}/status?group=${encodeURIComponent('da Vinci Xi')}`, '기기 설명 — da Vinci Xi');
    const t = await page.locator('[data-testid="stExpander"]').filter({ hasText: '기기 설명 —' }).first().innerText();
    ok('Xi 카드에 공식 역할 원문', t.includes('공식 역할 원문'));
    ok('CFR 원문 인용', t.includes('An endoscope and accessories is a device used to provide access'));
    ok('Xi 510(k) 사용 목적 원문', t.includes('Models: IS4000 and IS4200) is intended to assist'));
    ok('참고 번역 표시 2개', (t.match(/참고 번역\(공식 아님\)/g) || []).length === 2, String((t.match(/참고 번역\(공식 아님\)/g) || []).length));
    ok('1건 한정 문구', t.includes('같은 기종의 다른 510(k)와 다를 수 있다'));
    const hrefs = await page.locator('[data-testid="stExpander"]').filter({ hasText: '기기 설명 —' }).first().locator('a').evaluateAll(as => as.map(a => a.href));
    ok('eCFR 링크', hrefs.some(h => h.includes('ecfr.gov/current/title-21') && h.includes('876.1500')));
    ok('K231224 PDF 링크', hrefs.includes('https://www.accessdata.fda.gov/cdrh_docs/pdf23/K231224.pdf'));
    ok('원문이 510(k) 표 위', t.indexOf('공식 역할 원문') < t.indexOf('결정일'));
    ok('D 번호 0건', !/D-0\d\d/.test(await page.locator('body').innerText()));
    await page.screenshot({ path: 'C:/Users/hshon/AppData/Local/Temp/claude/s/182881366330/scratchpad/check36_xi.png', fullPage: false });
    await openCard(page, `${BASE}/explore?group=${encodeURIComponent('da Vinci SP')}`, '기기 설명 — da Vinci SP');
    const t2 = await page.locator('[data-testid="stExpander"]').filter({ hasText: '기기 설명 —' }).first().innerText();
    ok('보고 탐색 SP 원문 + K252675', t2.includes('Model SP1098') && t2.includes('K252675'));
    ok('SP 번역 범위 수정 반영', t2.includes('양성 종양 및 T1·T2로 분류된 악성 종양'));
    await page.goto(`${BASE}/status`, { waitUntil: 'domcontentloaded' });
    await page.getByText('연도별', { exact: false }).first().waitFor({ timeout: 60000 });
    ok('그룹 미선택 시 카드 없음', (await page.getByText('기기 설명 —').count()) === 0);
  } catch (e) { ok('실행 오류', false, e.message.split('\n')[0]); }
  await browser.close();
  for (const r of results) console.log(r.join('\t'));
  const pass = results.filter(r => r[0] === 'PASS').length;
  console.log(`${pass}/${results.length} PASS`);
  process.exit(pass === results.length ? 0 : 1);
})().catch(e => { console.error(e); process.exit(2); });
