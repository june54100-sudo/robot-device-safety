// 공개 URL 체크리스트 C23(공유 링크). 사용: node check23_share.cjs [url]
const { chromium } = require('playwright-core');
const URL = (process.argv[2] || 'https://robot-device-safety.vercel.app').replace(/\/$/, '');
const { EDGE, OUT } = require('./common.cjs');
const results = [];
const check = (name, ok, info = '') => { results.push({ name, ok: !!ok, info }); };
(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  const page = await browser.newPage({ viewport: { width: 1400, height: 1100 }, locale: 'ko-KR' });
  const body = async () => page.evaluate(() => document.body.innerText);
  const settle = async (re) => { await page.getByText(re).first().waitFor({ timeout: 90000 }); await page.waitForTimeout(3500); };
  const cnt = async () => { const m = (await body()).match(/조건에 맞는 보고 ([\d,]+)건/); return m ? +m[1].replace(/,/g, '') : -1; };

  // 1) 현황: 직접 링크로 열기
  await page.goto(URL + '/status?group=da+Vinci+Xi&types=Injury%2CDeath', { waitUntil: 'domcontentloaded', timeout: 90000 });
  await settle('8. 리콜 목록 (NAY)');
  let t = await body();
  check('① 현황 링크 → 기기 종류 Xi 적용', t.includes('기기 종류: da Vinci Xi 보고 18,197건만 집계'));
  check('① 현황 링크 → 보고 유형 2개만', t.includes('선택한 보고 유형(부상, 사망)'));
  check('① 주소 유지', page.url().includes('group=da+Vinci+Xi') && page.url().includes('types=Injury'), page.url());

  // 2) 현황: 조작하면 주소가 바뀐다
  await page.goto(URL + '/status', { waitUntil: 'domcontentloaded', timeout: 90000 });
  await settle('8. 리콜 목록 (NAY)');
  check('② 기본 상태 주소에 쿼리 없음', !page.url().includes('?'), page.url());
  await page.locator('[data-testid="stRadio"] label').filter({ hasText: 'PHL' }).click();
  await settle('2. PHL 사례 목록');
  check('② PHL로 바꾸면 ?code=PHL', page.url().endsWith('/status?code=PHL'), page.url());
  await page.getByText('이 화면 링크 (필터 포함)').click();
  await page.waitForTimeout(1000);
  const shown = await page.locator('[data-testid="stCode"]').first().innerText();
  check('② 링크 칸 = 현재 주소', shown.trim() === page.url(), shown.trim());
  // 새 탭에서 그 링크 열기 → 같은 화면
  const p2 = await browser.newPage({ viewport: { width: 1400, height: 1000 } });
  await p2.goto(shown.trim(), { waitUntil: 'domcontentloaded', timeout: 90000 });
  await p2.getByText('2. PHL 사례 목록').waitFor({ timeout: 90000 });
  await p2.getByText('57건은 통계가 아니다', { exact: false }).first().waitFor({ timeout: 30000 }).catch(() => {});  // 첫 렌더 지연
  check('② 복사한 링크 → PHL 화면', (await p2.evaluate(() => document.body.innerText)).includes('57건은 통계가 아니다'));
  await p2.close();

  // 3) 보고 탐색: 필터 링크
  await page.goto(URL + '/explore?from=2023&to=2025&group=da+Vinci+Xi&types=Malfunction', { waitUntil: 'domcontentloaded', timeout: 90000 });
  await settle(/조건에 맞는 보고/);
  const n1 = await cnt();
  check('③ 탐색 링크 → 건수 < 18,197 그리고 > 0', n1 > 0 && n1 < 18197, `${n1}`);
  t = await body();
  check('③ 슬라이더 2023–2025', t.includes('2023') && t.includes('2025'));
  // 4) 잘못된 값 → 기본값
  await page.goto(URL + '/explore?from=1990&group=nope&types=Bogus&problem=zzz', { waitUntil: 'domcontentloaded', timeout: 90000 });
  await settle(/조건에 맞는 보고/);
  const n2 = await cnt();
  check('④ 잘못된 링크 값 → 기본(149,905건)', n2 === 149905, `${n2}`);
  check('④ 잘못된 값은 주소에서 지움', !page.url().includes('?'), page.url());
  // 5) 리콜
  await page.goto(URL + '/recalls?code=PHL', { waitUntil: 'domcontentloaded', timeout: 90000 });
  await settle(/PHL 리콜 3건/);
  check('⑤ 리콜 링크 → PHL 3건', (await body()).includes('PHL 리콜 3건'));
  await browser.close();
  for (const x of results) console.log(`${x.ok ? 'PASS' : 'FAIL'}  ${x.name}${x.info ? '  (' + x.info + ')' : ''}`);
  const pass = results.filter(x => x.ok).length;
  console.log(`\n${pass}/${results.length} PASS`);
  process.exit(pass === results.length ? 0 : 1);
})().catch(e => { console.error(e); process.exit(2); });
