// 서비스 발표자료(PPTX) 생성기 — pptxgenjs
// 사용: node build_slides.cjs <슬라이드 마커 캡처 폴더> <1280px 캡처 폴더> <출력 .pptx>
// 스토리라인: docs/deliverables/목차_스토리라인_20261218_081700.md §3, 모양: mockup/slide.html, 색·서체: docs/design-tokens.md
const fs = require('fs');
const path = require('path');
const pptxgen = require('pptxgenjs');

const [ANN, SHOTS, OUT] = process.argv.slice(2);
if (!ANN || !SHOTS || !OUT) { console.error('usage: node build_slides.cjs <annotated_slide> <shots> <out.pptx>'); process.exit(1); }

// ── 디자인 토큰 ─────────────────────────────────────────────
const C = {
  primary: '08766D', primaryDark: '065F55', primaryLight: 'E3F2EF', ink: '142637', accent: 'C2255C',
  muted: '465C6D', edge: 'D6E0E6', bg: 'F3F6F8', paper: 'FFFFFF',
  ok: '2B7A3E', okBg: 'EAF6EC', info: '1D5FA8', infoBg: 'EAF2FB', warn: '8A5300', warnBg: 'FFF6E5',
};
// 구글 슬라이드용은 SLIDE_FONT='Noto Sans KR'(구글 슬라이드 기본 제공 글꼴)로 만든다
const FONT = process.env.SLIDE_FONT || 'Pretendard';
const W = 13.333, H = 7.5;
const X0 = 0.667;               // 본문 왼쪽 (시안 64px)
const CONTENT_Y = 2.05;         // 캡처·도식 시작 (시안 196px)
const CONTENT_B = 6.8;          // 캡처·도식 아래 한계 (출처 줄 위)

// ── 캡처 파일 ───────────────────────────────────────────────
const annIndex = JSON.parse(fs.readFileSync(path.join(ANN, 'annotated_slide.json'), 'utf8'));
const ann = name => path.join(ANN, annIndex.find(a => a.name === name).file);
const shotsJson = JSON.parse(fs.readFileSync(path.join(SHOTS, 'shots.json'), 'utf8'));
const shot = key => path.join(SHOTS, shotsJson.shots.find(s => s.key === key).file);
function pngSize(file) { const b = fs.readFileSync(file); return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) }; }
const APP_COMMIT = process.env.APP_COMMIT || 'fa85787';
const SRC_SCREEN = `화면: 로컬 실행(커밋 ${APP_COMMIT}), 2026-12-18 촬영 · 데이터: openFDA 스냅샷 2026-12-16`;

// ── 발표 시간(초): 스토리라인 §3 ──────────────────────────────
// 7장(도입 검토 비교)을 넣으며 3장 60→40, 4장 60→55, 5장 50→45, 6장 60→45, 9장 50→45, 10장 30→25로 줄였다
// 12-18 오후: 2장(왜 이 주제)·9장(기기 구조 3D)·12장(어려웠던 점)을 넣으며 10분 안에 맞게 다시 나눴다
// 12-18 12시: 14장 → 9장으로 압축(3+4장 문제·방법, 5+6장 흐름·보고 상세, 7장 비교 → 어려웠던 점 ①, 11+13+14장 상태·다음·출처). 2장에 1차 프로젝트·진로·현장 계기 추가
const TIMES = [20, 70, 40, 40, 40, 40, 95, 55, 35];
// 3D 진화·확대 캡처(C45 CSS → C49 canvas 2D → C51 WebGL), 기본은 docs/capture/out/slide_extra_20261218
const EXTRA = process.env.SLIDE_EXTRA || path.join(__dirname, '..', '..', 'capture', 'out', 'slide_extra_20261218');
const extra = f => path.join(EXTRA, f);
const B1 = TIMES.length + 1; // 백업 첫 장 번호
const TOTAL = TIMES.reduce((a, b) => a + b, 0);

const pres = new pptxgen();
pres.layout = 'LAYOUT_WIDE';
pres.title = '로봇 의료기기 안전정보 — 서비스 소개';
pres.subject = 'FDA 보고·리콜 근거를 한국어로 찾아 검토 기록까지';
pres.author = '로봇 의료기기 안전정보';
pres.theme = { headFontFace: FONT, bodyFontFace: FONT };

// ── 레이아웃(마스터) 5종 ─────────────────────────────────────
const bar = color => ({ rect: { x: 0, y: 0, w: 0.125, h: H, fill: { color } } });
const ph = (name, type, o) => ({ placeholder: { options: { name, type, fontFace: FONT, margin: 0, ...o }, text: '' } });
const kickerPh = () => ph('kicker', 'body', { x: X0, y: 0.38, w: 11.5, h: 0.32, fontSize: 14, bold: true, color: C.primary, valign: 'top' });
const titlePh = () => ph('title', 'title', { x: X0, y: 0.74, w: 12.0, h: 1.18, fontSize: 32, bold: true, color: C.ink, align: 'left', valign: 'top', lineSpacingMultiple: 0.95 });
const srcPh = () => ph('src', 'body', { x: X0, y: 7.02, w: 10.6, h: 0.3, fontSize: 11, color: C.muted, valign: 'middle' });
const slideNo = { x: 12.35, y: 7.02, w: 0.6, h: 0.3, fontFace: FONT, fontSize: 11, color: C.muted, align: 'right' };

pres.defineSlideMaster({ title: 'COVER', background: { color: C.ink },
  objects: [bar(C.primary),
    ph('kicker', 'body', { x: X0, y: 1.25, w: 6.2, h: 0.4, fontSize: 16, bold: true, color: '7FD3C6', valign: 'top' }),
    ph('title', 'title', { x: X0, y: 1.75, w: 6.2, h: 1.6, fontSize: 44, bold: true, color: C.paper, align: 'left', valign: 'top' }),
    ph('body', 'body', { x: X0, y: 3.45, w: 5.9, h: 1.3, fontSize: 20, color: 'D6E0E6', valign: 'top', lineSpacingMultiple: 1.15 }),
    ph('src', 'body', { x: X0, y: 6.55, w: 6.0, h: 0.5, fontSize: 14, color: 'B9C7D1', valign: 'bottom' }),
  ] });
for (const name of ['SCREEN', 'FLOW', 'COMPARE', 'TABLE']) {
  pres.defineSlideMaster({ title: name, background: { color: C.bg }, slideNumber: slideNo,
    objects: [bar(C.primary), kickerPh(), titlePh(), srcPh()] });
}

// ── 그리기 도구 ─────────────────────────────────────────────
const T = (slide, text, o) => slide.addText(text, { fontFace: FONT, color: C.ink, margin: 0, isTextBox: true, valign: 'top', ...o });
const shadow = () => ({ type: 'outer', color: '142637', opacity: 0.10, blur: 8, offset: 3, angle: 90 });

// 캡처를 상자 안에 비율 유지로 넣고 흰 테두리 카드로 감싼다. 반환: 실제 배치 영역
function framedShot(slide, file, box, o = {}) {
  const { w, h } = pngSize(file);
  let iw = box.w, ih = box.w * h / w;
  if (ih > box.h) { ih = box.h; iw = box.h * w / h; }
  const x = o.alignRight ? box.x + box.w - iw : box.x, y = box.y;
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: x - 0.04, y: y - 0.04, w: iw + 0.08, h: ih + 0.08, rectRadius: 0.08,
    fill: { color: C.paper }, line: { color: C.edge, width: 1 }, shadow: shadow(), objectName: 'frame' });
  slide.addImage({ path: file, x, y, w: iw, h: ih, altText: o.alt || '' });
  return { x, y, w: iw, h: ih };
}

// 브라우저 프레임(표지·데모 장에만)
function browserFrame(slide, file, box, alt, dark = false) {
  const { w, h } = pngSize(file);
  const barH = 0.32;
  let iw = box.w, ih = box.w * h / w;
  if (ih + barH > box.h) { ih = box.h - barH; iw = ih * w / h; }
  const x = box.x, y = box.y;
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: iw, h: ih + barH, rectRadius: 0.1,
    fill: { color: dark ? '2A3E50' : 'E6ECF0' }, line: { color: dark ? '2A3E50' : C.edge, width: 1 }, shadow: shadow(), objectName: 'browser' });
  ['E5534B', 'E6A23C', '3FA65B'].forEach((c, i) =>
    slide.addShape(pres.shapes.OVAL, { x: x + 0.16 + i * 0.17, y: y + 0.1, w: 0.12, h: 0.12, fill: { color: c }, line: { color: c, width: 0 } }));
  T(slide, 'robot-device-safety.vercel.app', { x: x + 0.75, y: y + 0.05, w: iw - 0.9, h: 0.22, fontSize: 11, color: dark ? 'B9C7D1' : C.muted, valign: 'middle' });
  slide.addImage({ path: file, x, y: y + barH, w: iw, h: ih, altText: alt });
  return { x, y, w: iw, h: ih + barH };
}

// 번호 원(청록) — 강조색은 캡처 마커와 제목에만 쓴다
function numDot(slide, n, x, y, d = 0.42, color = C.primary) {
  slide.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color }, line: { color, width: 0 } });
  T(slide, String(n), { x, y, w: d, h: d, fontSize: d > 0.4 ? 16 : 13, bold: true, color: C.paper, align: 'center', valign: 'middle' });
}

// 오른쪽 요점(시안 .pt): 왼쪽 청록 선 + 20pt 본문 + 14pt 보조
function point(slide, x, y, w, main, sub) {
  slide.addShape(pres.shapes.RECTANGLE, { x, y, w: 0.05, h: 1.05, fill: { color: C.primary }, line: { color: C.primary, width: 0 } });
  T(slide, [{ text: main, options: { fontSize: 20, bold: true, breakLine: true } }, { text: sub, options: { fontSize: 14, color: C.muted } }],
    { x: x + 0.22, y, w: w - 0.22, h: 1.1, paraSpaceAfter: 4 });
}

const title = (slide, parts) => slide.addText(Array.isArray(parts) ? parts.map(p => typeof p === 'string' ? { text: p } : { text: p.em, options: { color: C.accent } }) : parts, { placeholder: 'title' });
const kicker = (slide, t) => slide.addText(t, { placeholder: 'kicker' });
const src = (slide, t) => slide.addText(t, { placeholder: 'src' });

function notes(slide, n, { script, remember, extra = '' }) {
  const t = TIMES[n - 1];
  slide.addNotes(`[${n}장 · ${t}초]\n\n[대본]\n${script}\n\n[기억할 한 문장]\n${remember}${extra ? '\n\n' + extra : ''}`);
}

// ── 1. 표지 ────────────────────────────────────────────────
{
  const s = pres.addSlide({ masterName: 'COVER' });
  kicker(s, '서비스 소개 · 2026-12-18');
  s.addText('로봇 의료기기 안전정보', { placeholder: 'title' });
  s.addText('미국 FDA에 접수된 로봇 의료기기 보고·리콜 근거를 한국어로 찾아 검토 기록까지 남깁니다', { placeholder: 'body' });
  s.addText('https://robot-device-safety.vercel.app\n데이터: openFDA 스냅샷 2026-12-16', { placeholder: 'src' });
  browserFrame(s, shot('home_d'), { x: 7.05, y: 1.25, w: 5.75, h: 5.2 }, '서비스 홈 화면: 로봇 의료기기 안전정보 배너와 페이지 카드', true);
  const rows = TIMES.map((t, i) => `  ${String(i + 1).padStart(2)}장  ${String(t).padStart(3)}초`).join('\n');
  notes(s, 1, {
    script: '안녕하십니까. 오늘 소개할 서비스는 "로봇 의료기기 안전정보"입니다. 미국 FDA에 접수된 수술 로봇의 이상사례 보고와 리콜 근거를 한국어 화면에서 찾고, 검토 의견까지 Excel로 남기는 실무 도구입니다. RA/QA, 병원 구매, 의공 담당자를 위해 만들었습니다.',
    remember: 'FDA 근거를 한국어로 찾아 검토 기록까지 남기는 도구다.',
    extra: `[시간 배분표] 본편 ${TIMES.length}장, 10분 발표 기준\n${rows}\n  합계  ${TOTAL}초 (${Math.floor(TOTAL / 60)}분 ${TOTAL % 60}초, 10분의 ${Math.round(TOTAL / 6)}%)\n  백업 B1–B3(${B1}–${B1 + 2}장)은 시연이 막힐 때만 씁니다(시간 밖).`,
  });
}

// ── 2. 왜 이 주제 ───────────────────────────────────────────
{
  const s = pres.addSlide({ masterName: 'COMPARE' });
  kicker(s, '왜 이 주제인가');
  title(s, ['1차 외골격 분석의 한계를 넘어, 2025년 이후에도 ', { em: '리콜 12건' }, '이 나온 수술 로봇을 골랐습니다']);
  // 왼쪽: 2024 → 2025 막대
  const lx = X0, ly = CONTENT_Y + 0.1, lw = 5.3, lh = 3.85;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: lx, y: ly, w: lw, h: lh, rectRadius: 0.12, fill: { color: C.paper }, line: { color: C.edge, width: 1 }, shadow: shadow() });
  T(s, '수술 로봇(NAY) 이상사례 보고 · 접수 연도', { x: lx + 0.35, y: ly + 0.3, w: lw - 0.7, h: 0.4, fontSize: 16, bold: true, color: C.muted });
  const base = ly + 2.95, maxH = 1.85, bw = 1.3;
  [['2024', 12872, C.muted], ['2025', 49306, C.primary]].forEach(([yr, v, col], i) => {
    const h = maxH * v / 49306, x = lx + 0.9 + i * 2.1;
    s.addShape(pres.shapes.RECTANGLE, { x, y: base - h, w: bw, h, fill: { color: col }, line: { color: col, width: 0 } });
    T(s, v.toLocaleString('en-US') + '건', { x: x - 0.4, y: base - h - 0.5, w: bw + 0.8, h: 0.45, fontSize: i ? 24 : 20, bold: true, color: i ? C.primary : C.ink, align: 'center' });
    T(s, yr, { x, y: base + 0.08, w: bw, h: 0.35, fontSize: 16, color: C.muted, align: 'center' });
  });
  T(s, '보고 수는 발생률이 아니며, 늘어난 원인은 확인하지 않았습니다', { x: lx + 0.35, y: ly + 3.4, w: lw - 0.7, h: 0.35, fontSize: 13, color: C.muted });
  // 오른쪽: 이 근거가 필요한 사람
  const rx = 6.35, rw = 6.3;
  T(s, '이 근거를 찾아야 하는 사람', { x: rx, y: ly, w: rw, h: 0.4, fontSize: 18, bold: true, color: C.primaryDark });
  const who = [
    ['RA/QA 담당자', '인허가·시판 후 서류에 비교 기기의 이상사례·리콜을 정리 (510(k), EU MDR CER·PSUR)'],
    ['병원 구매·의공 담당자', '도입·유지 검토 때 기종별 보고·리콜 이력을 확인'],
    ['둘 다 겪는 일', '원문은 영어, 근거는 FDA 화면 세 곳에 흩어짐 → 다음 장'],
  ];
  who.forEach(([h, d], i) => {
    const y = ly + 0.55 + i * 1.18;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: rx, y, w: rw, h: 1.02, rectRadius: 0.1, fill: { color: i === 2 ? C.primaryLight : C.paper }, line: { color: C.edge, width: 1 } });
    T(s, [{ text: h, options: { fontSize: 18, bold: true, breakLine: true } }, { text: d, options: { fontSize: 15, color: C.muted } }],
      { x: rx + 0.3, y: y + 0.1, w: rw - 0.5, h: 0.85, valign: 'middle', paraSpaceAfter: 2 });
  });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: X0, y: 6.15, w: 11.95, h: 0.62, rectRadius: 0.08, fill: { color: C.primaryLight }, line: { color: C.primaryLight, width: 0 } });
  T(s, '1차 외골격 분석(ExoHip Check) → 2차: 실무자가 쓰는 수술 로봇 보고·리콜 근거 도구 · 목표 분야: 의료로봇·의료기기', { x: X0 + 0.3, y: 6.15, w: 11.4, h: 0.62, fontSize: 17, bold: true, color: C.primaryDark, valign: 'middle' });
  src(s, '보고 수: 앱 스냅샷 2026-12-16, 접수일 기준(D-003·D-004) · 리콜 12건: NAY 리콜 사건 2025년 8 + 2026년 4 · 사용자·서류 예: D-018·D-055');
  notes(s, 2, {
    script: '먼저 이 주제를 고른 이유입니다. 저는 의료로봇과 의료기기 분야로 가고 싶어서, 두 프로젝트 모두 이 분야에서 주제를 골랐습니다. 1차 ExoHip Check는 보행 보조 외골격 로봇이 평지와 오르막에서 고관절 힘을 얼마나 정확히 추정하는지 분석한 도구였습니다. 하지만 쓸 사람이 적고, 계산이 단순하고, 남의 연구 데이터 10명분에 의존해 서비스 가치를 입증하지 못했습니다. 그러던 중 의사인 후임에게서 병원에서 쓰는 수술로봇에 아직 결함 문제가 있다는 이야기를 들었습니다. 찾아보니 실제로 2025년 이후에만 수술로봇 리콜이 12건 나왔고, 보고는 2024년 1만 2천여 건에서 2025년 4만 9천여 건으로 약 3.8배가 됐습니다. 그래서 2차는 인허가·구매 담당자가 이 보고와 리콜 근거를 한국어로 빠르게 찾는 도구로 정했습니다.',
    remember: '1차의 한계와 현장 이야기에서 출발해, 실무자가 쓰는 근거 도구로 방향을 잡았다.',
    extra: '[발표자 메모] 리콜 12건 = FDA 수술로봇(NAY) 리콜 사건 2025년 8건 + 2026년 4건(2026-12-12 갱신 기준). 원인 예: 기구 케이블 끊어짐·풀림, 소프트웨어 오류, 드레이프 분리. "보고가 늘었으니 결함이 늘었다"고 말하지 않습니다(보고 수 ≠ 발생률). 질문이 오면 "리콜은 제조사가 문제를 확인하고 회수·수정 조치를 한 건"이라고 답합니다. 후임 이야기에는 병원·기기 이름을 말하지 않습니다.',
  });
}

// ── 3. 문제 + 방법 (기존 3·4장 합침) ─────────────────────────
{
  const s = pres.addSlide({ masterName: 'SCREEN' });
  kicker(s, '문제와 방법');
  title(s, ['NAY 보고 149,905건의 근거가 ', { em: 'FDA 화면 세 곳' }, '에 흩어져 있어, 미리 받아 정해 둔 규칙으로 셉니다']);
  // 큰 수치 카드
  const cy = CONTENT_Y + 0.1, chh = 3.45;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: X0, y: cy, w: 4.6, h: chh, rectRadius: 0.12, fill: { color: C.paper }, line: { color: C.edge, width: 1 }, shadow: shadow() });
  T(s, '제품코드 NAY 이상사례 보고', { x: X0 + 0.4, y: cy + 0.3, w: 3.9, h: 0.4, fontSize: 16, color: C.muted, bold: true });
  T(s, '149,905건', { x: X0 + 0.4, y: cy + 0.7, w: 3.9, h: 0.9, fontSize: 50, bold: true, color: C.primary });
  T(s, '접수 2000–2026', { x: X0 + 0.4, y: cy + 1.55, w: 3.9, h: 0.35, fontSize: 15, color: C.muted });
  s.addShape(pres.shapes.LINE, { x: X0 + 0.4, y: cy + 2.05, w: 3.8, h: 0, line: { color: C.edge, width: 1 } });
  T(s, '리콜 사건', { x: X0 + 0.4, y: cy + 2.2, w: 3.9, h: 0.35, fontSize: 16, color: C.muted, bold: true });
  T(s, '113건', { x: X0 + 0.4, y: cy + 2.55, w: 3.9, h: 0.7, fontSize: 36, bold: true, color: C.ink });
  // FDA 화면 세 곳
  const fda = [
    ['TPLC', '기기 전주기 요약', '연도별 보고 수·문제 유형 표가 없음'],
    ['MAUDE', '이상사례 보고 원문', '제품코드·접수일 검색, 한 번에 500건까지'],
    ['cfRES', '리콜 원인', '리콜 원인은 여기서 따로 검색'],
  ];
  fda.forEach(([name, what, how], i) => {
    const y = cy + i * 1.2;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 5.75, y, w: 6.9, h: 1.05, rectRadius: 0.1, fill: { color: C.paper }, line: { color: C.edge, width: 1 } });
    T(s, name, { x: 6.05, y: y + 0.12, w: 1.7, h: 0.45, fontSize: 21, bold: true, color: C.primaryDark });
    T(s, what, { x: 6.05, y: y + 0.6, w: 1.9, h: 0.35, fontSize: 13, color: C.muted });
    T(s, how, { x: 7.95, y: y + 0.1, w: 4.5, h: 0.85, fontSize: 17, valign: 'middle' });
  });
  // 방법 띠: 세 단계
  const my = 5.75, mh = 1.0;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: X0, y: my, w: 11.99, h: mh, rectRadius: 0.08, fill: { color: C.primaryLight }, line: { color: C.primaryLight, width: 0 } });
  T(s, '방법', { x: X0 + 0.3, y: my, w: 0.9, h: mh, fontSize: 18, bold: true, color: C.primaryDark, valign: 'middle' });
  const steps = [['미리 받은 공개 데이터', '2026-12-16 스냅샷'], ['정해 둔 규칙으로 세기', 'R1–R7, 결과 보기 전 고정'], ['한국어 화면 + 원문', '같은 기준일이면 같은 숫자']];
  steps.forEach(([h, d], i) => {
    const x = X0 + 1.25 + i * 3.6;
    numDot(s, i + 1, x, my + 0.3, 0.4);
    T(s, [{ text: h, options: { fontSize: 16, bold: true, breakLine: true } }, { text: d, options: { fontSize: 13, color: C.muted } }], { x: x + 0.5, y: my + 0.12, w: 2.75, h: 0.78, valign: 'middle' });
    if (i < 2) s.addShape(pres.shapes.RIGHT_ARROW, { x: x + 3.2, y: my + 0.38, w: 0.28, h: 0.26, fill: { color: C.primary }, line: { color: C.primary, width: 0 } });
  });
  src(s, '수치: 앱 스냅샷 2026-12-16 · FDA 화면: 2026-12 직접 확인(README 방법 절, D-021) · 규칙 R1–R7: README·docs/decision_log.md');
  notes(s, 3, {
    script: '문제는 근거가 흩어져 있다는 점입니다. 수술 로봇 제품코드 하나에만 보고가 약 15만 건, 리콜이 113건 있는데, FDA에서는 TPLC, MAUDE, cfRES 세 화면을 오가야 합니다. 그래서 FDA 공개 데이터를 미리 받아 두고, 결과를 보기 전에 정해 둔 규칙으로 세어 한국어 화면에 원문과 함께 보여 줍니다. 실시간으로 FDA를 부르지 않기 때문에, 같은 기준일이면 누가 열어도 같은 숫자가 나옵니다.',
    remember: '근거는 세 화면에 흩어져 있고, 이 앱은 같은 규칙으로 미리 세어 둔다.',
  });
}

// ── 5. 흐름 4단계 ───────────────────────────────────────────
{
  const s = pres.addSlide({ masterName: 'FLOW' });
  kicker(s, '핵심 흐름 · 보고 상세');
  title(s, ['찾기 → 확인 → 요약 → 기록, ', { em: '네 단계' }, '로 검토가 끝납니다']);
  const cells = [
    ['찾기', '보고 탐색: 키워드·필터로 보고 고르기', ann('s_keyword')],
    ['확인', '보고 상세: 한국어 + 원문 용어 → MAUDE 원문', ann('s_detail')],
    ['요약', '현황: 기종 근거 요약 Excel', ann('s_summary')],
    ['기록', '근거 부록: 검토 의견을 담아 Excel', ann('s_appendix')],
  ];
  const cw = 5.85, ch = 2.3;
  cells.forEach(([h, d, f], i) => {
    const col = i % 2, row = Math.floor(i / 2);
    const x = X0 + col * (cw + 0.25), y = CONTENT_Y + row * (ch + 0.2);
    numDot(s, i + 1, x, y, 0.4);
    T(s, [{ text: h + '  ', options: { fontSize: 20, bold: true } }, { text: d, options: { fontSize: 14, color: C.muted } }], { x: x + 0.52, y: y + 0.02, w: cw - 0.55, h: 0.4, valign: 'middle' });
    framedShot(s, f, { x: x + 0.04, y: y + 0.55, w: cw - 0.08, h: ch - 0.6 }, { alt: `${h} 단계 화면` });
  });
  src(s, SRC_SCREEN);
  notes(s, 4, {
    script: '사용 흐름은 네 단계입니다. 보고를 찾고, 원문으로 확인하고, 기종 단위로 요약하고, 검토 의견을 담아 부록으로 남깁니다. 보고 상세에서는 문제 유형이 한국어로 보이지만 괄호 안에 FDA 원문 용어를 그대로 두었고, 버튼 하나로 FDA 원문 페이지까지 갑니다. 번역은 참고이고, 근거는 언제나 원문입니다. 그림 속 번호는 잠시 뒤 시연에서 누를 순서와 같습니다.',
    remember: '찾기·확인·요약·기록, 네 단계면 검토 기록이 남는다. 번역은 참고, 근거는 원문.',
  });
}

// ── 5. 도입 검토 비교 (C46·C47) ────────────────────────────
{
  const s = pres.addSlide({ masterName: 'SCREEN' });
  kicker(s, '핵심 화면 2 · 도입 검토 비교');
  title(s, ['기종 2~3개의 같은 항목을 ', { em: '나란히 놓고' }, ' 검토 의견 칸이 있는 Excel로 남깁니다']);
  framedShot(s, ann('s_compare'), { x: X0, y: CONTENT_Y + 0.1, w: 8.75, h: CONTENT_B - CONTENT_Y - 0.1 }, { alt: '도입 검토 비교: da Vinci Xi·Si·SP를 고른 비교표. 행은 510(k)·보고 수·문제 유형 상위·연결 리콜·국내 보유·사용 목적 원문' });
  point(s, 9.75, CONTENT_Y + 0.3, 3.1, '510(k)·보고·리콜·국내 보유를 한 표에', '모두 앱에 있던 값 그대로\n열 순서 고정');
  point(s, 9.75, CONTENT_Y + 1.9, 3.1, '건수만 나란히, 추천·순위 없음', '분모(설치 대수)를 모르는\n건수라 많고 적음을 따지지 않음');
  point(s, 9.75, CONTENT_Y + 3.5, 3.1, 'Excel에 빈 \'검토 의견\' 열', '의견은 받은 파일에 직접 적음');
  src(s, SRC_SCREEN + ' · 국내 보유: 심평원 의료장비 현황 2025-12-31 · 규칙 D-076·D-077');
  notes(s, 5, {
    script: '병원에서 도입을 검토할 때는 기종끼리 같은 항목을 나란히 보고 싶어 합니다. 도입 검토 비교에서 da Vinci Xi, Si, SP를 고르면 510(k) 건수, 보고 수, 자주 보고된 문제 유형, 연결 리콜, 국내 보유 대수가 한 표에 나옵니다. 여기서 중요한 점은 추천이나 순위를 매기지 않는다는 것입니다. 보고 수는 설치 대수를 모르는 건수라 많다고 더 위험하다고 말할 수 없습니다. 표는 검토 의견 열이 빈 Excel로 받아 회의 자료에 바로 씁니다.',
    remember: '비교표는 건수를 나란히 둘 뿐, 판단은 검토자가 Excel에 적는다.',
  });
}

// ── 6. 기기 구조 3D (C45 → C49 → C51) ──────────────────────
{
  const s = pres.addSlide({ masterName: 'SCREEN' });
  kicker(s, '핵심 화면 3 · 기기 구조 3D');
  title(s, ['라이브러리 없이 ', { em: '직접 쓴 WebGL' }, '로 수술 로봇 구조를 돌려 보고, 부위별 보고까지 잇습니다']);
  framedShot(s, extra('hero_webgl_motion.png'), { x: X0, y: CONTENT_Y + 0.1, w: 6.45, h: CONTENT_B - CONTENT_Y - 0.1 },
    { alt: '기기 구조 3D 개념도(WebGL): 수술자 콘솔·환자 카트·비전 카트·수술대, 동작 보기를 켠 상태와 고정 문구' });
  // 오른쪽 위: 세 번 다시 그린 과정
  const rx = 7.45, tw = 1.55, gap = 0.3, ty = CONTENT_Y + 0.1;
  T(s, '하루 동안 세 번 다시 그렸습니다', { x: rx, y: ty - 0.05, w: 5.3, h: 0.35, fontSize: 16, bold: true, color: C.primaryDark });
  [['evo1_css.png', 'C45 · CSS 상자'], ['evo2_canvas.png', 'C49 · canvas 2D'], ['evo3_webgl.png', 'C51 · WebGL']].forEach(([f, lab], i) => {
    const x = rx + i * (tw + gap), y = ty + 0.42;
    const r = framedShot(s, extra(f), { x, y, w: tw, h: 1.25 }, { alt: `${lab} 단계의 3D 개념도` });
    T(s, lab, { x: x - 0.1, y: y + 1.2 + 0.08, w: tw + 0.2, h: 0.3, fontSize: 12, bold: i === 2, color: i === 2 ? C.primaryDark : C.muted, align: 'center' });
    if (i < 2) s.addShape(pres.shapes.RIGHT_ARROW, { x: x + tw + 0.05, y: y + r.h / 2 - 0.1, w: 0.2, h: 0.2, fill: { color: C.primary }, line: { color: C.primary, width: 0 } });
  });
  // 오른쪽 아래: 요점 3개
  const pts = [
    ['깊이 버퍼·부드러운 명암·그림자·계단 현상 제거', '외부 라이브러리·CDN 0개, WebGL이 안 되면 canvas 2D로 대체'],
    ['끌어서 회전 · 두 손가락 확대 · 동작 보기', '동작은 개념 설명용 단순 반복(기본 꺼짐)'],
    ['부위를 누르면 FDA 원문 + 관련 보고 수', '예: 수술 기구 → INSTRUMENT 보고 50,897건'],
  ];
  pts.forEach(([m, sub], i) => {
    const y = CONTENT_Y + 2.45 + i * 0.85;
    s.addShape(pres.shapes.RECTANGLE, { x: rx, y, w: 0.05, h: 0.72, fill: { color: C.primary }, line: { color: C.primary, width: 0 } });
    T(s, [{ text: m, options: { fontSize: 16, bold: true, breakLine: true } }, { text: sub, options: { fontSize: 13, color: C.muted } }],
      { x: rx + 0.2, y, w: 5.1, h: 0.75, paraSpaceAfter: 2 });
  });
  src(s, '화면: 커밋 9830afc(C51) 실행 캡처, 2026-12-18 · 부위 설명: FDA 510(k) K252675 요약 원문 · 실제 제품 형상 아님 · 규칙 D-075·D-081·D-082');
  notes(s, 6, {
    script: '세 번째 핵심 화면은 기기 구조입니다. 수술 로봇의 수술자 콘솔, 환자 카트, 비전 카트, 내시경, 수술 기구 다섯 부위를 3D로 돌려 볼 수 있습니다. 처음에는 CSS 상자로, 다음에는 canvas 2D로, 마지막에는 WebGL로 세 번 다시 그렸고, 외부 라이브러리 없이 렌더러를 직접 썼습니다. 깊이 버퍼와 부드러운 명암, 그림자를 넣었고, WebGL이 안 되는 브라우저에서는 이전 canvas 2D 그림으로 자동으로 바뀝니다. 부위를 누르면 FDA 510(k) 문서 원문과 참고 번역, 그리고 원문에 그 부위 단어가 나온 보고 수가 나옵니다. 수술 기구는 5만 897건입니다. 다만 이것은 개념도이고 실제 제품 모양이 아니며, 단어가 나온 보고 수이지 그 부위가 원인이라는 뜻은 아닙니다.',
    remember: '직접 만든 3D 그림에서 부위를 누르면 FDA 원문과 보고 수로 이어진다.',
    extra: '[시연 선택] 시간이 남으면 상단 [검토] > [기기 구조]에서 끌어서 돌리기와 [▶ 동작 보기]를 5초 보여 줍니다. 주소: https://robot-device-safety.vercel.app/structure',
  });
}

// ── 7. 시연 ────────────────────────────────────────────────
{
  const s = pres.addSlide({ masterName: 'SCREEN' });
  kicker(s, '시연 · 약 1분 30초');
  title(s, ['시연: da Vinci Xi 근거를 찾아 ', { em: '검토 의견이 담긴 부록' }, '으로 받습니다']);
  browserFrame(s, shot('explore_02_keyword_d'), { x: X0, y: CONTENT_Y, w: 6.5, h: 4.5 }, '보고 탐색 화면에 키워드 camera를 넣은 상태');
  const clicks = [
    '보고 탐색: 키워드 camera 입력',
    '667건 확인 → 기기 종류 da Vinci Xi',
    '목록 첫 행 선택 → 보고 상세',
    'MAUDE 원문 보기 → FDA 새 탭',
    '현황: 기종 근거 요약 Excel',
    '근거 부록: 2025–2026, 의견 입력 → Excel',
  ];
  clicks.forEach((c, i) => {
    const y = CONTENT_Y + 0.05 + i * 0.58;
    numDot(s, i + 1, 7.55, y, 0.4);
    T(s, c, { x: 8.1, y, w: 4.75, h: 0.4, fontSize: 18, valign: 'middle' });
  });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 7.55, y: 5.65, w: 5.25, h: 0.95, rectRadius: 0.08, fill: { color: C.okBg }, line: { color: C.okBg, width: 0 } });
  T(s, [{ text: '✓ 성공: ', options: { bold: true, color: C.ok } }, { text: '근거 부록 Excel 파일을 받음', options: { color: C.ink, breakLine: true } },
    { text: '막히면 백업 B1(1–4) · B2(5) · B3(6)', options: { fontSize: 14, color: C.muted } }],
    { x: 7.75, y: 5.7, w: 4.95, h: 0.85, fontSize: 16, valign: 'middle' });
  src(s, '배포 주소 https://robot-device-safety.vercel.app · ' + SRC_SCREEN);
  notes(s, 7, {
    script: '이제 실제 화면으로 보겠습니다. 상황은 이렇습니다. 우리 회사 제품과 비교하려고 da Vinci Xi의 카메라 관련 보고를 찾고, 검토 의견을 남겨 부록으로 받아야 합니다. (클릭 순서대로 진행하며 한 단계마다 화면의 숫자를 읽어 줍니다.) 마지막에 받은 Excel에는 조사 범위, 집계, 근거 목록, 그리고 방금 적은 검토 의견 시트가 들어 있습니다.',
    remember: '찾은 근거와 내 의견이 한 파일로 남는다.',
    extra: [
      '[클릭 순서 · 성공 조건 · 백업 장]',
      '0. 미리 연 탭: https://robot-device-safety.vercel.app (홈). 시작 전 새로고침.',
      '1. 상단 [조회] > [보고 탐색] → [원문 키워드]에 camera 입력 후 Enter',
      `   성공: "조건에 맞는 보고 667건" 표시   실패 시 → B1(${B1}장)`,
      '2. [세부 필터] 펼치기 → [기기 종류] da Vinci Xi',
      `   성공: 131건으로 줄어듦   실패 시 → B1(${B1}장)`,
      '3. 목록 첫 행(2026-11-09, MDR 51330308) 왼쪽 칸 선택',
      `   성공: 아래에 "보고 상세 — MDR 51330308"   실패 시 → B1(${B1}장) + 4장 ② 화면`,
      '4. [MAUDE 원문 보기] 클릭',
      '   성공: FDA MAUDE 새 탭이 열림(FDA 사이트가 느리면 열린 것만 보이고 닫음)   실패 시 → 4장 ② 화면으로 설명',
      '5. 상단 [조회] > [현황] → [기기 종류] da Vinci Xi → [기종 근거 요약 내려받기 (Excel)]',
      `   성공: robot-device-safety_da_Vinci_Xi_2026-12-16.xlsx 받기   실패 시 → B2(${B1 + 1}장)`,
      '6. 상단 [검토] > [근거 부록] → 기종 da Vinci Xi, 조사 연도 2025–2026 → [검토 대상 자사 제품과 모델]에 "예시 제품 A (모델 X-100, 가상)" → [검토 의견 포함해 부록 내려받기 (Excel)]',
      `   성공: "보고 9,953건 · 리콜 사건 2건" 확인 후 evidence-appendix_NAY_2025-2026.xlsx 받기(약 5.5초)   실패 시 → B3(${B1 + 2}장)`,
      '[시간 관리] 70초가 지났는데 4단계 전이면 5·6단계는 B2·B3 장으로 넘깁니다. 팝업 차단 표시가 뜨면 주소창 오른쪽에서 허용. 상단 메뉴는 묶음(조회·검토·참고)이라 한 번 더 눌러 페이지를 고릅니다.',
      '[주의] 검토 의견 칸에는 가짜 값만 넣습니다.',
    ].join('\n'),
  });
}

// ── 8. 어려웠던 점 (기존 7장 비교 합침) ─────────────────────────────────────────
{
  const s = pres.addSlide({ masterName: 'TABLE' });
  kicker(s, '어려웠던 점');
  title(s, ['막힌 곳마다 ', { em: '결과를 보기 전에 규칙을 먼저 적고' }, ' 넘었습니다']);
  const items = [
    ['기존 FDA 경로와 비교가 막힘', '기존 경로엔 연도별·문제 유형 표가 없고, 검색도 검증 페이지·HTTP 400으로 막힘', '앱은 세 질문의 답을 바로 보여 주지만, 속도는 재지 않아 "빠르다"는 주장은 뺌', 'D-021·D-060'],
    ['2025년 보고 급증, 원인 모름', '2024년 12,872건 → 2025년 49,306건', '발생률로 해석하지 않고 화면에 경고, 늘어난 몫을 나눠 보는 규칙은 집계 전에 등록', 'D-004·D-032'],
    ['정형 로봇 보고에 다른 기기가 섞임', 'OLO·HAW 코드에 로봇이 아닌 내비게이션 기기 보고도 함께 있음', '플랫폼 이름 허용 목록을 수집 전에 등록 → 예: OLO 로봇 보고 10,603건', 'D-001·D-067'],
    ['원 데이터 시스템이 바뀌는 중', 'FDA가 MAUDE를 새 시스템(AEMS)으로 옮긴다고 공지', '데이터로 전환 시점(2026-07-20~26)을 확인하고, 스냅샷 날짜 기준으로만 서술', 'D-064'],
  ];
  const cw = 5.9, ch = 2.0, gx = 0.15, gy = 0.12;
  items.forEach(([h, prob, act, ref], i) => {
    const col = i % 2, row = Math.floor(i / 2);
    const x = X0 + col * (cw + gx), y = CONTENT_Y + row * (ch + gy);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: cw, h: ch, rectRadius: 0.1, fill: { color: C.paper }, line: { color: C.edge, width: 1 }, shadow: shadow() });
    numDot(s, i + 1, x + 0.25, y + 0.22, 0.4);
    T(s, h, { x: x + 0.78, y: y + 0.2, w: cw - 1.0, h: 0.45, fontSize: 19, bold: true, valign: 'middle' });
    T(s, [{ text: '문제  ', options: { bold: true, color: C.accent } }, { text: prob, options: { color: C.ink } }], { x: x + 0.3, y: y + 0.72, w: cw - 0.55, h: 0.55, fontSize: 14 });
    T(s, [{ text: '대응  ', options: { bold: true, color: C.ok } }, { text: act, options: { color: C.ink } }], { x: x + 0.3, y: y + 1.33, w: cw - 0.55, h: 0.6, fontSize: 14 });
    T(s, ref, { x: x + cw - 1.6, y: y + 0.22, w: 1.35, h: 0.3, fontSize: 11, color: C.muted, align: 'right' });
  });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: X0, y: 6.3, w: 11.95, h: 0.55, rectRadius: 0.08, fill: { color: C.primaryLight }, line: { color: C.primaryLight, width: 0 } });
  T(s, '1인·3일 프로젝트라 외부 검토자가 없음 → 규칙 사전 등록, 결정 기록 82건, 자동 테스트 470개로 스스로 점검', { x: X0 + 0.3, y: 6.3, w: 11.4, h: 0.55, fontSize: 16, bold: true, color: C.primaryDark, valign: 'middle' });
  src(s, '근거: docs/decision_log.md(D 번호) · README 한계 절');
  notes(s, 8, {
    script: '만들면서 어려웠던 점이 네 가지 있었습니다. 첫째, 같은 세 질문으로 기존 FDA 경로와 비교하려 했는데, 기존 경로에는 연도별 표나 문제 유형 집계가 없었고 FDA 사이트가 자동 확인까지 막았습니다. 그래서 속도는 재지 않았고, 더 빠르다는 주장은 뺐습니다. 둘째, 보고가 왜 급증했는지 몰라서, 발생률이 아니라는 경고를 화면에 넣었습니다. 셋째, 정형 로봇 보고에 다른 기기가 섞여 있어, 데이터를 받기 전에 거르는 규칙부터 정했습니다. 넷째, FDA가 데이터 시스템을 옮기는 중이라 전환 시점을 직접 확인했습니다. 혼자 한 작업이라, 규칙을 먼저 적고 결정을 모두 기록했습니다.',
    remember: '막힐 때마다 규칙을 먼저 적고, 못 한 것은 못 했다고 공개했다.',
    extra: '[질문 대비 · 기존 경로 비교 세 질문] Q1 전년 대비 가장 많이 는 해 = 2025년(+36,434건) · Q2 상위 문제 유형 = Material Split, Cut or Torn 47,270건 외 2개 · Q3 가장 흔한 리콜 원인 = Device Design 24건(고유 리콜 사건). 기존 경로: TPLC에 표 없음, MAUDE 검증 페이지, cfRES HTTP 400 (README 결과 표, D-021).',
  });
}

// ── 9. 지금 상태 · 다음 목표 · 출처 (기존 11·13·14장 합침) ──────
{
  const s = pres.addSlide({ masterName: 'TABLE' });
  kicker(s, '지금 상태 · 다음 목표 · 출처');
  title(s, ['보여 드린 기능은 ', { em: '모두 실행으로 확인' }, '했습니다']);
  // 왼쪽: 상태 표
  const hdr = ['기능', '상태'].map(t => ({ text: t, options: { bold: true, color: C.primaryDark, fill: { color: C.primaryLight } } }));
  const st = (icon, t, color) => ({ text: `${icon} ${t}`, options: { bold: true, color } });
  const rows = [
    ['보고 찾기·원문 확인', st('✓', '실행 확인', C.ok)],
    ['기종 근거 요약 Excel', st('✓', '실행 확인', C.ok)],
    ['검토 의견을 담은 근거 부록', st('✓', '실행 확인', C.ok)],
    ['도입 검토 비교표·Excel', st('✓', '실행 확인', C.ok)],
    ['정형·신경 로봇 보고, 기기 구조 3D', st('✓', '실행 확인', C.ok)],
    ['초안 저장·화면 링크 복사', st('ⓘ', '코드 확인', C.info)],
  ];
  s.addTable([hdr, ...rows], { x: X0, y: CONTENT_Y, w: 6.6, colW: [4.6, 2.0], fontFace: FONT, fontSize: 15, color: C.ink,
    border: { type: 'solid', color: C.edge, pt: 1 }, fill: { color: C.paper }, rowH: 0.46, valign: 'middle', margin: [0.03, 0.15, 0.03, 0.15] });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: X0, y: 5.5, w: 6.6, h: 0.55, rectRadius: 0.08, fill: { color: C.paper }, line: { color: C.edge, width: 1 } });
  T(s, [{ text: '자동 테스트 470개 통과', options: { bold: true, color: C.primaryDark } }, { text: '  2026-12-18', options: { color: C.muted, fontSize: 14 } }],
    { x: X0 + 0.25, y: 5.5, w: 6.2, h: 0.55, fontSize: 17, valign: 'middle' });
  // 오른쪽: 다음 목표
  const rx = 7.65, rw = 5.0;
  T(s, '다음 목표 (시점 미정)', { x: rx, y: CONTENT_Y, w: rw, h: 0.4, fontSize: 18, bold: true, color: C.primaryDark });
  const goals = [
    ['새로 들어온 보고 비교', '갱신 때마다 달라진 보고만 따로'],
    ['원문 한국어 요약', '원문 인용 포함, 안전성 판단은 넣지 않음'],
    ['로봇 제품코드 추가', '거르는 규칙을 먼저 등록한 뒤'],
  ];
  goals.forEach(([h, d], i) => {
    const y = CONTENT_Y + 0.55 + i * 1.12;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: rx, y, w: rw, h: 0.98, rectRadius: 0.1, fill: { color: C.paper }, line: { color: C.edge, width: 1 } });
    numDot(s, i + 1, rx + 0.22, y + 0.27, 0.42);
    T(s, [{ text: h, options: { fontSize: 17, bold: true, breakLine: true } }, { text: d, options: { fontSize: 13, color: C.muted } }], { x: rx + 0.8, y: y + 0.08, w: rw - 0.95, h: 0.82, valign: 'middle' });
  });
  // 아래: 출처 띠
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: X0, y: 6.2, w: 11.99, h: 0.68, rectRadius: 0.08, fill: { color: C.primaryLight }, line: { color: C.primaryLight, width: 0 } });
  T(s, [{ text: '출처  ', options: { bold: true, color: C.primaryDark } },
    { text: '서비스 robot-device-safety.vercel.app · 저장소 github.com/june54100-sudo/robot-device-safety · 데이터 U.S. FDA open.fda.gov (스냅샷 2026\u201112\u201116) · 국내 보유 심평원 의료장비 현황(15051055)', options: { color: C.ink } }],
    { x: X0 + 0.3, y: 6.2, w: 11.4, h: 0.68, fontSize: 13, valign: 'middle' });
  src(s, `기능 상태: 커밋 ${APP_COMMIT} 로컬 실행, 2026-12-18 · 다음 목표: docs/plan.md '향후' 절 · 서체 ${FONT} (SIL OFL)`);
  notes(s, 9, {
    script: '지금 상태입니다. 방금 보신 흐름과 비교표, 3D 화면은 모두 직접 실행해서 파일까지 확인했고, 자동 테스트는 470개가 통과합니다. 다음 목표는 새로 들어온 보고만 따로 보여 주기, 원문 한국어 요약, 다른 로봇 제품코드 추가입니다. 모든 숫자는 FDA 공개 데이터와 기록으로 다시 확인할 수 있습니다. 들어 주셔서 감사합니다. 질문 받겠습니다.',
    remember: '보여 준 것은 모두 실제로 돌려 본 것이고, 모든 숫자는 출처로 되짚을 수 있다.',
  });
}

// ── 백업 B1–B3 ──────────────────────────────────────────────
function backup(code, clickRange, ttl, imgs, mode, note) {
  if (note === undefined) { note = mode; mode = 'stack'; }
  const s = pres.addSlide({ masterName: 'SCREEN' });
  kicker(s, `시연 백업 ${code} · 클릭 ${clickRange}`);
  s.addText(ttl, { placeholder: 'title' });
  const total = CONTENT_B - CONTENT_Y;
  const ratios = imgs.map(f => { const { w, h } = pngSize(f); return h / w; });
  const maxW = 11.9;
  const wFit = Math.min(maxW, (total - 0.2 * (imgs.length - 1)) / ratios.reduce((a, b) => a + b, 0));
  let y = CONTENT_Y;
  if (mode === 'side') {
    framedShot(s, imgs[0], { x: X0, y: CONTENT_Y, w: 7.2, h: total }, { alt: `${code} 시연 백업 화면 1` });
    framedShot(s, imgs[1], { x: 8.35, y: CONTENT_Y + 1.6, w: 4.45, h: 2 }, { alt: `${code} 시연 백업 화면 2` });
    T(s, '⑥ 누르면 evidence-appendix_NAY_2025-2026.xlsx', { x: 8.35, y: CONTENT_Y + 2.7, w: 4.45, h: 0.8, fontSize: 14, color: C.muted });
    imgs = [];
  }
  imgs.forEach((f, i) => { const r = framedShot(s, f, { x: X0, y, w: wFit, h: wFit * ratios[i] }, { alt: `${code} 시연 백업 화면 ${i + 1}` }); y += r.h + 0.2; });
  src(s, SRC_SCREEN);
  s.addNotes(`[백업 ${code} · 시간 밖]\n\n[대본]\n${note}\n\n[기억할 한 문장]\n화면이 막혀도 같은 단계를 캡처로 보여 준다.`);
}
backup('B1', '1–4', '보고 탐색: camera 667건 → da Vinci Xi → 첫 행 상세', [ann('s_keyword'), ann('s_row')],
  '시연 1–4단계가 막혔을 때 씁니다. 키워드 camera로 667건, 기기 종류 da Vinci Xi로 좁힌 목록에서 첫 행을 고르면 4장 ② 화면의 보고 상세가 나옵니다.');
backup('B2', '5', '현황: da Vinci Xi 기종 근거 요약을 Excel로 받습니다', [ann('s_summary')],
  '시연 5단계가 막혔을 때 씁니다. 기기 종류를 da Vinci Xi로 고르면 보고 18,197건과 주요 문제 유형, 510(k) 22건, 연결 리콜 38건이 한 문단으로 요약되고, 5번 버튼으로 같은 내용을 Excel로 받습니다.');
backup('B3', '6', '근거 부록: 검토 의견을 적고 부록 Excel로 받습니다', [shot('appendix_03_form_d'), ann('s_appendix')], 'side',
  '시연 6단계가 막혔을 때 씁니다. 검토 의견 양식에 가짜 예시 값을 넣었고, 이 브라우저에 자동 저장됩니다. 6번 버튼을 누르면 evidence-appendix_NAY_2025-2026.xlsx가 받아지고 \'검토 의견\' 시트에 입력값이 들어갑니다.');

// PowerPoint 기본은 한글을 글자 단위로 줄바꿈한다 → 모든 문단에 eaLnBrk="0"(한글 단어 잘림 허용 끔)
async function koreanWordWrap(file) {
  const JSZip = require(require.resolve('jszip', { paths: [path.dirname(require.resolve('pptxgenjs'))] }));
  const zip = await JSZip.loadAsync(fs.readFileSync(file));
  const parts = Object.keys(zip.files).filter(n => /^ppt\/(slides|slideLayouts|slideMasters)\/[^/]+\.xml$/.test(n));
  for (const n of parts) {
    let x = await zip.file(n).async('string');
    x = x.replace(/(<\/a:r>)<a:pPr\b[^>]*\/>/g, '$1').replace(/(<\/a:r>)<a:pPr\b[^>]*>.*?<\/a:pPr>/g, '$1')  // 문단 중간의 pPr(pptxgenjs가 여러 run에 붙임) 제거
      .replace(/<a:pPr(?![^>]*eaLnBrk)/g, '<a:pPr eaLnBrk="0"').replace(/<a:p>(?!<a:pPr)/g, '<a:p><a:pPr eaLnBrk="0"/>')
      .replace(/lang="en-US"/g, 'lang="ko-KR" altLang="en-US"');
    zip.file(n, x);
  }
  // 폴더 항목은 클라우드 열기 실패 원인 → 파일만 새 ZIP에 옮긴다(JSZip remove(폴더)는 하위 파일까지 지움)
  const out = new JSZip();
  for (const n of Object.keys(zip.files)) if (!zip.files[n].dir) out.file(n, await zip.file(n).async('nodebuffer'), { createFolders: false });
  fs.writeFileSync(file, await out.generateAsync({ type: 'nodebuffer', compression: 'DEFLATE' }));
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  const { applyTheme } = require('./apply_theme.js');
  await applyTheme(OUT, { name: '로봇 의료기기 안전정보', headFontFace: FONT, bodyFontFace: FONT,
    colors: { dk1: C.ink, lt1: C.paper, dk2: C.primaryDark, lt2: C.bg, accent1: C.primary, accent2: C.accent, accent3: C.muted,
      accent4: C.info, accent5: C.ok, accent6: C.warn, hlink: C.info, folHlink: C.muted } });
  await koreanWordWrap(OUT);
  console.log(`wrote ${OUT} · 본편 ${TIMES.length}장 ${TOTAL}초 + 백업 3장`);
})();
