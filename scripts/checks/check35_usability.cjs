// 공개 URL 체크리스트 C35 (D-061): 보고 탐색 모바일 결과 위치·세부 필터 접기, 리콜 연도별 표, 국내 보유 현황 링크, 현황 공유 링크 위치. 사용: node check35_usability.cjs [url]
const { chromium } = require('playwright-core');
const URL = (process.argv[2] || 'https://robot-device-safety.vercel.app').replace(/\/$/, '');
const { EDGE, OUT } = require('./common.cjs');
const results = [];
const check = (name, ok, info = '') => { results.push({ name, ok: !!ok, info }); };

(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  const mobile = await browser.newPage({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, locale: 'ko-KR' });
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 }, locale: 'ko-KR' });
  const wait = async (p, text) => { await p.getByText(text).first().waitFor({ timeout: 90000 }); await p.waitForTimeout(3000); };
  const top = async (loc) => (await loc.boundingBox())?.y ?? 1e9;

  // ① 보고 탐색 모바일
  await mobile.goto(URL + '/explore', { waitUntil: 'domcontentloaded', timeout: 90000 });
  await wait(mobile, '조건에 맞는 보고');
  const countY = await top(mobile.getByText(/조건에 맞는 보고 [\d,]+건/).first());
  check('① 모바일 결과 건수가 첫 화면 안(844px)', countY < 844, `y=${Math.round(countY)}`);
  const exp = mobile.locator('[data-testid="stExpander"]', { hasText: '세부 필터' });
  check('① 세부 필터 접는 칸 1개', await exp.count() === 1);
  check('① 기본은 접힘(연도 슬라이더 안 보임)', !(await mobile.getByText('FDA 접수 연도', { exact: true }).first().isVisible()));
  const tableY = await top(mobile.locator('[data-testid="stDataFrame"]').first());
  check('① 모바일 결과 표 위치 1,140px보다 위', tableY < 1140, `y=${Math.round(tableY)}`);
  check('① 가로 넘침 없음', await mobile.evaluate(() => document.documentElement.scrollWidth) === 390);
  await mobile.screenshot({ path: OUT + 'deploy_c35_explore_mobile.png' });
  await mobile.goto(URL + '/explore?from=2023&to=2025', { waitUntil: 'domcontentloaded', timeout: 90000 });
  await wait(mobile, '조건에 맞는 보고');
  check('① 링크에 세부 필터 있으면 펼침·적용 중 표시', (await mobile.getByText('1개 적용 중').count()) >= 1 && await mobile.getByText('FDA 접수 연도', { exact: true }).first().isVisible());

  // ② 리콜 연도별 표
  await page.goto(URL + '/recalls', { waitUntil: 'domcontentloaded', timeout: 90000 });
  await wait(page, '510(k) 허가·리콜·보고 타임라인');
  await page.getByText('연도별 건수 표').click();
  await page.waitForTimeout(2000);
  const tl = page.locator('.st-key-card_recall_timeline [data-testid="stDataFrame"]');
  check('② 타임라인 아래 연도별 표 펼침', await tl.count() === 1 && await tl.first().isVisible());
  check('② 마우스 안내 문구 제거', !(await page.evaluate(() => document.body.innerText)).includes('마우스를 올리면'));
  await page.keyboard.press('Tab');
  await tl.first().screenshot({ path: OUT + 'deploy_c35_recall_table.png' });

  // ③ 국내 보유 현황 링크
  await page.goto(URL + '/kr-holdings?model=IS2000', { waitUntil: 'domcontentloaded', timeout: 90000 });
  await wait(page, '조건에 맞는 신고');
  let t = await page.evaluate(() => document.body.innerText);
  const m = t.match(/조건에 맞는 신고 ([\d,]+)행/);
  check('③ model=IS2000 링크 → 2행', m && m[1] === '2', m && m[1]);
  await page.reload({ waitUntil: 'domcontentloaded' });
  await wait(page, '조건에 맞는 신고');
  t = await page.evaluate(() => document.body.innerText);
  check('③ 새로고침 후에도 2행', /조건에 맞는 신고 2행/.test(t) && page.url().includes('model=IS2000'), page.url());
  await page.goto(URL + '/kr-holdings?model=NOPE', { waitUntil: 'domcontentloaded', timeout: 90000 });
  await wait(page, '조건에 맞는 신고');
  check('③ 잘못된 값 → 전체 201행', /조건에 맞는 신고 201행/.test(await page.evaluate(() => document.body.innerText)));

  // ④ 현황 공유 링크 위치
  await page.goto(URL + '/status', { waitUntil: 'domcontentloaded', timeout: 90000 });
  await wait(page, '8. 리콜 목록 (NAY)');
  const linkY = await top(page.getByText('이 화면 링크 (필터 포함)').first());
  const groupY = await top(page.getByText('기기 종류 (브랜드명으로 묶음, 제조사 아님)').first());
  const firstY = await top(page.getByText('연도별 보고 추이 (NAY)').first());
  check('④ 공유 링크: 기기 종류 아래, 구역 1 위', groupY < linkY && linkY < firstY, `group ${Math.round(groupY)} link ${Math.round(linkY)} sec1 ${Math.round(firstY)}`);
  await browser.close();

  for (const r of results) console.log(`${r.ok ? 'PASS' : 'FAIL'}  ${r.name}${r.info ? '  (' + r.info + ')' : ''}`);
  const pass = results.filter(r => r.ok).length;
  console.log(`\n${pass}/${results.length} PASS`);
  process.exit(pass === results.length ? 0 : 1);
})().catch(e => { console.error(e); process.exit(2); });
