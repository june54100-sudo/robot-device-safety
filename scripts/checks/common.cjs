// 체크 스크립트 공통 설정. 브라우저는 로컬 Edge(EDGE_PATH로 바꿀 수 있음), 스크린샷·다운로드는 scripts/checks/out/(커밋 안 함).
const fs = require('fs');
const path = require('path');

const EDGE = process.env.EDGE_PATH || 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const OUT = path.join(__dirname, 'out') + path.sep;
fs.mkdirSync(OUT, { recursive: true });

module.exports = { EDGE, OUT };
