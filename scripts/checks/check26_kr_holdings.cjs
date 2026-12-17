// C26 국내 보유 현황 공개 URL 체크리스트. 사용: node check26_kr_holdings.cjs [url]
const { chromium } = require('playwright-core');
const URL = (process.argv[2] || 'https://robot-device-safety.vercel.app').replace(/\/$/, '');
const { EDGE, OUT } = require('./common.cjs');
const results = [];
const check = (name, ok, info = '') => results.push({ name, ok: !!ok, info });
(async () => {
  const r = await fetch(URL + '/kr-holdings');
  check('① HTTP 200 /kr-holdings', r.status === 200, `status ${r.status}`);
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 }, locale: 'ko-KR' });
  const body = async () => page.evaluate(() => document.body.innerText);
  const settle = async (text) => { await page.getByText(text).first().waitFor({ timeout: 90000 }); await page.waitForTimeout(3000); };
  // 홈 링크 → 페이지
  await page.goto(URL, { waitUntil: 'domcontentloaded', timeout: 90000 });
  await settle('데이터 범위');
  check('② 상단 메뉴: 국내 보유 현황', await page.getByRole('link', { name: '국내 보유 현황', exact: true }).count() >= 1);
  await page.locator('.st-key-home_action_kr_holdings a').click();
  await settle('4. 신고 목록');
  let t = await body();
  check('③ 홈 링크 → URL /kr-holdings', page.url().endsWith('/kr-holdings'), page.url());
  check('③ 제목', t.includes('국내 수술로봇 보유 현황'));
  check('③ 공통 안전성 고지가 맨 위', t.indexOf('안전성 판단 불가') >= 0 && t.indexOf('안전성 판단 불가') < t.indexOf('심평원 신고 기준이며'));
  check('③ 고정 문구 2개', t.includes('심평원 신고 기준이며 전수 목록이 아니다') && t.includes('미국 FDA 보고·리콜과 연결하지 않았다. 의료기관 평가나 순위가 아니다.'));
  check('③ 기준일·출처', t.includes('기준일 2025-12-31') && t.includes('공공데이터포털 15051055') && t.includes('open.fda.gov'));
  check('③ 합계 201행·120곳·218대', t.includes('신고 201행') && t.includes('의료기관 120곳') && t.includes('장비 218대'));
  check('③ 구역 1–4 제목', ['1. 기종별', '2. 의료기관 종별', '3. 시도별', '4. 신고 목록'].every(s => t.includes(s)));
  check('③ 표 4개·지표 카드 없음', await page.locator('[data-testid="stDataFrame"]').count() === 4 && await page.locator('[data-testid="stMetric"]').count() === 0);
  await page.screenshot({ path: OUT + 'deploy_c26.png', fullPage: true });
  // 필터
  await page.getByRole('combobox').first().click();
  await page.getByRole('option', { name: /IS4000/ }).click();
  await page.getByText('장비 110대').first().waitFor({ timeout: 60000 });
  t = await body();
  check('④ 기종 IS4000 선택 → 장비 110대', t.includes('장비 110대'));
  await page.getByRole('combobox').nth(1).click();
  await page.getByRole('option', { name: '서울특별시' }).click();
  await page.waitForTimeout(4000);
  t = await body();
  check('④ + 서울특별시 → 합계가 110대보다 줄어듦', /장비 (\d+)대/.test(t) && Number(t.match(/장비 (\d+)대/)[1]) < 110, (t.match(/조건에 맞는 신고[^\n]*/) || [''])[0]);
  // 직접 주소
  await page.goto(URL + '/kr-holdings', { waitUntil: 'domcontentloaded', timeout: 90000 });
  await settle('4. 신고 목록');
  check('⑤ /kr-holdings 직접 열기', (await body()).includes('국내 수술로봇 보유 현황'));
  await browser.close();
  for (const x of results) console.log(`${x.ok ? 'PASS' : 'FAIL'}  ${x.name}${x.info ? '  (' + x.info + ')' : ''}`);
  const pass = results.filter(x => x.ok).length;
  console.log(`\n${pass}/${results.length} PASS`);
  process.exit(pass === results.length ? 0 : 1);
})().catch(e => { console.error(e); process.exit(2); });
