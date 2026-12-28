#!/usr/bin/env python3
"""공개 백테스트 비교판(backtest-board.html)을 data/backtest-board.json 으로 만듭니다.

자료는 AutobotEx 저장소의 DEV_PublicBacktestBoard_20261219/update.py 가 매월 만듭니다(「깃허브 공개 백테스트 업데이트」).
이 스크립트는 그 JSON 을 읽어 페이지와 sitemap 날짜만 갱신합니다. 계산 코드는 이 저장소에 없습니다.

    python3 tools/build_backtest_board.py
"""

from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build_strategies as BS  # noqa: E402  (머리말 · 메뉴 · 바닥글을 같은 틀로 씀)

DATA_FILE = ROOT / "data" / "backtest-board.json"
PAGE_FILE = ROOT / "backtest-board.html"
SITEMAP_FILE = ROOT / "sitemap.xml"
URL = "https://zacra.github.io/backtest-board.html"
TITLE = "게만아 전략 백테스트 비교판 (매월 갱신) | 연복리·MDD·칼마 지수"
DESC = ("게만아 패키지 대표 전략과 슈퍼 이동평균 자산배분 예시 포트폴리오를 같은 기간·같은 비용으로 매월 다시 백테스트해 "
        "연복리, 최대 낙폭(MDD), 칼마 지수와 수익·낙폭 그래프를 나란히 비교합니다. SPY 단순 보유와도 비교합니다.")
OG_TITLE = "게만아 전략 백테스트 비교판 (매월 갱신)"
OG_DESC = "같은 기간·같은 비용으로 매월 다시 계산한 게만아 전략들의 연복리·MDD·칼마 지수와 그래프."

esc = BS.esc
# 전략별 검증 보고서 목록(AutobotEx 검증기의 `web --site` 가 더함). 비교판 목록과는 따로다
_VR = ROOT / "data" / "verify-reports.json"
REPORTS = json.loads(_VR.read_text(encoding="utf-8")) if _VR.exists() else []


def verify_section() -> str:
    if not REPORTS:
        return ""
    cards = "".join(
        f'<article class="card"><p class="eyebrow">패키지 {esc(r["num"])}번</p><h3><a href="{esc(r["url"])}">{esc(r["title"])}</a></h3>'
        f'<p>{esc(r["summary"])}</p><p class="muted small-note">자료 기준일 {kdate(r["end"])}</p></article>' for r in REPORTS)
    return (f'<section id="verify"><h2>전략 검증 보고서</h2>\n<p>전략을 하나씩 골라 비용을 올리고, 매매를 놓치고, 설정값을 흔들며 불리한 조건에서 다시 계산했습니다. '
            f'위 비교판과 기간·조건이 다릅니다.</p>\n<div class="grid cards two">{cards}</div>\n</section>\n\n')


def pct(v: float, sign: bool = False) -> str:
    return ("%+.1f%%" if sign else "%.1f%%") % v


def kdate(d: str) -> str:
    y, m, dd = d.split("-")
    return f"{y}.{m}.{dd}"


def row_pkg(x: dict) -> str:
    num = x["num"]
    badge = f'<span class="strat-no">{esc(num)}</span>' if num else ""
    name = esc(x["title"])
    if x.get("link"):
        ext = x["link"].startswith("http")
        name = f'<a href="{esc(x["link"])}"' + (' target="_blank" rel="noopener noreferrer"' if ext else "") + f">{name}</a>"
    for r in REPORTS:
        if num and num in r.get("nums", [r["num"]]):
            name += f'<br/><small><a href="{esc(r["url"])}">검증 보고서 보기</a></small>'
    cal = x["calmar"]
    calcls = ' class="bb-good"' if cal >= 1 else ""
    extra = ""
    if x.get("mdd_intraday") is not None and x["mdd_intraday"] < x["mdd"] - 0.05:
        extra = f'<br/><small class="muted">15분봉 기준 {pct(x["mdd_intraday"])}</small>'
    return (f'<tr><th scope="row">{badge}{name}</th><td data-label="대상">{esc(x["market"])}</td>'
            f'<td data-label="연복리" class="bb-up">{pct(x["cagr"])}</td>'
            f'<td data-label="MDD" class="bb-down">{pct(x["mdd"])}{extra}</td>'
            f'<td data-label="칼마"{calcls}><b>{cal:.2f}</b></td>'
            f'<td data-label="기간 누적">{pct(x["total"], True)}</td>'
            f'<td data-label="매매 비용">{esc(x["cost"])}</td></tr>')


def table(rows: list[dict], tid: str) -> str:
    head = ('<thead><tr><th>전략</th><th>대상</th><th>연복리</th><th>MDD</th><th>칼마</th>'
            '<th>기간 누적</th><th>매매 비용</th></tr></thead>')
    body = "".join(row_pkg(x) for x in rows)
    return f'<div class="table-wrap bb-table" id="{tid}"><table>{head}<tbody>{body}</tbody></table></div>'


def sma_cards(rows: list[dict]) -> str:
    out = []
    for x in rows:
        port = " · ".join(f'{esc(p["name"])}' + (f' <small>({esc(p["code"])})</small>' if p["name"] != p["code"] else "")
                          for p in x.get("portfolio", []))
        out.append(f'<article class="card bb-port"><h3>{esc(x["title"])}</h3><p class="bb-port-list">{port}</p></article>')
    return '<div class="grid cards bb-ports">' + "".join(out) + "</div>"


def listing_block(rows: list[dict], start: str, stages: dict) -> str:
    lines = []
    for x in rows:
        for n in x.get("listing_notes", []):
            parts = []
            if n["listed_in_window"]:
                parts.append(f'{kdate(n["first"])} 상장(기간 시작 뒤)')
            else:
                parts.append(f'{kdate(n["first"])} 상장')
            if n.get("fast_opt") and n["fast_opt"] > start:
                parts.append(f'빠른 이평 최적화 {kdate(n["fast_opt"])}부터')
            if n.get("slow_opt") and n["slow_opt"] > start:
                parts.append(f'느린 이평 최적화 {kdate(n["slow_opt"])}부터')
            elif n.get("slow_opt") is None:
                parts.append("느린 이평 최적화는 아직(상장 1,000거래일 전)")
            lines.append(f'<li><b>{esc(x["title"])}</b> · {esc(n["name"])} ({esc(n["code"])}): ' + ", ".join(parts) + "</li>")
    if not lines:
        return ""
    w = stages.get("weights", [])
    wtxt = ", ".join(f"{a}거래일 {int(b * 100)}%" for a, b in w)
    return (f'<div class="notice" id="young"><h3 style="margin-top:0">상장한 지 얼마 안 된 ETF는 이렇게 다룹니다</h3>'
            f'<p>슈퍼 이동평균 V3는 상장 기간이 짧은 종목을 바로 100% 넣지 않습니다. 상장 {stages.get("min", 60)}거래일이 지나야 편입하고, '
            f'비중은 {wtxt}로 늘립니다. 최적 이동평균은 과거 자료가 충분해야 고를 수 있어서, '
            f'빠른 이평은 {stages.get("fast_opt", 300)}거래일, 느린 이평은 {stages.get("slow_opt", 1000)}거래일이 쌓이기 전까지 '
            f'정해 둔 대체 이평(5·50일, 20·200일)으로 판단합니다.</p>'
            f'<p>그래서 아래 종목이 든 포트폴리오는 기간 앞부분에서 그 종목의 몫이 작거나 대체 이평으로 움직였습니다. '
            f'기간이 길수록 이 영향이 커지니 결과를 볼 때 함께 확인하세요.</p><ul>{"".join(lines)}</ul></div>')


STYLE = """<style>
.bb-up{color:#c2410c;font-weight:700}.bb-down{color:#1d4ed8;font-weight:700}.bb-good b{color:#b45309}
.bb-update{display:flex;flex-wrap:wrap;align-items:center;gap:10px 22px;background:#fff;border:2px solid var(--accent);border-radius:16px;padding:14px 18px;margin:18px 0 8px}
.bb-update .bb-month{font-size:1.25rem;font-weight:800;color:var(--accent);white-space:nowrap}
.bb-update .bb-month small{display:block;font-size:.75rem;font-weight:700;color:var(--muted);letter-spacing:.04em}
.bb-update dl{display:flex;flex-wrap:wrap;gap:6px 20px;margin:0}.bb-update dl div{min-width:120px}
.bb-update dt{font-size:.75rem;color:var(--muted);font-weight:700}.bb-update dd{margin:0;font-weight:800;font-size:.98rem}
.bb-live{background:#fff7ed;border:1px solid #fed7aa;border-radius:16px;padding:14px 18px;margin:12px 0 6px}.bb-live p{margin:0 0 8px}.bb-live .small-note{margin:0}
.bb-live-links{display:flex;flex-wrap:wrap;gap:8px}
.bb-tabs{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0 8px}
.bb-tab{border:1px solid var(--line);background:#fff;border-radius:10px;padding:8px 14px;font-weight:800;font-size:.95rem;cursor:pointer;color:#333}
.bb-tab[aria-selected="true"]{background:var(--brand);border-color:var(--brand);color:#fff}
.bb-chips{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0 12px}
.bb-chip{display:inline-flex;align-items:center;gap:6px;border:1px solid var(--line);background:#fff;border-radius:999px;padding:4px 11px;font-size:.82rem;font-weight:700;cursor:pointer;color:#9aa1ab}
.bb-chip i{width:10px;height:10px;border-radius:50%;display:inline-block;opacity:.35}
.bb-chip[hidden]{display:none}.bb-chip[aria-pressed="true"]{color:#222;border-color:#c9ced5}.bb-chip[aria-pressed="true"] i{opacity:1}
.bb-chart{position:relative;background:#fff;border:1px solid var(--line);border-radius:16px;padding:10px 8px 4px;margin:10px 0}
.bb-chart svg{display:block;width:100%;height:auto;touch-action:pan-y}.bb-chart h3{margin:4px 10px 0;font-size:1rem}
.bb-chart .bb-sub{margin:0 10px 4px;font-size:.82rem;color:var(--muted)}
.bb-tip{position:absolute;pointer-events:none;background:rgba(17,24,39,.94);color:#fff;border-radius:10px;padding:8px 10px;font-size:.78rem;line-height:1.45;min-width:170px;display:none;z-index:3}
.bb-tip b{display:block;font-size:.8rem;margin-bottom:3px}.bb-tip span{display:flex;justify-content:space-between;gap:12px}.bb-tip i{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:5px}
.bb-legend-table{margin:6px 0 4px}.bb-legend-table table{min-width:0}.bb-legend-table td,.bb-legend-table th{padding:8px 12px;font-size:.9rem;white-space:nowrap}
.bb-legend-table td:first-child{white-space:normal}.bb-dot{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:7px;vertical-align:0}
.bb-dash{display:inline-block;width:14px;border-top:2px dashed #6b7280;margin-right:6px;vertical-align:3px}
.bb-sum{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px;margin:18px 0}
.bb-sum article{background:#fff;border:1px solid var(--line);border-radius:14px;padding:14px 16px}
.bb-sum .bb-big{font-size:1.55rem;font-weight:800;line-height:1.2;margin:2px 0 6px}.bb-sum p{margin:0;font-size:.92rem;color:#3b414b}
.bb-sum .bb-k{font-size:.78rem;font-weight:800;color:var(--accent);letter-spacing:.03em}
.bb-calmar{background:var(--soft);border-radius:12px;padding:10px 14px;font-size:.92rem;margin:10px 0}
.bb-table table{min-width:760px}.bb-table th[scope="row"]{white-space:normal;width:auto;font-weight:700}
.bb-table td{white-space:nowrap}.bb-table th[scope="row"] a{color:var(--text)}
.bb-ports{grid-template-columns:repeat(auto-fit,minmax(230px,1fr))}.bb-port h3{margin:0 0 6px}
.bb-port-list{font-size:.9rem;color:var(--muted);margin:.2em 0 .6em}
.bb-meta{display:flex;flex-wrap:wrap;gap:8px;list-style:none;padding:0;margin:10px 0}.bb-meta li{background:var(--soft);border-radius:999px;padding:4px 12px;font-size:.85rem}
@media(max-width:640px){.bb-table table{min-width:0}.bb-table thead{display:none}.bb-table table,.bb-table tbody,.bb-table tr,.bb-table th,.bb-table td{display:block;width:100%}
.bb-table tr{border-bottom:1px solid var(--line);padding:10px 12px}.bb-table th,.bb-table td{border:0;padding:3px 0}
.bb-table td::before{content:attr(data-label) " ";font-size:.78rem;font-weight:700;color:var(--muted)}
.bb-legend-table td,.bb-legend-table th{padding:6px 6px;font-size:.8rem}.bb-update dl div{min-width:0}}
</style>"""

SCRIPT = r"""<script>
(function(){
var D=JSON.parse(document.getElementById('bb-data').textContent);
var COLORS=['#0f766e','#ea580c','#2563eb','#9333ea','#a16207','#06b6d4','#e11d48','#65a30d','#db2777','#1e3a8a','#7f1d1d','#c026d3','#15803d','#f59e0b','#64748b'];
var SCOL=['#1d4ed8','#b45309','#be185d','#16a34a'];
var items=D.items, on={}, byId={};
var ci=0,si=0;
items.forEach(function(x){x.color=x.group==='baseline'?'#4b5563':(x.group==='super'?SCOL[si++%SCOL.length]:COLORS[ci++%COLORS.length]);byId[x.id]=x;x.T=x.curve.map(function(p){return t(p[0]);});});
var PRESET={
  super:items.filter(function(x){return x.group==='super'||x.group==='baseline';}).map(function(x){return x.id;}),
  pkg:items.filter(function(x){return x.group==='package'||x.group==='baseline';}).map(function(x){return x.id;}),
  all:items.map(function(x){return x.id;})};
function label(x){return (x.num&&x.num!=='S'?x.num+'번 ':'')+x.title+(x.group==='super'?' (슈퍼 이동평균)':'');}
var chips=document.getElementById('bb-chips'),btn={};
items.forEach(function(x){
  var b=document.createElement('button');b.type='button';b.className='bb-chip';
  b.innerHTML='<i style="background:'+x.color+'"></i>'+label(x);
  b.onclick=function(){on[x.id]=!on[x.id];setTab(null);draw();};btn[x.id]=b;chips.appendChild(b);
});
var tabs=[].slice.call(document.querySelectorAll('.bb-tab'));
var cur='super';
function setTab(k){if(k)cur=k;tabs.forEach(function(a){a.setAttribute('aria-selected',a.dataset.k===k?'true':'false');});
  var vis={};PRESET[cur].forEach(function(id){vis[id]=1;});items.forEach(function(x){btn[x.id].hidden=!vis[x.id]&&!on[x.id];});}
tabs.forEach(function(a){a.onclick=function(){on={};PRESET[a.dataset.k].forEach(function(id){on[id]=true;});setTab(a.dataset.k);draw();};});
function t(d){return Date.parse(d+'T00:00:00Z');}
var t0=t(D.start),t1=t(D.end);
function sel(){return items.filter(function(x){return on[x.id];});}
function series(x,kind){var pk=0;return x.curve.map(function(p){var v=p[1];if(kind==='cum')return Math.log(v/100);pk=Math.max(pk,v);return (v/pk-1)*100;});}
var G={};
function svg(kind){
  var narrow=document.getElementById('bb-cum').clientWidth<600;
  var W=narrow?480:960,H=kind==='cum'?(narrow?340:400):(narrow?220:240),L=narrow?46:58,R=10,T=12,B=26,S=sel();
  var ys=[],lines=[];
  if(kind==='dd')S=S.filter(function(x){return x.points!=='year';});
  if(kind==='dd'&&sel().length>S.length&&!S.some(function(x){return x.group!=='baseline';})){G[kind]=null;return '<svg viewBox="0 0 '+W+' 96"><text text-anchor="middle" font-size="'+(narrow?17:16)+'" fill="#6b7280"><tspan x="'+W/2+'" y="42">고른 전략은 연말 값만 있어 낙폭 그래프를 그리지 않습니다.</tspan><tspan x="'+W/2+'" y="68">최대 낙폭은 아래 표에 있습니다.</tspan></text></svg>';}
  S.forEach(function(x){var v=series(x,kind);ys=ys.concat(v);lines.push([x,v]);});
  if(!ys.length){G[kind]=null;return '<svg viewBox="0 0 '+W+' '+H+'"><text x="'+W/2+'" y="'+H/2+'" text-anchor="middle" fill="#9aa1ab">위 버튼에서 전략을 골라 주세요</text></svg>';}
  var y0=Math.min.apply(null,ys),y1=Math.max.apply(null,ys);
  if(kind==='dd'){y1=0;}
  if(y1-y0<1e-9){y1=y0+1;}
  var pad=(y1-y0)*0.05;y0-=pad;if(kind==='cum')y1+=pad;
  function X(v){return L+(v-t0)/(t1-t0)*(W-L-R);}function Y(v){return T+(y1-v)/(y1-y0)*(H-T-B);}
  G[kind]={W:W,H:H,L:L,R:R,T:T,B:B,X:X,Y:Y,lines:lines};
  var g='',ticks=[];
  if(kind==='cum'){[-0.75,-0.5,-0.25,0,0.5,1,2,4,8,16,32].forEach(function(r){var lv=Math.log(1+r);if(lv>=y0&&lv<=y1)ticks.push([lv,(r>0?'+':'')+Math.round(r*100)+'%']);});}
  else{var st=(y1-y0)>45?20:10;for(var v=0;v>=y0;v-=st)ticks.push([v,v+'%']);}
  ticks.forEach(function(k){var y=Y(k[0]);g+='<line x1="'+L+'" x2="'+(W-R)+'" y1="'+y+'" y2="'+y+'" stroke="'+(k[1]==='0%'?'#9aa1ab':'#e5e7eb')+'"/><text x="'+(L-6)+'" y="'+(y+4)+'" font-size="12" text-anchor="end" fill="#6b7280">'+k[1]+'</text>';});
  var ya=new Date(t0).getUTCFullYear(),yb=new Date(t1).getUTCFullYear();
  for(var y=ya+1;y<=yb;y++){var x=X(Date.UTC(y,0,1));g+='<line x1="'+x+'" x2="'+x+'" y1="'+T+'" y2="'+(H-B)+'" stroke="#f0f1f3"/><text x="'+x+'" y="'+(H-8)+'" font-size="12" text-anchor="middle" fill="#6b7280">'+y+'</text>';}
  lines.forEach(function(l){var x=l[0],d='';l[1].forEach(function(v,i){d+=(i?'L':'M')+X(x.T[i]).toFixed(1)+' '+Y(v).toFixed(1);});
    var base=x.group==='baseline';
    g+='<path d="'+d+'" fill="none" stroke="'+x.color+'" stroke-width="'+(base?1.6:2.2)+'"'+(base?' stroke-dasharray="6 4"':'')+' stroke-linejoin="round"/>';});
  g+='<line class="bb-cross" x1="0" x2="0" y1="'+T+'" y2="'+(H-B)+'" stroke="#111827" stroke-width="1" opacity="0"/>';
  return '<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="'+(kind==='cum'?'누적 수익 그래프':'낙폭 그래프')+'">'+g+'</svg>';
}
function nearest(arr,tv){var lo=0,hi=arr.length-1;while(hi-lo>1){var m=(lo+hi)>>1;if(arr[m]<=tv)lo=m;else hi=m;}return Math.abs(arr[hi]-tv)<Math.abs(arr[lo]-tv)?hi:lo;}
function fmtDate(ms){var d=new Date(ms);return d.getUTCFullYear()+'.'+('0'+(d.getUTCMonth()+1)).slice(-2)+'.'+('0'+d.getUTCDate()).slice(-2);}
function hook(kind){
  var box=document.getElementById(kind==='cum'?'bb-cum':'bb-dd'),wrap=box.parentNode,tip=wrap.querySelector('.bb-tip');
  function move(e){var g=G[kind];if(!g)return;var sv=box.querySelector('svg'),r=sv.getBoundingClientRect();
    var px=(e.clientX-r.left)/r.width*g.W;if(px<g.L||px>g.W-g.R){hide();return;}
    var tv=t0+(px-g.L)/(g.W-g.L-g.R)*(t1-t0);
    var rows=g.lines.map(function(l){var i=nearest(l[0].T,tv),v=l[1][i];return [l[0],kind==='cum'?(Math.exp(v)-1)*100:v,l[0].points?' ('+fmtDate(l[0].T[i])+' 값)':''];});
    rows.sort(function(a,b){return b[1]-a[1];});
    var cx=g.X(tv);var cr=sv.querySelector('.bb-cross');cr.setAttribute('x1',cx);cr.setAttribute('x2',cx);cr.setAttribute('opacity','.35');
    tip.innerHTML='<b>'+fmtDate(tv)+(kind==='cum'?' · 처음 대비':' · 고점 대비')+'</b>'+rows.map(function(r){return '<span><em style="font-style:normal"><i style="background:'+r[0].color+'"></i>'+label(r[0])+r[2]+'</em><strong>'+(r[1]>0?'+':'')+r[1].toFixed(1)+'%</strong></span>';}).join('');
    tip.style.display='block';var wr=wrap.getBoundingClientRect(),x=e.clientX-wr.left,w=tip.offsetWidth;
    tip.style.left=(x+16+w>wr.width?Math.max(4,x-16-w):x+16)+'px';tip.style.top='40px';}
  function hide(){tip.style.display='none';var sv=box.querySelector('svg .bb-cross');if(sv)sv.setAttribute('opacity','0');}
  box.addEventListener('pointermove',move);box.addEventListener('pointerdown',move);box.addEventListener('pointerleave',hide);
}
function legend(){
  var S=sel().slice().sort(function(a,b){return b.calmar-a.calmar;});
  document.getElementById('bb-legend').innerHTML=S.length?'<table><thead><tr><th>그래프에 보이는 것</th><th>연복리</th><th>최대 낙폭</th><th>칼마</th></tr></thead><tbody>'+S.map(function(x){
    var mk=x.group==='baseline'?'<span class="bb-dash"></span>':'<span class="bb-dot" style="background:'+x.color+'"></span>';
    return '<tr><td>'+mk+label(x)+'</td><td class="bb-up">'+x.cagr.toFixed(1)+'%</td><td class="bb-down">'+x.mdd.toFixed(1)+'%</td><td><b>'+x.calmar.toFixed(2)+'</b></td></tr>';}).join('')+'</tbody></table>':'';
}
function draw(){
  items.forEach(function(x){btn[x.id].setAttribute('aria-pressed',on[x.id]?'true':'false');});
  document.getElementById('bb-cum').innerHTML=svg('cum');
  document.getElementById('bb-dd').innerHTML=svg('dd');
  legend();
}
hook('cum');hook('dd');
var rw=0;window.addEventListener('resize',function(){var w=document.getElementById('bb-cum').clientWidth;if(Math.abs(w-rw)>40){rw=w;draw();}});
PRESET.super.forEach(function(id){on[id]=true;});setTab('super');draw();
})();
</script>"""


def month_label(d: str) -> str:
    y, m, _ = d.split("-")
    return f"{y}년 {int(m)}월"


def next_month(d: str) -> str:
    y, m, _ = (int(v) for v in d.split("-"))
    y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return f"{y}년 {m}월 초"


def summary_cards(pkg: list[dict], sma: list[dict], base: list[dict]) -> str:
    cards = []
    spy = next((x for x in base if x["id"] == "base_spy"), None)
    if spy and sma:
        b = min(sma, key=lambda x: -x["mdd"])
        cards.append(f'<article><p class="bb-k">낙폭 비교</p><p class="bb-big"><span class="bb-down">{pct(b["mdd"])}</span> vs <span class="bb-down">{pct(spy["mdd"])}</span></p>'
                     f'<p>슈퍼 이동평균 {esc(b["title"])}의 최대 낙폭과 같은 기간 SPY 단순 보유의 최대 낙폭입니다.</p></article>')
    if pkg:
        n = sum(1 for x in pkg if x["calmar"] >= 1)
        cards.append(f'<article><p class="bb-k">패키지 대표 전략</p><p class="bb-big">{len(pkg)}개 중 {n}개</p>'
                     f'<p>칼마 지수 1 이상, 즉 1년 수익이 최대 낙폭보다 컸습니다.</p></article>')
        top = pkg[0]
        nm = (f'{top["num"]}번 ' if top["num"] not in ("", "S") else "") + top["title"]
        cards.append(f'<article><p class="bb-k">칼마 1위</p><p class="bb-big">{top["calmar"]:.2f}</p>'
                     f'<p>{esc(nm)} · 연복리 {pct(top["cagr"])}, 최대 낙폭 {pct(top["mdd"])}</p></article>')
    return '<div class="bb-sum">' + "".join(cards) + "</div>"



IMG_FILE = ROOT / "assets" / "backtest-board" / "board.webp"
FONT_CANDIDATES = [Path.home() / "Documents" / "BMJUA_ttf.ttf", Path("/System/Library/Fonts/AppleSDGothicNeo.ttc")]


def make_image(d: dict, pkg: list[dict], sma: list[dict], base: list[dict]) -> bool:
    """카탈로그 · 패키지 페이지에 넣는 요약 그림(9선 그림과 같은 모양). 매달 페이지와 함께 다시 만든다."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        print("경고: Pillow 가 없어 요약 그림을 만들지 않았습니다")
        return False
    font_path = next((f for f in FONT_CANDIDATES if f.exists()), None)
    if font_path is None:
        print("경고: 한글 글꼴이 없어 요약 그림을 만들지 않았습니다")
        return False
    F = lambda n: ImageFont.truetype(str(font_path), n)
    W, X0, X1, RH = 1800, 76, 1724, 92
    groups = [("패키지 대표 전략 (칼마 순)", pkg), ("슈퍼 이동평균 예시 포트폴리오", sorted(sma, key=lambda x: -x["calmar"])), ("비교 기준", base)]
    H = 360 + 80 + sum(64 + RH * len(g) for _, g in groups if g) + 180
    im = Image.new("RGB", (W, H), "white")
    dr = ImageDraw.Draw(im)
    dark, muted, red, blue, gold, soft = "#1f2430", "#6b7280", "#d93025", "#1f5fd1", "#b7791f", "#f3f4f8"
    dr.text((90, 60), "게만아 전략 백테스트 비교판", font=F(62), fill=dark)
    tw = dr.textlength("게만아 전략 백테스트 비교판", font=F(62))
    badge = f"{month_label(d['updated'])} 갱신"
    bw = dr.textlength(badge, font=F(34)) + 44
    dr.rounded_rectangle((90 + tw + 28, 66, 90 + tw + 28 + bw, 126), radius=30, fill="#0f766e")
    dr.text((90 + tw + 50, 77), badge, font=F(34), fill="white")
    dr.text((90, 160), f"같은 기간 {kdate(d['start'])} ~ {kdate(d['end'])} (미국장 {d['bars']:,}거래일), 매매마다 비용 0.15%, 세금 제외", font=F(34), fill=muted)
    dr.text((90, 210), "칼마 지수 = 연복리 수익률 / 최대 낙폭(MDD).  1을 넘으면 낙폭보다 1년 수익이 큽니다", font=F(34), fill=muted)
    y = 270
    cols = [(110, "번호", "l"), (240, "전략", "l"), (1040, "대상", "l"), (1345, "연복리", "r"), (1525, "MDD", "r"), (1690, "칼마", "r")]
    dr.rounded_rectangle((X0, y, X1, y + 74), radius=14, fill=dark)
    for x, t, a in cols:
        w = dr.textlength(t, font=F(34))
        dr.text((x - w if a == "r" else x, y + 18), t, font=F(34), fill="white")
    y += 74 + 16
    for gname, g in groups:
        if not g:
            continue
        dr.text((90, y + 14), gname, font=F(32), fill="#0f766e")
        y += 64
        for i, x in enumerate(g):
            if i % 2 == 0:
                dr.rounded_rectangle((X0, y, X1, y + RH - 6), radius=12, fill=soft)
            cy = y + (RH - 6) / 2
            num = x["num"] if x["num"] not in ("S", "") else ""
            title = x["title"] if x["group"] != "super" else x["title"] + " (슈퍼 이동평균)"
            title = title.replace("·", ", ")  # 주아체는 가운뎃점이 빈칸으로 찍힘
            fs = 40 if dr.textlength(title, font=F(40)) < 800 else 34
            row = [(110, num, F(42), dark, "l"), (240, title, F(fs), dark, "l"), (1040, x["market"], F(30), muted, "l"),
                   (1345, pct(x["cagr"]), F(44), red, "r"), (1525, pct(x["mdd"]), F(44), blue, "r"),
                   (1690, f"{x['calmar']:.2f}", F(44), gold if x["calmar"] >= 2 else dark, "r")]
            for px, t, f, c, a in row:
                if not t:
                    continue
                w = dr.textlength(t, font=f)
                dr.text((px - w if a == "r" else px, cy), t, font=f, fill=c, anchor="lm" if a == "l" else "lm")
            y += RH
    y += 20
    dr.line((X0, y, X1, y), fill="#d9dde3", width=3)
    dr.text((90, y + 34), "그래프와 전체 표는 zacra.github.io/backtest-board.html", font=F(38), fill=dark)
    dr.text((90, y + 100), "각 백테스트 파일의 기본 설정 그대로(바꾼 것은 기간, 비용, 이름에 적은 레버리지). MDD는 매일 평가금 기준.", font=F(28), fill=muted)
    dr.text((90, y + 142), "과거 백테스트 결과이며 앞으로의 수익을 보장하지 않습니다. 매달 같은 목록으로 다시 계산합니다.", font=F(28), fill=muted)
    IMG_FILE.parent.mkdir(parents=True, exist_ok=True)
    im.save(IMG_FILE, "WEBP", quality=90, method=6)
    print(f"요약 그림: {IMG_FILE.relative_to(ROOT)} ({W}x{H})")
    return True

def main() -> None:
    d = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    items = d["items"]
    pkg = sorted([x for x in items if x["group"] == "package"], key=lambda x: -x["calmar"])
    sma = [x for x in items if x["group"] == "super"]
    base = [x for x in items if x["group"] == "baseline"]
    start, end, updated = d["start"], d["end"], d["updated"]
    years = (int(end[:4]) - int(start[:4])) + (int(end[5:7]) - int(start[5:7])) / 12

    ld = {"@context": "https://schema.org", "@type": "WebPage", "name": OG_TITLE, "headline": OG_TITLE,
          "description": DESC, "url": URL, "inLanguage": "ko-KR", "dateModified": updated,
          "author": {"@type": "Person", "name": "게만아", "url": "https://zacra.github.io/about.html"}}
    jsonld = json.dumps(ld, ensure_ascii=False, separators=(",", ":"))
    chart_data = {"start": start, "end": end,
                  "items": [{k: x[k] for k in ("id", "group", "num", "title", "cagr", "mdd", "calmar", "curve", "points") if k in x} for x in items]}

    yr = [f'{x["num"]}번' for x in items if x.get("points") == "year" and x["num"] != "S"]
    ns = sum(x.get("points") == "year" and x["num"] == "S" for x in items)
    if ns:
        yr.append(f"슈퍼 이동평균 {ns}종")
    year_note = f" {', '.join(yr)}은 종목 수가 적어 촘촘한 곡선에서 전략 내용이 드러나므로 연말 값만 이었고, 낙폭 그래프에서는 뺐습니다. 최대 낙폭은 표에 있습니다." if yr else ""
    mo = [f'{x["num"]}번' for x in items if x.get("points") == "month"]
    if mo:
        year_note += f" {', '.join(mo)}은 달마다 마지막 거래일 값만 이어서, 달 중간에 빠졌다가 회복한 낙폭은 그래프에 덜 깊게 보입니다."
    chg = "".join(
        f'<li><b>{kdate(c["date"])}</b>: ' + ", ".join(f'{esc(r["old"])} → {esc(r["new"])}' for r in c["rows"])
        + ". 바꾸기 전 버전의 성적은 " + ", ".join(f'{esc(r["old"])} 연복리 {pct(r["cagr"])} · MDD {pct(r["mdd"])}' for r in c["rows"])
        + f'였습니다({kdate(c["end"])} 기준).</li>' for c in d.get("changes", []))
    changes = (f'<section id="changes"><h2>전략 목록을 바꾼 기록</h2>\n<ul class="check">{chg}</ul>\n'
               '<p class="muted small-note">새 버전은 지난 자료에서 드러난 약점을 고쳐 만든 것이라, 같은 과거 기간에서는 성적이 좋게 나오는 면이 있습니다.</p>\n</section>\n\n') if chg else ""

    body = f"""<main id="main">
<div class="breadcrumb"><a href="/">홈</a> › <a href="/strategies.html">전략 카탈로그</a> › 백테스트 비교판</div>
<p class="eyebrow">매월 갱신 · 같은 기간 · 같은 비용</p>
<h1>게만아 전략 백테스트 비교판</h1>
<p class="lead">게만아 전략들을 <strong>같은 기간, 같은 비용</strong>으로 매달 다시 계산해 한 그래프에 겹쳐 봅니다. 전략 목록은 정해 두고 쓰며, 결과가 나빠졌다고 빼지 않습니다. 전략에 새 버전이 나와 바꿀 때는 <a href="#changes">바꾼 기록</a>을 남깁니다.</p>
<div class="bb-update" role="note" aria-label="갱신 정보">
<p class="bb-month" style="margin:0"><small>이번 결과</small>{month_label(updated)} 갱신본</p>
<dl>
<div><dt>자료 기준일</dt><dd>{kdate(end)}</dd></div>
<div><dt>백테스트 기간</dt><dd>{kdate(start)} ~ {kdate(end)} (약 {years:.0f}년)</dd></div>
<div><dt>갱신한 날</dt><dd>{kdate(updated)}</dd></div>
<div><dt>다음 갱신</dt><dd>{next_month(updated)}</dd></div>
</dl></div>
<div class="bb-live"><p><b>여기 나온 전략은 제가 직접 투자하고 있습니다.</b> 실제 계좌를 매일 블로그에 공개하고 있으니, 백테스트 숫자와 함께 실제 운용 모습도 확인해 보세요.</p>
<p class="bb-live-links"><a class="btn" href="/investment-lab.html">투자 실험실 (실계좌 매일 기록) →</a><a class="btn" href="https://m.site.naver.com/1TgXn" target="_blank" rel="noopener noreferrer">월간 결산 보기 →</a></p>
<p class="muted small-note">※ 공개 계좌는 여러 전략과 운용 조건이 함께 반영된 개인 투자 사례라, 이 비교판의 백테스트 숫자와 같지 않으며 미래 수익을 보장하지 않습니다.</p></div>

<section id="chart"><h2 style="margin-top:1.4em">그래프로 먼저 보기</h2>
<div class="bb-tabs" role="tablist" aria-label="그래프 묶음">
<button type="button" class="bb-tab" role="tab" data-k="super">슈퍼 이동평균 예시 4종</button>
<button type="button" class="bb-tab" role="tab" data-k="pkg">패키지 대표 전략 {len(pkg)}개</button>
<button type="button" class="bb-tab" role="tab" data-k="all">전체</button>
</div>
<p class="muted small-note" style="margin:0">위 묶음을 고른 뒤, 아래 이름을 눌러 하나씩 넣고 뺄 수 있습니다. 점선은 SPY 단순 보유입니다. 그래프 위에 마우스를 올리거나(휴대폰은 누르면) 그날 값이 보입니다.</p>
<div class="bb-chips" id="bb-chips"></div>
<div class="bb-chart"><h3>얼마나 불어났나 (누적 수익)</h3><p class="bb-sub">처음 투자한 돈 대비 몇 % 늘었는지입니다. 세로 눈금은 로그라 수익이 큰 전략도 함께 보입니다.</p><div id="bb-cum"></div><div class="bb-tip"></div></div>
<div class="bb-chart"><h3>얼마나 빠졌나 (고점 대비 낙폭)</h3><p class="bb-sub">0%에 붙어 있을수록 덜 흔들린 것입니다. 가장 깊이 내려간 곳이 최대 낙폭(MDD)입니다.</p><div id="bb-dd"></div><div class="bb-tip"></div></div>
<div class="table-wrap bb-legend-table" id="bb-legend"></div>
<p class="muted small-note">그래프는 주 단위 점이라 표의 숫자(매일 평가금 기준)와 조금 다를 수 있습니다.{year_note}</p>
</section>

<section id="summary"><h2>이번 달 요약</h2>
{summary_cards(pkg, sma, base)}
<p class="bb-calmar"><b>칼마 지수</b> = 연복리 수익률 ÷ 최대 낙폭. 예를 들어 연 20% 벌면서 최대 -10% 빠졌다면 칼마 2입니다. 1을 넘으면 1년 수익이 최악의 낙폭보다 컸다는 뜻이라, 같은 수익이면 칼마가 높을수록 마음 편한 전략입니다.</p>
</section>

<section id="pkg"><h2>패키지 대표 전략 {len(pkg)}개</h2>
<p>칼마 지수가 높은 순입니다. 이름을 누르면 전략 설명 포스팅으로 갑니다.</p>
{table(pkg, "bb-pkg")}
</section>

{verify_section()}<section id="sma"><h2>슈퍼 이동평균 자산배분 예시 포트폴리오 4종</h2>
<p>포트폴리오만 정하면 비중과 추세 판단은 전략이 합니다. 한국·미국 각각 균형형과 성장형 예시이며, 같은 슈퍼 이동평균 V3 기본 설정입니다.</p>
{sma_cards(sma)}
{table(sma, "bb-sma")}
{listing_block(sma, start, d.get("stages", {}))}
</section>

<section id="base"><h2>비교 기준: SPY 단순 보유</h2>
<p>미국 대표 지수 ETF(SPY)를 첫날 사서 그대로 들고 있었을 때의 결과입니다. 배당을 포함한 수정주가 기준입니다.</p>
{table(base, "bb-base")}
</section>

{changes}<section id="method"><h2>어떻게 계산했나요</h2>
<ul class="bb-meta"><li>미국장 최근 {d["bars"]:,}거래일</li><li>매매마다 비용 0.15%</li><li>코인 선물은 패키지 기본 비용</li><li>세금 제외</li></ul>
<ul class="check">
<li>각 전략의 <b>패키지 백테스트 파일을 기본 설정 그대로</b> 실행했습니다. 바꾼 것은 기간, 비용, 그리고 이름에 적은 레버리지뿐입니다.</li>
<li>매달 초에 <b>지난달 마지막 거래일까지 미국장 최근 {d["bars"]:,}거래일</b>로 기간을 다시 잡습니다. 국내·코인 전략도 같은 달력 기간을 씁니다.</li>
<li>비용은 매수·매도마다 0.15%(수수료·미끄러짐 포함)입니다. 코인 선물 전략(109·110)만 패키지 기본값(109번 0.07%, 110번 0.10%)과 실제 펀딩비를 씁니다.</li>
<li>미국 주식 양도세와 국내 ETF 세금은 넣지 않았습니다.</li>
<li>시세는 공개 시세(미국 수정주가, 국내 ETF 일봉, 업비트·바이낸스 공개 캔들)입니다.</li>
<li>번호 안에 백테스트가 여럿인 전략은 대표 하나를 고정해 씁니다. 슈퍼 이동평균은 걸어가며 다시 고르는 Rolling / Walk-Forward 방식입니다.</li>
</ul>
<p class="muted small-note">※ 백테스트는 과거 데이터에 기반한 모의 결과입니다. 미래 성과를 보장하지 않으며, 시장과 포트폴리오 구성, 실제 체결에 따라 결과가 달라집니다. 교육·기술 정보 제공 목적이며 종목 추천이나 투자 권유가 아닙니다.</p>
</section>

<section class="notice"><h2>직접 돌려 보고 싶다면</h2>
<p>여기 나온 백테스트 파일과 자동매매 코드는 모두 게만아 패키지에 들어 있습니다. 내 포트폴리오, 내 비용, 내 기간으로 직접 돌려 볼 수 있습니다.</p>
<div class="actions"><a class="btn primary" href="https://www.latpeed.com/products/Wxjik" target="_blank" rel="noopener noreferrer">패키지 시작하기 · 500,000원</a><a class="btn" href="/super-moving-average.html">슈퍼 이동평균 단독 · 200,000원</a><a class="btn" href="/strategies.html">전략 카탈로그</a></div>
<p class="buy-note">※ 파이썬 소스코드·교육자료 상품이며, 투자자문·투자일임 서비스가 아닙니다.</p></section>
<p class="updated">{month_label(updated)} 갱신본 · 자료 기준일 {kdate(end)} · 갱신한 날 {kdate(updated)}</p>
<script type="application/json" id="bb-data">{json.dumps(chart_data, ensure_ascii=False, separators=(",", ":"))}</script>
{SCRIPT}
"""
    head = BS.HEAD.replace(' aria-current="page"', "")
    page = head.format(title=esc(TITLE), desc=esc(DESC), url=URL, ogt=esc(OG_TITLE), ogd=esc(OG_DESC), jsonld=jsonld)
    page = page.replace("</head>", STYLE + "</head>", 1) + body + BS.FOOT.format(date=updated)
    PAGE_FILE.write_text(page, encoding="utf-8")
    make_image(d, pkg, sma, base)

    if SITEMAP_FILE.exists():
        sm = SITEMAP_FILE.read_text(encoding="utf-8")
        entry = f"  <url>\n    <loc>{URL}</loc>\n    <lastmod>{updated}</lastmod>\n  </url>\n"
        if f"<loc>{URL}</loc>" in sm:
            sm = re.sub(r"(<loc>" + re.escape(URL) + r"</loc>\s*<lastmod>)[^<]*", r"\g<1>" + updated, sm)
        else:
            sm = sm.replace("</urlset>", entry + "</urlset>")
        SITEMAP_FILE.write_text(sm, encoding="utf-8")
    print(f"{PAGE_FILE.name}: {len(items)}개 항목, 기간 {start} ~ {end}")


if __name__ == "__main__":
    main()
