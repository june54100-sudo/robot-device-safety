// C25: 보고 탐색에서 새로 번역된 문제 유형이 한국어로 보이는지. 사용: node check25_problem_labels.cjs [url]
const { chromium } = require('playwright-core');
const { EDGE, OUT } = require('./common.cjs');
const U = process.argv[2] || 'https://robot-device-safety.vercel.app';
const cases = [['Melted', '녹아내림 (Melted)'], ['Wrinkled', '주름짐 (Wrinkled)'], ['Unintended Arm Motion', '의도하지 않은 팔(암) 움직임 (Unintended Arm Motion)']];
(async () => {
  const b = await chromium.launch({ executablePath: EDGE, headless: true });
  const p = await b.newPage({ viewport: { width: 1400, height: 900 } });
  let pass = 0, n = 0;
  for (const [raw, label] of cases) {
    await p.goto(`${U}/explore?problem=${encodeURIComponent(raw)}`, { timeout: 90000 });
    await p.getByText(/조건에 맞는 보고 [\d,]+건/).waitFor({ timeout: 90000 });
    await p.waitForTimeout(2500);
    const txt = await p.evaluate(() => document.body.innerText + ' ' + [...document.querySelectorAll('input')].map(i => i.value).join(' '));
    const m = txt.match(/조건에 맞는 보고 ([\d,]+)건/);
    const ok = txt.includes(label) && m && m[1] !== '149,905';
    n++; if (ok) pass++;
    console.log(`${ok ? 'PASS' : 'FAIL'}  ${raw} → '${label}' 표시, 건수 ${m && m[1]}`);
  }
  const caption = (await p.evaluate(() => document.body.innerText)).includes('FDA 공식 번역이 아니다. 필터와 상세에는 원문을 함께 보인다');
  n++; if (caption) pass++; console.log(`${caption ? 'PASS' : 'FAIL'}  새 캡션`);
  console.log(`${pass}/${n} PASS`);
  await b.close();
})().catch(e => { console.error(e.message); process.exit(1); });
