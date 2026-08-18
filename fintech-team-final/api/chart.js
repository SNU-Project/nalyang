/* ============================================================
   api/chart.js — 실시간 주가 및 10년 시계열 데이터 파이프라인
   ============================================================ */
export default async function handler(req, res) {
  res.setHeader("Access-Control-Allow-Origin", "*");
  res.setHeader("Access-Control-Allow-Methods", "GET, OPTIONS");
  if (req.method === "OPTIONS") return res.status(200).end();

  const symbol = req.query.symbol || req.query.id;
  if (!symbol) return res.status(400).json({ error: "symbol 파라미터가 필요합니다" });

  try {
    const targetUrl = `https://query1.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(symbol)}?range=10y&interval=1mo`;
    const response = await fetch(targetUrl, {
      headers: {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
      }
    });

    if (!response.ok) {
      return res.status(response.status).json({ error: "실시간 차트 API 호출 실패" });
    }

    const data = await response.json();
    const result = data.chart?.result?.[0];
    if (!result) return res.status(404).json({ error: "시계열 데이터를 찾을 수 없습니다" });

    const meta = result.meta || {};
    const timestamps = result.timestamp || [];
    const closes = result.indicators?.quote?.[0]?.close || [];
    const livePrice = meta.regularMarketPrice || (closes.length ? closes[closes.length - 1] : 100);

    // 10년 월별 시계열 지수(Index 100.0) 생성
    const indexMap = {};
    let basePrice = null;

    timestamps.forEach((ts, idx) => {
      const price = closes[idx];
      if (price != null && !isNaN(price)) {
        const date = new Date(ts * 1000);
        const ym = `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}`;
        if (basePrice == null) basePrice = price;
        indexMap[ym] = Number(((price / basePrice) * 100).toFixed(2));
      }
    });

    // 현재 실시간 주가(livePrice)를 최신 지점에 반영
    const now = new Date();
    const currentYM = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}`;
    if (basePrice != null && basePrice > 0) {
      indexMap[currentYM] = Number(((livePrice / basePrice) * 100).toFixed(2));
    }

    // 통계 지표 계산 (CAGR & MDD)
    const dates = Object.keys(indexMap).sort();
    const firstVal = indexMap[dates[0]] || 100;
    const lastVal = indexMap[dates[dates.length - 1]] || 100;
    const totalReturn = (lastVal - firstVal) / firstVal;
    const years = dates.length / 12 || 1;
    const cagr = Number((Math.pow(1 + totalReturn, 1 / years) - 1).toFixed(4));

    let peak = -Infinity;
    let maxMdd = 0;
    dates.forEach(d => {
      const val = indexMap[d];
      if (val > peak) peak = val;
      const dd = (val - peak) / peak;
      if (dd < maxMdd) maxMdd = dd;
    });

    return res.status(200).json({
      id: symbol.toLowerCase().replace(/[^a-z0-9]/g, '_'),
      symbol: meta.symbol || symbol,
      name: meta.longName || meta.shortName || symbol,
      category: meta.instrumentType === "EQUITY" ? "주식" : (meta.instrumentType === "ETF" ? "ETF" : "자산"),
      currency: meta.currency || "USD",
      live_price: livePrice,
      last_updated: meta.regularMarketTime ? new Date(meta.regularMarketTime * 1000).toISOString() : new Date().toISOString(),
      cagr: cagr,
      volatility: 0.22,
      mdd: { depth: Number(maxMdd.toFixed(4)) },
      index: indexMap
    });
  } catch (error) {
    console.error("Chart API Error:", error);
    return res.status(500).json({ error: "실시간 주가 로드 실패" });
  }
}
