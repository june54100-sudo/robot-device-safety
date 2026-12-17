// C27 신뢰 정리 공개 URL 체크리스트. 사용: node check27_trust.cjs [url]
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
  // ③ 빈 결과 → 필터 초기화 (공유 링크로 2000년 + da Vinci Xi = 0건)
  await page.goto(URL + '/explore?from=2000&to=2000&group=' + encodeURIComponent('da Vinci Xi'), { waitUntil: 'domcontentloaded', timeout: 90000 });
  await settle('조건에 맞는 보고 0건');
  let t = await body();
  check('③ 빈 결과 문구', t.includes('조건에 맞는 보고가 없습니다'));
  const btn = page.getByRole('button', { name: /필터 초기화/ });
  check('③ 필터 초기화 버튼 1개', await btn.count() === 1);
  await btn.click();
  await settle('조건에 맞는 보고 149,905건');
  t = await body();
  check('③ 초기화 후 149,905건·표 1개', t.includes('조건에 맞는 보고 149,905건') && await page.locator('[data-testid="stDataFrame"]').count() === 1);
  check('③ 초기화 후 버튼 없음', await page.getByRole('button', { name: /필터 초기화/ }).count() === 0);
  check('③ 초기화 후 주소 쿼리 비움', !page.url().includes('?'), page.url());
  check('③ 화면 D 번호 0건(보고 탐색)', !/D-0\d\d/.test(t));
  // ④ 리콜 목록 범위 표기
  await page.goto(URL + '/status', { waitUntil: 'domcontentloaded', timeout: 90000 });
  await settle('8. 리콜 목록');
  t = await body();
  check('④ 현황 NAY 범위', t.includes('범위: openFDA 리콜 중 제품코드 NAY') && t.includes('개시일 2005-03-24 – 2026-04-24') && t.includes('고유 리콜 이벤트 113건') && t.includes('리콜 갱신일 2026-12-12'));
  check('④ 화면 D 번호 0건(현황)', !/D-0\d\d/.test(t));
  await page.goto(URL + '/recalls?code=PHL', { waitUntil: 'domcontentloaded', timeout: 90000 });
  await settle('PHL 리콜 3건');
  t = await body();
  check('④ 리콜 PHL 범위', t.includes('범위: openFDA 리콜 중 제품코드 PHL') && t.includes('개시일 2017-08-14 – 2025-04-03') && t.includes('고유 리콜 이벤트 3건'));
  await page.screenshot({ path: OUT + 'deploy_c27.png', fullPage: true });
  await browser.close();
  for (const r of results) console.log(`${r.ok ? 'PASS' : 'FAIL'}  ${r.name}${r.info ? '  (' + r.info + ')' : ''}`);
  console.log(`${results.filter(r => r.ok).length}/${results.length} PASS`);
})().catch(e => { console.error(e); for (const r of results) console.log(`${r.ok ? 'PASS' : 'FAIL'}  ${r.name}`); process.exit(1); });
