// 공개 URL 체크리스트 C20 + C34(홈 디자인: 머리 박스·이동 카드 5개·한계 접는 칸). 현황 페이지는 check19.cjs <url>/status 로 따로 확인. 사용: node check34_home_guide.cjs [url]
const { chromium } = require('playwright-core');
const URL = (process.argv[2] || 'https://robot-device-safety.vercel.app').replace(/\/$/, '');
const { EDGE, OUT } = require('./common.cjs');
const results = [];
const check = (name, ok, info = '') => { results.push({ name, ok: !!ok, info }); };
const FIXED = ['안전성 판단 불가', '보고 수는 발생률이 아니며', 'event_type은 보고자가 분류한 값이며'];

(async () => {
  for (const p of ['', '/status', '/guide']) {
    const r = await fetch(URL + p);
    check(`① HTTP 200 ${p || '/'}`, r.status === 200, `status ${r.status}`);
  }
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 }, locale: 'ko-KR' });
  const body = async () => page.evaluate(() => document.body.innerText);
  const settle = async (text) => { await page.getByText(text).first().waitFor({ timeout: 90000 }); await page.waitForTimeout(3000); };

  // 홈(기본 페이지)
  await page.goto(URL, { waitUntil: 'domcontentloaded', timeout: 90000 });
  await settle('데이터 범위');
  let t = await body();
  check('② 기본 페이지 = 홈 (제목)', t.includes('로봇 의료기기 안전정보'));
  check('② 홈 고정 문구', FIXED.every(s => t.includes(s)));
  check('② 홈 스냅샷·출처', /스냅샷 \d{4}-\d{2}-\d{2} 수집/.test(t) && t.includes('open.fda.gov'));
  check('② 홈 소개 문장', t.includes('근거가 되는 원문을 확인하세요'));
  check('② 홈 이동 카드 6개', await page.locator('[class*="st-key-home_action_"] [data-testid="stPageLink-NavLink"]').count() === 6);
  check('② 홈 가로 넘침 없음', await page.evaluate(() => document.documentElement.scrollWidth) === 1400);
  check('② 홈 할 수 있는 것/없는 것 목록 없음', !t.includes('할 수 있는 것') && !t.includes('할 수 없는 것') && await page.locator('[data-testid="stExpander"]').count() === 0);
  check('② 홈 데이터 범위 표 1개', await page.locator('[data-testid="stDataFrame"]').count() === 1);
  check('② 홈 차트·지표 카드 없음', await page.locator('[data-testid="stVegaLiteChart"], [data-testid="stMetric"]').count() === 0);
  // C48 (D-079): 상단 메뉴 = 홈 + 묶음 3개(조회·검토·참고 드롭다운)
  const nav = page.locator('header');
  for (const n of ['홈', '조회', '검토', '참고'])
    check(`③ 상단 메뉴: ${n}`, await nav.getByText(n, { exact: true }).count() >= 1);
  await page.screenshot({ path: OUT + 'deploy_c34_home.png', fullPage: true });

  // 홈 → 현황 (본문 링크)
  await page.locator('.st-key-home_action_status a').click();
  await settle('8. 리콜 목록 (NAY)');
  t = await body();
  check('④ 홈 링크 → 현황 (URL /status)', page.url().endsWith('/status'), page.url());
  check('④ 현황 제목·구역 8·고정 문구', t.includes('로봇 의료기기 보고·리콜 현황') && FIXED.every(s => t.includes(s)));

  // 상단 메뉴 → 읽는 법
  await page.locator('header').getByText('참고', { exact: true }).first().click();
  await page.locator('[data-testid="stTopNavDropdownLink"]').filter({ hasText: '읽는 법·용어집' }).first().click();
  await settle('용어집');
  t = await body();
  check('⑤ 메뉴 → 읽는 법 (URL /guide)', page.url().endsWith('/guide'), page.url());
  check('⑤ 읽는 법 고정 문구 4개', FIXED.every(s => t.includes(s)) && t.includes('2019년 6월 이전 요약 보고(ASR)는 MAUDE에 없다') && t.includes('57건은 통계가 아니다'));
  check('⑤ 읽는 법 규칙 R1–R7·용어집 표', ['R1','R7'].every(r => t.includes(r)) && await page.locator('table').count() === 1 && t.includes('MAUDE'));
  check('⑤ 읽는 법 FDA 안내 링크', await page.getByRole('link', { name: 'FDA MAUDE 안내' }).count() === 1);
  await page.screenshot({ path: OUT + 'deploy_c20_guide.png', fullPage: true });

  // 직접 주소로 열기
  await page.goto(URL + '/guide', { waitUntil: 'domcontentloaded', timeout: 90000 });
  await settle('용어집');
  check('⑥ /guide 직접 열기', (await body()).includes('읽는 법·용어집'));
  await browser.close();

  for (const r of results) console.log(`${r.ok ? 'PASS' : 'FAIL'}  ${r.name}${r.info ? '  (' + r.info + ')' : ''}`);
  const pass = results.filter(r => r.ok).length;
  console.log(`\n${pass}/${results.length} PASS`);
  process.exit(pass === results.length ? 0 : 1);
})().catch(e => { console.error(e); process.exit(2); });
