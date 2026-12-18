"""C45 (D-075): 기기 구조 — NAY 수술로봇 일반 구성 5부위의 역할(FDA 510(k) 원문)과 부위 키워드 → 보고 연결.

3D는 외부 라이브러리 없이 직접 쓴 canvas 2D 렌더러(C49, D-081)로 그린 단순 도형 개념도이며 특정 제품 외관을 본뜨지 않는다.
부위 건수는 보고 탐색(C28) 키워드 검색과 같은 조건: NAY·전체 연도·전체 보고 유형, `text_head` 대소문자 무시 리터럴 포함.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from urllib.parse import urlencode

import pandas as pd

from src.labels_ko import PROBLEM, ko

CODE = "NAY"
TOP_N = 5
SOURCE_K = "K252675"
SOURCE_URL = "https://www.accessdata.fda.gov/cdrh_docs/pdf25/K252675.pdf"
SOURCE_LABEL = f"FDA 510(k) {SOURCE_K} 요약 6쪽 'Device Description' (da Vinci SP, 2025-12-15 허가)"
NOT_REAL_SHAPE = "단순 도형으로 그린 개념도이며 실제 제품 형상이 아니다. 부위 배치는 이해를 돕기 위한 것이다."
NOT_CAUSE = "원문 앞 300자에 그 단어가 나온 보고 수이며, 그 부위가 원인이라는 뜻이 아니다. 원문이 없는 보고는 세지 않는다."
KEYWORD_LIMIT = ("부위마다 키워드 1개만 쓴다. 같은 부위를 다른 말로 쓴 보고(예: SP의 'Patient Cart'·'Vision Cart', "
                 "약어 PSC·VSC)는 세지 않으므로 보고 탐색에서 키워드를 바꿔 더 찾아볼 수 있다.")
TRANSLATION_NOTE = "한국어는 이해를 돕는 참고 번역이며 FDA 공식 번역이 아니다."


@dataclass(frozen=True)
class Part:
    key: str
    name: str
    name_en: str
    keyword: str
    quote_en: str
    quote_ko: str


_OVERVIEW = ("The system consists of a Surgeon Console, a Vision Cart, and a Patient Cart "
             "and is used with an endoscope, instruments, and accessories.")
_DRIVES = ("The instrument arm contains four instrument drives that hold up to three surgical "
           "instruments and the endoscope.")
_ASSIST = ("The bedside surgical assistant installs and removes the endoscope and instruments "
           "intra-operatively as needed.")

PARTS: list[Part] = [
    Part("console", "수술자 콘솔", "Surgeon Console", "CONSOLE",
         "The surgeon seated at the Surgeon Console controls all movement of the instruments and "
         "endoscope by using two hand controls and a set of foot pedals. The surgeon views the "
         "endoscopic image on a three-dimensional (3D) viewer, which provides a view of patient "
         "anatomy and instrumentation, along with icons and other user interface features.",
         "수술자 콘솔에 앉은 외과의는 손 조작기 2개와 발 페달로 기구와 내시경의 모든 움직임을 조종한다. "
         "외과의는 3차원(3D) 뷰어로 내시경 영상을 보며, 뷰어는 환자 해부 구조와 기구, 아이콘 등 "
         "사용자 화면 요소를 함께 보여 준다."),
    Part("patient_cart", "환자 카트(기구 팔)", "Patient Cart", "PATIENT SIDE CART",
         "The Patient Cart is the operative component of the da Vinci SP Surgical System. Its primary "
         "function is to support the positioning of the surgical port and to manipulate the surgical "
         "instruments and endoscope. The Patient Cart is positioned beside the operating room table "
         "and contains an instrument arm that is positioned with respect to the target patient anatomy.",
         "환자 카트는 시스템에서 실제 수술 동작을 하는 구성품이다. 주된 기능은 수술 포트 위치를 잡도록 "
         "지지하고 수술 기구와 내시경을 움직이는 것이다. 환자 카트는 수술대 옆에 놓이며, 목표 해부 부위에 "
         "맞춰 위치를 잡는 기구 팔을 갖고 있다."),
    Part("vision_cart", "비전 카트", "Vision Cart", "VISION SIDE CART",
         "The Vision Cart includes supporting electronic equipment, such as the light source, video "
         "and image processing, and the networking hardware. The Vision Cart also has a touchscreen "
         "to view the endoscopic image and adjust system settings.",
         "비전 카트에는 광원, 영상·이미지 처리, 네트워크 하드웨어 같은 보조 전자 장비가 들어 있다. "
         "비전 카트에는 내시경 영상을 보고 시스템 설정을 바꾸는 터치스크린도 있다."),
    Part("endoscope", "내시경", "Endoscope", "ENDOSCOPE",
         f"{_OVERVIEW} {_DRIVES}",
         "시스템은 수술자 콘솔, 비전 카트, 환자 카트로 이루어지며 내시경, 기구, 부속품과 함께 쓰인다. "
         "기구 팔에는 기구 구동부 4개가 있어 수술 기구 최대 3개와 내시경을 잡는다."),
    Part("instrument", "수술 기구", "Instruments", "INSTRUMENT",
         f"{_DRIVES} {_ASSIST}",
         "기구 팔에는 기구 구동부 4개가 있어 수술 기구 최대 3개와 내시경을 잡는다. "
         "수술대 옆의 보조 인력이 수술 중 필요에 따라 내시경과 기구를 끼우고 뺀다."),
]

KEYS = [p.key for p in PARTS]


def matches(df: pd.DataFrame, keyword: str) -> pd.DataFrame:
    """보고 탐색 키워드 검색과 같은 조건(NAY, 전체 연도·보고 유형, 대소문자 무시 리터럴)."""
    nay = df[df["product_code"] == CODE]
    pattern = re.compile(re.escape(keyword), re.IGNORECASE)
    return nay[nay["text_head"].str.contains(pattern, na=False)]


def top_problems(rows: pd.DataFrame, n: int = TOP_N) -> list[tuple[str, int]]:
    """문제 유형별 보고 수 상위 n개. 한 보고 안의 같은 값은 1번만 센다. 동점은 이름순."""
    values = (rows["problems"].fillna("").str.split("; ")
              .map(lambda xs: sorted({x for x in xs if x})).explode().dropna())
    counts = values.value_counts()
    ordered = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    return [(p, int(c)) for p, c in ordered[:n]]


def explore_href(keyword: str, base: str = "explore") -> str:
    return f"{base}?{urlencode({'code': CODE, 'q': keyword})}"


def part_stats(df: pd.DataFrame, explore_base: str = "explore") -> list[dict]:
    out = []
    for p in PARTS:
        rows = matches(df, p.keyword)
        out.append({"key": p.key, "name": p.name, "name_en": p.name_en, "keyword": p.keyword,
                    "quote_en": p.quote_en, "quote_ko": p.quote_ko, "count": int(len(rows)),
                    "top": [{"en": en, "ko": ko(en, PROBLEM), "n": c} for en, c in top_problems(rows)],
                    "href": explore_href(p.keyword, explore_base)})
    return out


def scene_html(stats: list[dict], selected: str = PARTS[0].key) -> str:
    """canvas 3D 개념도 + 부위 정보 칸. 데이터는 JSON으로 넣고 화면 글자는 JS에서 textContent로 넣는다."""
    data = json.dumps(stats, ensure_ascii=False).replace("</", "<\\/")
    labels = json.dumps({"notCause": NOT_CAUSE, "source": SOURCE_LABEL, "sourceUrl": SOURCE_URL,
                         "translation": TRANSLATION_NOTE}, ensure_ascii=False).replace("</", "<\\/")
    return _TEMPLATE.replace("__DATA__", data).replace("__LABELS__", labels) \
        .replace("__SELECTED__", json.dumps(selected if selected in KEYS else PARTS[0].key))


_TEMPLATE = r"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8">
<style>
:root{--ink:#1f2933;--muted:#52606d;--line:#d9e2ec;--accent:#08766d;--sel:#f0b429}
*{box-sizing:border-box}
body{margin:0;font-family:"Pretendard","Noto Sans KR","Malgun Gothic",system-ui,sans-serif;color:var(--ink);background:#fff}
.wrap{display:flex;gap:16px;flex-wrap:wrap}
.stage{flex:1 1 520px;min-width:300px;height:460px;position:relative;border:1px solid var(--line);border-radius:10px;
  overflow:hidden;cursor:grab;touch-action:none;background:#eef1f4}
.stage.dragging{cursor:grabbing}
.stage.hover{cursor:pointer}
canvas{position:absolute;inset:0;width:100%;height:100%;display:block}
.badge{position:absolute;left:10px;top:8px;font-size:12px;color:var(--muted);background:#ffffffd9;padding:2px 8px;border-radius:6px;z-index:5}
.hint{position:absolute;left:10px;bottom:8px;font-size:12px;color:var(--muted);background:#ffffffb3;padding:1px 6px;border-radius:6px;z-index:5}
.ctrl{position:absolute;right:8px;top:8px;display:flex;flex-direction:column;gap:4px;z-index:6}
.ctrl button{font:inherit;font-size:15px;width:30px;height:30px;border:1px solid var(--line);background:#fff;border-radius:7px;cursor:pointer;color:var(--ink)}
.ctrl button:hover{background:#f5f7fa}
.tag{position:absolute;left:0;top:0;white-space:nowrap;font-size:12.5px;font-weight:600;background:#fff;z-index:4;
  border:1px solid var(--line);border-radius:6px;padding:2px 7px;cursor:pointer;box-shadow:0 1px 3px #0000001a;user-select:none}
.tag:hover{border-color:#9fb3c8}
.tag.sel{border-color:var(--sel);background:#fff8e1}
.ctx-tag{position:absolute;left:0;top:0;white-space:nowrap;font-size:11.5px;color:var(--muted);z-index:3;pointer-events:none;
  background:#ffffffb3;border-radius:5px;padding:1px 5px}
.panel{flex:1 1 300px;min-width:280px;max-height:460px;overflow:auto;border:1px solid var(--line);border-radius:10px;padding:12px 14px}
.btns{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:10px}
.btns button{font:inherit;font-size:13px;border:1px solid var(--line);background:#fff;border-radius:999px;padding:3px 10px;cursor:pointer}
.btns button[aria-pressed=true]{background:var(--accent);border-color:var(--accent);color:#fff}
h3{margin:4px 0 2px;font-size:18px}
.en{color:var(--muted);font-size:13px}
.count{margin:10px 0 4px;font-size:15px}
.count b{font-size:20px;color:var(--accent)}
ol{margin:4px 0 8px;padding-left:20px;font-size:13px}
blockquote{margin:8px 0;padding:6px 10px;border-left:3px solid var(--line);font-size:12.5px;color:var(--muted)}
.ko{font-size:13.5px;margin:6px 0}
.small{font-size:12px;color:var(--muted)}
a{color:var(--accent)}
</style></head><body>
<div class="wrap">
  <div class="stage" id="stage" aria-label="수술로봇 구성 3D 개념도">
    <canvas id="cv"></canvas>
    <div class="badge">개념도 · 실제 제품 형상 아님</div>
    <div class="ctrl" role="group" aria-label="시점 조작">
      <button type="button" id="zin" title="확대" aria-label="확대">+</button>
      <button type="button" id="zout" title="축소" aria-label="축소">−</button>
      <button type="button" id="reset" title="시점 초기화" aria-label="시점 초기화">⟲</button>
    </div>
    <div class="hint">끌어서 돌리기 · 휠/버튼으로 확대 · 부위를 누르면 설명</div>
  </div>
  <div class="panel" id="panel">
    <div class="btns" id="btns" role="group" aria-label="부위 선택"></div>
    <div id="info"></div>
  </div>
</div>
<script>
const DATA = __DATA__;
const L = __LABELS__;
let selected = __SELECTED__;
let hover = null;

/* ---------- 작은 3D 수학 (외부 라이브러리 없음) ---------- */
const I3=[[1,0,0],[0,1,0],[0,0,1]];
const add3=(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]], sub3=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]];
const mul3=(a,k)=>[a[0]*k,a[1]*k,a[2]*k], dot3=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const cross3=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const norm3=a=>{const l=Math.hypot(a[0],a[1],a[2])||1;return [a[0]/l,a[1]/l,a[2]/l]};
function mm(A,B){const R=[[0,0,0],[0,0,0],[0,0,0]];for(let i=0;i<3;i++)for(let j=0;j<3;j++)R[i][j]=A[i][0]*B[0][j]+A[i][1]*B[1][j]+A[i][2]*B[2][j];return R}
function ap(M,p){const R=M.R;return [R[0][0]*p[0]+R[0][1]*p[1]+R[0][2]*p[2]+M.t[0],R[1][0]*p[0]+R[1][1]*p[1]+R[1][2]*p[2]+M.t[1],R[2][0]*p[0]+R[2][1]*p[1]+R[2][2]*p[2]+M.t[2]]}
const cm=(A,B)=>({R:mm(A.R,B.R),t:ap(A,B.t)});
const chain=(...Ms)=>Ms.reduce(cm);
const Tr=(x,y,z)=>({R:I3,t:[x,y,z]});
const Ry=a=>{const c=Math.cos(a),s=Math.sin(a);return {R:[[c,0,s],[0,1,0],[-s,0,c]],t:[0,0,0]}};
const Rx=a=>{const c=Math.cos(a),s=Math.sin(a);return {R:[[1,0,0],[0,c,-s],[0,s,c]],t:[0,0,0]}};
const Rz=a=>{const c=Math.cos(a),s=Math.sin(a);return {R:[[c,-s,0],[s,c,0],[0,0,1]],t:[0,0,0]}};
const Sc=(x,y,z)=>({R:[[x,0,0],[0,y,0],[0,0,z]],t:[0,0,0]});
const ID={R:I3,t:[0,0,0]};

/* ---------- 도형(로컬 좌표, 원점 중심) ---------- */
function boxP(w,h,d){const x=w/2,y=h/2,z=d/2;const v=[[-x,-y,-z],[x,-y,-z],[x,y,-z],[-x,y,-z],[-x,-y,z],[x,-y,z],[x,y,z],[-x,y,z]];
  return [[0,1,2,3],[5,4,7,6],[4,0,3,7],[1,5,6,2],[3,2,6,7],[4,5,1,0]].map(f=>f.map(i=>v[i]))}
function cylP(r1,r2,h,n){const out=[],b=[],t=[];for(let i=0;i<n;i++){const a=i/n*Math.PI*2;b.push([r1*Math.cos(a),-h/2,r1*Math.sin(a)]);t.push([r2*Math.cos(a),h/2,r2*Math.sin(a)])}
  for(let i=0;i<n;i++){const j=(i+1)%n;out.push([b[i],b[j],t[j],t[i]])}out.push(b.slice().reverse());out.push(t);return out}
function sphP(r,nl,nu){const out=[];for(let i=0;i<nl;i++){const a0=-Math.PI/2+i/nl*Math.PI,a1=-Math.PI/2+(i+1)/nl*Math.PI;
  for(let j=0;j<nu;j++){const b0=j/nu*Math.PI*2,b1=(j+1)/nu*Math.PI*2;const P=(a,b)=>[r*Math.cos(a)*Math.cos(b),r*Math.sin(a),r*Math.cos(a)*Math.sin(b)];
    const q=[P(a0,b0),P(a0,b1),P(a1,b1),P(a1,b0)];out.push(i===0?[q[0],q[2],q[3]]:i===nl-1?[q[0],q[1],q[2]]:q)}}return out}

/* ---------- 장면 ---------- */
const FACES=[], SHADOWS=[], BOUNDS={};
const hex=h=>{const n=parseInt(h.slice(1),16);return [(n>>16)&255,(n>>8)&255,n&255]};
function addPolys(part,color,M,polys){const c=ap(M,[0,0,0]);const col=hex(color);
  for(const poly of polys){const pts=poly.map(p=>ap(M,p));let n=[0,0,0];
    for(let i=0;i<pts.length;i++){const a=pts[i],b=pts[(i+1)%pts.length];n[0]+=(a[1]-b[1])*(a[2]+b[2]);n[1]+=(a[2]-b[2])*(a[0]+b[0]);n[2]+=(a[0]-b[0])*(a[1]+b[1])}
    n=norm3(n);const cen=mul3(pts.reduce(add3,[0,0,0]),1/pts.length);if(dot3(n,sub3(cen,c))<0)n=mul3(n,-1);
    FACES.push({part,col,pts,n,cen});
    if(part!=='ctx'){const B=BOUNDS[part]||(BOUNDS[part]={min:[1e9,1e9,1e9],max:[-1e9,-1e9,-1e9]});
      for(const p of pts)for(let k=0;k<3;k++){B.min[k]=Math.min(B.min[k],p[k]);B.max[k]=Math.max(B.max[k],p[k])}}}}
const box=(part,color,M,x,y,z,w,h,d,R)=>addPolys(part,color,chain(M,Tr(x,y,z),R||ID),boxP(w,h,d));
const cyl=(part,color,M,x,y,z,r,h,o={})=>addPolys(part,color,chain(M,Tr(x,y,z),o.R||ID),cylP(r,o.r2??r,h,o.n||16));
const sph=(part,color,M,x,y,z,r,S)=>addPolys(part,color,chain(M,Tr(x,y,z),S||ID),sphP(r,6,12));
function rod(part,color,M,A,B,r,n){const v=sub3(B,A),len=Math.hypot(...v),y=norm3(v);
  const a=Math.abs(y[0])<0.9?[1,0,0]:[0,0,1];const x=norm3(cross3(y,a)),z=cross3(x,y);
  const R={R:[[x[0],y[0],z[0]],[x[1],y[1],z[1]],[x[2],y[2],z[2]]],t:mul3(add3(A,B),0.5)};
  addPolys(part,color,chain(M,R),cylP(r,r,len,n||10))}
const wheel=(part,M,x,z)=>{cyl(part,'#323f4b',M,x,7,z,7,5,{R:Rz(Math.PI/2),n:14});cyl(part,'#9aa5b1',M,x,7,z,3,5.6,{R:Rz(Math.PI/2),n:10})};
function shadow(M,x,z,rx,rz){const c=ap(M,[x,0,z]);SHADOWS.push([c[0],c[2],rx,rz])}

// 수술대(맥락, 부위 아님)
box('ctx','#9aa5b1',ID,0,3,0,64,6,44); cyl('ctx','#bcccdc',ID,0,40,0,13,68,{n:18}); box('ctx','#9aa5b1',ID,0,78,0,70,8,40);
box('ctx','#cbd2d9',ID,0,84,0,200,7,56); box('ctx','#7fa39c',ID,0,89,0,186,4,66);
sph('ctx','#8fb3ab',ID,-8,90,0,1,Sc(70,15,22)); sph('ctx','#8fb3ab',ID,-82,93,0,1,Sc(13,9,13));
shadow(ID,0,0,110,44);

// 환자 카트: 받침·기둥·붐·관절 팔·기구 구동부 4개
const PC=Tr(0,0,-150);
box('patient_cart','#d9e2ec',PC,0,18,0,84,20,104); for(const [x,z] of [[-36,-44],[36,-44],[-36,44],[36,44]])wheel('patient_cart',PC,x,z);
box('patient_cart','#52606d',PC,0,29,-30,40,4,30);
cyl('patient_cart','#e4e7eb',PC,0,146,-24,14,236,{n:18}); cyl('patient_cart','#52606d',PC,0,32,-24,17,6,{n:18});
box('patient_cart','#e4e7eb',PC,0,266,40,26,22,150); box('patient_cart','#cbd2d9',PC,0,266,-24,34,28,34);
sph('patient_cart','#52606d',PC,0,252,112,11); rod('patient_cart','#e4e7eb',PC,[0,252,112],[5,234,130],8,14);
sph('patient_cart','#52606d',PC,5,234,130,9); rod('patient_cart','#e4e7eb',PC,[5,234,130],[10,214,150],7,14);
cyl('patient_cart','#cbd2d9',PC,10,207,150,24,16,{n:20}); cyl('patient_cart','#52606d',PC,10,198,150,20,3,{n:20});
const DRV=[0.785,2.356,3.927,5.498].map(a=>[10+14*Math.cos(a),150+14*Math.sin(a)]);
for(const [x,z] of DRV)box('patient_cart','#9aa5b1',PC,x,182,z,10,28,10);
shadow(PC,0,-5,62,70);

// 수술 기구 3개(구동부 3곳에서 포트로) + 내시경 1개
const PORT=[10,108,0], toW=p=>ap(PC,p);
DRV.forEach(([x,z],i)=>{const top=toW([x,168,z]);const a=Math.atan2(z-150,x-10);
  const tip=[PORT[0]+4*Math.cos(a),PORT[1],PORT[2]+4*Math.sin(a)];
  if(i<3){box('instrument','#486581',PC,x,163,z,11,10,11);rod('instrument','#a6b5c4',ID,top,tip,2.2,8);
    const dir=norm3(sub3(tip,top));const w=add3(tip,mul3(dir,5));rod('instrument','#334e68',ID,tip,w,2.6,8);
    rod('instrument','#334e68',ID,w,add3(w,[2.5,-4,0]),1,6);rod('instrument','#334e68',ID,w,add3(w,[-2.5,-4,0]),1,6)}
  else{box('endoscope','#243b53',PC,x,162,z,14,14,14);rod('endoscope','#243b53',ID,top,tip,3.6,10);
    cyl('endoscope','#102a43',ID,tip[0],tip[1]-2,tip[2],3.6,4,{n:10});rod('endoscope','#334e68',ID,toW([x,168,z]),toW([x-26,196,z-30]),1.6,6)}});

// 수술자 콘솔(수술대 왼쪽, 앞면이 수술대 쪽을 향함)
const CO=chain(Tr(-300,0,70),Ry(0.65));
box('console','#52606d',CO,0,7,0,112,14,104); box('console','#e4e7eb',CO,0,62,-16,92,96,58);
box('console','#e4e7eb',CO,0,142,4,104,40,78); box('console','#1f2933',CO,0,140,43.5,54,14,2);
box('console','#323f4b',CO,0,123,30,96,6,36);
box('console','#cbd2d9',CO,0,96,40,104,8,18); box('console','#9aa5b1',CO,-44,90,24,8,14,20); box('console','#9aa5b1',CO,44,90,24,8,14,20);
for(const s of [-1,1]){rod('console','#52606d',CO,[s*22,100,36],[s*22,110,42],2,8);sph('console','#323f4b',CO,s*22,112,43,4);
  box('console','#9aa5b1',CO,s*22,112,48,3,3,8,Ry(s*0.4))}
box('console','#9aa5b1',CO,0,2.5,58,86,5,34);
for(const x of [-30,-10,10,30])box('console','#323f4b',CO,x,7,60,14,3,20,Rx(-0.22));
shadow(CO,0,10,72,70);

// 비전 카트(수술대 오른쪽 뒤): 장비 칸·터치스크린
const VC=chain(Tr(250,0,-60),Ry(-0.55));
box('vision_cart','#d9e2ec',VC,0,15,0,72,14,62); for(const [x,z] of [[-30,-24],[30,-24],[-30,24],[30,24]])wheel('vision_cart',VC,x,z);
box('vision_cart','#e4e7eb',VC,0,96,0,62,150,52);
[[52,'#334e68'],[86,'#3e4c59'],[120,'#486581']].forEach(([y,c])=>{box('vision_cart',c,VC,0,y,26.5,54,24,3);
  cyl('vision_cart','#9fb3c8',VC,-18,y,28.5,3.2,2,{R:Rx(Math.PI/2),n:10})});
box('vision_cart','#cbd2d9',VC,0,172,0,64,4,54); rod('vision_cart','#9aa5b1',VC,[0,174,4],[0,192,8],3,10);
box('vision_cart','#3e4c59',VC,0,214,10,74,48,5,Rx(-0.2)); box('vision_cart','#243b53',VC,0,214.4,12.6,66,40,1,Rx(-0.2));
shadow(VC,0,0,50,45);

// 시스템 케이블(맥락)
const cable=pts=>{for(let i=0;i+1<pts.length;i++)rod('ctx','#3e4c59',ID,pts[i],pts[i+1],1.6,6)};
cable([[235,2,-45],[130,2,-120],[30,2,-140]]); cable([[225,2,-35],[150,2,95],[-180,2,120],[-262,2,92]]);

const LABEL={console:'수술자 콘솔',patient_cart:'환자 카트(기구 팔)',vision_cart:'비전 카트',endoscope:'내시경',instrument:'수술 기구'};
const ANCHOR={console:ap(CO,[0,170,0]),patient_cart:ap(PC,[0,282,0]),vision_cart:ap(VC,[0,246,8]),
  endoscope:toW([DRV[3][0],140,DRV[3][1]]),instrument:toW([DRV[0][0],140,DRV[0][1]])};
const TAGOFF={console:[0,-22],patient_cart:[0,-22],vision_cart:[0,-22],endoscope:[62,-6],instrument:[-66,-6]};
const CENTER={};for(const [k,B] of Object.entries(BOUNDS))CENTER[k]=mul3(add3(B.min,B.max),0.5);
const HOME=[-20,110,-30];

/* ---------- 카메라·그리기 ---------- */
const stage=document.getElementById('stage'), cv=document.getElementById('cv'), g=cv.getContext('2d');
const DEF={yaw:0.55,pitch:0.45,zoom:0.86};
let yaw=DEF.yaw,pitch=DEF.pitch,zoom=DEF.zoom,tgt=HOME.slice(),goal=HOME.slice(),W=0,H=0,dpr=1,drawn=[],raf=0;
const tags={};
for(const p of DATA){const t=document.createElement('div');t.className='tag';t.dataset.part=p.key;t.textContent=LABEL[p.key]||p.name;
  t.addEventListener('pointerdown',e=>e.stopPropagation());t.addEventListener('click',e=>{e.stopPropagation();select(p.key)});stage.appendChild(t);tags[p.key]=t}
const ctxTag=document.createElement('div');ctxTag.className='ctx-tag';ctxTag.textContent='수술대(참고)';stage.appendChild(ctxTag);
const L1=norm3([-0.45,0.85,0.55]),L2=norm3([0.7,0.25,-0.5]),SEL=[240,180,41];
const mix=(a,b,t)=>[a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,a[2]+(b[2]-a[2])*t];
const rgb=(c,k)=>`rgb(${Math.min(255,c[0]*k)|0},${Math.min(255,c[1]*k)|0},${Math.min(255,c[2]*k)|0})`;
function camera(){const dist=780/zoom;const C=add3(tgt,[dist*Math.cos(pitch)*Math.sin(yaw),dist*Math.sin(pitch),dist*Math.cos(pitch)*Math.cos(yaw)]);
  const F=norm3(sub3(tgt,C)),R=norm3(cross3(F,[0,1,0])),U=cross3(R,F);return {C,F,R,U,f:Math.min(W*0.95,H*1.4)}}
function proj(cam,p){const d=sub3(p,cam.C),z=dot3(d,cam.F);if(z<10)return null;const s=cam.f/z;return [W/2+dot3(d,cam.R)*s,H*0.56-dot3(d,cam.U)*s,z]}
function poly(pts){g.beginPath();g.moveTo(pts[0][0],pts[0][1]);for(let i=1;i<pts.length;i++)g.lineTo(pts[i][0],pts[i][1]);g.closePath()}
function draw(){raf=0;const cam=camera();g.setTransform(dpr,0,0,dpr,0,0);
  const bg=g.createLinearGradient(0,0,0,H);bg.addColorStop(0,'#f7f9fb');bg.addColorStop(1,'#dde3ea');g.fillStyle=bg;g.fillRect(0,0,W,H);
  // 바닥 격자
  g.lineWidth=1;for(let i=-400;i<=400;i+=50){for(const [a,b] of [[[i,0,-400],[i,0,400]],[[-400,0,i],[400,0,i]]]){
    const A=proj(cam,a),B=proj(cam,b);if(!A||!B)continue;g.strokeStyle=i===0?'#bcc6d1':'#cfd6de';g.beginPath();g.moveTo(A[0],A[1]);g.lineTo(B[0],B[1]);g.stroke()}}
  // 바닥 그림자
  for(const [x,z,rx,rz] of SHADOWS)for(const k of [1.15,0.85]){const pts=[];for(let i=0;i<28;i++){const a=i/28*Math.PI*2;const q=proj(cam,[x+rx*k*Math.cos(a),0.3,z+rz*k*Math.sin(a)]);if(!q){pts.length=0;break}pts.push(q)}
    if(pts.length){g.fillStyle='rgba(31,41,51,0.07)';poly(pts);g.fill()}}
  // 면: 뒷면 제거 → 깊이 정렬(먼 것부터)
  const list=[];for(const f of FACES){if(dot3(f.n,sub3(cam.C,f.cen))<=0)continue;const sp=[];let zs=0,ok=true;
    for(const p of f.pts){const q=proj(cam,p);if(!q){ok=false;break}sp.push(q);zs+=q[2]}if(ok)list.push({f,sp,z:zs/sp.length})}
  list.sort((a,b)=>b.z-a.z);
  for(const {f,sp} of list){const k=0.5+0.5*Math.max(0,dot3(f.n,L1))+0.16*Math.max(0,dot3(f.n,L2));
    let c=f.col;if(f.part===selected)c=mix(c,SEL,0.5);else if(f.part===hover)c=mix(c,SEL,0.22);
    const fill=rgb(c,k);poly(sp);g.fillStyle=fill;g.fill();g.lineWidth=0.7;
    g.strokeStyle=f.part===selected?'rgba(150,100,0,0.28)':fill;g.stroke()}
  drawn=list;
  // 라벨 + 지시선
  for(const [k,t] of Object.entries(tags)){const q=proj(cam,ANCHOR[k]);if(!q){t.style.display='none';continue}t.style.display='';
    const [ox,oy]=TAGOFF[k];const hw=t.offsetWidth/2+6,hh=t.offsetHeight/2+6;
    const tx=Math.max(hw,Math.min(W-hw-44,q[0]+ox)),ty=Math.max(hh+24,Math.min(H-hh-26,q[1]+oy));t.style.transform=`translate(${tx}px,${ty}px) translate(-50%,-50%)`;
    g.strokeStyle=k===selected?'#b7791f':'#7b8794';g.lineWidth=1;g.beginPath();g.moveTo(q[0],q[1]);g.lineTo(tx,ty);g.stroke();
    g.fillStyle=g.strokeStyle;g.beginPath();g.arc(q[0],q[1],2.6,0,Math.PI*2);g.fill()}
  const qc=proj(cam,[60,98,40]);if(qc){ctxTag.style.display='';ctxTag.style.transform=`translate(${qc[0]}px,${qc[1]}px) translate(-50%,-50%)`}else ctxTag.style.display='none';
  stage.dataset.view=`${yaw.toFixed(3)},${pitch.toFixed(3)},${zoom.toFixed(3)}`;
  // 선택 부위로 시점 중심 부드럽게 이동
  const d=sub3(goal,tgt);if(Math.hypot(...d)>0.5){tgt=add3(tgt,mul3(d,0.15));req()}}
const req=()=>{if(!raf)raf=requestAnimationFrame(draw)};
function resize(){dpr=window.devicePixelRatio||1;W=stage.clientWidth;H=stage.clientHeight;cv.width=W*dpr;cv.height=H*dpr;draw()}
new ResizeObserver(resize).observe(stage);
function inPoly(x,y,pts){let c=false;for(let i=0,j=pts.length-1;i<pts.length;j=i++){const a=pts[i],b=pts[j];
  if((a[1]>y)!==(b[1]>y)&&x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0])c=!c}return c}
function pick(e){const r=stage.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top;
  for(let i=drawn.length-1;i>=0;i--){if(inPoly(x,y,drawn[i].sp)){const p=drawn[i].f.part;return p==='ctx'?null:p}}return null}
let drag=null;
stage.addEventListener('pointerdown',e=>{if(e.target.closest('.ctrl'))return;drag={x:e.clientX,y:e.clientY,yaw,pitch,moved:false};stage.setPointerCapture(e.pointerId)});
stage.addEventListener('pointermove',e=>{if(drag){const dx=e.clientX-drag.x,dy=e.clientY-drag.y;if(Math.abs(dx)+Math.abs(dy)>3){drag.moved=true;stage.classList.add('dragging')}
    yaw=drag.yaw-dx*0.008;pitch=Math.max(0.15,Math.min(1.35,drag.pitch+dy*0.006));req();return}
  const h=pick(e);if(h!==hover){hover=h;stage.classList.toggle('hover',!!h);req()}});
stage.addEventListener('pointerup',e=>{if(drag&&!drag.moved){const p=pick(e);if(p)select(p)}drag=null;stage.classList.remove('dragging')});
stage.addEventListener('pointerleave',()=>{if(!drag&&hover){hover=null;stage.classList.remove('hover');req()}});
stage.addEventListener('wheel',e=>{e.preventDefault();zoom=Math.max(0.55,Math.min(2.6,zoom*(e.deltaY<0?1.08:0.93)));req()},{passive:false});
document.getElementById('zin').addEventListener('click',()=>{zoom=Math.min(2.6,zoom*1.2);req()});
document.getElementById('zout').addEventListener('click',()=>{zoom=Math.max(0.55,zoom/1.2);req()});
document.getElementById('reset').addEventListener('click',()=>{yaw=DEF.yaw;pitch=DEF.pitch;zoom=DEF.zoom;goal=HOME.slice();req()});

/* ---------- 정보 칸 ---------- */
function el(tag, text, cls){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e}
const btns=document.getElementById('btns');
for(const p of DATA){const b=el('button',p.name);b.dataset.part=p.key;b.addEventListener('click',()=>select(p.key));btns.appendChild(b)}
function select(key, instant){selected=key;
  goal=CENTER[key]&&!instant?mix(HOME,CENTER[key],0.3):HOME.slice();if(instant)tgt=goal.slice();
  for(const [k,t] of Object.entries(tags))t.classList.toggle('sel',k===key);
  btns.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.part===key)));
  const p=DATA.find(d=>d.key===key); const info=document.getElementById('info'); info.replaceChildren();
  info.appendChild(el('h3',p.name)); info.appendChild(el('div',p.name_en,'en'));
  info.appendChild(el('p',p.quote_ko,'ko')); info.appendChild(el('blockquote',p.quote_en));
  const src=el('div','','small'); src.append('출처: '); const a=el('a',L.source);a.href=L.sourceUrl;a.target='_blank';a.rel='noopener';src.appendChild(a);
  src.append(' · '+L.translation); info.appendChild(src);
  const c=el('div','','count'); c.append(`원문에 '${p.keyword}'가 나온 NAY 보고 `); c.appendChild(el('b',p.count.toLocaleString('ko-KR')));c.append('건');
  info.appendChild(c);
  if(p.top.length){info.appendChild(el('div','그 보고에서 자주 보고된 문제 유형','small'));const ol=el('ol');
    for(const t of p.top){ol.appendChild(el('li',`${t.ko} (${t.en}) — ${t.n.toLocaleString('ko-KR')}건`))}info.appendChild(ol)}
  const go=el('a',`보고 탐색에서 '${p.keyword}' 보고 보기 →`); go.href=p.href; go.target='_blank'; go.rel='noopener'; info.appendChild(go);
  info.appendChild(el('p',L.notCause,'small'));
  req();
}
select(selected, true);
</script></body></html>"""
