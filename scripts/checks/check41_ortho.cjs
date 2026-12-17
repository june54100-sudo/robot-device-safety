// C41 정형·신경 로봇(OLO·HAW) 공개 URL 체크리스트. 기대값은 data/app/ortho_meta.json. 사용: node check41_ortho.cjs [url]
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright-core');
const URL = (process.argv[2] || 'https://robot-device-safety.vercel.app').replace(/\/$/, '');
const { EDGE, OUT } = require('./common.cjs');
const META = JSON.parse(fs.readFileSync(path.join(__dirname, '..', '..', 'data', 'app', 'ortho_meta.json'), 'utf8'));
const fmt = (n) => n.toLocaleString('en-US');
const results = [];
const check = (name, ok, info = '') => results.push({ name, ok: !!ok, info });
(async () => {
  const r = await fetch(URL + '/ortho');
  check('① HTTP 200 /ortho', r.status === 200, `status ${r.status}`);
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  const page = await browser.newPage({ viewport: { width: 1400, height: 1000 }, locale: 'ko-KR' });
  const body = async () => page.evaluate(() => document.body.innerText);
  const settle = async (text) => { await page.getByText(text).first().waitFor({ timeout: 90000 }); await page.waitForTimeout(3000); };
  await page.goto(URL + '/ortho', { waitUntil: 'domcontentloaded', timeout: 90000 });
  await settle('3. 로봇 보고 문제 유형 Top 10');
  let t = await body();
  const olo = META.codes.OLO, haw = META.codes.HAW;
  check('② 상단 메뉴: 정형·신경 로봇', await page.getByRole('link', { name: '정형·신경 로봇', exact: true }).count() >= 1);
  check('② 제목·안전성 고지가 위', t.includes('정형·신경 로봇 보고 (OLO·HAW)') && t.indexOf('안전성 판단 불가') >= 0 && t.indexOf('안전성 판단 불가') < t.indexOf('1. 플랫폼별 보고 수'));
  check('③ OLO 요약: 로봇·미분류 건수', t.includes(`로봇 플랫폼 이름이 있는 보고 ${fmt(olo.robot)}건`) && t.includes(`로봇 아님·미분류 ${fmt(olo.not_robot)}건`));
  check('③ 구역 1–3·주의·출처', ['1. 플랫폼별 보고 수', '2. 연도별 보고 추이', '3. 로봇 보고 문제 유형 Top 10', '읽을 때 주의', 'open.fda.gov'].every(s => t.includes(s)));
  check('③ 표 2개·차트·지표 카드 없음', await page.locator('[data-testid="stDataFrame"]').count() === 2
    && await page.locator('[data-testid="stVegaLiteChart"]').count() === 1 && await page.locator('[data-testid="stMetric"]').count() === 0);
  await page.screenshot({ path: OUT + 'deploy_c41.png', fullPage: true });
  await page.getByText('HAW · Neurological', { exact: false }).first().click();
  await page.getByText(`${fmt(haw.robot)}건`).first().waitFor({ timeout: 60000 });
  t = await body();
  check('④ HAW 선택 → 로봇·미분류 건수', t.includes(`로봇 플랫폼 이름이 있는 보고 ${fmt(haw.robot)}건`) && t.includes(`로봇 아님·미분류 ${fmt(haw.not_robot)}건`));
  await page.waitForTimeout(3000);  // 코드 전환 뒤 재렌더 대기
  const box = page.getByRole('combobox').first();
  await box.click();
  await box.fill('ROSA');
  await page.keyboard.press('Enter');
  await page.getByText('선택: ROSA').first().waitFor({ timeout: 60000 });
  check('④ 플랫폼 ROSA 선택 → 캡션', (await body()).includes('선택: ROSA'));
  await browser.close();
  for (const x of results) console.log(`${x.ok ? 'PASS' : 'FAIL'}  ${x.name}${x.info ? '  (' + x.info + ')' : ''}`);
  const pass = results.filter(x => x.ok).length;
  console.log(`\n${pass}/${results.length} PASS`);
  process.exit(pass === results.length ? 0 : 1);
})().catch(e => { console.error(e); process.exit(2); });
