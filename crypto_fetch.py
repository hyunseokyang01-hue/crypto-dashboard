"""
crypto_fetch.py — 암호화폐 중장기(10년) 트렌드 지표 수집 (Step A)
용도: run_crypto_daily.py에서 호출 → 결과 반환 → HTML/메일로 전달
설계: step1_fetch.py와 동일 역할 (순수 수집 함수만. 저장·발송 로직 없음)
실패 시 예외를 그대로 raise → 상위 오케스트레이터에서 재시도/스킵 판단
"""
import requests
import datetime
import yfinance as yf

VS_CURRENCY = "usd"
COIN_IDS = ["bitcoin", "ethereum"]
FUNDING_SYMBOLS = ["BTCUSDT", "ETHUSDT"]
NEXT_HALVING_DATE = datetime.date(2028, 4, 20)
LAST_HALVING_DATE = datetime.date(2024, 4, 20)
STABLE_STOCKS = {"COIN": "코인베이스", "HOOD": "로빈후드", "CRCL": "써클"}
TIMEOUT = 10


def fetch_prices(coin_ids=COIN_IDS, vs=VS_CURRENCY):
    url = "https://api.coingecko.com/api/v3/coins/markets"
    params = {"vs_currency": vs, "ids": ",".join(coin_ids),
              "price_change_percentage": "24h,7d,30d"}
    r = requests.get(url, params=params, timeout=TIMEOUT)
    r.raise_for_status()
    out = []
    for c in r.json():
        out.append({
            "코인": c["symbol"].upper(),
            "현재가": c["current_price"],
            "24h%": c.get("price_change_percentage_24h_in_currency"),
            "7d%": c.get("price_change_percentage_7d_in_currency"),
            "30d%": c.get("price_change_percentage_30d_in_currency"),
            "전고점대비%": c.get("ath_change_percentage"),
        })
    return out


def fetch_fear_greed():
    r = requests.get("https://api.alternative.me/fng/?limit=1", timeout=TIMEOUT)
    r.raise_for_status()
    d = r.json()["data"][0]
    return {"값": int(d["value"]), "분류": d["value_classification"]}


def fetch_stablecoin_mcap():
    r = requests.get("https://stablecoins.llama.fi/stablecoincharts/all", timeout=TIMEOUT)
    r.raise_for_status()
    last = r.json()[-1]
    total = last["totalCirculating"]["peggedUSD"]
    return {"총시총_USD": total}


def fetch_funding_rates(symbols=FUNDING_SYMBOLS):
    out = []
    for sym in symbols:
        # Binance는 GitHub Actions(미국 IP)를 451로 차단 → OKX USDT 무기한(8h 펀딩)으로 대체
        inst = sym.replace("USDT", "-USDT-SWAP")   # BTCUSDT → BTC-USDT-SWAP
        r = requests.get("https://www.okx.com/api/v5/public/funding-rate",
                         params={"instId": inst}, timeout=TIMEOUT)
        r.raise_for_status()
        d = r.json()["data"][0]
        out.append({"심볼": sym, "펀딩비%": float(d["fundingRate"]) * 100})
    return out


def halving_countdown(target=NEXT_HALVING_DATE):
    return {"다음반감기_추정": target.isoformat(),
            "D-day": (target - datetime.date.today()).days}


def fetch_price_series(coin_ids=COIN_IDS, vs=VS_CURRENCY, days=7):
    out = {}
    for cid in coin_ids:
        url = f"https://api.coingecko.com/api/v3/coins/{cid}/market_chart"
        params = {"vs_currency": vs, "days": days, "interval": "daily"}
        r = requests.get(url, params=params, timeout=TIMEOUT)
        r.raise_for_status()
        prices = r.json()["prices"]
        sym = "BTC" if cid == "bitcoin" else ("ETH" if cid == "ethereum" else cid.upper())
        out[sym] = {
            "날짜": [datetime.datetime.utcfromtimestamp(p[0]/1000).strftime("%m-%d") for p in prices],
            "가격": [round(p[1], 2) for p in prices],
        }
    return out


def fetch_fear_greed_series(limit=30):
    r = requests.get(f"https://api.alternative.me/fng/?limit={limit}", timeout=TIMEOUT)
    r.raise_for_status()
    data = list(reversed(r.json()["data"]))
    return {
        "날짜": [datetime.datetime.utcfromtimestamp(int(d["timestamp"])).strftime("%m-%d") for d in data],
        "값": [int(d["value"]) for d in data],
    }


def fetch_stablecoin_series(days=30):
    r = requests.get("https://stablecoins.llama.fi/stablecoincharts/all", timeout=TIMEOUT)
    r.raise_for_status()
    hist = r.json()[-days:]
    return {
        "날짜": [datetime.datetime.utcfromtimestamp(int(h["date"])).strftime("%m-%d") for h in hist],
        "시총_B": [round(h["totalCirculating"]["peggedUSD"]/1e9, 1) for h in hist],
    }


def fetch_stable_stocks(stocks=STABLE_STOCKS):
    out = []
    for ticker, name in stocks.items():
        try:
            hist = yf.Ticker(ticker).history(period="5d", auto_adjust=True).dropna(subset=["Close"])
            if len(hist) >= 2:
                prev, last = float(hist["Close"].iloc[-2]), float(hist["Close"].iloc[-1])
                chg = round((last - prev) / prev * 100, 2)
            elif len(hist) == 1:
                last, chg = float(hist["Close"].iloc[-1]), None
            else:
                last, chg = None, None
            out.append({"티커": ticker, "이름": name,
                        "현재가": round(last, 2) if last else None, "전일대비%": chg})
        except Exception as e:
            print(f"{ticker} 수집 실패: {e}")
            out.append({"티커": ticker, "이름": name, "현재가": None, "전일대비%": None})
    return out


def halving_cycle(last=LAST_HALVING_DATE, target=NEXT_HALVING_DATE):
    today = datetime.date.today()
    total = (target - last).days
    elapsed = (today - last).days
    pct = round(elapsed / total * 100, 1)
    if pct < 25:   stage = "반감기 직후 (축적기)"
    elif pct < 55: stage = "상승기"
    elif pct < 80: stage = "과열·고점 구간"
    else:          stage = "조정·바닥 구간"
    return {
        "지난반감기": last.isoformat(),
        "다음반감기_추정": target.isoformat(),
        "D-day": (target - today).days,
        "경과일": elapsed,
        "진행률%": pct,
        "단계": stage,
    }


# ══════════════════════════════════════════════════════════════
# ⑥ USDC 트래킹 — Circle 매출 ≈ USDC 잔액 × 단기금리 의 '수량' 변수 추적
#   소스: DefiLlama stablecoins (무료·키 불필요), 금리는 yfinance ^IRX
#   순발행 = DefiLlama 일별 유통량 차분 (프록시). Circle 공식 주간 mint/burn은
#   circle.com/transparency 에 PDF/웹으로만 공개 → API 없음, 주 1회 수동 대조.
# ══════════════════════════════════════════════════════════════
LLAMA = "https://stablecoins.llama.fi"
USDC_ID = 2
USDT_ID = 1
PEG_ALERT = 0.995          # 이 값 미만이면 페그 이탈 경고
TBILL_TICKER = "^IRX"      # 13주(3개월) 미국 국채 금리, % 단위


def _llama_hist(stablecoin_id=None):
    """DefiLlama 일별 유통량 이력 → {date(int): 유통량(USD)}"""
    url = f"{LLAMA}/stablecoincharts/all"
    params = {"stablecoin": stablecoin_id} if stablecoin_id else None
    r = requests.get(url, params=params, timeout=TIMEOUT)
    r.raise_for_status()
    out = {}
    for h in r.json():
        v = (h.get("totalCirculating") or {}).get("peggedUSD")
        if v is not None:
            out[int(h["date"])] = float(v)
    if not out:
        raise ValueError(f"DefiLlama 이력 비어있음 (stablecoin={stablecoin_id})")
    return out


def _md(ts):
    return datetime.datetime.utcfromtimestamp(ts).strftime("%m-%d")


def fetch_usdc_metrics(days=90, flow_days=30, weeks=8):
    """USDC 유통량·순발행·점유율 지표.
    - 유통량 시계열(days일), 일별 순발행(flow_days일), 주간 순발행(weeks주, 최신 주부터 7일 블록)
    - 점유율 = USDC / 스테이블 전체, USDT 점유율 병기
    - 연속 상환 주수 = 최근 주부터 거꾸로 센 '주간 순발행 < 0' 연속 횟수"""
    usdc = _llama_hist(USDC_ID)
    usdt = _llama_hist(USDT_ID)
    total = _llama_hist(None)

    dates = sorted(d for d in usdc if d in total)
    need = max(days, weeks * 7) + 1
    if len(dates) < need:
        raise ValueError(f"USDC 이력 부족: {len(dates)}일 (필요 {need}일)")

    def circ_at(i):
        return usdc[dates[i]]

    last = circ_at(-1)
    d7, d30 = circ_at(-8), circ_at(-31)
    share = usdc[dates[-1]] / total[dates[-1]] * 100
    share_30 = usdc[dates[-31]] / total[dates[-31]] * 100
    usdt_share = usdt.get(dates[-1], 0) / total[dates[-1]] * 100

    # 일별 순발행 (B$)
    flow_dates = dates[-(flow_days + 1):]
    daily_flow = [round((usdc[b] - usdc[a]) / 1e9, 3)
                  for a, b in zip(flow_dates[:-1], flow_dates[1:])]

    # 주간 순발행 (B$) — 최신일 기준 7일 블록, 오래된 주 → 최신 주 순
    weekly = []
    for k in range(weeks, 0, -1):
        end_i, start_i = -1 - 7 * (k - 1), -1 - 7 * k
        weekly.append({
            "주": _md(dates[end_i]),
            "순발행_B": round((usdc[dates[end_i]] - usdc[dates[start_i]]) / 1e9, 2),
        })
    streak = 0
    for w in reversed(weekly):
        if w["순발행_B"] < 0:
            streak += 1
        else:
            break

    series = dates[-days:]
    return {
        "기준일": datetime.datetime.utcfromtimestamp(dates[-1]).strftime("%Y-%m-%d"),
        "유통량_B": round(last / 1e9, 2),
        "7d순발행_B": round((last - d7) / 1e9, 2),
        "30d순발행_B": round((last - d30) / 1e9, 2),
        "30d%": round((last / d30 - 1) * 100, 2),
        "점유율%": round(share, 2),
        "점유율30d변화pp": round(share - share_30, 2),
        "USDT점유율%": round(usdt_share, 2),
        "연속상환주": streak,
        "시계열": {
            "날짜": [_md(d) for d in series],
            "유통량_B": [round(usdc[d] / 1e9, 2) for d in series],
            "점유율%": [round(usdc[d] / total[d] * 100, 2) for d in series],
        },
        "일별순발행": {"날짜": [_md(d) for d in flow_dates[1:]], "순발행_B": daily_flow},
        "주간순발행": weekly,
    }


def fetch_usdc_chains(top=6):
    """체인별 USDC 분포 (상위 top개 + 기타). Base = Coinbase 체인 → Coinbase 의존도 프록시."""
    r = requests.get(f"{LLAMA}/stablecoin/{USDC_ID}", timeout=60)  # 응답 ~4MB
    r.raise_for_status()
    d = r.json()
    bal = {}
    cur = d.get("currentChainBalances")
    if cur:
        for chain, v in cur.items():
            amt = (v or {}).get("peggedUSD")
            if amt:
                bal[chain] = float(amt)
    else:  # currentChainBalances가 없으면 chainBalances의 마지막 tokens 값 사용
        for chain, v in (d.get("chainBalances") or {}).items():
            toks = (v or {}).get("tokens") or []
            amt = (toks[-1].get("circulating") or {}).get("peggedUSD") if toks else None
            if amt:
                bal[chain] = float(amt)
    if not bal:
        raise ValueError("USDC 체인별 잔액 없음")
    tot = sum(bal.values())
    ranked = sorted(bal.items(), key=lambda kv: kv[1], reverse=True)
    out = [{"체인": c, "잔액_B": round(a / 1e9, 2), "비중%": round(a / tot * 100, 1)}
           for c, a in ranked[:top]]
    rest = sum(a for _, a in ranked[top:])
    if rest > 0:
        out.append({"체인": "기타", "잔액_B": round(rest / 1e9, 2), "비중%": round(rest / tot * 100, 1)})
    base = bal.get("Base")
    return {"체인": out,
            "Base비중%": round(base / tot * 100, 1) if base else None}


def fetch_usdc_peg():
    """USDC 시장가격 (페그 점검). price가 null이면 None (0으로 취급 금지)."""
    r = requests.get(f"{LLAMA}/stablecoins", params={"includePrices": "true"}, timeout=TIMEOUT)
    r.raise_for_status()
    for a in r.json().get("peggedAssets", []):
        if str(a.get("id")) == str(USDC_ID):
            p = a.get("price")
            return {"가격": float(p) if isinstance(p, (int, float)) else None,
                    "경고기준": PEG_ALERT}
    raise ValueError("USDC가 peggedAssets에 없음")


def fetch_tbill_3m():
    """3개월 미국 국채 금리(%) — Circle 준비금 수익률의 상한 프록시."""
    h = yf.Ticker(TBILL_TICKER).history(period="10d").dropna(subset=["Close"])
    if h.empty:
        raise ValueError(f"{TBILL_TICKER}: 금리 이력 없음")
    return {"금리%": round(float(h["Close"].iloc[-1]), 3),
            "기준일": h.index[-1].strftime("%Y-%m-%d")}


# ══════════════════════════════════════════════════════════════
# ⑦ 스테이블코인 관련주 브리핑 — semi-dashboard/semi_fetch.py와 동일 로직
#   (fetch_one_briefing · fetch_ai_cpu_metrics 복제. 대상만 STABLE_STOCKS)
# ══════════════════════════════════════════════════════════════
TREND_BENCH = "BTC-USD"   # 디커플링 확인용 기준선


def _pct_n(series, n):
    """n 거래일 전 대비 변동률(%). 데이터 부족 시 None. (semi_fetch._pct와 동일)"""
    if len(series) <= n:
        return None
    prev = series.iloc[-1 - n]
    if prev == 0:
        return None
    return (series.iloc[-1] / prev - 1) * 100


def fetch_one_briefing(ticker, kr_name=None):
    """한 종목 브리핑 데이터 수집 (semi_fetch.fetch_one_briefing과 동일 필드)."""
    tk = yf.Ticker(ticker)
    h = tk.history(period="1y", auto_adjust=True)
    if h.empty:
        raise ValueError(f"{ticker}: 가격 이력 없음 (야후 응답 비어있음)")
    close = h["Close"]
    vol = h["Volume"]
    last_date = close.index[-1].strftime("%Y-%m-%d")
    last = float(close.iloc[-1])

    this_year = close.index[-1].year
    ytd_series = close[close.index.year == this_year]
    ytd = (last / float(ytd_series.iloc[0]) - 1) * 100 if len(ytd_series) > 1 else None

    hi52 = float(close.max())
    off_high = (last / hi52 - 1) * 100 if hi52 else None

    vol_last = int(vol.iloc[-1]) if len(vol) else None
    vol_avg21 = float(vol.tail(21).mean()) if len(vol) >= 5 else None
    vol_ratio = (vol_last / vol_avg21 * 100) if (vol_last and vol_avg21) else None

    short_pct_float = None
    short_ratio = None
    name = ticker
    try:
        info = tk.info
        name = info.get("shortName") or ticker
        spf = info.get("shortPercentOfFloat")
        short_pct_float = spf * 100 if spf is not None else None
        short_ratio = info.get("shortRatio")
    except Exception:
        pass  # 시세만으로 브리핑 진행 (공매도는 '수집 불가' 표기)

    return {
        "ticker": ticker,
        "name": name,
        "krName": kr_name,
        "date": last_date,
        "price": round(last, 2),
        "d1": _pct_n(close, 1),
        "d7": _pct_n(close, 5),      # 5거래일 ≈ 7일
        "d30": _pct_n(close, 21),    # 21거래일 ≈ 30일
        "ytd": ytd,
        "offHigh52w": off_high,
        "volume": vol_last,
        "volRatioPct": vol_ratio,
        "shortPctFloat": short_pct_float,
        "shortRatio": short_ratio,
    }


def fetch_stable_trend(stocks=STABLE_STOCKS, bench=TREND_BENCH):
    """관련주 + BTC 주간 추이 (6개월, 첫 주=100). semi_fetch.fetch_ai_cpu_metrics와 동일 방식."""
    tickers = list(stocks.keys()) + [bench]
    df = yf.download(tickers, period="6mo", interval="1wk",
                     auto_adjust=True, progress=False)["Close"]
    df = df.dropna(how="all").ffill().dropna(axis=1, how="all").bfill()
    if df.empty or len(df) < 2:
        raise ValueError("관련주 추이: 주간 종가 다운로드 실패/부족")
    idx = df / df.iloc[0] * 100
    return {
        "날짜": [d.strftime("%Y-%m-%d") for d in df.index],
        "지수": {t: [round(float(v), 1) for v in idx[t]] for t in idx.columns},
        "기준": bench,
    }
