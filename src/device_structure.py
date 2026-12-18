"""C45 (D-075): 기기 구조 — NAY 수술로봇 일반 구성 5부위의 역할(FDA 510(k) 원문)과 부위 키워드 → 보고 연결.

3D는 외부 라이브러리 없이 직접 쓴 WebGL 렌더러(C51, D-082)로 그린 단순 도형 개념도이며 특정 제품 외관을 본뜨지 않는다.
WebGL이 안 되는 브라우저는 C49 canvas 2D 렌더러(D-081)로 대체한다.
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
MOTION_NOTE = "움직임은 개념 설명용 단순 반복이며 실제 동작 범위·속도가 아니다."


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
    """WebGL 3D 개념도(canvas 2D 대체) + 부위 정보 칸. 데이터는 JSON으로 넣고 화면 글자는 JS에서 textContent로 넣는다."""
    data = json.dumps(stats, ensure_ascii=False).replace("</", "<\\/")
    labels = json.dumps({"notCause": NOT_CAUSE, "source": SOURCE_LABEL, "sourceUrl": SOURCE_URL,
                         "translation": TRANSLATION_NOTE, "motionNote": MOTION_NOTE}, ensure_ascii=False).replace("</", "<\\/")
    return _TEMPLATE.replace("__DATA__", data).replace("__LABELS__", labels) \
        .replace("__SELECTED__", json.dumps(selected if selected in KEYS else PARTS[0].key))


_TEMPLATE = r"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8">
<style>
:root{--ink:#1f2933;--muted:#52606d;--line:#d9e2ec;--accent:#08766d;--sel:#f0b429}
*{box-sizing:border-box}
body{margin:0;font-family:"Pretendard","Noto Sans KR","Malgun Gothic",system-ui,sans-serif;color:var(--ink);background:#fff}
.wrap{display:flex;gap:16px;flex-wrap:wrap}
.stage{flex:1 1 520px;min-width:280px;height:460px;position:relative;border:1px solid var(--line);border-radius:10px;
  overflow:hidden;cursor:grab;touch-action:none;background:linear-gradient(180deg,#f8fafc 0%,#e9eef3 62%,#dfe5eb 100%)}
.stage.dragging{cursor:grabbing}
.stage.hover{cursor:pointer}
canvas{position:absolute;inset:0;width:100%;height:100%;display:block}
#ov{pointer-events:none;z-index:2}
.badge{position:absolute;left:10px;top:8px;font-size:12px;color:var(--muted);background:#ffffffd9;padding:2px 8px;border-radius:6px;z-index:5}
.mnote{position:absolute;left:10px;top:34px;max-width:calc(100% - 60px);font-size:11.5px;color:#7c5e10;background:#fff8e1e6;padding:2px 8px;border-radius:6px;z-index:5;display:none}
.stage.moving .mnote{display:block}
.hint{position:absolute;left:10px;bottom:8px;right:120px;font-size:12px;color:var(--muted);z-index:5;pointer-events:none}
.hint span{background:#ffffffb3;padding:1px 6px;border-radius:6px}
.hint .narrow{display:none}
.ctrl{position:absolute;right:8px;top:8px;display:flex;flex-direction:column;gap:4px;z-index:6}
.ctrl button{font:inherit;font-size:15px;width:30px;height:30px;border:1px solid var(--line);background:#fff;border-radius:7px;cursor:pointer;color:var(--ink)}
.ctrl button:hover{background:#f5f7fa}
.mot{position:absolute;right:8px;bottom:8px;z-index:6;font:inherit;font-size:12.5px;border:1px solid var(--line);background:#fff;
  border-radius:999px;padding:4px 11px;cursor:pointer;color:var(--ink);box-shadow:0 1px 3px #0000001a}
.mot[aria-pressed=true]{background:var(--accent);border-color:var(--accent);color:#fff}
.tag{position:absolute;left:0;top:0;white-space:nowrap;font-size:12.5px;font-weight:600;background:#fff;z-index:4;
  border:1px solid var(--line);border-radius:6px;padding:2px 7px;cursor:pointer;box-shadow:0 1px 3px #0000001a;user-select:none}
.tag:hover{border-color:#9fb3c8}
.tag.sel{border-color:var(--sel);background:#fff8e1}
.ctx-tag{position:absolute;left:0;top:0;white-space:nowrap;font-size:11.5px;color:var(--muted);z-index:3;pointer-events:none;
  background:#ffffffb3;border-radius:5px;padding:1px 5px}
.panel{flex:1 1 300px;min-width:260px;max-height:460px;overflow:auto;border:1px solid var(--line);border-radius:10px;padding:12px 14px}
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
@media (max-width:640px){
  .stage{flex-basis:100%;height:360px}
  .panel{flex-basis:100%;max-height:none;overflow:visible}
  .tag{font-size:11.5px;padding:1px 5px}
  .hint .wide{display:none}.hint .narrow{display:inline}
}
</style></head><body>
<div class="wrap">
  <div class="stage" id="stage" aria-label="수술로봇 구성 3D 개념도">
    <canvas id="cv"></canvas>
    <canvas id="ov"></canvas>
    <div class="badge">개념도 · 실제 제품 형상 아님</div>
    <div class="mnote" id="mnote"></div>
    <div class="ctrl" role="group" aria-label="시점 조작">
      <button type="button" id="zin" title="확대" aria-label="확대">+</button>
      <button type="button" id="zout" title="축소" aria-label="축소">−</button>
      <button type="button" id="reset" title="시점 초기화" aria-label="시점 초기화">⟲</button>
    </div>
    <div class="hint"><span class="wide">끌어서 돌리기 · 휠·두 손가락으로 확대 · 부위를 누르면 설명</span><span class="narrow">끌기·두 손가락: 돌리기·확대</span></div>
    <button type="button" class="mot" id="motion" aria-pressed="false">▶ 동작 보기</button>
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
const ap3=(R,v)=>[R[0][0]*v[0]+R[0][1]*v[1]+R[0][2]*v[2],R[1][0]*v[0]+R[1][1]*v[1]+R[1][2]*v[2],R[2][0]*v[0]+R[2][1]*v[1]+R[2][2]*v[2]];
function ap(M,p){return add3(ap3(M.R,p),M.t)}
const cm=(A,B)=>({R:mm(A.R,B.R),t:ap(A,B.t)});
const chain=(...Ms)=>Ms.reduce(cm);
const Tr=(x,y,z)=>({R:I3,t:[x,y,z]});
const Ry=a=>{const c=Math.cos(a),s=Math.sin(a);return {R:[[c,0,s],[0,1,0],[-s,0,c]],t:[0,0,0]}};
const Rx=a=>{const c=Math.cos(a),s=Math.sin(a);return {R:[[1,0,0],[0,c,-s],[0,s,c]],t:[0,0,0]}};
const Rz=a=>{const c=Math.cos(a),s=Math.sin(a);return {R:[[c,-s,0],[s,c,0],[0,0,1]],t:[0,0,0]}};
const Sc=(x,y,z)=>({R:[[x,0,0],[0,y,0],[0,0,z]],t:[0,0,0]});
const ID={R:I3,t:[0,0,0]};
function nrmMat(R){const [[a,b,c],[d,e,f],[g,h,i]]=R;const C=[[e*i-f*h,-(d*i-f*g),d*h-e*g],[-(b*i-c*h),a*i-c*g,-(a*h-b*g)],[b*f-c*e,-(a*f-c*d),a*e-b*d]];
  const det=a*C[0][0]+b*C[0][1]+c*C[0][2]||1;return C.map(r=>r.map(v=>v/det))}  // (R^-1)^T
function rotAxis(ax,a){const [x,y,z]=norm3(ax),c=Math.cos(a),s=Math.sin(a),t=1-c;
  return [[t*x*x+c,t*x*y-s*z,t*x*z+s*y],[t*x*y+s*z,t*y*y+c,t*y*z-s*x],[t*x*z-s*y,t*y*z+s*x,t*z*z+c]]}
const rotAbout=(ax,a,p)=>{const R=rotAxis(ax,a);return {R,t:sub3(p,ap3(R,p))}};

/* ---------- 면 다각형(canvas 2D 대체 경로용) ---------- */
function boxP(w,h,d){const x=w/2,y=h/2,z=d/2;const v=[[-x,-y,-z],[x,-y,-z],[x,y,-z],[-x,y,-z],[-x,-y,z],[x,-y,z],[x,y,z],[-x,y,z]];
  return [[0,1,2,3],[5,4,7,6],[4,0,3,7],[1,5,6,2],[3,2,6,7],[4,5,1,0]].map(f=>f.map(i=>v[i]))}
function cylP(r1,r2,h,n){const out=[],b=[],t=[];for(let i=0;i<n;i++){const a=i/n*Math.PI*2;b.push([r1*Math.cos(a),-h/2,r1*Math.sin(a)]);t.push([r2*Math.cos(a),h/2,r2*Math.sin(a)])}
  for(let i=0;i<n;i++){const j=(i+1)%n;out.push([b[i],b[j],t[j],t[i]])}out.push(b.slice().reverse());out.push(t);return out}
function sphP(r,nl,nu){const out=[];for(let i=0;i<nl;i++){const a0=-Math.PI/2+i/nl*Math.PI,a1=-Math.PI/2+(i+1)/nl*Math.PI;
  for(let j=0;j<nu;j++){const b0=j/nu*Math.PI*2,b1=(j+1)/nu*Math.PI*2;const P=(a,b)=>[r*Math.cos(a)*Math.cos(b),r*Math.sin(a),r*Math.cos(a)*Math.sin(b)];
    const q=[P(a0,b0),P(a0,b1),P(a1,b1),P(a1,b0)];out.push(i===0?[q[0],q[2],q[3]]:i===nl-1?[q[0],q[1],q[2]]:q)}}return out}

/* ---------- 매끈한 삼각형 메시(WebGL 경로용): 둥근 모서리 상자·회전체 ---------- */
const PKEY=['ctx','console','patient_cart','vision_cart','endoscope','instrument'];
const VB=[]; let GRP=0, MAT=0;   // GRP: 움직임 묶음 번호(0=고정), MAT: 0 무광 외장 · 1 금속/유리
const hex=h=>{const n=parseInt(h.slice(1),16);return [(n>>16)&255,(n>>8)&255,n&255]};
function meshTris(part,color,M,P,N,idx){const nm=nrmMat(M.R),c=hex(color).map(v=>v/255),pid=PKEY.indexOf(part);
  const WP=P.map(p=>ap(M,p)),WN=N.map(n=>norm3(ap3(nm,n)));
  for(const i of idx){const p=WP[i],n=WN[i];VB.push(p[0],p[1],p[2],n[0],n[1],n[2],c[0],c[1],c[2],MAT,pid,GRP)}}
function lathe(part,color,M,prof,n){const P=[],N=[],idx=[],m=prof.length;
  for(let k=0;k<=n;k++){const a=k/n*Math.PI*2,c=Math.cos(a),s=Math.sin(a);for(const [r,y,nr,ny] of prof){P.push([r*c,y,r*s]);N.push([nr*c,ny,nr*s])}}
  for(let k=0;k<n;k++)for(let i=0;i+1<m;i++){const a=k*m+i,b=a+1,c=a+m,d=c+1;idx.push(a,c,b,b,c,d)}
  meshTris(part,color,M,P,N,idx)}
function cylProf(r1,r2,h,bv){const b=Math.max(0.05,Math.min(bv??1.4,r1*0.3,r2*0.3,h*0.3)),out=[[0,-h/2,0,-1]];
  for(let j=0;j<=4;j++){const t=j/4*Math.PI/2;out.push([r1-b+b*Math.sin(t),-h/2+b-b*Math.cos(t),Math.sin(t),-Math.cos(t)])}
  for(let j=0;j<=4;j++){const t=j/4*Math.PI/2;out.push([r2-b+b*Math.cos(t),h/2-b+b*Math.sin(t),Math.cos(t),Math.sin(t)])}
  out.push([0,h/2,0,1]);return out}
function sphProf(r,nl){const out=[];for(let i=0;i<=nl;i++){const f=-Math.PI/2+i/nl*Math.PI;out.push([r*Math.cos(f),r*Math.sin(f),Math.cos(f),Math.sin(f)])}return out}
function rboxMesh(part,color,M,w,h,d){const hs=[w/2,h/2,d/2],r=Math.min(3.5,0.25*Math.min(w,h,d)),inn=hs.map(v=>v-r),m=3;
  const samp=hh=>{const s=[];for(let k=0;k<=m;k++)s.push(-hh+r*(1-Math.sin((m-k)/m*Math.PI/2)));for(let k=m;k>=0;k--)s.push(hh-r*(1-Math.sin((m-k)/m*Math.PI/2)));return s};
  const P=[],N=[],idx=[];
  for(let a=0;a<3;a++)for(const sg of [-1,1]){const u=(a+1)%3,v=(a+2)%3,su=samp(hs[u]),sv=samp(hs[v]),base=P.length,nv=sv.length;
    for(const x of su)for(const y of sv){const p=[0,0,0];p[a]=sg*hs[a];p[u]=x;p[v]=y;
      const c=p.map((q,i)=>Math.max(-inn[i],Math.min(inn[i],q)));const n=norm3(sub3(p,c));P.push(add3(c,mul3(n,r)));N.push(n)}
    for(let i=0;i+1<su.length;i++)for(let j=0;j+1<nv;j++){const q=base+i*nv+j;idx.push(q,q+nv,q+1,q+1,q+nv,q+nv+1)}}
  meshTris(part,color,M,P,N,idx)}

/* ---------- 장면 ---------- */
const FACES=[], SHADOWS=[], BOUNDS={};
function addPolys(part,color,M,polys){const c=ap(M,[0,0,0]);const col=hex(color);
  for(const poly of polys){const pts=poly.map(p=>ap(M,p));let n=[0,0,0];
    for(let i=0;i<pts.length;i++){const a=pts[i],b=pts[(i+1)%pts.length];n[0]+=(a[1]-b[1])*(a[2]+b[2]);n[1]+=(a[2]-b[2])*(a[0]+b[0]);n[2]+=(a[0]-b[0])*(a[1]+b[1])}
    n=norm3(n);const cen=mul3(pts.reduce(add3,[0,0,0]),1/pts.length);if(dot3(n,sub3(cen,c))<0)n=mul3(n,-1);
    FACES.push({part,col,pts,n,cen,grp:GRP});
    if(part!=='ctx'){const B=BOUNDS[part]||(BOUNDS[part]={min:[1e9,1e9,1e9],max:[-1e9,-1e9,-1e9]});
      for(const p of pts)for(let k=0;k<3;k++){B.min[k]=Math.min(B.min[k],p[k]);B.max[k]=Math.max(B.max[k],p[k])}}}}
const box=(part,color,M,x,y,z,w,h,d,R)=>{const T=chain(M,Tr(x,y,z),R||ID);addPolys(part,color,T,boxP(w,h,d));rboxMesh(part,color,T,w,h,d)};
const cyl=(part,color,M,x,y,z,r,h,o={})=>{const T=chain(M,Tr(x,y,z),o.R||ID),r2=o.r2??r;addPolys(part,color,T,cylP(r,r2,h,o.n||16));lathe(part,color,T,cylProf(r,r2,h),Math.max(24,Math.min(56,Math.round(r*2.4))))};
const sph=(part,color,M,x,y,z,r,S)=>{const T=chain(M,Tr(x,y,z),S||ID);addPolys(part,color,T,sphP(r,6,12));lathe(part,color,T,sphProf(r,16),32)};
function rod(part,color,M,A,B,r,n){const v=sub3(B,A),len=Math.hypot(...v),y=norm3(v);
  const a=Math.abs(y[0])<0.9?[1,0,0]:[0,0,1];const x=norm3(cross3(y,a)),z=cross3(x,y);
  const T=chain(M,{R:[[x[0],y[0],z[0]],[x[1],y[1],z[1]],[x[2],y[2],z[2]]],t:mul3(add3(A,B),0.5)});
  addPolys(part,color,T,cylP(r,r,len,n||10));lathe(part,color,T,cylProf(r,r,len,Math.min(0.7,r*0.3)),24)}
const wheel=(part,M,x,z)=>{cyl(part,'#323f4b',M,x,7,z,7,5,{R:Rz(Math.PI/2),n:14});MAT=1;cyl(part,'#9aa5b1',M,x,7,z,3,5.6,{R:Rz(Math.PI/2),n:10});MAT=0};
function shadow(M,x,z,rx,rz){const c=ap(M,[x,0,z]);SHADOWS.push([c[0],c[2],rx,rz])}
// 움직임 묶음: 고정점 p 둘레로 축 ax를 따라 base+amp·sin 만큼 돌린다(부모 묶음 위에 겹침)
const GROUPS=[null];
const group=def=>{GROUPS.push(def);return GROUPS.length-1};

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

// 수술 기구 3개(구동부 3곳에서 포트로, 끝마디·집게가 움직임) + 내시경 1개
const PORT=[10,108,0], toW=p=>ap(PC,p);
const PH=[0,Math.PI];   // 왼손·오른손 조작기 위상 — 기구 끝이 같은 위상으로 따라 움직임
DRV.forEach(([x,z],i)=>{const top=toW([x,168,z]);const a=Math.atan2(z-150,x-10);
  const tip=[PORT[0]+4*Math.cos(a),PORT[1],PORT[2]+4*Math.sin(a)];
  if(i<3){box('instrument','#486581',PC,x,163,z,11,10,11);MAT=1;rod('instrument','#a6b5c4',ID,top,tip,2.2,8);
    const dir=norm3(sub3(tip,top)),side=norm3(cross3(dir,[0,1,0])),up2=cross3(side,dir),ph=PH[i%2];
    const wg=group({p:tip,rots:[{ax:side,amp:0.45,ph},{ax:up2,amp:0.3,ph:ph+Math.PI/2}]});
    GRP=wg;sph('instrument','#334e68',ID,tip[0],tip[1],tip[2],2.7);const w=add3(tip,mul3(dir,5));rod('instrument','#334e68',ID,tip,w,2.6,8);
    for(const s of [-1,1]){GRP=group({p:w,parent:wg,rots:[{ax:up2,amp:0.2,ph:ph*0.5,f:2,base:0.24,sign:s}]});
      rod('instrument','#334e68',ID,w,add3(add3(w,mul3(dir,5)),mul3(side,s*1.1)),1,6)}
    GRP=0;MAT=0}
  else{box('endoscope','#243b53',PC,x,162,z,14,14,14);MAT=1;rod('endoscope','#243b53',ID,top,tip,3.6,10);
    cyl('endoscope','#102a43',ID,tip[0],tip[1]-2,tip[2],3.6,4,{n:10});MAT=0;rod('endoscope','#334e68',ID,toW([x,168,z]),toW([x-26,196,z-30]),1.6,6)}});

// 수술자 콘솔(수술대 왼쪽, 앞면이 수술대 쪽을 향함)
const CO=chain(Tr(-300,0,70),Ry(0.65));
box('console','#52606d',CO,0,7,0,112,14,104); box('console','#e4e7eb',CO,0,62,-16,92,96,58);
box('console','#e4e7eb',CO,0,142,4,104,40,78); MAT=1;box('console','#1f2933',CO,0,140,43.5,54,14,2);MAT=0;
box('console','#323f4b',CO,0,123,30,96,6,36);
box('console','#cbd2d9',CO,0,96,40,104,8,18); box('console','#9aa5b1',CO,-44,90,24,8,14,20); box('console','#9aa5b1',CO,44,90,24,8,14,20);
for(const s of [-1,1]){const ph=PH[s<0?0:1];
  GRP=group({p:ap(CO,[s*22,100,36]),rots:[{ax:ap3(CO.R,[1,0,0]),amp:0.22,ph},{ax:ap3(CO.R,[0,1,0]),amp:0.3,ph:ph+Math.PI/2}]});
  rod('console','#52606d',CO,[s*22,100,36],[s*22,110,42],2,8);sph('console','#323f4b',CO,s*22,112,43,4);
  MAT=1;box('console','#9aa5b1',CO,s*22,112,48,3,3,8,Ry(s*0.4));MAT=0;GRP=0}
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
box('vision_cart','#3e4c59',VC,0,214,10,74,48,5,Rx(-0.2)); MAT=1;box('vision_cart','#243b53',VC,0,214.4,12.6,66,40,1,Rx(-0.2));MAT=0;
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

/* ---------- 움직임('동작 보기'): 개념 설명용 단순 반복 ---------- */
const OMEGA=1.6; let animT=0, motion=false, lastTs=0, visible=true;
function groupMats(t){const out=[ID];for(let g=1;g<GROUPS.length;g++){const G=GROUPS[g];let M=ID;
    for(const r of G.rots){const w=OMEGA*(r.f||1);const a=(r.sign||1)*((r.base||0)+r.amp*(Math.sin(w*t+r.ph)-Math.sin(r.ph)));M=cm(rotAbout(r.ax,a,G.p),M)}
    out.push(G.parent?cm(out[G.parent],M):M)}return out}

/* ---------- 카메라 ---------- */
const stage=document.getElementById('stage'), ov=document.getElementById('ov'), og=ov.getContext('2d');
let cv=document.getElementById('cv'), g=null;
const DEF={yaw:0.55,pitch:0.45,zoom:0.86};
let yaw=DEF.yaw,pitch=DEF.pitch,zoom=DEF.zoom,tgt=HOME.slice(),goal=HOME.slice(),W=0,H=0,dpr=1,drawn=[],raf=0;
function camera(){const dist=780/zoom;const C=add3(tgt,[dist*Math.cos(pitch)*Math.sin(yaw),dist*Math.sin(pitch),dist*Math.cos(pitch)*Math.cos(yaw)]);
  const F=norm3(sub3(tgt,C)),R=norm3(cross3(F,[0,1,0])),U=cross3(R,F);return {C,F,R,U,f:Math.min(W*0.95,H*1.4)}}
function proj(cam,p){const d=sub3(p,cam.C),z=dot3(d,cam.F);if(z<10)return null;const s=cam.f/z;return [W/2+dot3(d,cam.R)*s,H*0.56-dot3(d,cam.U)*s,z]}
const NEAR=10, FAR=5000;
function mul4(A,B){const R=[[0,0,0,0],[0,0,0,0],[0,0,0,0],[0,0,0,0]];for(let i=0;i<4;i++)for(let j=0;j<4;j++)for(let k=0;k<4;k++)R[i][j]+=A[i][k]*B[k][j];return R}
function colMajor(rows){const o=new Float32Array(16);for(let r=0;r<4;r++)for(let c=0;c<4;c++)o[c*4+r]=rows[r][c];return o}
const viewRows=(C,R,U,F)=>[[...R,-dot3(R,C)],[...U,-dot3(U,C)],[...F,-dot3(F,C)],[0,0,0,1]];
// proj()와 같은 화면 좌표를 주는 원근 행렬(화면 세로 중심 0.56H)
function camVP(cam){const a=(FAR+NEAR)/(FAR-NEAR),b=-2*FAR*NEAR/(FAR-NEAR);
  return colMajor(mul4([[2*cam.f/W,0,0,0],[0,2*cam.f/H,-0.12,0],[0,0,a,b],[0,0,1,0]],viewRows(cam.C,cam.R,cam.U,cam.F)))}
const KEY=norm3([-0.4,1,0.5]), FILL=norm3([0.7,0.3,-0.5]);
const LIGHT=(()=>{const C=[-30,100,-40],F=mul3(KEY,-1),R=norm3(cross3(F,[0,1,0])),U=cross3(R,F),n=200,f=1800,e=440;
  return colMajor(mul4([[1/e,0,0,0],[0,1/e,0,0],[0,0,2/(f-n),-(f+n)/(f-n)],[0,0,0,1]],viewRows(add3(C,mul3(KEY,1000)),R,U,F)))})();

/* ---------- WebGL 렌더러(깊이 버퍼·정점 법선 명암·재질 2종·그림자 맵·안티에일리어싱·ID 버퍼로 누르기) ---------- */
const SHADOW_GLSL=`
float shadowAt(vec4 ls){vec3 p=ls.xyz/ls.w*.5+.5;if(p.x<0.||p.y<0.||p.x>1.||p.y>1.||p.z>1.)return 1.;
  vec2 t=1./vec2(textureSize(uSh,0));float s=0.;
  for(int x=-2;x<=2;x++)for(int y=-2;y<=2;y++)s+=texture(uSh,vec3(p.xy+vec2(x,y)*t*2.2,p.z-.0007));return s/25.;}`;
const VS_OBJ=`#version 300 es
in vec3 aPos;in vec3 aNrm;in vec3 aCol;in float aMat;in float aPid;in float aGrp;
uniform mat4 uVP;uniform mat4 uLight;uniform mat4 uG[16];
out vec3 vPos;out vec3 vNrm;out vec3 vCol;out float vMat;flat out int vPid;out vec4 vLS;
void main(){mat4 G=uG[int(aGrp+.5)];vec4 w=G*vec4(aPos,1.);vPos=w.xyz;vNrm=mat3(G)*aNrm;vCol=aCol;vMat=aMat;vPid=int(aPid+.5);
  vLS=uLight*vec4(w.xyz+normalize(vNrm)*.6,1.);gl_Position=uVP*w;}`;
const FS_OBJ=`#version 300 es
precision highp float;precision highp sampler2DShadow;
in vec3 vPos;in vec3 vNrm;in vec3 vCol;in float vMat;flat in int vPid;in vec4 vLS;
uniform sampler2DShadow uSh;uniform vec3 uCam;uniform vec3 uKey;uniform vec3 uFill;uniform int uSel;uniform int uHov;
out vec4 o;${SHADOW_GLSL}
vec3 aces(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
void main(){vec3 N=normalize(vNrm),V=normalize(uCam-vPos);float m=vMat;
  vec3 base=pow(vCol,vec3(2.2)),SC=pow(vec3(.94,.70,.16),vec3(2.2));
  bool sel=vPid>0&&vPid==uSel,hov=vPid>0&&vPid==uHov;
  if(sel)base=mix(base,SC,.42);else if(hov)base=mix(base,SC,.2);
  float sh=shadowAt(vLS);
  vec3 sky=vec3(.80,.86,.95),gnd=vec3(.45,.42,.40);
  vec3 amb=mix(gnd,sky,N.y*.5+.5)*.62;
  float ao=mix(.62,1.,smoothstep(0.,28.,vPos.y));
  float kd=max(dot(N,uKey),0.),kf=max(dot(N,uFill),0.);
  float nh=max(dot(N,normalize(uKey+V)),0.);
  float spec=mix(.07*pow(nh,28.),1.1*pow(nh,120.),m);
  float fr=pow(1.-max(dot(N,V),0.),4.);
  vec3 R=reflect(-V,N),env=mix(gnd,sky,smoothstep(-.3,.7,R.y));
  vec3 c=base*(1.-.5*m)*(amb*ao+vec3(1.,.96,.9)*1.2*kd*sh+vec3(.55,.65,.8)*.38*kf);
  c+=m*base*env*.55*ao+m*env*.05;
  c+=vec3(1.,.97,.92)*spec*sh;
  c+=fr*(sel?SC*.9:sky*.12);
  o=vec4(pow(aces(c*1.1),vec3(1./2.2)),1.);}`;
const VS_GND=`#version 300 es
in vec3 aPos;uniform mat4 uVP;uniform mat4 uLight;out vec3 vPos;out vec4 vLS;
void main(){vPos=aPos;vLS=uLight*vec4(aPos,1.);gl_Position=uVP*vec4(aPos,1.);}`;
const FS_GND=`#version 300 es
precision highp float;precision highp sampler2DShadow;
in vec3 vPos;in vec4 vLS;uniform sampler2DShadow uSh;uniform vec4 uBlob[8];out vec4 o;${SHADOW_GLSL}
void main(){vec2 q=vPos.xz;float r=length((q-vec2(-30.,-40.))*vec2(1.,1.3));float a=1.-smoothstep(300.,640.,r);
  vec2 c=q/50.;vec2 gd=abs(fract(c-.5)-.5)/fwidth(c);float line=(1.-min(min(gd.x,gd.y),1.))*.45;
  float ao=1.;for(int i=0;i<8;i++){vec2 d=(q-uBlob[i].xy)/max(uBlob[i].zw,vec2(1.));ao*=1.-.30*exp(-dot(d,d)*1.7)*step(1.,uBlob[i].z);}
  float sh=shadowAt(vLS);vec3 col=vec3(.945,.952,.962)*(.72+.28*sh)*ao;col=mix(col,vec3(.70,.74,.78),line*a);
  o=vec4(col*a,a);}`;
const VS_SH=`#version 300 es
in vec3 aPos;in float aGrp;uniform mat4 uLight;uniform mat4 uG[16];
void main(){gl_Position=uLight*(uG[int(aGrp+.5)]*vec4(aPos,1.));}`;
const FS_SH=`#version 300 es
precision mediump float;out vec4 o;void main(){o=vec4(1.);}`;
const VS_PICK=`#version 300 es
in vec3 aPos;in float aPid;in float aGrp;uniform mat4 uVP;uniform mat4 uG[16];flat out int vPid;
void main(){vPid=int(aPid+.5);gl_Position=uVP*(uG[int(aGrp+.5)]*vec4(aPos,1.));}`;
const FS_PICK=`#version 300 es
precision mediump float;flat in int vPid;out vec4 o;void main(){o=vec4(float(vPid)/255.,0.,0.,1.);}`;

function initGL(gl){
  const ATTR=['aPos','aNrm','aCol','aMat','aPid','aGrp'];
  const shd=(t,src)=>{const s=gl.createShader(t);gl.shaderSource(s,src);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw new Error(gl.getShaderInfoLog(s));return s};
  const prog=(vs,fs)=>{const p=gl.createProgram();gl.attachShader(p,shd(gl.VERTEX_SHADER,vs));gl.attachShader(p,shd(gl.FRAGMENT_SHADER,fs));
    ATTR.forEach((n,i)=>gl.bindAttribLocation(p,i,n));gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw new Error(gl.getProgramInfoLog(p));
    const u={};const k=gl.getProgramParameter(p,gl.ACTIVE_UNIFORMS);for(let i=0;i<k;i++){const nm=gl.getActiveUniform(p,i).name.replace(/\[0\]$/,'');u[nm]=gl.getUniformLocation(p,nm)}return {p,u}};
  const P={obj:prog(VS_OBJ,FS_OBJ),gnd:prog(VS_GND,FS_GND),sh:prog(VS_SH,FS_SH),pick:prog(VS_PICK,FS_PICK)};
  const data=new Float32Array(VB),count=data.length/12;
  const vao=gl.createVertexArray();gl.bindVertexArray(vao);gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,data,gl.STATIC_DRAW);
  [[0,3,0],[1,3,12],[2,3,24],[3,1,36],[4,1,40],[5,1,44]].forEach(([i,s,o])=>{gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,s,gl.FLOAT,false,48,o)});
  const gvao=gl.createVertexArray();gl.bindVertexArray(gvao);gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());
  const E=1400;gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-E,0,-E,E,0,-E,-E,0,E,E,0,E]),gl.STATIC_DRAW);gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,3,gl.FLOAT,false,12,0);
  gl.bindVertexArray(null);
  const SS=2048,stex=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,stex);gl.texStorage2D(gl.TEXTURE_2D,1,gl.DEPTH_COMPONENT24,SS,SS);
  for(const [k,v] of [[gl.TEXTURE_MIN_FILTER,gl.LINEAR],[gl.TEXTURE_MAG_FILTER,gl.LINEAR],[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE],
    [gl.TEXTURE_COMPARE_MODE,gl.COMPARE_REF_TO_TEXTURE],[gl.TEXTURE_COMPARE_FUNC,gl.LEQUAL]])gl.texParameteri(gl.TEXTURE_2D,k,v);
  const sfb=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,sfb);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.TEXTURE_2D,stex,0);
  gl.drawBuffers([gl.NONE]);gl.readBuffer(gl.NONE);
  if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw new Error('shadow fbo');
  gl.bindFramebuffer(gl.FRAMEBUFFER,null);
  const blobs=new Float32Array(32);SHADOWS.slice(0,8).forEach(([x,z,rx,rz],i)=>blobs.set([x,z,rx*0.95,rz*0.95],i*4));
  const G=new Float32Array(16*16);let pfb=null,pw=0,ph=0,shadowT=null;
  const setG=mats=>{for(let i=0;i<16;i++){const M=mats[i]||ID,R=M.R,t=M.t;G.set([R[0][0],R[1][0],R[2][0],0,R[0][1],R[1][1],R[2][1],0,R[0][2],R[1][2],R[2][2],0,t[0],t[1],t[2],1],i*16)}};
  function pickFB(){const w=cv.width,h=cv.height;if(pfb&&pw===w&&ph===h)return pfb;pw=w;ph=h;
    if(!pfb){pfb={fb:gl.createFramebuffer(),c:gl.createRenderbuffer(),d:gl.createRenderbuffer()}}
    gl.bindRenderbuffer(gl.RENDERBUFFER,pfb.c);gl.renderbufferStorage(gl.RENDERBUFFER,gl.RGBA8,w,h);
    gl.bindRenderbuffer(gl.RENDERBUFFER,pfb.d);gl.renderbufferStorage(gl.RENDERBUFFER,gl.DEPTH_COMPONENT24,w,h);
    gl.bindFramebuffer(gl.FRAMEBUFFER,pfb.fb);gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.RENDERBUFFER,pfb.c);
    gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.RENDERBUFFER,pfb.d);return pfb}
  return {
    render(cam,mats,t){setG(mats);const VP=camVP(cam);gl.enable(gl.DEPTH_TEST);gl.disable(gl.CULL_FACE);
      if(shadowT!==t){shadowT=t;gl.bindFramebuffer(gl.FRAMEBUFFER,sfb);gl.viewport(0,0,SS,SS);gl.clear(gl.DEPTH_BUFFER_BIT);
        gl.enable(gl.POLYGON_OFFSET_FILL);gl.polygonOffset(2,3);gl.useProgram(P.sh.p);gl.uniformMatrix4fv(P.sh.u.uLight,false,LIGHT);gl.uniformMatrix4fv(P.sh.u.uG,false,G);
        gl.bindVertexArray(vao);gl.drawArrays(gl.TRIANGLES,0,count);gl.disable(gl.POLYGON_OFFSET_FILL)}
      gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.viewport(0,0,cv.width,cv.height);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
      gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,stex);
      const o=P.obj;gl.useProgram(o.p);gl.uniformMatrix4fv(o.u.uVP,false,VP);gl.uniformMatrix4fv(o.u.uLight,false,LIGHT);gl.uniformMatrix4fv(o.u.uG,false,G);
      gl.uniform1i(o.u.uSh,0);gl.uniform3fv(o.u.uCam,cam.C);gl.uniform3fv(o.u.uKey,KEY);gl.uniform3fv(o.u.uFill,FILL);
      gl.uniform1i(o.u.uSel,PKEY.indexOf(selected));gl.uniform1i(o.u.uHov,hover?PKEY.indexOf(hover):-1);
      gl.disable(gl.BLEND);gl.bindVertexArray(vao);gl.drawArrays(gl.TRIANGLES,0,count);
      const q=P.gnd;gl.useProgram(q.p);gl.uniformMatrix4fv(q.u.uVP,false,VP);gl.uniformMatrix4fv(q.u.uLight,false,LIGHT);gl.uniform1i(q.u.uSh,0);gl.uniform4fv(q.u.uBlob,blobs);
      gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);gl.depthMask(false);gl.bindVertexArray(gvao);gl.drawArrays(gl.TRIANGLE_STRIP,0,4);
      gl.depthMask(true);gl.disable(gl.BLEND);gl.bindVertexArray(null)},
    pick(x,y,cam,mats){setG(mats);const f=pickFB(),px=Math.floor(x*dpr),py=Math.floor((H-y)*dpr);if(px<0||py<0||px>=cv.width||py>=cv.height)return null;
      gl.bindFramebuffer(gl.FRAMEBUFFER,f.fb);gl.viewport(0,0,cv.width,cv.height);gl.enable(gl.SCISSOR_TEST);gl.scissor(px,py,1,1);
      gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.enable(gl.DEPTH_TEST);
      const k=P.pick;gl.useProgram(k.p);gl.uniformMatrix4fv(k.u.uVP,false,camVP(cam));gl.uniformMatrix4fv(k.u.uG,false,G);
      gl.bindVertexArray(vao);gl.drawArrays(gl.TRIANGLES,0,count);const px4=new Uint8Array(4);gl.readPixels(px,py,1,1,gl.RGBA,gl.UNSIGNED_BYTE,px4);
      gl.disable(gl.SCISSOR_TEST);gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.bindVertexArray(null);const id=px4[0];return id>0&&id<PKEY.length?PKEY[id]:null}};
}
let R3=null;
function useCanvas2D(){if(R3||g===null){const n=document.createElement('canvas');n.id='cv';cv.replaceWith(n);cv=n}R3=null;g=cv.getContext('2d');stage.dataset.renderer='canvas2d'}
try{const gl=cv.getContext('webgl2',{antialias:true,alpha:true,premultipliedAlpha:true});
  if(gl){R3=initGL(gl);stage.dataset.renderer='webgl';
    cv.addEventListener('webglcontextlost',e=>{e.preventDefault();useCanvas2D();resize()})}}catch(err){R3=null}
if(!R3)useCanvas2D();

/* ---------- canvas 2D 대체 렌더러(C49) ---------- */
const L1=norm3([-0.45,0.85,0.55]),L2=norm3([0.7,0.25,-0.5]),SEL=[240,180,41];
const mix=(a,b,t)=>[a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,a[2]+(b[2]-a[2])*t];
const rgb=(c,k)=>`rgb(${Math.min(255,c[0]*k)|0},${Math.min(255,c[1]*k)|0},${Math.min(255,c[2]*k)|0})`;
function poly(pts){g.beginPath();g.moveTo(pts[0][0],pts[0][1]);for(let i=1;i<pts.length;i++)g.lineTo(pts[i][0],pts[i][1]);g.closePath()}
function draw2D(cam,mats){g.setTransform(dpr,0,0,dpr,0,0);
  const bg=g.createLinearGradient(0,0,0,H);bg.addColorStop(0,'#f7f9fb');bg.addColorStop(1,'#dde3ea');g.fillStyle=bg;g.fillRect(0,0,W,H);
  g.lineWidth=1;for(let i=-400;i<=400;i+=50){for(const [a,b] of [[[i,0,-400],[i,0,400]],[[-400,0,i],[400,0,i]]]){
    const A=proj(cam,a),B=proj(cam,b);if(!A||!B)continue;g.strokeStyle=i===0?'#bcc6d1':'#cfd6de';g.beginPath();g.moveTo(A[0],A[1]);g.lineTo(B[0],B[1]);g.stroke()}}
  for(const [x,z,rx,rz] of SHADOWS)for(const k of [1.15,0.85]){const pts=[];for(let i=0;i<28;i++){const a=i/28*Math.PI*2;const q=proj(cam,[x+rx*k*Math.cos(a),0.3,z+rz*k*Math.sin(a)]);if(!q){pts.length=0;break}pts.push(q)}
    if(pts.length){g.fillStyle='rgba(31,41,51,0.07)';poly(pts);g.fill()}}
  const list=[];for(const f of FACES){const M=f.grp?mats[f.grp]:null;const pts=M?f.pts.map(p=>ap(M,p)):f.pts,n=M?ap3(M.R,f.n):f.n,cen=M?ap(M,f.cen):f.cen;
    if(dot3(n,sub3(cam.C,cen))<=0)continue;const sp=[];let zs=0,ok=true;
    for(const p of pts){const q=proj(cam,p);if(!q){ok=false;break}sp.push(q);zs+=q[2]}if(ok)list.push({f,n,sp,z:zs/sp.length})}
  list.sort((a,b)=>b.z-a.z);
  for(const {f,n,sp} of list){const k=0.5+0.5*Math.max(0,dot3(n,L1))+0.16*Math.max(0,dot3(n,L2));
    let c=f.col;if(f.part===selected)c=mix(c,SEL,0.5);else if(f.part===hover)c=mix(c,SEL,0.22);
    const fill=rgb(c,k);poly(sp);g.fillStyle=fill;g.fill();g.lineWidth=0.7;
    g.strokeStyle=f.part===selected?'rgba(150,100,0,0.28)':fill;g.stroke()}
  drawn=list}

/* ---------- 그리기(필요할 때만; '동작 보기' 켰을 때만 연속) ---------- */
const tags={};
for(const p of DATA){const t=document.createElement('div');t.className='tag';t.dataset.part=p.key;t.textContent=LABEL[p.key]||p.name;
  t.addEventListener('pointerdown',e=>e.stopPropagation());t.addEventListener('click',e=>{e.stopPropagation();select(p.key)});stage.appendChild(t);tags[p.key]=t}
const ctxTag=document.createElement('div');ctxTag.className='ctx-tag';ctxTag.textContent='수술대(참고)';stage.appendChild(ctxTag);
const running=()=>motion&&visible&&!document.hidden;
function draw(){raf=0;
  if(running()){const now=performance.now();if(lastTs)animT+=Math.min(0.05,(now-lastTs)/1000);lastTs=now}else lastTs=0;
  const cam=camera(),mats=groupMats(animT);
  if(R3)R3.render(cam,mats,animT);else draw2D(cam,mats);
  og.setTransform(dpr,0,0,dpr,0,0);og.clearRect(0,0,W,H);
  for(const [k,t] of Object.entries(tags)){const q=proj(cam,ANCHOR[k]);if(!q){t.style.display='none';continue}t.style.display='';
    const [ox,oy]=TAGOFF[k];const hw=t.offsetWidth/2+6,hh=t.offsetHeight/2+6;
    const tx=Math.max(hw,Math.min(W-hw-44,q[0]+ox)),ty=Math.max(hh+24,Math.min(H-hh-34,q[1]+oy));t.style.transform=`translate(${tx}px,${ty}px) translate(-50%,-50%)`;
    og.strokeStyle=k===selected?'#b7791f':'#7b8794';og.lineWidth=1;og.beginPath();og.moveTo(q[0],q[1]);og.lineTo(tx,ty);og.stroke();
    og.fillStyle=og.strokeStyle;og.beginPath();og.arc(q[0],q[1],2.6,0,Math.PI*2);og.fill()}
  const qc=proj(cam,[60,98,40]);if(qc){ctxTag.style.display='';ctxTag.style.transform=`translate(${qc[0]}px,${qc[1]}px) translate(-50%,-50%)`}else ctxTag.style.display='none';
  stage.dataset.view=`${yaw.toFixed(3)},${pitch.toFixed(3)},${zoom.toFixed(3)}`;
  const d=sub3(goal,tgt);if(Math.hypot(...d)>0.5){tgt=add3(tgt,mul3(d,0.15));req()}
  if(running())req()}
const req=()=>{if(!raf)raf=requestAnimationFrame(draw)};
function resize(){dpr=Math.min(2,window.devicePixelRatio||1);W=stage.clientWidth;H=stage.clientHeight;
  for(const c of [cv,ov]){c.width=Math.round(W*dpr);c.height=Math.round(H*dpr)}draw()}
new ResizeObserver(resize).observe(stage);
new IntersectionObserver(es=>{visible=es[es.length-1].isIntersecting;if(visible)req()}).observe(stage);
document.addEventListener('visibilitychange',()=>{if(!document.hidden)req()});

/* ---------- 누르기·끌기·두 손가락 ---------- */
function inPoly(x,y,pts){let c=false;for(let i=0,j=pts.length-1;i<pts.length;j=i++){const a=pts[i],b=pts[j];
  if((a[1]>y)!==(b[1]>y)&&x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0])c=!c}return c}
function pick(e){const r=stage.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top;
  if(R3){const p=R3.pick(x,y,camera(),groupMats(animT));if(!running())req();return p}
  for(let i=drawn.length-1;i>=0;i--){if(inPoly(x,y,drawn[i].sp)){const p=drawn[i].f.part;return p==='ctx'?null:p}}return null}
const ptrs=new Map();let drag=null,pinch=null;
const clampZ=z=>Math.max(0.55,Math.min(2.6,z)), clampP=p=>Math.max(0.15,Math.min(1.35,p));
const two=()=>{const [a,b]=[...ptrs.values()];return {d:Math.hypot(b.x-a.x,b.y-a.y)||1,ang:Math.atan2(b.y-a.y,b.x-a.x),my:(a.y+b.y)/2}};
stage.addEventListener('pointerdown',e=>{if(e.target.closest('.ctrl,.mot'))return;ptrs.set(e.pointerId,{x:e.clientX,y:e.clientY});
  try{stage.setPointerCapture(e.pointerId)}catch(_){}
  if(ptrs.size===1){drag={x:e.clientX,y:e.clientY,yaw,pitch,moved:false};pinch=null}
  else if(ptrs.size===2){drag=null;pinch={...two(),zoom,yaw,pitch}}});
stage.addEventListener('pointermove',e=>{if(ptrs.has(e.pointerId))ptrs.set(e.pointerId,{x:e.clientX,y:e.clientY});
  if(pinch&&ptrs.size>=2){const n=two();let da=n.ang-pinch.ang;if(da>Math.PI)da-=2*Math.PI;if(da<-Math.PI)da+=2*Math.PI;
    zoom=clampZ(pinch.zoom*n.d/pinch.d);yaw=pinch.yaw-da;pitch=clampP(pinch.pitch+(n.my-pinch.my)*0.006);req();return}
  if(drag){const dx=e.clientX-drag.x,dy=e.clientY-drag.y;if(Math.abs(dx)+Math.abs(dy)>3){drag.moved=true;stage.classList.add('dragging')}
    yaw=drag.yaw-dx*0.008;pitch=clampP(drag.pitch+dy*0.006);req();return}
  if(e.pointerType==='mouse'){const h=pick(e);if(h!==hover){hover=h;stage.classList.toggle('hover',!!h);req()}}});
function endPtr(e,cancel){const had=ptrs.delete(e.pointerId);
  if(pinch){if(ptrs.size<2)pinch=null;drag=null}
  else if(had&&drag&&!drag.moved&&!cancel){const p=pick(e);if(p)select(p)}
  if(!ptrs.size){drag=null;stage.classList.remove('dragging')}}
stage.addEventListener('pointerup',e=>endPtr(e,false));
stage.addEventListener('pointercancel',e=>endPtr(e,true));
stage.addEventListener('pointerleave',e=>{if(e.pointerType==='mouse'&&!drag&&hover){hover=null;stage.classList.remove('hover');req()}});
stage.addEventListener('wheel',e=>{e.preventDefault();zoom=clampZ(zoom*(e.deltaY<0?1.08:0.93));req()},{passive:false});
document.getElementById('zin').addEventListener('click',()=>{zoom=clampZ(zoom*1.2);req()});
document.getElementById('zout').addEventListener('click',()=>{zoom=clampZ(zoom/1.2);req()});
document.getElementById('reset').addEventListener('click',()=>{yaw=DEF.yaw;pitch=DEF.pitch;zoom=DEF.zoom;goal=HOME.slice();req()});
const mbtn=document.getElementById('motion');document.getElementById('mnote').textContent=L.motionNote;
mbtn.addEventListener('click',()=>{motion=!motion;mbtn.setAttribute('aria-pressed',String(motion));mbtn.textContent=motion?'■ 동작 멈춤':'▶ 동작 보기';
  stage.classList.toggle('moving',motion);stage.dataset.motion=motion?'on':'off';req()});
stage.dataset.motion='off';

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
