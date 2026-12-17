// C39: 공개 URL 회귀 점검 — 이전 check19–38을 하나로 모았다.
// 사용: cd scripts/checks && npm install && node public_check.cjs [기본 URL]
// 기대값: expected.json (python scripts/checks/expected.py 로 data/app에서 계산). 브라우저: 설치된 Edge(msedge) 헤드리스.
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright-core');

const BASE = (process.argv[2] || 'https://robot-device-safety.vercel.app').replace(/\/$/, '');
const E = JSON.parse(fs.readFileSync(path.join(__dirname, 'expected.json'), 'utf8'));
const fmt = n => n.toLocaleString('en-US');
const results = [];
const check = (name, pass, info = '') => results.push([pass ? 'PASS' : 'FAIL', name, String(info)]);
const D_NO = /D-0\d\d/;
const PAGES = [
  ['/', '로봇 의료기기 안전정보'],
  ['/status', '로봇 의료기기 보고·리콜 현황'],
  ['/explore', '보고 탐색'],
  ['/recalls', '리콜'],
  ['/structure', '기기 구조'],
  ['/kr-holdings', '국내 수술로봇 보유 현황'],
  ['/guide', '읽는 법·용어집'],
];

async function http(url) {
  const res = await fetch(url, { redirect: 'follow' });
  const buf = Buffer.from(await res.arrayBuffer());
  return { status: res.status, type: res.headers.get('content-type') || '', zip: buf.subarray(0, 2).toString() === 'PK' };
}

// Streamlit는 다시 그린 뒤 이전 요소가 잠깐 남는다(C22 기록) → 원하는 글자가 나올 때까지 기다린 뒤 잠깐 더 쉰다.
async function open(page, route, waitText) {
  await page.goto(BASE + route, { waitUntil: 'domcontentloaded' });
  await page.getByText(waitText, { exact: false }).first().waitFor({ timeout: 90000 });
  await page.waitForTimeout(2500);
  return page.locator('body').innerText();
}

async function safe(name, fn) {
  try { await fn(); } catch (e) { check(name, false, e.message.split('\n')[0]); }
}

(async () => {
  await safe('HTTP 경로', async () => {
    const home = await http(BASE + '/');
    check('HTTP / 200', home.status === 200, home.status);
    const rep = await http(BASE + '/report.xlsx');
    check('Excel 리포트 /report.xlsx 200·xlsx', rep.status === 200 && rep.zip, `${rep.status} ${rep.type}`);
    const sum = await http(`${BASE}/summary.xlsx?group=${encodeURIComponent(E.card_group)}`);
    check('기종 요약 /summary.xlsx 200·xlsx', sum.status === 200 && sum.zip, sum.status);
    const bad = await http(`${BASE}/summary.xlsx?group=${encodeURIComponent('미분류')}`);
    check('기종 요약 잘못된 기종 400', bad.status === 400, bad.status);
  });

  const browser = await chromium.launch({ channel: 'msedge', headless: true });
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });

  for (const [route, title] of PAGES) {
    await safe(`페이지 ${route}`, async () => {
      const body = await open(page, route, title);
      const fixed = E.fixed.every(t => body.includes(t));
      const ok = fixed && body.includes(E.attribution) && !D_NO.test(body) && !/Traceback|StreamlitAPIException/.test(body);
      check(`페이지 ${route}: 제목·고정 문구·출처·D 번호 0·오류 없음`, ok,
        ok ? '' : `fixed=${fixed} attr=${body.includes(E.attribution)} D=${D_NO.test(body)}`);
    });
  }

  await safe('현황', async () => {
    let body = await open(page, '/status', `NAY 보고 ${fmt(E.totals.NAY)}건`);
    check(`현황 NAY 보고 ${fmt(E.totals.NAY)}건`, body.includes(`NAY 보고 ${fmt(E.totals.NAY)}건`));
    check('현황 차트 1개 이상', (await page.locator('[data-testid="stVegaLiteChart"], .vega-embed').count()) > 0);
    body = await open(page, '/status?code=PHL', `PHL 보고 ${fmt(E.totals.PHL)}건`);
    check(`현황 PHL 보고 ${E.totals.PHL}건·PHL 고정 문구`, body.includes(E.fixed_phl));
  });

  await safe('기종 카드', async () => {
    await open(page, `/status?group=${encodeURIComponent(E.card_group)}`, `기기 설명 — ${E.card_group}`);
    await page.getByText(`기기 설명 — ${E.card_group}`, { exact: false }).first().click();
    await page.getByText('공식 역할 원문', { exact: false }).first().waitFor({ timeout: 30000 });
    const card = page.locator('[data-testid="stExpander"]').filter({ hasText: '기기 설명 —' }).first();
    const text = await card.innerText();
    const links = await card.locator('a').evaluateAll(as => as.map(a => a.href));
    check(`기종 카드 ${E.card_group} 510(k) ${E.card_510k}건`, text.includes(`510(k) ${E.card_510k}건`));
    check('기종 카드 공식 역할 원문·참고 번역 2개', (text.match(/참고 번역\(공식 아님\)/g) || []).length === 2);
    check('기종 카드 사용 목적 PDF 링크', links.includes(E.card_ifu_pdf));
  });

  await safe('보고 탐색', async () => {
    let body = await open(page, '/explore', '조건에 맞는 보고');
    check(`보고 탐색 기본 ${fmt(E.totals.NAY)}건`, body.includes(`조건에 맞는 보고 ${fmt(E.totals.NAY)}건`));
    check('보고 탐색 키워드 없으면 원문 없음 안내 없음', !body.includes('키워드로 찾을 수 없다'));
    body = await open(page, `/explore?q=${E.keyword}`, `조건에 맞는 보고 ${fmt(E.keyword_nay)}건`);
    check(`키워드 '${E.keyword}' ${fmt(E.keyword_nay)}건`, body.includes(`조건에 맞는 보고 ${fmt(E.keyword_nay)}건`));
    check(`원문 없음 안내 ${fmt(E.no_text_nay)}건`, body.includes(`원문이 없는 ${fmt(E.no_text_nay)}건은 키워드로 찾을 수 없다`));
    body = await open(page, '/explore?code=OLO', `조건에 맞는 보고 ${fmt(E.ortho_robot.OLO)}건`);
    check(`보고 탐색 OLO 로봇 ${fmt(E.ortho_robot.OLO)}건(C44)`, body.includes(`조건에 맞는 보고 ${fmt(E.ortho_robot.OLO)}건`));
    check('보고 탐색 결과 표', (await page.locator('[data-testid="stDataFrame"]').count()) === 1);
  });

  await safe('리콜', async () => {
    let body = await open(page, '/recalls', `NAY 리콜 ${fmt(E.recalls.NAY)}건`);
    check(`리콜 NAY ${E.recalls.NAY}건`, body.includes(`NAY 리콜 ${fmt(E.recalls.NAY)}건`));
    body = await open(page, '/recalls?code=PHL', `PHL 리콜 ${fmt(E.recalls.PHL)}건`);
    check(`리콜 PHL ${E.recalls.PHL}건`, body.includes(`PHL 리콜 ${fmt(E.recalls.PHL)}건`));
  });

  await safe('정형·신경 로봇 리콜', async () => {
    const o = E.ortho_recalls.OLO;
    const want = `OLO 리콜 ${fmt(o.events)}건 중 제품 설명에 로봇 플랫폼 이름이 있는 리콜 ${fmt(o.robot)}건`;
    const body = await open(page, '/ortho', want);
    check(`정형·신경 로봇 OLO 리콜 ${o.events}건·로봇 ${o.robot}건`, body.includes(want));
  });

  await safe('국내 보유 현황', async () => {
    const want = `신고 ${fmt(E.kr.rows)}행 · 의료기관 ${fmt(E.kr.institutions)}곳 · 장비 ${fmt(E.kr.devices)}대`;
    const body = await open(page, '/kr-holdings', '국내 수술로봇 보유 현황');
    check(`국내 보유 ${want}`, body.includes(want));
  });

  await safe('기기 구조', async () => {
    await open(page, '/structure', '부위별 보고 연결');
    const n = (await page.frameLocator('iframe').first().locator('#info .count b').innerText()).replace(/,/g, '');
    check(`기기 구조 콘솔 ${fmt(E.structure.console)}건(C45)`, Number(n) === E.structure.console, n);
  });

  await browser.close();
  for (const r of results) console.log(r.join('\t'));
  const passed = results.filter(r => r[0] === 'PASS').length;
  console.log(`${passed}/${results.length} PASS · ${BASE}`);
  process.exit(passed === results.length ? 0 : 1);
})();
