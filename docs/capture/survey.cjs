// 1차 조사용: 각 페이지 전체 화면 캡처 + 화면 글자(innerText) 저장. 사용: node survey.cjs [url]
// 결과는 docs/capture/out/survey/ (문서에 바로 쓰지 않는다. UI 용어 대조와 캡처 계획용)
const path = require('path');
const fs = require('fs');
const { chromium } = require(path.join(__dirname, '../../scripts/checks/node_modules/playwright-core'));
const EDGE = process.env.EDGE_PATH || 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const URL = (process.argv[2] || 'http://localhost:8642').replace(/\/$/, '');
const OUT = path.join(__dirname, 'out', 'survey');
fs.mkdirSync(OUT, { recursive: true });
const PAGES = ['home', 'status', 'explore', 'recalls', 'ortho', 'appendix', 'kr-holdings', 'guide'];

(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  const page = await browser.newPage({ viewport: { width: 1280, height: 800 }, locale: 'ko-KR' });
  for (const p of PAGES) {
    await page.goto(`${URL}/${p}`, { waitUntil: 'domcontentloaded', timeout: 90000 });
    await page.getByText('Data provided by the U.S.').first().waitFor({ timeout: 90000 }).catch(() => {});
    await page.waitForTimeout(3500);
    await page.screenshot({ path: path.join(OUT, `${p}.png`), fullPage: true });
    fs.writeFileSync(path.join(OUT, `${p}.txt`), await page.evaluate(() => document.body.innerText));
    console.log('ok', p);
  }
  await browser.close();
})();
