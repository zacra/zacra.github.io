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
.bb-table table{min-width:760px}.bb-table th[scope="row"]{white-space:normal;width:auto;font-weight:700}
.bb-table td{white-space:nowrap}.bb-table th[scope="row"] a{color:var(--text)}
.bb-ports{grid-template-columns:repeat(auto-fit,minmax(230px,1fr))}.bb-port h3{margin:0 0 6px}
.bb-port-list{font-size:.9rem;color:var(--muted);margin:.2em 0 .6em}.bb-nums{display:flex;gap:12px;flex-wrap:wrap;margin:0;font-size:.95rem}
.bb-chips{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0 14px}
.bb-chip{border:1px solid var(--line);background:#fff;border-radius:999px;padding:4px 12px;font-size:.85rem;font-weight:700;cursor:pointer;color:#444}
.bb-chip[aria-pressed="true"]{color:#fff;border-color:transparent}
.bb-chart{background:#fff;border:1px solid var(--line);border-radius:16px;padding:10px 8px 4px;margin:10px 0}
.bb-chart svg{display:block;width:100%;height:auto}.bb-chart h3{margin:4px 10px 0;font-size:1rem}
.bb-legend{font-size:.82rem;color:var(--muted);margin:2px 10px 8px}
.bb-meta{display:flex;flex-wrap:wrap;gap:8px;list-style:none;padding:0;margin:14px 0}.bb-meta li{background:var(--soft);border-radius:999px;padding:4px 12px;font-size:.88rem}
@media(max-width:640px){.bb-table table{min-width:0}.bb-table thead{display:none}.bb-table table,.bb-table tbody,.bb-table tr,.bb-table th,.bb-table td{display:block;width:100%}
.bb-table tr{border-bottom:1px solid var(--line);padding:10px 12px}.bb-table th,.bb-table td{border:0;padding:3px 0}
.bb-table td::before{content:attr(data-label) " ";font-size:.78rem;font-weight:700;color:var(--muted)}}
</style>"""

SCRIPT = r"""<script>
(function(){
var D=JSON.parse(document.getElementById('bb-data').textContent);
var COLORS=['#0f766e','#c2410c','#1d4ed8','#9333ea','#b45309','#0891b2','#be123c','#4d7c0f','#7c3aed','#0369a1','#a16207','#db2777','#15803d','#6b7280','#991b1b','#334155'];
var items=D.items, on={};
items.forEach(function(x,i){x.color=COLORS[i%COLORS.length];});
var def=['sma_kr_balanced','sma_kr_growth','sma_us_balanced','sma_us_growth','base_spy'];
def.forEach(function(id){on[id]=true;});
var chips=document.getElementById('bb-chips');
items.forEach(function(x){
  var b=document.createElement('button');b.type='button';b.className='bb-chip';
  b.textContent=(x.num&&x.num!=='S'?x.num+' ':'')+x.title;b.setAttribute('aria-pressed',on[x.id]?'true':'false');
  function paint(){var p=!!on[x.id];b.setAttribute('aria-pressed',p?'true':'false');b.style.background=p?x.color:'#fff';}
  b.onclick=function(){on[x.id]=!on[x.id];paint();draw();};paint();chips.appendChild(b);
});
function t(d){return Date.parse(d+'T00:00:00Z');}
var t0=t(D.start),t1=t(D.end);
function svg(kind){
  var W=960,H=kind==='cum'?380:240,L=58,R=12,T=12,B=26,sel=items.filter(function(x){return on[x.id];});
  var ys=[],lines=[];
  sel.forEach(function(x){
    var pts=x.curve, pk=0, arr=[];
    pts.forEach(function(p){var v=p[1];if(kind==='cum'){arr.push([t(p[0]),Math.log(v/100)]);}else{pk=Math.max(pk,v);arr.push([t(p[0]),(v/pk-1)*100]);}});
    arr.forEach(function(a){ys.push(a[1]);});lines.push([x,arr]);
  });
  if(!ys.length) return '<svg viewBox="0 0 '+W+' '+H+'"></svg>';
  var y0=Math.min.apply(null,ys),y1=Math.max.apply(null,ys);
  if(kind==='dd'){y1=0;}
  if(y1-y0<1e-9){y1=y0+1;}
  var pad=(y1-y0)*0.05;y0-=pad;if(kind==='cum')y1+=pad;
  function X(v){return L+(v-t0)/(t1-t0)*(W-L-R);}function Y(v){return T+(y1-v)/(y1-y0)*(H-T-B);}
  var g='';
  var ticks=[];
  if(kind==='cum'){[-0.75,-0.5,-0.25,0,0.5,1,2,4,8,16,32].forEach(function(r){var lv=Math.log(1+r);if(lv>=y0&&lv<=y1)ticks.push([lv,(r>0?'+':'')+Math.round(r*100)+'%']);});}
  else{for(var v=0;v>=y0;v-=10)ticks.push([v,v+'%']);}
  ticks.forEach(function(k){var y=Y(k[0]);g+='<line x1="'+L+'" x2="'+(W-R)+'" y1="'+y+'" y2="'+y+'" stroke="'+(k[1]==='0%'?'#9aa1ab':'#e5e7eb')+'"/><text x="'+(L-6)+'" y="'+(y+4)+'" font-size="11" text-anchor="end" fill="#6b7280">'+k[1]+'</text>';});
  var ya=new Date(t0).getUTCFullYear(),yb=new Date(t1).getUTCFullYear();
  for(var y=ya+1;y<=yb;y++){var tx=Date.UTC(y,0,1);var x=X(tx);g+='<line x1="'+x+'" x2="'+x+'" y1="'+T+'" y2="'+(H-B)+'" stroke="#f0f1f3"/><text x="'+x+'" y="'+(H-8)+'" font-size="11" text-anchor="middle" fill="#6b7280">'+y+'</text>';}
  lines.forEach(function(l){var d='';l[1].forEach(function(a,i){d+=(i?'L':'M')+X(a[0]).toFixed(1)+' '+Y(a[1]).toFixed(1);});
    g+='<path d="'+d+'" fill="none" stroke="'+l[0].color+'" stroke-width="'+(l[0].group==='baseline'?1.4:2)+'"'+(l[0].group==='baseline'?' stroke-dasharray="5 4"':'')+'/>';});
  return '<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="'+(kind==='cum'?'누적 수익 그래프':'낙폭 그래프')+'">'+g+'</svg>';
}
function draw(){
  document.getElementById('bb-cum').innerHTML=svg('cum');
  document.getElementById('bb-dd').innerHTML=svg('dd');
}
draw();
})();
</script>"""


def main() -> None:
    d = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    items = d["items"]
    pkg = sorted([x for x in items if x["group"] == "package"], key=lambda x: -x["calmar"])
    sma = [x for x in items if x["group"] == "super"]
    base = [x for x in items if x["group"] == "baseline"]
    start, end, updated = d["start"], d["end"], d["updated"]
    period = f"{kdate(start)} ~ {kdate(end)}"
    n_good = sum(1 for x in pkg if x["calmar"] >= 1)

    ld = {"@context": "https://schema.org", "@type": "WebPage", "name": OG_TITLE, "headline": OG_TITLE,
          "description": DESC, "url": URL, "inLanguage": "ko-KR", "dateModified": updated,
          "author": {"@type": "Person", "name": "게만아", "url": "https://zacra.github.io/about.html"}}
    jsonld = json.dumps(ld, ensure_ascii=False, separators=(",", ":"))
    chart_data = {"start": start, "end": end,
                  "items": [{k: x[k] for k in ("id", "group", "num", "title", "calmar", "curve")} for x in items]}

    body = f"""<main id="main">
<div class="breadcrumb"><a href="/">홈</a> › <a href="/strategies.html">전략 카탈로그</a> › 백테스트 비교판</div>
<p class="eyebrow">매월 갱신 · 같은 기간 · 같은 비용</p>
<h1>게만아 전략 백테스트 비교판</h1>
<p class="lead">게만아 패키지의 대표 전략과 <a href="/super-moving-average.html">슈퍼 이동평균 자산배분</a> 예시 포트폴리오를 <strong>같은 기간, 같은 비용</strong>으로 매달 다시 계산해 나란히 보여 줍니다. 전략 목록은 고정이라 결과가 나빠진 달에도 빼지 않습니다.</p>
<ul class="bb-meta"><li>기간 <b>{period}</b> (미국장 최근 {d["bars"]:,}거래일)</li><li>매매마다 비용 <b>0.15%</b> (코인 선물은 패키지 기본)</li><li>세금 제외</li><li>마지막 갱신 <b>{kdate(updated)}</b></li></ul>
<p class="muted small-note">칼마 지수 = 연복리 수익률 ÷ 최대 낙폭(MDD). 1을 넘으면 최대 낙폭보다 1년 수익이 큽니다. MDD는 매일 평가금 기준입니다.</p>

<section id="pkg"><h2>패키지 대표 전략 {len(pkg)}개</h2>
<p>칼마 지수가 높은 순입니다. 이번 달 {len(pkg)}개 중 <b>{n_good}개</b>가 칼마 1 이상입니다.</p>
{table(pkg, "bb-pkg")}
</section>

<section id="sma"><h2>슈퍼 이동평균 자산배분 예시 포트폴리오 4종</h2>
<p>포트폴리오만 정하면 비중과 추세 판단은 전략이 합니다. 한국·미국 각각 균형형과 성장형 예시이며, 같은 슈퍼 이동평균 V3 기본 설정입니다.</p>
{sma_cards(sma)}
{table(sma, "bb-sma")}
{listing_block(sma, start, d.get("stages", {}))}
</section>

<section id="base"><h2>비교 기준</h2>
<p>미국 대표 지수 ETF(SPY)를 첫날 사서 그대로 들고 있었을 때의 결과입니다. 배당을 포함한 수정주가 기준입니다.</p>
{table(base, "bb-base")}
</section>

<section id="chart"><h2>수익·낙폭 그래프</h2>
<p>처음에는 슈퍼 이동평균 예시 4종과 SPY를 보여 줍니다. 버튼을 눌러 다른 전략을 넣고 뺄 수 있습니다. 위는 누적 수익(로그 눈금), 아래는 고점 대비 낙폭입니다. 점선은 SPY 단순 보유입니다.</p>
<div class="bb-chips" id="bb-chips"></div>
<div class="bb-chart"><h3>누적 수익</h3><div id="bb-cum"></div></div>
<div class="bb-chart"><h3>낙폭(고점 대비)</h3><div id="bb-dd"></div><p class="bb-legend">그래프는 주 단위 점이라 표의 MDD(매일 기준)와 조금 다를 수 있습니다.</p></div>
</section>

<section id="method"><h2>어떻게 계산했나요</h2>
<ul class="check">
<li>각 전략의 <b>패키지 백테스트 파일을 기본 설정 그대로</b> 실행했습니다. 바꾼 것은 기간과 비용뿐입니다.</li>
<li>기간은 매달 초에 <b>지난달 마지막 거래일까지 미국장 최근 {d["bars"]:,}거래일</b>로 다시 잡습니다. 국내·코인 전략도 같은 달력 기간을 씁니다.</li>
<li>비용은 매수·매도마다 0.15%(수수료·미끄러짐 포함)입니다. 코인 선물 전략(109·110)만 패키지 기본값(109번 0.07%, 110번 0.10%)과 실제 펀딩비를 씁니다.</li>
<li>미국 주식 양도세는 넣지 않았습니다. 국내 ETF 세금도 넣지 않았습니다.</li>
<li>시세는 공개 시세(미국 수정주가, 국내 ETF 일봉, 업비트·바이낸스 공개 캔들)입니다.</li>
<li>번호 안에 백테스트가 여럿인 전략은 대표 하나를 고정해 씁니다. 슈퍼 이동평균은 걸어가며 다시 고르는 Rolling / Walk-Forward 방식입니다.</li>
</ul>
<p class="muted small-note">※ 백테스트는 과거 데이터에 기반한 모의 결과입니다. 미래 성과를 보장하지 않으며, 시장과 포트폴리오 구성, 실제 체결에 따라 결과가 달라집니다. 교육·기술 정보 제공 목적이며 종목 추천이나 투자 권유가 아닙니다.</p>
</section>

<section class="notice"><h2>직접 돌려 보고 싶다면</h2>
<p>여기 나온 백테스트 파일과 자동매매 코드는 모두 게만아 패키지에 들어 있습니다. 내 포트폴리오, 내 비용, 내 기간으로 직접 돌려 볼 수 있습니다.</p>
<div class="actions"><a class="btn primary" href="https://www.latpeed.com/products/Wxjik" target="_blank" rel="noopener noreferrer">패키지 시작하기 · 500,000원</a><a class="btn" href="/super-moving-average.html">슈퍼 이동평균 단독 · 200,000원</a><a class="btn" href="/strategies.html">전략 카탈로그</a></div>
<p class="buy-note">※ 파이썬 소스코드·교육자료 상품이며, 투자자문·투자일임 서비스가 아닙니다.</p></section>
<p class="updated">자료 기준일: {kdate(end)} · 문서 업데이트: {updated}</p>
<script type="application/json" id="bb-data">{json.dumps(chart_data, ensure_ascii=False, separators=(",", ":"))}</script>
{SCRIPT}
"""
    head = BS.HEAD.replace(' aria-current="page"', "")
    page = head.format(title=esc(TITLE), desc=esc(DESC), url=URL, ogt=esc(OG_TITLE), ogd=esc(OG_DESC), jsonld=jsonld)
    page = page.replace("</head>", STYLE + "</head>", 1) + body + BS.FOOT.format(date=updated)
    PAGE_FILE.write_text(page, encoding="utf-8")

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
