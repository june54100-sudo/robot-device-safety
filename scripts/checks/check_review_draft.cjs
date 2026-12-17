// 새로고침 복원·조사 범위 분리·복원 후 다운로드·저장 실패 안내를 확인한다.
const { chromium } = require('playwright-core');
const { EDGE, OUT } = require('./common.cjs');
const fs = require('fs');
const base = (process.argv[2] || 'https://robot-device-safety.vercel.app').replace(/\/$/, '');
const text = '검토 초안\n원문 확인 <img src=x onerror=alert(1)> & "인용"';

(async () => {
  const browser = await chromium.launch({ executablePath: EDGE, headless: true });
  const context = await browser.newContext({ viewport: { width: 1400, height: 1100 } });
  const page = await context.newPage();
  let timer;
  const waitForm = async () => {
    await page.getByRole('heading', { name: '검토 의견 작성', exact: true }).waitFor({ timeout: 90000 });
    await page.waitForFunction(() => document.getElementById('evidence-review-form')?.dataset.draftReady === 'true');
  };
  const open = async (code, start) => {
    await page.goto(`${base}/appendix?code=${code}&from=${start}&to=2026`, { timeout: 90000 });
    await waitForm();
  };
  const field = name => page.getByLabel(name, { exact: true });
  let passed = 0;  // run_all.cjs는 마지막 'N/M PASS' 줄로 판정한다. 실패는 예외로 끝나 결과 줄이 남지 않는다
  const equal = (actual, expected, name) => {
    if (actual !== expected) throw new Error(name);
    passed += 1;
    console.log('PASS', name);
  };
  try {
    await open('PHL', 2020);
    await field('검토 대상 자사 제품과 모델').fill('PUBLIC-DRAFT-TEST');
    await field('최종 검토 의견').fill(text);
    await field('승인 상태').selectOption('검토 중');
    await page.getByText('이 브라우저에 저장했습니다. 새로고침해도 복원됩니다.', { exact: true }).waitFor();
    await page.reload({ timeout: 90000 });
    await waitForm();
    equal(await field('검토 대상 자사 제품과 모델').inputValue(), 'PUBLIC-DRAFT-TEST', 'product restored after reload');
    equal(await field('최종 검토 의견').inputValue(), text, 'multiline and HTML-like text restored as text');
    equal(await field('승인 상태').inputValue(), '검토 중', 'status restored after reload');
    equal(new URL(page.url()).searchParams.get('code'), 'PHL', 'selected product restored');
    equal(new URL(page.url()).searchParams.get('from'), '2020', 'selected period restored');
    equal(await page.locator('.evidence-review-form img').count(), 0, 'stored HTML is not executed');
    await open('PHL', 2021);
    equal(await field('최종 검토 의견').inputValue(), '', 'different periods have separate drafts');
    await open('NAY', 2020);
    equal(await field('최종 검토 의견').inputValue(), '', 'different products have separate drafts');
    await open('PHL', 2020);
    equal(await field('최종 검토 의견').inputValue(), text, 'returning to scope restores its draft');
    const [draftFile] = await Promise.all([
      page.waitForEvent('download'), page.getByRole('button', { name: '초안 파일 내려받기', exact: true }).click(),
    ]);
    const draftPath = OUT + 'review_transfer.json';
    await draftFile.saveAs(draftPath);
    const otherContext = await browser.newContext();
    try {
      const other = await otherContext.newPage();
      await other.goto(`${base}/appendix?code=NAY&from=2021&to=2026`);
      await other.waitForFunction(() => document.getElementById('evidence-review-form')?.dataset.draftReady === 'true');
      equal(await other.getByLabel('최종 검토 의견', { exact: true }).inputValue(), '', 'new browser context starts empty');
      await other.locator('[data-import-draft]').setInputFiles(draftPath);
      await other.getByText('초안 파일을 불러와 이 브라우저에 저장했습니다.', { exact: true }).waitFor({ timeout: 30000 });
      equal(await other.getByLabel('최종 검토 의견', { exact: true }).inputValue(), text, 'draft opens on another browser context');
      equal(await other.getByLabel('승인 상태', { exact: true }).inputValue(), '검토 중', 'import restores approval state');
      equal(new URL(other.url()).searchParams.get('from'), '2020', 'import opens original scope');
    } finally {
      await otherContext.close();
    }
    const downloaded = new Promise(resolve => {
      page.once('download', resolve);
      context.once('page', popup => popup.once('download', resolve));
    });
    const request = context.waitForEvent('request', {
      predicate: r => r.method() === 'POST' && r.url().endsWith('/appendix.xlsx'), timeout: 30000,
    });
    await page.getByRole('button', { name: '검토 의견 포함해 부록 내려받기 (Excel)', exact: true }).click();
    const sent = await request;
    equal(new URLSearchParams(sent.postData()).get('conclusion').replace(/\r\n/g, '\n'), text, 'restored opinion submitted to download');
    const download = await Promise.race([downloaded, new Promise((_, reject) => {
      timer = setTimeout(() => reject(new Error('download timeout')), 90000);
    })]);
    clearTimeout(timer);
    await download.saveAs(OUT + 'appendix_draft_restored.xlsx');
    equal(fs.readFileSync(OUT + 'appendix_draft_restored.xlsx').subarray(0, 2).toString(), 'PK', 'restored draft workbook downloaded');
    await page.screenshot({ path: OUT + 'appendix_draft_restored.png', fullPage: true });
    await page.getByRole('button', { name: '저장된 의견 지우기', exact: true }).click();
    await page.reload({ timeout: 90000 });
    await waitForm();
    equal(await field('최종 검토 의견').inputValue(), '', 'deleted draft stays cleared after reload');

    await context.addInitScript(() => {
      Storage.prototype.setItem = () => { throw new Error('storage disabled for test'); };
    });
    await page.reload({ timeout: 90000 });
    await waitForm();
    await field('최종 검토 의견').fill('storage failure test');
    await page.getByText('이 브라우저에서 자동 저장을 사용할 수 없습니다. 부록을 내려받아 보관하세요.', { exact: true }).waitFor();
    passed += 1;
    console.log('PASS storage failure is visible');
    console.log(`\n${passed}/${passed} PASS`);
  } finally {
    clearTimeout(timer);
    await browser.close();
  }
})().catch(error => { console.error(error.message); process.exit(1); });
