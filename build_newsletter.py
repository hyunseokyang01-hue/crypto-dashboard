"""
build_newsletter.py v2 — USD 시세 + BTC/ETH 그래프 세로 배치 2배 크기 + 포인트 시세 표시
"""
import datetime, os, json
import crypto_fetch, crypto_news
from render_bills import render_html

H2  = "font-size:18px;color:#111;border-bottom:2px solid #111;padding-bottom:8px;margin-top:32px;"
WHY = "font-size:12px;color:#888;margin:6px 0 14px;"

def _pct(v):
    if v is None:
        return '<span style="color:#999;">—</span>'
    color = "#2f8f5b" if v >= 0 else "#c0392b"
    sign  = "+" if v >= 0 else ""
    return f'<span style="color:{color};font-weight:600;">{sign}{v:.2f}%</span>'

def _card(title, body, why):
    return f'''
    <div style="border:1px solid #e4e6e9;border-radius:8px;padding:14px 16px;margin:10px 0;">
      <div style="font-size:13px;color:#888;">{title}</div>
      <div style="font-size:17px;font-weight:700;color:#111;margin:4px 0;">{body}</div>
      <div style="font-size:11px;color:#aaa;">{why}</div>
    </div>'''

def _section_prices(prices, price_series, stable_stocks):
    rows = ""
    for c in prices:
        rows += f'''
        <tr>
          <td style="padding:8px 10px;font-weight:700;border-top:1px solid #eee;">{c["코인"]}</td>
          <td style="padding:8px 10px;text-align:right;border-top:1px solid #eee;">${c["현재가"]:,.2f}</td>
          <td style="padding:8px 10px;text-align:right;border-top:1px solid #eee;">{_pct(c["24h%"])}</td>
          <td style="padding:8px 10px;text-align:right;border-top:1px solid #eee;">{_pct(c["7d%"])}</td>
          <td style="padding:8px 10px;text-align:right;border-top:1px solid #eee;">{_pct(c["30d%"])}</td>
          <td style="padding:8px 10px;text-align:right;border-top:1px solid #eee;">{_pct(c["전고점대비%"])}</td>
        </tr>'''

    btc_data   = price_series.get("BTC", {})
    eth_data   = price_series.get("ETH", {})
    btc_labels = json.dumps(btc_data.get("날짜", []))
    btc_vals   = json.dumps(btc_data.get("가격", []))
    eth_labels = json.dumps(eth_data.get("날짜", []))
    eth_vals   = json.dumps(eth_data.get("가격", []))

    stock_rows = ""
    for s in stable_stocks:
        price_str = f"${s['현재가']:.2f}" if s["현재가"] else "—"
        stock_rows += f'''
        <tr>
          <td style="padding:6px 10px;border-top:1px solid #eee;">{s["티커"]}</td>
          <td style="padding:6px 10px;text-align:right;border-top:1px solid #eee;">{price_str}</td>
          <td style="padding:6px 10px;text-align:right;border-top:1px solid #eee;">{_pct(s["전일대비%"])}</td>
        </tr>'''

    return f'''
    <h2 style="{H2}">① 시세 · 변동성</h2>
    <div style="{WHY}">모든 판단의 기준선 — 7일/30일 추세로 지금 위치 확인</div>
    <table style="width:100%;border-collapse:collapse;font-size:13px;">
      <tr style="background:#f0f1f3;color:#555;font-size:12px;">
        <th style="padding:8px 10px;text-align:left;">코인</th>
        <th style="padding:8px 10px;text-align:right;">현재가(USD)</th>
        <th style="padding:8px 10px;text-align:right;">24h</th>
        <th style="padding:8px 10px;text-align:right;">7d</th>
        <th style="padding:8px 10px;text-align:right;">30d</th>
        <th style="padding:8px 10px;text-align:right;">전고점대비</th>
      </tr>
      {rows}
    </table>

    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>

    <div style="margin-top:24px;">
      <canvas id="chartBTC" style="width:100%;height:300px;"></canvas>
    </div>
    <div style="margin-top:24px;">
      <canvas id="chartETH" style="width:100%;height:300px;"></canvas>
    </div>
    <script>
    const btcCfg = {{
      type: "line",
      data: {{
        labels: {btc_labels},
        datasets: [{{ label: "BTC (USD)", data: {btc_vals},
          borderColor: "#f7931a", backgroundColor: "rgba(247,147,26,0.08)",
          borderWidth: 2, pointRadius: 4, pointHoverRadius: 6, tension: 0.3 }}]
      }},
      options: {{
        responsive: true,
        plugins: {{
          legend: {{ display: true }},
          tooltip: {{ callbacks: {{ label: ctx => "$" + (ctx.parsed.y/1000).toFixed(1) + "K" }} }},
          datalabels: {{ display: false }}
        }},
        scales: {{
          y: {{ ticks: {{ callback: v => "$" + (v/1000).toFixed(1) + "K" }} }}
        }}
      }}
    }};
    const ethCfg = {{
      type: "line",
      data: {{
        labels: {eth_labels},
        datasets: [{{ label: "ETH (USD)", data: {eth_vals},
          borderColor: "#627eea", backgroundColor: "rgba(98,126,234,0.08)",
          borderWidth: 2, pointRadius: 4, pointHoverRadius: 6, tension: 0.3 }}]
      }},
      options: {{
        responsive: true,
        plugins: {{
          legend: {{ display: true }},
          tooltip: {{ callbacks: {{ label: ctx => "$" + (ctx.parsed.y/1000).toFixed(1) + "K" }} }}
        }},
        scales: {{
          y: {{ ticks: {{ callback: v => "$" + (v/1000).toFixed(1) + "K" }} }}
        }}
      }}
    }};

    const labelPlugin = {{
      id: "pointLabels",
      afterDatasetsDraw(chart) {{
        const ctx = chart.ctx;
        chart.data.datasets.forEach((ds, di) => {{
          const meta = chart.getDatasetMeta(di);
          meta.data.forEach((pt, i) => {{
            const val = ds.data[i];
            if (val == null) return;
            const txt = "$" + (val/1000).toFixed(1) + "K";
            ctx.save();
            ctx.font = "bold 10px sans-serif";
            ctx.fillStyle = ds.borderColor;
            ctx.textAlign = "center";
            ctx.fillText(txt, pt.x, pt.y - 8);
            ctx.restore();
          }});
        }});
      }}
    }};

    new Chart(document.getElementById("chartBTC"), {{ ...btcCfg, plugins: [labelPlugin] }});
    new Chart(document.getElementById("chartETH"), {{ ...ethCfg, plugins: [labelPlugin] }});
    </script>

    <div style="margin-top:20px;">
      <div style="font-size:13px;font-weight:700;color:#555;margin-bottom:6px;">크립토 관련주</div>
      <table style="width:100%;border-collapse:collapse;font-size:13px;">
        <tr style="background:#f0f1f3;color:#555;font-size:12px;">
          <th style="padding:6px 10px;text-align:left;">심볼</th>
          <th style="padding:6px 10px;text-align:right;">현재가(USD)</th>
          <th style="padding:6px 10px;text-align:right;">전일대비</th>
        </tr>
        {stock_rows}
      </table>
    </div>'''

def _section_indicators(fg, fg_series, funding, stable, stable_series):
    if funding:
        funding_body = " · ".join(f"{f['심볼']} {f['펀딩비%']:+.4f}%" for f in funding)
    else:
        funding_body = "수집 불가"

    stable_b = stable["총시총_USD"] / 1e9

    fg_labels = json.dumps(fg_series.get("날짜", []))
    fg_vals   = json.dumps(fg_series.get("값", []))
    st_labels = json.dumps(stable_series.get("날짜", []))
    st_vals   = json.dumps(stable_series.get("시총_B", []))

    cards = (
        _card("공포탐욕지수", f"{fg['값']} ({fg['분류']})", "극단 공포=누적 / 극단 탐욕=분산")
        + _card("펀딩비 (참고)", funding_body, "롱/숏 과열 — 장기엔 참고만")
        + _card("스테이블코인 시총", f"${stable_b:,.1f}B", "시장 대기 매수 유동성 프록시")
    )

    return f'''
    <h2 style="{H2}">② 시장 심리 · 유동성</h2>
    {cards}

    <div style="display:flex;gap:16px;margin-top:16px;">
      <div style="flex:1;"><canvas id="chartFG"></canvas></div>
      <div style="flex:1;"><canvas id="chartST"></canvas></div>
    </div>
    <script>
    new Chart(document.getElementById("chartFG"), {{
      type: "line",
      data: {{
        labels: {fg_labels},
        datasets: [{{ label: "공포탐욕 (30일)", data: {fg_vals},
          borderColor: "#e74c3c", backgroundColor: "rgba(231,76,60,0.08)",
          borderWidth: 2, pointRadius: 1, tension: 0.3 }}]
      }},
      options: {{ plugins: {{ legend: {{ display: true }} }}, scales: {{ y: {{ min: 0, max: 100 }} }} }}
    }});
    new Chart(document.getElementById("chartST"), {{
      type: "line",
      data: {{
        labels: {st_labels},
        datasets: [{{ label: "스테이블 시총 (B$)", data: {st_vals},
          borderColor: "#27ae60", backgroundColor: "rgba(39,174,96,0.08)",
          borderWidth: 2, pointRadius: 1, tension: 0.3 }}]
      }},
      options: {{ plugins: {{ legend: {{ display: true }} }} }}
    }});
    </script>'''

def _section_halving(halving_cycle):
    h = halving_cycle
    pct = h["진행률%"]
    bar_color = "#f7931a" if pct < 50 else "#e74c3c"
    return f'''
    <h2 style="{H2}">③ 반감기 사이클</h2>
    <div style="{WHY}">4년 주기 포지션 확인 — 지금 사이클 어디쯤?</div>
    <div style="background:#f8f8f8;border-radius:8px;padding:16px;margin-bottom:8px;">
      <div style="font-size:13px;color:#555;margin-bottom:8px;">사이클 진행률 {pct:.1f}%</div>
      <div style="background:#e0e0e0;border-radius:4px;height:12px;overflow:hidden;">
        <div style="background:{bar_color};width:{min(pct,100):.1f}%;height:100%;border-radius:4px;"></div>
      </div>
      <div style="display:flex;justify-content:space-between;font-size:11px;color:#aaa;margin-top:4px;">
        <span>반감기</span><span>다음 반감기</span>
      </div>
    </div>
    <div style="display:flex;gap:12px;flex-wrap:wrap;margin-top:8px;">
      {_card("경과일", f"{h['경과일']}일", "")}
      {_card("D-day", f"D-{h['D-day']}  ({h['다음반감기_추정']})", "[추정]")}
      {_card("현재 단계", h["단계"], "")}
    </div>
    <div style="font-size:11px;color:#aaa;margin-top:8px;">⚠ 반감기 사이클은 과거 패턴 참고용. 미래 수익 보장 없음.</div>'''

def _section_news(news):
    seen_titles = set()
    deduped = []
    for n in news:
        title_key = n["제목"][:40] if n["제목"] else ""
        if title_key in seen_titles:
            continue
        seen_titles.add(title_key)
        deduped.append(n)

    cats = {}
    for n in deduped:
        cats.setdefault(n["분류"], []).append(n)
    blocks = ""
    for cat, arts in cats.items():
        items = ""
        for a in arts:
            src = a.get("출처") or ""
            items += f'''
            <li style="margin:7px 0;font-size:13px;line-height:1.4;">
              <a href="{a["링크"]}" style="color:#1a4ba8;text-decoration:none;">{a["제목"]}</a>
              <span style="color:#aaa;font-size:11px;"> · {src} · {a["언어"]}</span>
            </li>'''
        blocks += f'''
        <div style="margin-bottom:16px;">
          <div style="font-weight:700;color:#111;font-size:14px;margin-bottom:4px;">{cat}</div>
          <ul style="margin:0;padding-left:18px;">{items}</ul>
        </div>'''
    return f'''
    <h2 style="{H2}">⑤ 뉴스 헤드라인</h2>
    <div style="{WHY}">법률·기술·지정학 중장기 내러티브 (최근 7일)</div>
    {blocks}'''

# ══════════════════════════════════════════════════════════════
# ⑥ USDC 트래킹 / ⑦ 스테이블코인 관련주 브리핑
#   수집 실패 시 해당 블록만 '수집 불가' 표기 (펀딩비와 같은 방식 — 뉴스레터 전체는 계속 생성)
# ══════════════════════════════════════════════════════════════
UP, DOWN = "#2f8f5b", "#c0392b"
GRID3 = "display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:0 12px;"
NA = '<div style="font-size:13px;color:#999;margin:8px 0;">수집 불가 — 다음 실행 때 재시도</div>'

def _signed(v, unit="", digits=2):
    if v is None:
        return "—"
    color = UP if v >= 0 else DOWN
    return f'<span style="color:{color};">{"+" if v >= 0 else ""}{v:,.{digits}f}{unit}</span>'

def _load_quarterly(path="usdc_quarterly.json"):
    full = os.path.join(os.path.dirname(os.path.abspath(__file__)), path)
    try:
        with open(full, encoding="utf-8-sig") as f:
            return json.load(f).get("quarters", [])
    except Exception as e:
        print(f"[경고] {path} 읽기 실패 (무시): {e}")
        return []

def _dist_ratio(q):
    """유통비용 비율 = 유통비용 ÷ (총매출 − 일회성 매출). 일회성(예: ARC 프리세일)은 유통비용이 붙지 않아 분모에서 제외."""
    rev, dist = q.get("총매출_M"), q.get("유통비용_M")
    if not rev or dist is None:
        return None
    base = rev - (q.get("일회성_M") or 0)
    return dist / base if base > 0 else None

def _section_usdc(m, chains, peg, tbill, quarters):
    html = f'''
    <h2 style="{H2}">⑥ USDC 트래킹</h2>
    <div style="{WHY}">Circle 매출 ≈ USDC 잔액 × 단기금리 — 잔액이 다시 늘어나는지가 핵심. 감소 지속 시 매수 보류</div>'''

    # 최근 확정 유통비용 비율 (분기 수동 입력)
    dist_ratio = None
    for q in reversed(quarters):
        dist_ratio = _dist_ratio(q)
        if dist_ratio is not None:
            break

    # ── 신호 박스 ──
    if m:
        up = m["30d순발행_B"] >= 0
        lines = [f'{"🟢" if up else "🔴"} 30일 순발행 <b>{_signed(m["30d순발행_B"], "B")}</b> '
                 f'({_signed(m["30d%"], "%")}) — {"증가" if up else "감소"} 추세']
        if m["연속상환주"] >= 3:
            lines.append(f'⚠️ 주간 상환 우위 <b>{m["연속상환주"]}주 연속</b> — 추가 매수 보류 구간')
        elif m["연속상환주"] > 0:
            lines.append(f'주간 상환 우위 {m["연속상환주"]}주 연속 (3주 이상이면 경고)')
        else:
            lines.append('최근 주 순발행 플러스')
        if peg and peg.get("가격") is not None and peg["가격"] < peg["경고기준"]:
            lines.append(f'🚨 페그 이탈 — USDC ${peg["가격"]:.4f}')
        html += f'''
    <div style="background:#f8f8f8;border-radius:8px;padding:14px 16px;margin:6px 0 10px;font-size:14px;line-height:1.8;">
      {"<br>".join(lines)}
      <div style="font-size:11px;color:#aaa;margin-top:4px;">DefiLlama 기준일 {m["기준일"]}</div>
    </div>'''

    # ── KPI 카드 ──
    cards = ""
    if m:
        cards += _card("USDC 유통량", f'${m["유통량_B"]:,.1f}B', f'30일 {_signed(m["30d%"], "%")}')
        cards += _card("순발행 7일 / 30일", f'{_signed(m["7d순발행_B"], "B")} / {_signed(m["30d순발행_B"], "B")}',
                       "발행−상환 (일별 유통량 차분 프록시)")
        cards += _card("스테이블 점유율", f'USDC {m["점유율%"]:.1f}% · USDT {m["USDT점유율%"]:.1f}%',
                       f'USDC 30일 변화 {_signed(m["점유율30d변화pp"], "%p")}')
    if tbill:
        cards += _card("3개월 미 국채금리", f'{tbill["금리%"]:.2f}%', f'준비금 수익률 상한 프록시 · {tbill["기준일"]}')
    if m and tbill:
        gross = m["유통량_B"] * tbill["금리%"] / 100
        why = "유통량 × 3M 금리 [추정]"
        body = f"${gross:,.2f}B"
        if dist_ratio is not None:
            body += f' → Circle 몫 ${gross * (1 - dist_ratio):,.2f}B'
            why += f" · 유통비용 {dist_ratio*100:.0f}% 차감"
        cards += _card("연환산 준비금 수익", body, why)
    if peg:
        pv = peg.get("가격")
        cards += _card("페그", f"${pv:.4f}" if pv is not None else "가격 미제공",
                       f'{peg["경고기준"]} 미만이면 경고')
    html += f'<div style="{GRID3}">{cards}</div>' if cards else NA

    # ── 차트 ──
    if m:
        s, f = m["시계열"], m["일별순발행"]
        wk = m["주간순발행"]
        wk_vals = [w["순발행_B"] for w in wk]
        html += f'''
    <div style="display:flex;gap:16px;margin-top:16px;flex-wrap:wrap;">
      <div style="flex:1;min-width:280px;"><canvas id="chartUSDC"></canvas></div>
      <div style="flex:1;min-width:280px;"><canvas id="chartUSDCShare"></canvas></div>
    </div>
    <div style="display:flex;gap:16px;margin-top:16px;flex-wrap:wrap;">
      <div style="flex:1;min-width:280px;"><canvas id="chartUSDCFlow"></canvas></div>
      <div style="flex:1;min-width:280px;"><canvas id="chartUSDCWeek"></canvas></div>
    </div>
    <script>
    const usdcBarColor = vals => vals.map(v => v >= 0 ? "rgba(47,143,91,0.75)" : "rgba(192,57,43,0.75)");
    new Chart(document.getElementById("chartUSDC"), {{
      type: "line",
      data: {{ labels: {json.dumps(s["날짜"])},
        datasets: [{{ label: "USDC 유통량 (B$, 90일)", data: {json.dumps(s["유통량_B"])},
          borderColor: "#2775ca", backgroundColor: "rgba(39,117,202,0.08)",
          borderWidth: 2, pointRadius: 0, tension: 0.3, fill: true }}] }},
      options: {{ plugins: {{ legend: {{ display: true }} }} }}
    }});
    new Chart(document.getElementById("chartUSDCShare"), {{
      type: "line",
      data: {{ labels: {json.dumps(s["날짜"])},
        datasets: [{{ label: "USDC 점유율 (%, 90일)", data: {json.dumps(s["점유율%"])},
          borderColor: "#8e44ad", backgroundColor: "rgba(142,68,173,0.08)",
          borderWidth: 2, pointRadius: 0, tension: 0.3 }}] }},
      options: {{ plugins: {{ legend: {{ display: true }} }} }}
    }});
    const usdcFlow = {json.dumps(f["순발행_B"])};
    new Chart(document.getElementById("chartUSDCFlow"), {{
      type: "bar",
      data: {{ labels: {json.dumps(f["날짜"])},
        datasets: [{{ label: "일별 순발행 (B$, 30일)", data: usdcFlow, backgroundColor: usdcBarColor(usdcFlow) }}] }},
      options: {{ plugins: {{ legend: {{ display: true }} }} }}
    }});
    const usdcWeek = {json.dumps(wk_vals)};
    new Chart(document.getElementById("chartUSDCWeek"), {{
      type: "bar",
      data: {{ labels: {json.dumps([w["주"] for w in wk])},
        datasets: [{{ label: "주간 순발행 (B$, 8주 · 주말일 기준)", data: usdcWeek, backgroundColor: usdcBarColor(usdcWeek) }}] }},
      options: {{ plugins: {{ legend: {{ display: true }} }} }}
    }});
    </script>'''

    # ── 체인별 분포 ──
    html += '<div style="font-size:13px;font-weight:700;color:#555;margin:22px 0 6px;">체인별 분포</div>'
    if chains:
        rows = ""
        for c in chains["체인"]:
            hl = c["체인"] == "Base"
            color = "#1652f0" if hl else "#9aa5b1"
            rows += f'''
      <div style="display:flex;align-items:center;margin:5px 0;font-size:13px;">
        <div style="width:110px;color:#333;{"font-weight:700;" if hl else ""}">{c["체인"]}</div>
        <div style="flex:1;background:#f0f1f3;border-radius:4px;height:16px;">
          <div style="width:{c["비중%"]}%;height:100%;background:{color};border-radius:4px;"></div>
        </div>
        <div style="width:150px;text-align:right;color:#666;font-size:12px;">${c["잔액_B"]:,.1f}B · {c["비중%"]:.1f}%</div>
      </div>'''
        base = chains.get("Base비중%")
        rows += (f'<div style="font-size:11px;color:#aaa;margin-top:4px;">Base = Coinbase 체인 → Coinbase 의존도 프록시'
                 f'{f" (현재 {base:.1f}%)" if base is not None else ""}. Open USD 확산 시 이 비중 변화 확인</div>')
        html += rows
    else:
        html += NA

    # ── 분기 실적 (수동 입력: usdc_quarterly.json) ──
    html += '<div style="font-size:13px;font-weight:700;color:#555;margin:22px 0 6px;">Circle 분기 지표 (수동 입력 · usdc_quarterly.json)</div>'
    if quarters:
        def cell(v, fmt):
            return "—" if v is None else fmt.format(v)
        trs = ""
        for q in quarters:
            r_ = _dist_ratio(q)
            ratio = r_ * 100 if r_ is not None else None
            trs += f'''
        <tr>
          <td style="padding:6px 10px;border-top:1px solid #eee;">{q["분기"]}</td>
          <td style="padding:6px 10px;text-align:right;border-top:1px solid #eee;">{cell(q.get("총매출_M"), "${:,.0f}M")}</td>
          <td style="padding:6px 10px;text-align:right;border-top:1px solid #eee;">{cell(ratio, "{:.0f}%")}</td>
          <td style="padding:6px 10px;text-align:right;border-top:1px solid #eee;">{cell(q.get("준비금수익률%"), "{:.1f}%")}</td>
          <td style="padding:6px 10px;text-align:right;border-top:1px solid #eee;">{cell(q.get("기말USDC_B"), "${:,.1f}B")}</td>
          <td style="padding:6px 10px;border-top:1px solid #eee;font-size:11px;color:#888;">{q.get("메모", "")}</td>
        </tr>'''
        html += f'''
    <table style="width:100%;border-collapse:collapse;font-size:13px;">
      <tr style="background:#f0f1f3;color:#555;font-size:12px;">
        <th style="padding:6px 10px;text-align:left;">분기</th>
        <th style="padding:6px 10px;text-align:right;">총매출</th>
        <th style="padding:6px 10px;text-align:right;">유통비용 비율<br><span style="font-weight:400;font-size:10px;">일회성 제외</span></th>
        <th style="padding:6px 10px;text-align:right;">준비금 수익률</th>
        <th style="padding:6px 10px;text-align:right;">기말 USDC</th>
        <th style="padding:6px 10px;text-align:left;">메모</th>
      </tr>{trs}
    </table>'''
    else:
        html += NA

    html += ('<div style="font-size:11px;color:#aaa;margin-top:10px;">출처: DefiLlama stablecoins · Yahoo ^IRX · Circle 분기보고서. '
             '순발행은 일별 유통량 차분 프록시 — 공식 주간 발행·상환은 circle.com/transparency 에서 대조.</div>')
    return html


STOCK_COLORS = {"CRCL": "#7b61ff", "COIN": "#1652f0", "HOOD": "#00a86b", "BTC-USD": "#f7931a"}

def _section_stable_briefing(briefings, trend):
    html = f'''
    <h2 style="{H2}">⑦ 스테이블코인 관련주 브리핑</h2>
    <div style="{WHY}">반도체 대시보드 '종목 브리핑'과 같은 지표 · BTC 대비 디커플링 여부 확인</div>'''

    # ── 6개월 추이 (주간, 첫 주=100) ──
    if trend:
        ds = []
        for t, vals in trend["지수"].items():
            is_bench = t == trend["기준"]
            ds.append({"label": f'{t} ({vals[-1]:.0f})', "data": vals,
                       "borderColor": STOCK_COLORS.get(t, "#888"), "borderWidth": 2,
                       "borderDash": [6, 4] if is_bench else [], "pointRadius": 2, "tension": 0.3, "fill": False})
        html += f'''
    <div style="font-size:13px;font-weight:700;color:#555;margin:6px 0;">6개월 추이 (주간 · 첫 주=100 · 점선=BTC)</div>
    <div><canvas id="chartStableTrend" style="width:100%;height:300px;"></canvas></div>
    <script>
    new Chart(document.getElementById("chartStableTrend"), {{
      type: "line",
      data: {{ labels: {json.dumps([d[2:] for d in trend["날짜"]])}, datasets: {json.dumps(ds, ensure_ascii=False)} }},
      options: {{ responsive: true, plugins: {{ legend: {{ display: true }} }} }}
    }});
    </script>
    <div style="font-size:11px;color:#aaa;margin:4px 0 14px;">관련주가 BTC 점선과 같이 움직이면 '크립토 바스켓'으로 거래되는 중, 벌어지면 디커플링.</div>'''
    else:
        html += NA

    # ── 종목 카드 (semi 종목 브리핑과 동일 필드) ──
    if not briefings:
        return html + NA
    def stat(label, value):
        return (f'<div><div style="font-size:11px;color:#888;">{label}</div>'
                f'<div style="font-size:14px;font-weight:600;">{value}</div></div>')
    for b in briefings:
        news = "".join(
            f'<div style="padding:3px 0;font-size:12px;"><a href="{n["링크"]}" style="color:#1a4ba8;text-decoration:none;">▸ {n["제목"]}</a>'
            f'<span style="color:#aaa;font-size:10px;"> · {n.get("출처") or ""}</span></div>'
            for n in (b.get("news") or []))
        html += f'''
    <div style="border:1px solid #e4e6e9;border-radius:8px;padding:14px 16px;margin:10px 0;">
      <div style="display:flex;gap:10px;align-items:baseline;flex-wrap:wrap;margin-bottom:10px;">
        <span style="font-size:17px;font-weight:700;color:#111;">{b["ticker"]}</span>
        <span style="font-size:12px;color:#888;">{b.get("krName") or ""} · {b["name"]}</span>
        <span style="font-size:16px;font-weight:700;margin-left:auto;">${b["price"]:,.2f}</span>
        <span style="font-size:10px;color:#aaa;">{b["date"]}</span>
      </div>
      <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(100px,1fr));gap:8px;">
        {stat("1D", _pct(b["d1"]))}{stat("7D", _pct(b["d7"]))}{stat("30D", _pct(b["d30"]))}{stat("YTD", _pct(b["ytd"]))}
        {stat("52주 고점比", _pct(b["offHigh52w"]))}
        {stat("거래량/21일평균", "—" if b["volRatioPct"] is None else f'{b["volRatioPct"]:.0f}%')}
        {stat("공매도/유통주식", "수집 불가" if b["shortPctFloat"] is None else f'{b["shortPctFloat"]:.2f}%')}
        {stat("Days to Cover", "—" if b["shortRatio"] is None else b["shortRatio"])}
      </div>
      {f'<div style="border-top:1px solid #eee;margin-top:10px;padding-top:6px;">{news}</div>' if news else ""}
    </div>'''
    return html

def _collect_usdc_and_stocks():
    """⑥⑦ 데이터 수집. 항목별 실패는 None으로 두고 계속 (펀딩비와 같은 처리)."""
    def safe(label, fn, *a):
        try:
            return fn(*a)
        except Exception as e:
            print(f"[경고] {label} 수집 실패 (무시): {type(e).__name__}: {e}")
            return None
    m      = safe("USDC 지표", crypto_fetch.fetch_usdc_metrics)
    chains = safe("USDC 체인분포", crypto_fetch.fetch_usdc_chains)
    peg    = safe("USDC 페그", crypto_fetch.fetch_usdc_peg)
    tbill  = safe("3M 국채금리", crypto_fetch.fetch_tbill_3m)
    trend  = safe("관련주 추이", crypto_fetch.fetch_stable_trend)
    briefings = []
    for t, kr in crypto_fetch.STABLE_STOCKS.items():
        b = safe(f"{t} 브리핑", crypto_fetch.fetch_one_briefing, t, kr)
        if b is None:
            continue
        b["news"] = safe(f"{t} 뉴스", crypto_news.fetch_ticker_news, t, b["name"]) or []
        briefings.append(b)
    return m, chains, peg, tbill, trend, briefings

def build_html():
    prices        = crypto_fetch.fetch_prices()
    price_series  = crypto_fetch.fetch_price_series()
    fg            = crypto_fetch.fetch_fear_greed()
    fg_series     = crypto_fetch.fetch_fear_greed_series()
    stable        = crypto_fetch.fetch_stablecoin_mcap()
    stable_series = crypto_fetch.fetch_stablecoin_series()
    try:
        funding = crypto_fetch.fetch_funding_rates()
    except Exception as e:
        print(f"[경고] 펀딩비 수집 실패 (무시): {e}")
        funding = []
    halving_cyc   = crypto_fetch.halving_cycle()
    stable_stocks = crypto_fetch.fetch_stable_stocks()
    news          = crypto_news.fetch_news()
    bills_html    = render_html()
    usdc_m, usdc_chains, usdc_peg, tbill, stable_trend, stable_briefings = _collect_usdc_and_stocks()
    quarters      = _load_quarterly()

    today = datetime.date.today().isoformat()

    return f"""<!DOCTYPE html>
<html lang="ko"><head>
<meta charset="utf-8">
<title>크립토 트렌드 뉴스레터</title>
</head>
<body style="font-family:'Malgun Gothic',sans-serif;background:#fff;padding:24px;max-width:860px;margin:0 auto;color:#222;">
  <h1 style="font-size:22px;color:#111;margin-bottom:2px;">🪙 크립토 중장기 트렌드 뉴스레터</h1>
  <div style="font-size:12px;color:#999;margin-bottom:8px;">{today} · 10년 보유 관점 · 트렌드 파악용</div>
  {_section_prices(prices, price_series, stable_stocks)}
  {_section_indicators(fg, fg_series, funding, stable, stable_series)}
  {_section_halving(halving_cyc)}
  {bills_html}
  {_section_news(news)}
  {_section_usdc(usdc_m, usdc_chains, usdc_peg, tbill, quarters)}
  {_section_stable_briefing(stable_briefings, stable_trend)}
</body></html>"""

if __name__ == "__main__":
    html = build_html()
    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"생성 완료 → {out_path}")
