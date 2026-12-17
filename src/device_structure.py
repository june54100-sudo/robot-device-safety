"""C45 (D-075): 기기 구조 — NAY 수술로봇 일반 구성 5부위의 역할(FDA 510(k) 원문)과 부위 키워드 → 보고 연결.

3D는 외부 라이브러리 없이 CSS 3D 변환으로 그린 단순 도형 개념도이며 특정 제품 외관을 본뜨지 않는다.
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
    """CSS 3D 개념도 + 부위 정보 칸. 데이터는 JSON으로 넣고 화면 글자는 JS에서 textContent로 넣는다."""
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
.stage{flex:1 1 520px;min-width:320px;height:460px;position:relative;border:1px solid var(--line);border-radius:10px;
  background:linear-gradient(#f5f7fa,#e4e7eb);overflow:hidden;perspective:1100px;cursor:grab;touch-action:none}
.stage:active{cursor:grabbing}
.badge{position:absolute;left:10px;top:8px;font-size:12px;color:var(--muted);background:#ffffffcc;padding:2px 8px;border-radius:6px;z-index:5}
.hint{position:absolute;right:10px;bottom:8px;font-size:12px;color:var(--muted);z-index:5}
.world{position:absolute;left:50%;top:62%;transform-style:preserve-3d}
.cub{position:absolute;transform-style:preserve-3d}
.f{position:absolute;left:0;top:0;backface-visibility:visible;border:1px solid #0000001f}
.part{cursor:pointer}
.part.sel .f{outline:2px solid var(--sel);outline-offset:-2px}
.floor{position:absolute;width:900px;height:620px;left:-450px;top:-310px;transform:rotateX(90deg);
  background:repeating-linear-gradient(0deg,#cbd2d9 0 1px,transparent 1px 40px),repeating-linear-gradient(90deg,#cbd2d9 0 1px,transparent 1px 40px),#eef1f4}
.tag{position:absolute;transform-style:preserve-3d;white-space:nowrap;font-size:13px;font-weight:600;background:#fff;
  border:1px solid var(--line);border-radius:6px;padding:2px 6px;cursor:pointer}
.tag.sel{border-color:var(--sel);background:#fff8e1}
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
    <div class="badge">개념도 · 실제 제품 형상 아님</div>
    <div class="hint">끌어서 돌리기 · 휠로 확대/축소 · 부위를 누르면 설명</div>
    <div class="world" id="world"><div class="floor"></div></div>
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
const world = document.getElementById('world');
const groups = {};
function shade(hex, k){const n=parseInt(hex.slice(1),16);let r=(n>>16)&255,g=(n>>8)&255,b=n&255;
  r=Math.min(255,Math.round(r*k));g=Math.min(255,Math.round(g*k));b=Math.min(255,Math.round(b*k));return `rgb(${r},${g},${b})`}
// x: 좌우, y: 바닥에서 위로(+), z: 앞으로(+). w·h·d = 폭·높이·깊이
function box(part, x, y, z, w, h, d, color){
  const c=document.createElement('div'); c.className='cub';
  c.style.transform=`translate3d(${x}px,${-y-h/2}px,${z}px)`;
  const faces=[[w,h,`translateZ(${d/2}px)`,1.0],[w,h,`rotateY(180deg) translateZ(${d/2}px)`,0.8],
    [d,h,`rotateY(90deg) translateZ(${w/2}px)`,0.86],[d,h,`rotateY(-90deg) translateZ(${w/2}px)`,0.9],
    [w,d,`rotateX(90deg) translateZ(${h/2}px)`,1.15],[w,d,`rotateX(-90deg) translateZ(${h/2}px)`,0.7]];
  for(const [fw,fh,t,k] of faces){const f=document.createElement('div');f.className='f';
    f.style.width=fw+'px';f.style.height=fh+'px';f.style.marginLeft=(-fw/2)+'px';f.style.marginTop=(-fh/2)+'px';
    f.style.transform=t;f.style.background=shade(color,k);c.appendChild(f)}
  group(part).appendChild(c);
}
function group(part){if(!groups[part]){const g=document.createElement('div');g.className='cub part';g.dataset.part=part;
  g.addEventListener('click',e=>{e.stopPropagation();select(part)});world.appendChild(g);groups[part]=g}return groups[part]}
function tag(part, text, x, y, z){const t=document.createElement('div');t.className='tag';t.dataset.part=part;t.textContent=text;
  t.style.transform=`translate3d(${x}px,${-y}px,${z}px) translate(-50%,-50%)`;t.addEventListener('click',e=>{e.stopPropagation();select(part)});
  world.appendChild(t)}
// 수술자 콘솔 (왼쪽)
box('console',-300,0,0,130,30,110,'#6b7c93'); box('console',-300,30,-10,120,110,80,'#9aa5b1');
box('console',-300,140,20,110,36,90,'#52606d'); box('console',-335,105,55,26,10,26,'#3e4c59'); box('console',-265,105,55,26,10,26,'#3e4c59');
box('console',-320,0,75,30,8,22,'#323f4b'); box('console',-280,0,75,30,8,22,'#323f4b');
// 환자 카트 (가운데): 바닥·기둥·붐
box('patient_cart',0,0,-40,150,34,120,'#7b8794'); box('patient_cart',0,34,-60,44,230,44,'#cbd2d9'); box('patient_cart',0,264,-10,52,26,150,'#9aa5b1');
box('patient_cart',0,232,60,34,34,34,'#9aa5b1');
// 기구 (환자 카트 팔 끝의 막대)
box('instrument',-40,120,70,8,110,8,'#829ab1'); box('instrument',40,120,70,8,110,8,'#829ab1'); box('instrument',0,100,100,8,120,8,'#829ab1');
box('instrument',-40,110,70,14,12,14,'#486581'); box('instrument',40,110,70,14,12,14,'#486581');
box('patient_cart',-40,230,70,14,26,14,'#cbd2d9'); box('patient_cart',40,230,70,14,26,14,'#cbd2d9');
// 내시경 (가운데 앞 막대)
box('endoscope',0,140,40,12,92,12,'#243b53'); box('endoscope',0,128,40,20,14,20,'#102a43');
// 비전 카트 (오른쪽)
box('vision_cart',290,0,0,100,24,80,'#7b8794'); box('vision_cart',290,24,0,86,180,66,'#bcccdc'); box('vision_cart',290,204,6,96,62,8,'#1f2933');
tag('console','수술자 콘솔',-300,200,40); tag('patient_cart','환자 카트',0,310,-10); tag('vision_cart','비전 카트',290,290,6);
tag('endoscope','내시경',60,175,40); tag('instrument','수술 기구',-80,80,70);
let rx=-18, ry=-28, zoom=0.85;
function render(){world.style.transform=`translateZ(-200px) scale(${zoom}) rotateX(${rx}deg) rotateY(${ry}deg)`}
render();
const stage=document.getElementById('stage'); let drag=null;
stage.addEventListener('pointerdown',e=>{drag={x:e.clientX,y:e.clientY,rx,ry,moved:false}});
window.addEventListener('pointermove',e=>{if(!drag)return;const dx=e.clientX-drag.x,dy=e.clientY-drag.y;
  if(Math.abs(dx)+Math.abs(dy)>3)drag.moved=true;ry=drag.ry+dx*0.4;rx=Math.max(-70,Math.min(10,drag.rx-dy*0.3));render()});
window.addEventListener('pointerup',()=>{drag=null});
stage.addEventListener('wheel',e=>{e.preventDefault();zoom=Math.max(0.5,Math.min(1.6,zoom*(e.deltaY<0?1.08:0.93)));render()},{passive:false});
function el(tag, text, cls){const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e}
const btns=document.getElementById('btns');
for(const p of DATA){const b=el('button',p.name);b.dataset.part=p.key;b.addEventListener('click',()=>select(p.key));btns.appendChild(b)}
function select(key){selected=key;
  for(const [k,g] of Object.entries(groups))g.classList.toggle('sel',k===key);
  document.querySelectorAll('.tag').forEach(t=>t.classList.toggle('sel',t.dataset.part===key));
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
}
select(selected);
</script></body></html>"""
