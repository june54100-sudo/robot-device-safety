// 공개 URL 회귀 체크 전체 실행: C39 핵심 점검(public_check) + 이전 카드별 상세 점검. 사용: node scripts/checks/run_all.cjs [url] [이름 일부...]
// 스크립트를 차례로 돌리고 각 'N/M PASS' 줄을 모은다. 실패한 스크립트는 한 번 더 돌리고, 결과에 '재실행'으로 표시한다
// (Streamlit 첫 렌더 지연으로 대기 시간을 넘는 일이 있었다: plan.md C22·C26 기록). 하나라도 최종 실패면 종료 코드 1.
const { spawnSync } = require('child_process');
const path = require('path');

const URL = (process.argv[2] || 'https://robot-device-safety.vercel.app').replace(/\/$/, '');
const only = process.argv.slice(3);
// [파일, 이 스크립트에 넘길 주소]. check19는 현황 페이지 주소를 받는다.
const SCRIPTS = [
  ['public_check.cjs', URL],  // C39 핵심 항목(기대값 expected.json) 먼저
  ['check34_home_guide.cjs', URL],
  ['check19_status.cjs', URL + '/status'],
  ['check21_explore.cjs', URL],
  ['check22_recalls.cjs', URL],
  ['check23_share.cjs', URL],
  ['check25_problem_labels.cjs', URL],
  ['check26_kr_holdings.cjs', URL],
  ['check27_trust.cjs', URL],
  ['check30_device_card.cjs', URL],
  ['check30b_dv5_empty.cjs', URL],
  ['check33_summary.cjs', URL],
  ['check35_usability.cjs', URL],
  ['check36_official_roles.cjs', URL],
  ['check41_ortho.cjs', URL],
  ['check45_structure.cjs', URL],  // C45 기기 구조
  ['check46_compare.cjs', URL],  // C46 도입 검토 비교
  ['check_review_draft.cjs', URL],  // D-070 근거 부록 검토 의견 자동 저장·복원
].filter(([f]) => only.length === 0 || only.some(o => f.includes(o)));

function run(file, url) {
  const r = spawnSync(process.execPath, [path.join(__dirname, file), url], { encoding: 'utf8', timeout: 600000 });
  const out = (r.stdout || '') + (r.stderr || '');
  const tally = (out.match(/(\d+)\/(\d+) PASS/g) || []).pop() || '결과 줄 없음';
  const fails = out.split('\n').filter(l => /^FAIL/.test(l) || /Error/.test(l)).slice(0, 5);
  // 종료 코드만 믿지 않는다: 'a/b PASS'에서 a < b이거나 결과 줄이 없으면 실패
  const m = tally.match(/(\d+)\/(\d+)/);
  const allPass = !!m && m[1] === m[2] && Number(m[2]) > 0;
  return { ok: r.status === 0 && allPass, tally, fails };
}

const rows = [];
for (const [file, url] of SCRIPTS) {
  let res = run(file, url);
  let note = '';
  if (!res.ok) {
    const first = res;
    res = run(file, url);
    note = res.ok ? `재실행 통과 (첫 실행 ${first.tally})` : '재실행도 실패';
  }
  rows.push({ file, ...res, note });
  console.log(`${res.ok ? 'PASS' : 'FAIL'}  ${file}  ${res.tally}${note ? '  · ' + note : ''}`);
  if (!res.ok) res.fails.forEach(l => console.log('      ' + l.trim()));
}
const bad = rows.filter(r => !r.ok);
console.log(`\n스크립트 ${rows.length - bad.length}/${rows.length} 통과 · 대상 ${URL}`);
process.exit(bad.length ? 1 : 0);
