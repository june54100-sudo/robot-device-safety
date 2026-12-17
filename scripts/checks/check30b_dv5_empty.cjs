// C30 보완: 510(k) 0건 기종(da Vinci 5) 카드의 '510(k)가 없다는 뜻이 아니다' 문구. 사용: node check30b_dv5_empty.cjs [url]
const { chromium } = require('playwright-core');
const { EDGE } = require('./common.cjs');
const URL = (process.argv[2] || 'https://robot-device-safety.vercel.app').replace(/\/$/, '');

(async () => {
  const b = await chromium.launch({ executablePath: EDGE, headless: true });
  const p = await b.newPage({ viewport: { width: 1400, height: 1000 } });
  await p.goto(URL + '/explore?group=' + encodeURIComponent('da Vinci 5'), { waitUntil: 'domcontentloaded', timeout: 90000 });
  await p.getByText('조건에 맞는 보고').first().waitFor({ timeout: 90000 });
  await p.waitForTimeout(3000);
  const e = p.locator('[data-testid="stExpander"]').filter({ hasText: '기기 설명 — da Vinci 5' });
  const n = await e.count();
  if (n) { await e.locator('summary').click(); await p.waitForTimeout(1500); }
  const ok = n === 1 && (await e.innerText()).includes('510(k)가 없다는 뜻이 아니다');
  await b.close();
  console.log(`${ok ? 'PASS' : 'FAIL'}  da Vinci 5 카드 0건 문구${ok ? '' : `  (카드 ${n}개)`}`);
  console.log(`\n${ok ? 1 : 0}/1 PASS`);
  process.exit(ok ? 0 : 1);
})().catch(e => { console.error(e); process.exit(2); });
