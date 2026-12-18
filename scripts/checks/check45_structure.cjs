// C45 기기 구조 페이지 점검(D-075). 사용: node check45_structure.cjs [url]
const { chromium } = require('playwright-core');
const fs = require('fs');
const path = require('path');
const URL = (process.argv[2] || 'https://robot-device-safety.vercel.app').replace(/\/$/, '');
const { EDGE, OUT } = require('./common.cjs');
const EXP = JSON.parse(fs.readFileSync(path.join(__dirname, 'expected.json'), 'utf-8')).structure;
const results = [];
const check = (name, ok, info = '') => results.push({ name, ok: !!ok, info });
(async () => {
  const r = await fetch(URL + '/structure');
  check('① HTTP 200 /structure', r.status === 200, `status ${r.status}`);
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 }, locale: 'ko-KR' });
  const body = async () => page.evaluate(() => document.body.innerText);
  await page.goto(URL + '/structure', { waitUntil: 'domcontentloaded', timeout: 90000 });
  await page.getByText('부위별 보고 연결').first().waitFor({ timeout: 90000 });
  await page.waitForTimeout(3000);
  const t = await body();
  check('② 상단 메뉴: 기기 구조', /* C48: 묶음 드롭다운 */ await (async () => { await page.locator('header').getByText('검토', { exact: true }).first().click(); const n = await page.locator('[data-testid="stTopNavDropdownLink"]').filter({ hasText: '기기 구조' }).count(); await page.keyboard.press('Escape'); return n; })() >= 1);
  check('② 고정 문구(형상·원인 아님·안전성)', t.includes('실제 제품 형상이 아니다') && t.includes('그 부위가 원인이라는 뜻이 아니다') && t.includes('안전성 판단 불가'));
  check('② 출처 K252675', t.includes('K252675'));
  const frame = page.frameLocator('iframe').first();
  await frame.locator('#info h3').waitFor({ timeout: 30000 });
  check('③ 3D 개념도: 캔버스 + 부위 라벨 5종', await frame.locator('canvas#cv').count() === 1 && await frame.locator('.tag').count() === 5); // C49 canvas 렌더러(D-081)
  check('③ 기본 선택 = 수술자 콘솔', (await frame.locator('#info h3').innerText()) === '수술자 콘솔');
  const consoleCount = (await frame.locator('#info .count b').innerText()).replace(/,/g, '');
  check('③ 콘솔 건수 = 기대값', Number(consoleCount) === EXP.console, `${consoleCount} vs ${EXP.console}`);
  await page.screenshot({ path: OUT + 'deploy_c45_console.png', fullPage: true });
  // 3D 도형 클릭 → 선택 바뀜
  await frame.locator('.tag[data-part="vision_cart"]').click();
  check('④ 3D 라벨 클릭 → 비전 카트', (await frame.locator('#info h3').innerText()) === '비전 카트');
  await frame.locator('#btns button[data-part="instrument"]').click();
  const instCount = (await frame.locator('#info .count b').innerText()).replace(/,/g, '');
  check('④ 버튼 → 수술 기구 건수 = 기대값', Number(instCount) === EXP.instrument, `${instCount} vs ${EXP.instrument}`);
  // 드래그 회전
  const before = await frame.locator('#stage').getAttribute('data-view');
  const box = await frame.locator('#stage').boundingBox();
  await page.mouse.move(box.x + 100, box.y + 100); await page.mouse.down();
  await page.mouse.move(box.x + 260, box.y + 140, { steps: 8 }); await page.mouse.up();
  check('④ 드래그 → 회전', (await frame.locator('#stage').getAttribute('data-view')) !== before);
  await page.screenshot({ path: OUT + 'deploy_c45_instrument.png', fullPage: true });
  // 보고 탐색 링크 → 같은 건수
  const href = await frame.locator('#info a', { hasText: '보고 탐색에서' }).getAttribute('href');
  check('⑤ 링크 = /explore?code=NAY&q=INSTRUMENT', href.endsWith('/explore?code=NAY&q=INSTRUMENT') || href === 'explore?code=NAY&q=INSTRUMENT', href);
  await page.goto(URL + '/explore?code=NAY&q=INSTRUMENT', { waitUntil: 'domcontentloaded', timeout: 90000 });
  await page.getByText('조건에 맞는 보고').first().waitFor({ timeout: 90000 });
  await page.waitForTimeout(3000);
  const m = (await body()).match(/조건에 맞는 보고 ([\d,]+)건/);
  check('⑤ 보고 탐색 건수 = 기기 구조 건수', m && Number(m[1].replace(/,/g, '')) === EXP.instrument, m ? m[1] : 'no match');
  await browser.close();
  for (const x of results) console.log(`${x.ok ? 'PASS' : 'FAIL'}  ${x.name}${x.info ? '  (' + x.info + ')' : ''}`);
  const pass = results.filter(x => x.ok).length;
  console.log(`\n${pass}/${results.length} PASS`);
  process.exit(pass === results.length ? 0 : 1);
})().catch(e => { console.error(e); process.exit(2); });
