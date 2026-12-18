// 사용설명서 DOCX 생성 (docx-js). 디자인 규칙: docs/design-tokens.md
// 사용: node build_manual.cjs <annotated 폴더(doc)> <1000px 캡처 폴더> <출력 docx 경로>
// 캡처는 docs/capture/capture.cjs(CAPTURE_W=1000)와 annotate.py doc 결과를 쓴다.
const fs = require('fs');
const path = require('path');
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType, BorderStyle, ShadingType,
  AlignmentType, HeadingLevel, LevelFormat, PageNumber, Header, Footer, TableOfContents, TabStopType, VerticalAlign,
  PageBreak, TableLayoutType,
} = require('docx');

const [ANN, SHOTS, OUTFILE] = process.argv.slice(2);
const ann = Object.fromEntries(JSON.parse(fs.readFileSync(path.join(ANN, 'annotated_doc.json'), 'utf8')).map(r => [r.name, r]));
const shots = JSON.parse(fs.readFileSync(path.join(SHOTS, 'shots.json'), 'utf8'));
const shotFile = Object.fromEntries(shots.shots.map(s => [s.key, s.file]));
const state = Object.fromEntries(shots.shots.map(s => [s.key, s.state]));

// ── 토큰 ──
const C = { primary: '08766D', primaryDark: '065F55', primaryLight: 'E3F2EF', ink: '142637', accent: 'C2255C',
  muted: '465C6D', edge: 'D6E0E6', bg: 'F3F6F8', info: '1D5FA8', infoBg: 'EAF2FB', ok: '2B7A3E', okBg: 'EAF6EC',
  warn: '8A5300', warnBg: 'FFF6E5', danger: 'B42318', dangerBg: 'FDECEA' };
const FONT = 'Pretendard';
const PT = n => n * 2; // half-points
const MM = n => Math.round(n * 56.6929); // DXA
const BODY_W_MM = 210 - 36;
const BODY_W_DXA = MM(BODY_W_MM);
const BODY_W_PX = Math.round(BODY_W_MM / 25.4 * 96); // ImageRun 단위(px@96dpi)
const APP_URL = 'https://robot-device-safety.vercel.app';
const DOC_DATE = '2026-12-18';
const SNAP = '2026-12-16';

// ── 기본 조각 ──
const r = (text, o = {}) => new TextRun({ text, font: FONT, ...o });
const b = (text, o = {}) => r(text, { bold: true, ...o });
const ui = text => b(`[${text}]`); // UI 요소 표기 하나로 통일: [대괄호] + 굵게
const P = (children, o = {}) => new Paragraph({ children: typeof children === 'string' ? [r(children)] : children, ...o });
const H1 = (text, o = {}) => new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: true, children: [r(text)], ...o });
const H2 = text => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [r(text)] });
const H3 = text => new Paragraph({ heading: HeadingLevel.HEADING_3, children: [r(text)] });
const kicker = text => P([r(text, { color: C.primary, bold: true, size: PT(9) })], { spacing: { before: 0, after: 40 }, keepNext: true });

function pngSize(file) {
  const buf = fs.readFileSync(file);
  return { w: buf.readUInt32BE(16), h: buf.readUInt32BE(20), buf };
}
let figNo = {};
function figure(chap, file, alt, caption, widthFrac = 1) {
  const { w, h, buf } = pngSize(file);
  const width = Math.round(BODY_W_PX * widthFrac);
  const height = Math.round(width * h / w);
  figNo[chap] = (figNo[chap] || 0) + 1;
  return [
    new Paragraph({ keepNext: true, spacing: { before: 80, after: 40 }, alignment: AlignmentType.LEFT,
      border: { top: { style: BorderStyle.SINGLE, size: 4, color: C.edge, space: 0 }, bottom: { style: BorderStyle.SINGLE, size: 4, color: C.edge, space: 0 },
        left: { style: BorderStyle.SINGLE, size: 4, color: C.edge, space: 0 }, right: { style: BorderStyle.SINGLE, size: 4, color: C.edge, space: 0 } },
      children: [new ImageRun({ type: 'png', data: buf, transformation: { width, height }, altText: { title: alt, description: alt, name: alt } })] }),
    P([r(`그림 ${chap}-${figNo[chap]}  `, { bold: true, color: C.muted, size: PT(9) }), r(caption, { color: C.muted, size: PT(9) })],
      { spacing: { before: 0, after: 160 } }),
  ];
}
const annFile = name => path.join(ANN, ann[name].file);
const shotPath = key => path.join(SHOTS, shotFile[key]);

// 팁·주의·경고·성공 박스 (아이콘 + 머리말 + 색 띠)
function callout(kind, runs) {
  const k = { tip: ['ⓘ 팁', C.info, C.infoBg], warn: ['⚠ 주의', C.warn, C.warnBg], danger: ['⛔ 경고', C.danger, C.dangerBg],
    ok: ['✓ 이렇게 보이면 성공입니다', C.ok, C.okBg] }[kind];
  const none = { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' };
  return new Table({
    width: { size: BODY_W_DXA, type: WidthType.DXA }, columnWidths: [BODY_W_DXA], layout: TableLayoutType.FIXED,
    rows: [new TableRow({ cantSplit: true, children: [new TableCell({
      width: { size: BODY_W_DXA, type: WidthType.DXA },
      shading: { type: ShadingType.CLEAR, fill: k[2], color: 'auto' },
      borders: { top: none, bottom: none, right: none, left: { style: BorderStyle.SINGLE, size: 36, color: k[1] } },
      margins: { top: 100, bottom: 100, left: 220, right: 200 },
      children: [P([b(k[0] + '  ', { color: k[1] }), ...(typeof runs === 'string' ? [r(runs)] : runs)], { spacing: { before: 0, after: 0, line: 330 } })],
    })] })],
  });
}
const gap = (after = 120) => P('', { spacing: { before: 0, after } });

// 단계 목록: 장마다 번호를 1부터(인스턴스), 번호 = 캡처 마커 번호
let stepInstance = 0;
const newSteps = () => ++stepInstance;
const step = (inst, runs, keepNext = false) => new Paragraph({ numbering: { reference: 'steps', level: 0, instance: inst },
  children: typeof runs === 'string' ? [r(runs)] : runs, keepNext, spacing: { before: 40, after: 80 } });
const bullet = runs => new Paragraph({ numbering: { reference: 'bullets', level: 0 }, children: typeof runs === 'string' ? [r(runs)] : runs, spacing: { before: 20, after: 60 } });

// 표: 머리글 옅은 주색, 머리글 반복, 숫자 열 오른쪽 정렬
function table(header, rows, widthsMm, numCols = []) {
  const widths = widthsMm.map(MM);
  const total = widths.reduce((a, c) => a + c, 0);
  const border = { style: BorderStyle.SINGLE, size: 4, color: C.edge };
  const borders = { top: border, bottom: border, left: border, right: border };
  const cell = (text, i, head) => new TableCell({
    width: { size: widths[i], type: WidthType.DXA }, borders, verticalAlign: VerticalAlign.CENTER,
    shading: head ? { type: ShadingType.CLEAR, fill: C.primaryLight, color: 'auto' } : undefined,
    margins: { top: 60, bottom: 60, left: 100, right: 100 },
    children: [].concat(text).map(t => P(typeof t === 'string' ? [head ? b(t, { size: PT(9.5) }) : r(t, { size: PT(9.5) })] : t,
      { alignment: numCols.includes(i) && !head ? AlignmentType.RIGHT : AlignmentType.LEFT, spacing: { before: 0, after: 0, line: 300 } })),
  });
  return new Table({
    width: { size: total, type: WidthType.DXA }, columnWidths: widths, layout: TableLayoutType.FIXED,
    rows: [new TableRow({ tableHeader: true, cantSplit: true, children: header.map((h, i) => cell(h, i, true)) }),
      ...rows.map(row => new TableRow({ cantSplit: true, children: row.map((t, i) => cell(t, i, false)) }))],
  });
}
function metaBox(items) {
  const w1 = MM(24), w2 = BODY_W_DXA - w1;
  const none = { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' };
  const borders = { top: none, bottom: none, left: none, right: none };
  return new Table({ width: { size: BODY_W_DXA, type: WidthType.DXA }, columnWidths: [w1, w2], layout: TableLayoutType.FIXED,
    rows: items.map(([k, v]) => new TableRow({ cantSplit: true, children: [
      new TableCell({ width: { size: w1, type: WidthType.DXA }, borders, shading: { type: ShadingType.CLEAR, fill: C.bg, color: 'auto' },
        margins: { top: 50, bottom: 50, left: 160, right: 80 }, children: [P([b(k, { color: C.primaryDark, size: PT(9.5) })], { spacing: { before: 0, after: 0 } })] }),
      new TableCell({ width: { size: w2, type: WidthType.DXA }, borders, shading: { type: ShadingType.CLEAR, fill: C.bg, color: 'auto' },
        margins: { top: 50, bottom: 50, left: 80, right: 160 }, children: [P(typeof v === 'string' ? [r(v, { size: PT(9.5) })] : v, { spacing: { before: 0, after: 0 } })] }),
    ] })) });
}
function chapterHead(no, kick, title, does, time, prep, menuPath) {
  return [
    H1(`${no}. ${title}`),
    kicker(kick),
    P(does, { spacing: { after: 120 } }),
    metaBox([['소요 시간', time], ['준비물', prep], ['메뉴 경로', [b(menuPath, { size: PT(9.5) })]]]),
    gap(80),
  ];
}
// 두 그림을 한 줄에: 그림마다 번호·캡션을 따로 단다
function twoFigs(chap, a, b) {
  const half = Math.round(BODY_W_PX * 0.47);
  const none = { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' };
  const edge = { style: BorderStyle.SINGLE, size: 4, color: C.edge, space: 0 };
  const cw = Math.round(BODY_W_DXA / 2);
  const cell = ([file, alt, caption]) => {
    const { w, h, buf } = pngSize(file);
    figNo[chap] = (figNo[chap] || 0) + 1;
    return new TableCell({ width: { size: cw, type: WidthType.DXA }, borders: { top: none, bottom: none, left: none, right: none }, children: [
      new Paragraph({ spacing: { before: 0, after: 40 }, border: { top: edge, bottom: edge, left: edge, right: edge },
        children: [new ImageRun({ type: 'png', data: buf, transformation: { width: half, height: Math.round(half * h / w) }, altText: { title: alt, description: alt, name: alt } })] }),
      P([r(`그림 ${chap}-${figNo[chap]}  `, { bold: true, color: C.muted, size: PT(9) }), r(caption, { color: C.muted, size: PT(9) })], { spacing: { before: 0, after: 0 } }),
    ] });
  };
  return [new Table({ width: { size: BODY_W_DXA, type: WidthType.DXA }, columnWidths: [cw, cw], layout: TableLayoutType.FIXED,
    rows: [new TableRow({ cantSplit: true, children: [cell(a), cell(b)] })] }), gap(160)];
}

function twoUp(fileA, altA, fileB, altB, caption, chap) {
  const half = Math.round(BODY_W_PX * 0.46);
  const img = (f, alt) => { const { w, h, buf } = pngSize(f); return new ImageRun({ type: 'png', data: buf, transformation: { width: half, height: Math.round(half * h / w) }, altText: { title: alt, description: alt, name: alt } }); };
  const none = { style: BorderStyle.NONE, size: 0, color: 'FFFFFF' };
  const borders = { top: none, bottom: none, left: none, right: none };
  const cw = Math.round(BODY_W_DXA / 2);
  figNo[chap] = (figNo[chap] || 0) + 1;
  return [
    new Table({ width: { size: BODY_W_DXA, type: WidthType.DXA }, columnWidths: [cw, cw], layout: TableLayoutType.FIXED,
      rows: [new TableRow({ cantSplit: true, children: [fileA, fileB].map((f, i) => new TableCell({ width: { size: cw, type: WidthType.DXA }, borders,
        children: [P([img(f, i ? altB : altA)], { alignment: AlignmentType.CENTER, spacing: { before: 0, after: 0 } })] })) })] }),
    P([r(`그림 ${chap}-${figNo[chap]}  `, { bold: true, color: C.muted, size: PT(9) }), r(caption, { color: C.muted, size: PT(9) })], { spacing: { before: 40, after: 160 } }),
  ];
}

// ── 본문 ──
const kwCount = (state.explore_02_keyword_d || '').match(/→ ([\d,]+)건/)?.[1] || '?';
const devCount = (state.explore_03_filter_d || '').match(/→ ([\d,]+)건/)?.[1] || '?';
const apScope = (state.appendix_02_scope_d || '').match(/보고 [\d,]+건 · 리콜 사건 [\d,]+건/)?.[0] || '';
const oloCount = (state.explore_07_olo_d || '').match(/Mako → ([\d,]+)건/)?.[1] || '?';
const oloScope = (state.appendix_05_olo_d || '').match(/보고 [\d,]+건 · 리콜 사건 [\d,]+건/)?.[0] || '';
const compareName = (shots.compareFile || '').split(' (')[0] || 'adoption-review_….xlsx';
const APP_COMMIT = process.env.APP_COMMIT || 'fa85787';

const body = [];
const add = (...xs) => xs.flat().forEach(x => body.push(x));

// 표지
add(
  P('', { spacing: { before: MM(6) } }),
  P([r('사용설명서', { color: C.primary, bold: true, size: PT(14) })], { spacing: { after: 120 } }),
  P([r('로봇 의료기기 안전정보', { bold: true, size: PT(34), color: C.ink })], { spacing: { after: 160 } }),
  P([r('미국 FDA에 접수된 로봇 의료기기 이상사례 보고와 리콜 근거를 한국어로 찾고, 검토 의견을 담아 Excel로 남기는 방법', { size: PT(13), color: C.muted })], { spacing: { after: 480, line: 380 } }),
  ...figure('표지', shotPath('home_d'), '홈 화면: 서비스 제목, 안전성 고지, 페이지 이동 카드 6개', `홈 화면 (${APP_URL})`, 0.6),
  P('', { spacing: { before: MM(2) } }),
  metaBox([['문서 기준일', DOC_DATE], ['데이터 기준', `openFDA 스냅샷 ${SNAP} 수집`], ['문서 버전', '1.1'], ['접속 주소', APP_URL]]),
);
// 목차
add(
  new Paragraph({ pageBreakBefore: true, children: [r('목차', { bold: true, size: PT(20) })], spacing: { after: 200 } }),
  new TableOfContents('목차', { hyperlink: true, headingStyleRange: '1-2' }),
);

// 1. 빠른 시작
let s = newSteps();
add(
  H1('1. 빠른 시작: 5단계로 첫 근거 찾기'),
  P('처음이라면 이 쪽만 따라 하세요. 수술 로봇 보고 한 건을 찾아 FDA 원문까지 확인합니다. 로그인은 필요 없습니다.', { spacing: { after: 120 } }),
  step(s, [r('브라우저 주소창에 '), b(APP_URL), r('을 입력해 홈 화면을 엽니다.')]),
  step(s, [r('홈 화면에서 '), ui('보고 탐색'), r(' 카드를 누릅니다.')], true),
  ...figure(1, annFile('qs2_home'), '홈 화면의 페이지 카드, ② 보고 탐색 카드 강조', '② 보고 탐색 카드', 0.5),
  step(s, [ui('원문 키워드'), r(' 칸에 '), b('camera'), r('를 입력하고 Enter 키를 누릅니다.')], true),
  ...figure(1, annFile('qs3_keyword'), '보고 탐색 화면, ③ 원문 키워드 칸에 camera 입력', '③ 원문 키워드 칸', 0.5),
  step(s, [r('목록 첫 행의 맨 왼쪽 네모 칸을 누릅니다.')], true),
  ...figure(1, annFile('qs4_row'), '보고 목록 표, ④ 첫 행 선택 칸 강조', '④ 목록 첫 행', 0.5),
  step(s, [r('아래에 나온 보고 상세에서 '), ui('MAUDE 원문 보기'), r('를 누릅니다. 새 탭에 FDA 원문이 열립니다.')], true),
  ...figure(1, annFile('qs5_maude'), '보고 상세, ⑤ MAUDE 원문 보기 버튼 강조', '⑤ 보고 상세와 MAUDE 원문 보기 버튼', 0.5),
);

// 2. 시작하기 전에
add(
  H1('2. 시작하기 전에'),
  H2('이 서비스로 할 수 있는 것'),
  bullet('미국 FDA에 접수된 로봇 의료기기 이상사례 보고를 조건과 키워드로 찾고, 보고자가 쓴 원문 앞부분과 FDA 원문 링크를 확인합니다.'),
  bullet('수술 로봇(제품코드 NAY)의 기기 종류 하나를 골라 보고 수·주요 문제 유형·510(k) 수·연결 리콜 수를 한 줄 요약과 Excel 1장으로 받습니다.'),
  bullet('검토할 기기와 기간을 골라 보고·리콜 근거 목록과 집계, 검토 의견을 담은 Excel 부록을 만듭니다.'),
  bullet('리콜 상세와 510(k) 결정·리콜 개시·보고 접수를 같은 연도 축에서 봅니다.'),
  bullet('수술 로봇 기종 2~3개의 510(k)·보고·리콜·국내 보유 건수를 한 표에 나란히 놓고, 검토 의견 칸이 있는 Excel로 받습니다.'),
  bullet('정형외과(OLO)·신경외과(HAW) 로봇 보고도 보고 탐색·근거 부록에서 같은 방법으로 찾고 받습니다.'),
  H2('이 서비스로 할 수 없는 것'),
  bullet('기기가 안전한지 위험한지 판단하기. 화면은 FDA에 접수된 보고·리콜 건수만 보여 줍니다.'),
  bullet('사고 발생률 계산, 제품이나 회사끼리 안전성 비교·순위·추천. 비교표는 같은 기준의 건수를 나란히 둘 뿐입니다.'),
  bullet(`최신 데이터 실시간 조회. 데이터는 ${SNAP}에 받아 둔 스냅샷이며, 그 뒤 접수분은 없습니다.`),
  gap(60),
  callout('warn', [r('보고 수는 발생률이 아닙니다. 보고 유형(오작동·부상·사망)은 보고자가 고른 값이며 기기가 원인이라는 뜻이 아닙니다. 이 내용은 모든 화면 위쪽 고지에도 있습니다.')]),
  H2('준비물'),
  table(['항목', '내용'], [
    ['계정', '필요 없음. 로그인·회원가입 화면이 없고 모든 사용자가 같은 화면을 봅니다'],
    ['브라우저', 'Microsoft Edge 또는 Google Chrome 최신판 (이 문서의 화면은 Edge에서 촬영)'],
    ['기기', 'PC 권장. 휴대전화에서도 열리지만 표가 좁게 보입니다'],
    ['Excel 프로그램', '내려받은 .xlsx 파일을 열 때 필요 (Microsoft Excel 등)'],
  ], [32, BODY_W_MM - 32]),
  gap(),
  ...twoUp(shotPath('home_m'), '휴대전화 홈 화면', shotPath('explore_01_start_m'), '휴대전화 보고 탐색 화면', '휴대전화(390×844)에서 본 홈과 보고 탐색', 2),
);

// 3. 화면 구성
add(
  H1('3. 화면 구성 한눈에 보기'),
  P('모든 페이지는 같은 틀을 씁니다. 홈 화면으로 영역별 역할을 익혀 두세요.', { spacing: { after: 120 } }),
  ...figure(3, annFile('home_regions'), '홈 화면 영역: ① 상단 메뉴 ② 안전성 고지 ③ 페이지 카드 ④ 데이터 범위', '홈 화면의 영역 번호', 1),
  table(['번호', '영역', '역할'], [
    ['①', '상단 메뉴', '홈과 메뉴 묶음 3개(조회·검토·참고). 묶음을 누르면 그 안의 페이지 목록이 펼쳐집니다(그림 3-2)'],
    ['②', '안전성 고지', '모든 페이지 맨 위에 고정. 보고 수는 발생률이 아니라는 등 숫자를 읽는 전제를 알려 줍니다'],
    ['③', '페이지 카드', '자주 쓰는 페이지 6개로 이동합니다. 카드 아래에 페이지 설명이 있습니다'],
    ['④', '데이터 범위', '제품코드별 보고 수·리콜 수와 openFDA 갱신일, 스냅샷 날짜를 보여 줍니다'],
  ], [14, 32, BODY_W_MM - 46]),
  ...figure(3, annFile('home_menu'), '상단 메뉴: ① 검토 묶음 ② 펼쳐진 페이지 목록(기기 구조·도입 검토 비교·근거 부록)', '상단 메뉴 ① [검토]를 누르면 ② 페이지 목록이 펼쳐집니다', 0.6),
  H2('메뉴와 페이지 10개'),
  table(['메뉴', '페이지', '하는 일', '이 문서'], [
    ['홈', '홈', '서비스 소개, 페이지 카드, 데이터 범위', '3장'],
    ['조회', '현황', '연도별 보고 추이·문제 유형 Top 10 등 차트, 기기 종류 선택 시 기종 근거 요약', '5장, 9장'],
    ['조회', '보고 탐색', '조건·키워드로 보고를 찾고 원문 앞 300자와 MAUDE 원문 링크 확인 (NAY·PHL·OLO·HAW)', '4장'],
    ['조회', '리콜', '리콜 상세, 510(k)·리콜·보고 타임라인', '7장'],
    ['조회', '정형·신경 로봇', '정형외과(OLO)·신경외과(HAW) 로봇 플랫폼별 보고·리콜', '9장'],
    ['검토', '기기 구조', '수술 로봇 구성 5부위 개념도, 부위별 FDA 역할 원문과 그 부위가 원문에 나온 보고 수', '9장'],
    ['검토', '도입 검토 비교', '수술 로봇 기종 2~3개의 건수를 나란히, 검토 의견 칸이 있는 Excel', '8장'],
    ['검토', '근거 부록', '기기·기간을 골라 근거 목록과 검토 의견을 Excel로', '6장'],
    ['참고', '국내 보유 현황', '건강보험심사평가원에 신고된 로봇수술기 보유 현황', '9장'],
    ['참고', '읽는 법·용어집', '데이터 범위, 집계 규칙 R1–R7, 용어 설명', '9장, 12장'],
  ], [16, 30, BODY_W_MM - 64, 18]),
  gap(60),
  P([r('홈의 페이지 카드 6개는 자주 쓰는 페이지로 가는 지름길입니다. 기기 구조와 도입 검토 비교는 상단 메뉴 '), ui('검토'), r('에서 엽니다.')]),
);

// 4. 보고 탐색
s = newSteps();
add(
  ...chapterHead(4, '핵심 작업 1', '보고를 찾고 FDA 원문 확인하기',
    '원하는 조건의 FDA 이상사례 보고를 좁혀 찾고, 한 건을 골라 보고자가 쓴 원문 앞부분과 FDA MAUDE 원문 링크를 확인합니다.',
    '약 3분 (예상)', '브라우저. 찾을 영어 단어(예: camera)', '상단 메뉴 > [조회] > [보고 탐색]'),
  H2('키워드로 보고 좁히기'),
  step(s, [ui('원문 키워드'), r(' 칸에 찾을 영어 단어(예: camera)를 입력하고 Enter 키를 누릅니다.')]),
  step(s, [b('조건에 맞는 보고 N건'), r('의 숫자가 바뀌었는지 확인합니다.')], true),
  ...figure(4, annFile('explore_1_keyword'), `보고 탐색: ① 원문 키워드 칸에 camera 입력 ② 조건에 맞는 보고 ${kwCount}건`, `키워드 camera 입력 후 ${kwCount}건 (스냅샷 ${SNAP} 기준)`),
  callout('tip', [r('키워드는 원문 '), b('앞 300자'), r('에서만 찾고 대소문자를 구분하지 않습니다. 원문이 없는 보고는 키워드로 찾을 수 없으며, 그 건수가 숫자 아래에 함께 표시됩니다.')]),
  H2('기기 종류로 더 좁히기'),
  step(s, [ui('세부 필터 (접수 연도·기기 종류·보고 유형·문제 유형)'), r('를 눌러 펼칩니다.')]),
  step(s, [ui('기기 종류 (브랜드명으로 묶음, 제조사 아님)'), r('에서 '), b('da Vinci Xi'), r('를 고릅니다. 숫자가 다시 바뀝니다.')], true),
  ...figure(4, annFile('explore_2_filter'), `세부 필터: ③ 세부 필터 펼침 ④ 기기 종류 da Vinci Xi 선택 → ${devCount}건`, `세부 필터를 펼치고 기기 종류 da Vinci Xi 선택 (${devCount}건)`),
  P([r('세부 필터에서는 '), ui('접수 연도'), r(' 범위, '), ui('보고 유형'), r(', '), ui('문제 유형'), r('도 같은 방법으로 고를 수 있습니다. 세부 필터 제목 끝에 '), b('· N개 적용 중'), r('이 붙습니다.')]),
  H2('한 건을 골라 원문 확인하기'),
  step(s, [r('목록에서 볼 보고 행의 맨 왼쪽 네모 칸을 누릅니다. 목록에는 접수일이 최근인 1,000건까지 보입니다.')], true),
  ...figure(4, annFile('explore_3_row'), '보고 목록 표, ⑤ 첫 행 선택 칸', '보고 목록. 원문 일치 구절 열에 키워드가 【 】로 표시됩니다'),
  step(s, [r('목록 아래 '), b('보고 상세 — MDR 번호'), r(' 상자에서 '), ui('MAUDE 원문 보기'), r('를 누릅니다.')], true),
  ...figure(4, annFile('explore_4_detail'), '보고 상세: 접수일·제품코드·브랜드명·기기 종류·보고 유형·문제 유형·요약 보고, 원문 앞 300자, ⑥ MAUDE 원문 보기 버튼', '보고 상세와 ⑥ MAUDE 원문 보기'),
  callout('ok', [r('보고 상세에 접수일·보고 유형·문제 유형(한국어 참고 번역과 영어 원문)과 원문 앞 300자가 보이고, '), ui('MAUDE 원문 보기'), r('를 누르면 새 탭에 FDA 원문 페이지가 열립니다.')]),
  H2('정형·신경 로봇(OLO·HAW) 보고 찾기'),
  P([r('① '), ui('제품코드'), r('에서 '), b('OLO — 정형외과 정위 기구 로봇'), r(' 또는 '), b('HAW — 신경외과 정위 기구 로봇'), r('을 누르면, 세부 필터의 기기 종류 자리가 ② '), ui('로봇 플랫폼 (브랜드명의 플랫폼 이름, 제조사 확인 아님)'), r('으로 바뀝니다. Mazor·Mako·ROSA 같은 플랫폼을 고르면 ③ 건수가 바뀝니다. 키워드·행 선택·보고 상세는 위와 같습니다.')]),
  ...figure(4, annFile('explore_5_olo'), `OLO: ① 제품코드 OLO ② 로봇 플랫폼 Mako ③ 조건에 맞는 보고 ${oloCount}건`, `제품코드 OLO에서 로봇 플랫폼 Mako 선택 (${oloCount}건)`),
  callout('tip', '목록에는 브랜드명에 로봇 플랫폼 이름이 있는 보고만 있습니다. 로봇 아님·미분류 보고(내비게이션 장비 등)는 빠지며, 그 건수가 숫자 아래 안내에 있습니다. 두 플랫폼 이름이 함께 적힌 보고는 \'복수 표기\'로 묶입니다.'),
  H3('다음에 할 일'),
  P([r('같은 기기의 보고 수·문제 유형을 한 장으로 정리하려면 5장, 검토 의견을 담은 근거 목록을 받으려면 6장으로 가세요. '), ui('이 화면 링크 (필터 포함)'), r('에는 지금 조건이 담긴 주소가 있어 동료와 같은 화면을 볼 수 있습니다(코드 확인 기능).')]),
);

// 5. 현황 → 기종 근거 요약
s = newSteps();
add(
  ...chapterHead(5, '핵심 작업 2', '기종 하나의 근거 요약 받기',
    '수술 로봇(NAY)의 기기 종류 하나를 골라 보고 수·주요 문제 유형 3개·510(k) 수·연결 리콜 수를 한 줄로 보고, 같은 내용을 Excel 1장으로 받습니다.',
    '약 2분 (예상)', '브라우저, Excel 프로그램', '상단 메뉴 > [조회] > [현황] > [기기 종류]'),
  step(s, [r('상단 메뉴 '), ui('조회'), r('를 누르고 '), ui('현황'), r('을 고릅니다. 제품코드는 처음에 NAY로 선택되어 있습니다.')]),
  step(s, [ui('기기 종류 (브랜드명으로 묶음, 제조사 아님)'), r('을 누르고 '), b('da Vinci Xi'), r('를 고릅니다.')], true),
  ...figure(5, annFile('status_1_group'), '현황 화면: ① 상단 메뉴 조회 묶음 ② 기기 종류 선택 칸', '현황 화면 첫 상태 (NAY, 기기 종류 전체)'),
  step(s, [r('나타난 '), b('기종 근거 요약'), r(' 상자에서 '), ui('기종 근거 요약 내려받기 (Excel)'), r('을 누릅니다.')], true),
  ...figure(5, annFile('status_2_summary'), '기종 근거 요약: da Vinci Xi 보고 18,197건, 주요 문제 유형, 510(k) 22건, 연결 리콜 38건, ③ 내려받기 버튼', 'da Vinci Xi를 고른 뒤 나타나는 기종 근거 요약'),
  callout('ok', [r('브라우저 다운로드 목록에 '), b('robot-device-safety_da_Vinci_Xi_2026-12-16.xlsx'), r(' 같은 파일이 생기고, 파일을 열면 '), b('요약'), r(' 시트 1장이 있습니다.')]),
  P([r('요약 상자 아래 '), ui('기기 설명 — da Vinci Xi (FDA 510(k) 기록)'), r('을 펼치면 이 기종의 510(k) 결정 기록과 공식 역할 원문(규정 정의·사용 목적)이 보입니다. 원문 아래 한국어는 공식 번역이 아닌 참고 번역입니다.')]),
  callout('warn', '기기 종류를 고르면 1 연도별 추이·2 문제 유형 Top 10·4 문제 유형 × 연도·5 기간 구역이 그 종류의 보고만으로 다시 계산됩니다. 리콜 구역과 6 기기 종류 구역은 전체 기준 그대로입니다.'),
  H3('다음에 할 일'),
  P('이 기종의 보고·리콜 근거 전체 목록과 검토 의견을 남기려면 6장으로 가세요.'),
);

// 6. 근거 부록
s = newSteps();
add(
  ...chapterHead(6, '핵심 작업 3', '검토 의견을 넣어 근거 부록 Excel 받기',
    '검토할 기기와 기간을 골라 보고·리콜 근거 목록과 집계를 Excel로 받습니다. 자사 제품과의 관련성, 검토 의견과 승인 상태를 입력해 함께 담을 수 있습니다.',
    '약 5분 (입력 분량에 따라 다름)', '브라우저, Excel 프로그램, 검토 대상 자사 제품 정보', '상단 메뉴 > [검토] > [근거 부록]'),
  H2('기기와 기간 고르기'),
  step(s, [ui('기종'), r('에서 검토할 기종(예: da Vinci Xi)을 고릅니다. PHL을 보려면 먼저 '), ui('제품코드'), r('에서 PHL을 누릅니다.')]),
  step(s, [ui('조사 연도'), r(' 막대의 양 끝 동그라미를 끌어 기간(예: 2025–2026)을 정합니다.')], true),
  ...figure(6, annFile('appendix_1_scope'), '근거 부록: ① 기종 선택 칸 ② 조사 연도 막대', '근거 부록 첫 화면 (NAY 전체, 2000–2026)'),
  step(s, [r('아래의 '), b('보고 N건 · 리콜 사건 N건'), r(' 숫자로 범위를 확인합니다.')], true),
  ...figure(6, annFile('appendix_2_count'), `범위 확인: ③ ${apScope}`, `da Vinci Xi, 2025–2026 선택 후 ${apScope}`),
  callout('tip', '보고는 FDA 접수일, 리콜은 개시일로 기간을 적용합니다. 범위가 넓으면 파일을 만드는 데 몇 분 걸릴 수 있으니 필요한 연도만 고르세요.'),
  H2('검토 의견 입력하고 내려받기'),
  step(s, [ui('검토 대상 자사 제품과 모델'), r(' 칸에 제품과 모델을 적습니다.')]),
  step(s, [ui('작성자와 작성일'), r(' 등 필요한 칸을 채웁니다. 빈 칸이 있어도 내려받을 수 있고, 칸마다 최대 3,000자입니다.')], true),
  ...figure(6, annFile('appendix_3_form'), '검토 의견 작성 양식: ④ 검토 대상 자사 제품과 모델 ⑤ 작성자와 작성일 (가짜 예시 값)', '검토 의견 양식 (입력값은 가짜 예시)'),
  step(s, [ui('승인 상태'), r('(미검토·검토 중·검토 완료·승인 완료)를 고른 뒤 '), ui('검토 의견 포함해 부록 내려받기 (Excel)'), r('를 누릅니다.')], true),
  ...figure(6, annFile('appendix_4_submit'), '⑥ 검토 의견 포함해 부록 내려받기 (Excel) 버튼', '내려받기 버튼과 초안 버튼'),
  callout('ok', [r('새 탭이 열리며 '), b('evidence-appendix_NAY_2025-2026.xlsx'), r(' 같은 파일이 내려받아집니다. 파일에는 '), b('조사 범위와 방법 · 집계 · 보고 근거 목록 · 리콜 근거 목록 · 검토 의견'), r(' 시트가 있고, 입력한 의견은 검토 의견 시트에 들어갑니다.')]),
  H2('정형·신경 로봇(OLO·HAW) 부록 만들기'),
  P([r('① '), ui('제품코드'), r('에서 '), b('OLO (로봇)'), r(' 또는 '), b('HAW (로봇)'), r('을 누르면 ② 기종 칸이 '), ui('로봇 플랫폼'), r('으로 바뀝니다. ③ 범위 숫자의 리콜은 로봇 플랫폼이 연결된 리콜만 셉니다. 조사 연도·검토 의견·내려받기는 위 순서와 같습니다.')]),
  ...figure(6, annFile('appendix_5_olo'), `OLO 부록: ① 제품코드 OLO (로봇) ② 로봇 플랫폼 칸 ③ ${oloScope}`, `제품코드 OLO, 로봇 플랫폼 전체 (${oloScope})`),
  H2('입력 중인 의견 보관하기'),
  P('입력한 의견은 기기·기간별로 이 브라우저에 자동 저장되어, 새로고침해도 다시 나타납니다(양식 아래 "이 브라우저에 저장했습니다" 문구로 확인).'),
  P([r('다른 PC에서 이어 쓰려면 '), ui('초안 파일 내려받기'), r('로 파일을 옮긴 뒤 그 PC에서 '), ui('초안 파일 열기'), r('를 누릅니다. '), ui('저장된 의견 지우기'), r('는 이 브라우저의 저장분을 지웁니다. (이 세 버튼은 이번 문서 작성 때 직접 누르지 않은 코드 확인 기능입니다.)')]),
  callout('danger', '초안 파일과 내려받은 부록에는 입력한 의견이 그대로 들어 있습니다. 회사 내부 정보를 적었다면 파일을 공유할 때 주의하세요.'),
);

// 7. 리콜
s = newSteps();
add(
  ...chapterHead(7, '핵심 작업 4', '리콜 상세와 허가·리콜·보고 타임라인 보기',
    '리콜 한 건을 골라 원인·상태·사유 요약과 제품 설명을 보고, 510(k) 결정·리콜 개시·보고 접수를 같은 연도 축에서 봅니다.',
    '약 2분 (예상)', '브라우저', '상단 메뉴 > [조회] > [리콜]'),
  step(s, [r('리콜 표에서 볼 리콜 행의 맨 왼쪽 네모 칸을 누릅니다.')], true),
  ...figure(7, annFile('recalls_1_row'), '리콜 표: 개시일·원인·사유 요약(원문)·상태·기기 종류·제품 수, ① 첫 행 선택 칸', 'NAY 리콜 표 (고유 리콜 이벤트 113건)'),
  step(s, [r('아래 '), b('리콜 상세 — 이벤트 번호'), r('에서 개시일·원인·상태·사유 요약(원문)과 제품 설명을 읽습니다.')], true),
  ...figure(7, annFile('recalls_2_detail'), '리콜 상세: 개시일, 원인, 상태, 사유 요약(원문), 제품 설명', '리콜 상세'),
  P([r('페이지 아래 '), b('510(k) 허가·리콜·보고 타임라인'), r('은 제품코드와 연도만 같이 놓은 그림입니다. 개별 허가·리콜·보고 사이의 연결이나 인과관계를 뜻하지 않습니다. 숫자는 '), ui('연도별 건수 표'), r('를 펼쳐 봅니다.')]),
);

// 8. 도입 검토 비교 (C46·C47)
s = newSteps();
add(
  ...chapterHead(8, '핵심 작업 5', '기종 2~3개를 나란히 놓고 비교표 받기',
    '수술 로봇(NAY) 기종 2~3개를 골라 510(k)·보고 수·문제 유형 상위·연결 리콜·국내 보유 대수·사용 목적 원문을 같은 행으로 나란히 보고, 검토 의견 칸이 있는 Excel로 받습니다.',
    '약 2분 (예상)', '브라우저, Excel 프로그램', '상단 메뉴 > [검토] > [도입 검토 비교]'),
  callout('warn', '이 표는 같은 기준의 건수를 나란히 둔 것이며 추천·순위가 아닙니다. 보고 수와 리콜 수는 설치·사용 대수(분모)를 모르는 건수라, 많고 적음으로 기종의 안전성을 비교할 수 없습니다. 국내 보유 대수는 국내 신고 대수이며 미국 보고의 분모가 아닙니다.'),
  gap(60),
  step(s, [ui('비교할 기종'), r(' 칸을 누르고 기종을 2~3개 고릅니다(예: da Vinci Xi·Si·SP). 1개만 고르면 표 대신 안내 한 줄이 보입니다.')]),
  step(s, [r('나타난 표에서 510(k)·보고 수·문제 유형 상위·연결 리콜·국내 보유·사용 목적 원문 행을 읽습니다. 열 순서는 고른 순서와 관계없이 늘 같습니다.')], true),
  ...figure(8, annFile('compare_1_table'), '도입 검토 비교: ① 비교할 기종 칸 (da Vinci Xi·Si·SP) ② 비교표', `da Vinci Xi·Si·SP를 고른 비교표 (스냅샷 ${SNAP} 기준)`),
  step(s, [ui('비교표 내려받기 (Excel, 검토 의견 칸 포함)'), r('을 누릅니다.')]),
  step(s, [r('표 아래 '), b('사용 목적 원문'), r('에서 기종 이름을 눌러 펼치면 FDA 510(k) 문서의 사용 목적 원문 전체와 참고 번역, PDF 링크가 보입니다.')], true),
  ...figure(8, annFile('compare_2_xlsx'), '③ 비교표 내려받기 버튼 ④ 사용 목적 원문 (기종별 접는 칸, 첫 칸 펼침)', '내려받기 버튼과 사용 목적 원문'),
  callout('ok', [r('브라우저 다운로드 목록에 '), b(compareName), r(' 같은 파일이 생기고, '), b('비교표'), r(' 시트 1장에 화면과 같은 행·열, 맨 오른쪽 빈 '), b('검토 의견'), r(' 열, 아래 종합 의견·작성자·작성일 칸이 있습니다. 의견은 받은 파일에 직접 적습니다(서버로 보내지 않음).')]),
  P('표 아래 설명에 행마다 센 방법이 있습니다. 기종은 보고서 브랜드명 글자로 묶은 것이고, 리콜은 리콜 제품 설명의 글자로 기종을 연결해 한 리콜이 여러 기종에 걸릴 수 있습니다. 국내 보유는 심평원 신고의 모델 번호 묶음 이름이 기종 이름과 같을 때만 적습니다.'),
  H3('다음에 할 일'),
  P('한 기종의 보고·리콜 근거 전체 목록이 필요하면 6장 근거 부록으로 가세요.'),
);

// 8. 그 밖의 화면
add(
  H1('9. 그 밖의 화면 둘러보기'),
  H2('현황 차트 읽기'),
  ...figure(9, shotPath('status_chart_yearly_d'), '현황 1. 연도별 보고 추이 차트: 막대는 보고 유형별 누적, 막대 위 세로 숫자는 연도 합계', '현황 1. 연도별 보고 추이 (NAY 전체)'),
  P([ui('보여 줄 보고 유형'), r('에서 오작동·부상·사망·기타/미상을 켜고 끌 수 있습니다. 막대 위 합계 숫자는 가장 큰 해의 10% 이상인 해만 세로로 표시되고, 나머지 해는 막대에 마우스를 올리면 보입니다. 2026년처럼 *가 붙은 해는 스냅샷까지만 든 부분 연도라 다른 해와 그대로 비교하지 않습니다. 현황 화면 위 '), ui('리포트 내보내기 (Excel)'), r('는 모든 구역의 표를 한 파일로 내려 줍니다(코드 확인 기능).')]),
  H2('정형·신경 로봇'),
  ...figure(9, shotPath('ortho_01_start_d'), '정형·신경 로봇 페이지 첫 화면', '정형외과(OLO)·신경외과(HAW) 정위 기구 보고 중 로봇 플랫폼 이름이 있는 보고', 1),
  P('제품코드 OLO·HAW 보고 중 브랜드명에 로봇 플랫폼 이름(Mazor·Mako·ROSA 등)이 있는 보고를 플랫폼별로 봅니다. 같은 보고를 한 건씩 찾거나 부록으로 받으려면 보고 탐색(4장)·근거 부록(6장)에서 제품코드 OLO·HAW를 고릅니다.'),
  H2('기기 구조'),
  ...figure(9, annFile('structure_part'), '기기 구조: 개념도와 ① 부위 이름(환자 카트(기구 팔)) ② 원문에 PATIENT SIDE CART가 나온 NAY 보고 수', '기기 구조에서 ① 환자 카트(기구 팔)를 누른 화면'),
  P([r('상단 메뉴 '), ui('검토'), r(' > '), ui('기기 구조'), r('. 수술 로봇의 일반 구성 5부위(수술자 콘솔·환자 카트(기구 팔)·비전 카트·내시경·수술 기구)를 단순 도형 개념도로 보여 줍니다. ① 부위 이름을 누르면 FDA 510(k) K252675 문서의 역할 설명 원문과 참고 번역, ② 원문 앞 300자에 그 부위 영어 단어가 나온 NAY 보고 수와 자주 보고된 문제 유형이 보이고, 아래 링크로 같은 키워드의 보고 탐색 화면이 열립니다. 개념도는 끌어서 돌리고 휠로 확대할 수 있습니다.')]),
  callout('warn', '개념도는 실제 제품 형상이 아닙니다. 보고 수는 원문에 그 단어가 나온 보고 수이며, 그 부위가 원인이라는 뜻이 아닙니다. 부위마다 키워드 1개만 써서 다른 말로 쓴 보고(예: SP의 Patient Cart)는 세지 않습니다.'),
  H2('국내 보유 현황'),
  ...figure(9, shotPath('kr_01_start_d'), '국내 보유 현황 페이지 첫 화면', '건강보험심사평가원 의료장비 현황(로봇수술기, 기준일 2025-12-31)', 1),
  P('미국 FDA 보고·리콜과 연결하지 않은 별도 자료입니다. 다른 분류로 신고된 로봇은 빠질 수 있습니다.'),
  H2('읽는 법·용어집'),
  P('데이터가 무엇인지, 숫자를 읽기 전에 알아 둘 점, 집계 규칙 R1–R7, 용어 설명이 있습니다. 화면의 숫자가 왜 그렇게 나왔는지 궁금할 때 먼저 보세요.'),
);

// 9. 업무별 추천 경로
add(
  H1('10. 업무별 추천 경로'),
  P('이 서비스에는 로그인·권한 구분이 없어 모든 사용자가 같은 화면을 봅니다. 대신 업무별로 자주 쓰는 경로를 정리했습니다.', { spacing: { after: 120 } }),
  table(['업무', '추천 순서', '받는 결과'], [
    ['RA/QA 담당자 (시판 후 근거 검토)', '보고 탐색(4장) → 근거 부록(6장)', '검토 의견이 담긴 근거 부록 Excel'],
    ['병원 구매 담당자 (도입 검토)', '도입 검토 비교(8장) → 현황 기기 종류(5장) → 리콜(7장) → 국내 보유 현황(9장)', '검토 의견 칸이 있는 비교표 Excel, 기종 근거 요약 Excel'],
    ['의공(의료기기 관리) 담당자', '리콜(7장) → 기기 구조(9장) → 보고 탐색 키워드(4장)', '해당 기기의 리콜 상세, 부위별 유사 보고 원문'],
    ['처음 보는 사람', '빠른 시작(1장) → 읽는 법·용어집(9장)', '서비스 범위와 숫자 읽는 법'],
  ], [48, 70, BODY_W_MM - 118]),
);

// 10. 문제 해결
add(
  H1('11. 문제 해결'),
  table(['증상 (화면 문구 그대로)', '원인', '해결 방법'], [
    ['"조건에 맞는 보고가 없습니다."', '키워드나 필터가 너무 좁거나, 원문이 없는 보고만 남음', '[필터 초기화]를 누르거나(그림 11-1) 키워드를 바꿉니다'],
    ['"보고 유형을 하나 이상 고르세요."', '세부 필터의 보고 유형을 모두 끔', '오작동·부상·사망·기타/미상 중 하나 이상을 다시 켭니다'],
    ['키워드를 넣었는데 기대한 보고가 안 나옴', '키워드는 원문 앞 300자만 찾음. 2026-07 말 FDA 보고 시스템(AEMS) 전환 이후 보고는 원문이 없는 경우가 많음', '숫자 아래 "원문이 없는 N건" 안내를 확인하고, 세부 필터(문제 유형 등)로 찾습니다'],
    ['"Page not found"', '주소를 잘못 입력함', '창을 닫으면 홈 화면이 열립니다. 상단 메뉴로 이동합니다(그림 11-2)'],
    ['"앱 데이터 파일을 읽지 못해 화면을 그리지 않습니다."', '서버의 데이터 파일을 읽지 못함', '잠시 후 새로고침합니다. 계속되면 관리자에게 알립니다(그림 11-3)'],
    ['부록 내려받기가 오래 걸림', '조사 연도 범위가 넓어 목록이 큼', '필요한 연도만 고르거나 기종을 좁힙니다'],
    ['부록 버튼을 눌러도 파일이 안 받아짐', '브라우저가 새 탭(팝업)을 막음', '주소창 오른쪽의 팝업 차단 표시에서 이 사이트를 허용합니다'],
  ], [50, 58, BODY_W_MM - 108]),
  gap(),
  ...twoFigs(11, [annFile('explore_empty'), '빈 결과: 조건에 맞는 보고가 없습니다, ① 필터 초기화 버튼', '빈 결과와 ① [필터 초기화] (키워드 zzqxv 입력 예)'],
    [annFile('error_notfound'), 'Page not found 안내 창', '잘못된 주소를 열었을 때']),
  ...figure(11, annFile('error_nodata'), '데이터 파일을 읽지 못했을 때의 오류 문구', '데이터 파일을 읽지 못했을 때 (로컬에서 데이터 폴더를 비워 재현)', 0.6),
);

// 11. FAQ·용어집
add(
  H1('12. 자주 묻는 질문과 용어집'),
  H2('자주 묻는 질문'),
  H3('보고가 많은 기기가 더 위험한가요?'),
  P('아닙니다. 많이 팔리고 많이 쓰인 기기일수록 보고도 많을 수 있고, 보고 방식이 바뀌면 건수가 갑자기 늘기도 합니다(예: 2025년 NAY 급증). FDA도 MAUDE 보고만으로 발생률을 구하거나 기기끼리 비교하지 말라고 안내합니다.'),
  H3('비교표에서 보고가 적은 기종이 더 안전한가요?'),
  P('아닙니다. 기종마다 설치·사용 대수와 판매 기간이 달라 보고 수를 그대로 비교할 수 없습니다. 비교표는 같은 기준의 건수를 나란히 둔 것이며 추천이나 순위가 아닙니다.'),
  H3('데이터는 언제 기준인가요?'),
  P(`openFDA에서 ${SNAP}에 받아 둔 스냅샷입니다. 화면 위쪽(현황)과 홈의 데이터 범위 표에 openFDA 갱신일(이상사례 2026-12-09, 리콜 2026-12-12)이 있습니다.`),
  H3('한국어 문제 유형은 공식 번역인가요?'),
  P('아닙니다. 이해를 돕는 참고 번역이며 화면과 Excel에 영어 원문을 함께 둡니다.'),
  H3('입력한 검토 의견이 서버에 저장되나요?'),
  P('양식 내용은 내려받기를 누를 때 파일을 만드는 데만 쓰이고, 주소(URL)에는 담기지 않습니다. 이어 쓰기용 사본은 이 브라우저에 저장됩니다.'),
  H2('용어집 (한글–영문)'),
  table(['용어', '영문', '뜻'], [
    ['이상사례 보고', 'Medical Device Report (MDR)', '의료기기를 쓰다 생긴 문제를 FDA에 알린 보고'],
    ['MAUDE', 'Manufacturer and User Facility Device Experience', 'FDA의 의료기기 이상사례 보고 데이터베이스'],
    ['openFDA', 'openFDA', 'FDA 공개 데이터를 프로그램으로 받는 API'],
    ['제품코드', 'Product Code', 'FDA가 기기 종류에 붙인 세 글자 코드. NAY = 수술 로봇, PHL = 동력 외골격, OLO·HAW = 정형외과·신경외과 정위 기구(이 서비스는 로봇 보고만)'],
    ['보고 유형', 'event_type', '보고자가 고른 분류: 오작동(Malfunction)·부상(Injury)·사망(Death)·기타/미상'],
    ['문제 유형', 'Product Problem', '보고서에 적힌 기기 문제 코드. 한 보고에 여러 개 가능'],
    ['리콜 이벤트', 'Recall Event', 'FDA가 한 번의 리콜에 붙인 번호 단위'],
    ['510(k)', 'Premarket Notification', '시판 전 신고. 기존 기기와 실질적으로 동등하다는 FDA 결정'],
    ['요약 보고', 'Summary Report (ASR·VMSR)', '여러 사건을 한 보고에 묶은 것. 1건으로 셈'],
    ['스냅샷', 'Snapshot', '데이터를 받아 둔 시점'],
    ['부분 연도', 'Partial Year', '스냅샷까지만 든 마지막 해(* 표시)'],
    ['기기 종류', 'Device Group', '브랜드명 글자 규칙으로 묶은 종류. 제조사 구분 아님'],
    ['로봇 플랫폼', 'Robot Platform', 'OLO·HAW 보고의 브랜드명에 적힌 로봇 이름(Mazor·Mako·ROSA 등)으로 묶은 것. 제조사 확인 아님'],
    ['참고 번역', 'Reference Translation', '이해를 돕는 한국어. FDA 공식 번역 아님'],
  ], [30, 52, BODY_W_MM - 82]),
);

// 12. 문서 정보
add(
  H1('13. 문서 정보'),
  table(['항목', '내용'], [
    ['문서 기준일', `${DOC_DATE} (버전 1.1)`],
    ['데이터 기준', `openFDA 스냅샷 ${SNAP} 수집 · 이상사례 갱신 2026-12-09 · 리콜 갱신 2026-12-12 · 510(k) 갱신 2026-12-07`],
    ['확인 환경', `Windows 11, Microsoft Edge(헤드리스) · 데스크톱 1000×800(설명서 캡처)·1280×800(발표자료)·휴대전화 390×844 · 배율 2`],
    ['확인한 앱 버전', `저장소 커밋 ${APP_COMMIT}(2026-12-18 배포본)을 내 PC에서 배포와 같은 방식(uvicorn app:app)으로 실행해 촬영`],
    ['계정 상태', '로그인 없음(앱에 계정 기능이 없음). 검토 의견 칸에는 가짜 예시 값만 입력'],
    ['서체', 'Pretendard (없으면 맑은 고딕으로 바뀜)'],
  ], [32, BODY_W_MM - 32]),
  H2('이 문서가 다루는 기능 범위'),
  table(['기능', '상태'], [
    ['보고 탐색: 키워드·세부 필터·행 선택·보고 상세·MAUDE 원문 링크·빈 결과', '실행 확인'],
    ['현황: 기기 종류 선택·기종 근거 요약·요약 Excel 내려받기', '실행 확인'],
    ['근거 부록: 기종·조사 연도·검토 의견 입력·부록 Excel 내려받기·브라우저 자동 저장 문구', '실행 확인'],
    ['리콜: 행 선택·리콜 상세·타임라인', '실행 확인'],
    ['보고 탐색·근거 부록: 정형·신경 로봇(OLO·HAW)·로봇 플랫폼 선택', '실행 확인'],
    ['도입 검토 비교: 기종 선택·비교표·사용 목적 원문 펼치기·비교표 Excel 내려받기', '실행 확인'],
    ['기기 구조: 부위 선택·역할 원문·보고 수', '실행 확인'],
    ['상단 메뉴 묶음(조회·검토·참고) 펼치기', '실행 확인'],
    ['정형·신경 로봇, 국내 보유 현황, 읽는 법·용어집 화면 표시', '실행 확인'],
    ['리포트 내보내기 (Excel), 초안 파일 내려받기·열기·지우기, 이 화면 링크', '코드 확인 (이번에 직접 누르지 않음)'],
    ['원문 한국어 요약, 스냅샷 비교 "새로 들어온 보고"', '예정 (시점 미정)'],
  ], [BODY_W_MM - 50, 50]),
  H2('출처'),
  table(['자료', '위치'], [
    ['서비스', APP_URL],
    ['FDA 데이터', 'Data provided by the U.S. Food and Drug Administration (https://open.fda.gov). FDA의 보증을 뜻하지 않음'],
    ['국내 보유 현황', '건강보험심사평가원 의료장비 상세 현황(공공데이터포털 15051055, 기준일 2025-12-31), 공공누리 제1유형'],
    ['화면 캡처', `저장소 docs/capture/ (capture.cjs, annotate.py), 촬영 ${shots.ts}`],
    ['디자인 규칙', '저장소 docs/design-tokens.md'],
  ], [32, BODY_W_MM - 32]),
);

// ── 문서 ──
const doc = new Document({
  creator: 'robot-device-safety',
  title: '로봇 의료기기 안전정보 사용설명서',
  description: '처음 쓰는 사람을 위한 사용설명서',
  features: { updateFields: true },
  styles: {
    default: { document: { run: { font: FONT, size: PT(10.5), color: C.ink }, paragraph: { spacing: { line: 360, after: 100 } } } },
    paragraphStyles: [
      { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true,
        run: { font: FONT, size: PT(20), bold: true, color: C.ink },
        paragraph: { spacing: { before: 0, after: 160, line: 300 }, keepNext: true, outlineLevel: 0,
          border: { left: { style: BorderStyle.SINGLE, size: 36, color: C.primary, space: 8 } } } },
      { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Normal', quickFormat: true,
        run: { font: FONT, size: PT(15), bold: true, color: C.ink },
        paragraph: { spacing: { before: 280, after: 120, line: 300 }, keepNext: true, outlineLevel: 1 } },
      { id: 'Heading3', name: 'Heading 3', basedOn: 'Normal', next: 'Normal', quickFormat: true,
        run: { font: FONT, size: PT(12), bold: true, color: C.primaryDark },
        paragraph: { spacing: { before: 200, after: 80, line: 300 }, keepNext: true, outlineLevel: 2 } },
    ],
  },
  numbering: { config: [
    { reference: 'steps', levels: [{ level: 0, format: LevelFormat.DECIMAL, text: '%1', alignment: AlignmentType.LEFT,
      style: { run: { bold: true, color: C.accent, font: FONT }, paragraph: { indent: { left: MM(8), hanging: MM(8) } } } }] },
    { reference: 'bullets', levels: [{ level: 0, format: LevelFormat.BULLET, text: '•', alignment: AlignmentType.LEFT,
      style: { run: { color: C.primary }, paragraph: { indent: { left: MM(6), hanging: MM(4) } } } }] },
  ] },
  sections: [{
    properties: { page: { size: { width: MM(210), height: MM(297) }, margin: { top: MM(20), bottom: MM(20), left: MM(18), right: MM(18), header: MM(9), footer: MM(9) } },
      titlePage: true },
    headers: {
      default: new Header({ children: [P([r('로봇 의료기기 안전정보 사용설명서', { size: PT(8.5), color: C.muted })],
        { border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: C.edge, space: 4 } } })] }),
      first: new Header({ children: [P('')] }),
    },
    footers: {
      default: new Footer({ children: [P([
        r(`문서 기준일 ${DOC_DATE} · 데이터 스냅샷 ${SNAP}`, { size: PT(8.5), color: C.muted }),
        r('\t', { size: PT(8.5) }),
        new TextRun({ children: [PageNumber.CURRENT, ' / ', PageNumber.TOTAL_PAGES], font: FONT, size: PT(8.5), color: C.muted }),
      ], { tabStops: [{ type: TabStopType.RIGHT, position: BODY_W_DXA }] })] }),
      first: new Footer({ children: [P('')] }),
    },
    children: body,
  }],
});

Packer.toBuffer(doc).then(buf => { fs.writeFileSync(OUTFILE, buf); console.log('wrote', OUTFILE, (buf.length / 1024 / 1024).toFixed(2), 'MB'); });
