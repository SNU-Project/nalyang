/* ============================================================
   api/search.js — 전 세계 상장 주식/ETF/암호화폐 실시간 검색 API
   ============================================================ */
export default async function handler(req, res) {
  // CORS 헤더 설정
  res.setHeader("Access-Control-Allow-Origin", "*");
  res.setHeader("Access-Control-Allow-Methods", "GET, OPTIONS");
  if (req.method === "OPTIONS") return res.status(200).end();

  const q = req.query.q || req.query.query;
  if (!q) return res.status(200).json({ quotes: [] });

  try {
    const targetUrl = `https://query1.finance.yahoo.com/v1/finance/search?q=${encodeURIComponent(q)}&quotesCount=15&newsCount=0`;
    const response = await fetch(targetUrl, {
      headers: {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
      }
    });

    if (!response.ok) {
      return res.status(response.status).json({ error: "검색 API 호출 실패" });
    }

    const data = await response.json();
    const quotes = (data.quotes || []).map((item) => ({
      symbol: item.symbol,
      name: item.longname || item.shortname || item.symbol,
      exchange: item.exchDisp || item.exchange || "",
      quoteType: item.quoteType || "EQUITY",
      category: item.quoteType === "EQUITY" ? "주식" : (item.quoteType === "ETF" ? "ETF" : (item.quoteType === "CRYPTOCURRENCY" ? "암호화폐" : "지수/원자재")),
      score: item.score || 0
    }));

    return res.status(200).json({ quotes });
  } catch (error) {
    console.error("Search API Error:", error);
    return res.status(500).json({ error: "실시간 검색 중 오류 발생" });
  }
}
