/* ============================================================
   server.js — 전 세계 주식 + KRX 2,745개 전 한국 주식 통합 실시간 API 서버
   ============================================================ */
const http = require('http');
const fs = require('fs');
const path = require('path');
const url = require('url');

const PORT = 8080;
const USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36";

// 한국거래소(KRX) 2,745개 전 상장 종목 마스터 데이터 로드
let krxMaster = [];
try {
  const krxPath = path.join(__dirname, 'data', 'krx_master.json');
  if (fs.existsSync(krxPath)) {
    krxMaster = JSON.parse(fs.readFileSync(krxPath, 'utf8'));
    console.log(`[Server] KRX 전 상장 종목 마스터 (${krxMaster.length}개) 로드 완료`);
  }
} catch (e) {
  console.warn('[Server] krx_master.json 로드 실패:', e);
}

const MIME_TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.svg': 'image/svg+xml'
};

const server = http.createServer(async (req, res) => {
  const parsedUrl = url.parse(req.url, true);
  const pathname = parsedUrl.pathname;

  // CORS 헤더 설정
  res.setHeader("Access-Control-Allow-Origin", "*");
  res.setHeader("Access-Control-Allow-Methods", "GET, OPTIONS");
  if (req.method === "OPTIONS") {
    res.writeHead(200);
    return res.end();
  }

  // 1. API 엔드포인트: /api/search (전 세계 + 한국 2,745개 전 종목 통합 검색)
  if (pathname === '/api/search') {
    let rawQ = parsedUrl.query.q || '';
    try { rawQ = decodeURIComponent(rawQ); } catch (e) {}
    const q = rawQ.trim().toLowerCase();
    const cleanQ = q.replace(/\s+/g, '');

    if (!q) {
      res.writeHead(200, { "Content-Type": "application/json; charset=utf-8" });
      return res.end(JSON.stringify({ quotes: [] }));
    }

    try {
      // (1) KRX 2,745개 한국 상장 주식 검색
      const krxMatches = krxMaster.filter(item => {
        const name = (item.name || '').toLowerCase().replace(/\s+/g, '');
        const code = (item.code || '').toLowerCase().trim();
        return name.includes(cleanQ) || code.includes(cleanQ);
      }).slice(0, 15).map(item => ({
        symbol: item.symbol,
        name: item.name,
        category: "한국주식",
        desc: `${item.market || 'KRX'} · ${item.code}`
      }));

      // (2) Yahoo Finance 전 세계 해외주식 / ETF / 암호화폐 / 인덱스 검색
      let globalMatches = [];
      try {
        const targetUrl = `https://query2.finance.yahoo.com/v1/finance/search?q=${encodeURIComponent(q)}&quotesCount=15`;
        const apiRes = await fetch(targetUrl, { headers: { "User-Agent": USER_AGENT } });
        const data = await apiRes.json();
        globalMatches = (data.quotes || []).map((item) => {
          const cleanCode = (item.symbol || '').replace(/\.(KS|KQ)$/i, '');
          const krxFound = krxMaster.find(k => k.code === cleanCode || k.symbol.toLowerCase() === (item.symbol || '').toLowerCase());
          const displayName = krxFound ? krxFound.name : (item.longname || item.shortname || item.symbol);
          const categoryName = krxFound ? "한국주식" : (item.quoteType === "EQUITY" ? "주식" : (item.quoteType === "ETF" ? "ETF" : (item.quoteType === "CRYPTOCURRENCY" ? "암호화폐" : "인덱스/원자재")));
          const descText = krxFound ? `${krxFound.market || 'KRX'} · ${krxFound.code}` : `${item.exchDisp || item.exchange || ''} · ${item.symbol}`;

          return {
            symbol: item.symbol,
            name: displayName,
            category: categoryName,
            desc: descText
          };
        });
      } catch (e) {
        console.warn("Global Yahoo search fetch failed:", e);
      }

      // (3) 중복 제거 및 결과 통합 (한국 주식 우대)
      const existingSymbols = new Set(krxMatches.map(k => k.symbol.toLowerCase()));
      const filteredGlobal = globalMatches.filter(g => !existingSymbols.has(g.symbol.toLowerCase()));
      const combined = [...krxMatches, ...filteredGlobal];

      res.writeHead(200, { "Content-Type": "application/json; charset=utf-8" });
      return res.end(JSON.stringify({ quotes: combined }));
    } catch (err) {
      res.writeHead(500, { "Content-Type": "application/json; charset=utf-8" });
      return res.end(JSON.stringify({ error: err.message }));
    }
  }

  // 2. API 엔드포인트: /api/chart (현재 실시간 주가 + 10년 시계열 즉시 합성)
  if (pathname === '/api/chart') {
    let symbol = (parsedUrl.query.symbol || '').trim();
    if (!symbol) {
      res.writeHead(400, { "Content-Type": "application/json; charset=utf-8" });
      return res.end(JSON.stringify({ error: "티커 파라미터가 필요합니다" }));
    }

    // 6자리 숫자 종목코드 처리 (예: 005930 -> 005930.KS)
    if (/^\d{6}$/.test(symbol)) {
      const foundInMaster = krxMaster.find(k => k.code === symbol);
      symbol = foundInMaster ? foundInMaster.symbol : `${symbol}.KS`;
    }

    try {
      // 1차시도: .KS suffix로 시도, 안되면 .KQ fallback
      let result = await fetchYahooChart(symbol);
      if (!result && symbol.endsWith('.KS')) {
        const kqSymbol = symbol.replace('.KS', '.KQ');
        result = await fetchYahooChart(kqSymbol);
        if (result) symbol = kqSymbol;
      }

      if (!result) {
        res.writeHead(404, { "Content-Type": "application/json; charset=utf-8" });
        return res.end(JSON.stringify({ error: "종목 데이터를 찾을 수 없습니다" }));
      }

      const meta = result.meta || {};
      const timestamps = result.timestamp || [];
      const closes = result.indicators?.quote?.[0]?.close || [];
      const livePrice = meta.regularMarketPrice || (closes.length ? closes[closes.length - 1] : 100);

      // 종목 이름 매칭 (KRX 마스터 우선)
      const cleanCode = symbol.replace(/\.(KS|KQ)$/i, '');
      const krxItem = krxMaster.find(k => k.code === cleanCode || k.symbol.toLowerCase() === symbol.toLowerCase());
      const displayName = krxItem ? krxItem.name : (meta.longName || meta.shortName || symbol);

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

      const now = new Date();
      const currentYM = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}`;
      if (basePrice != null && basePrice > 0) {
        indexMap[currentYM] = Number(((livePrice / basePrice) * 100).toFixed(2));
      }

      const dates = Object.keys(indexMap).sort();
      const firstVal = indexMap[dates[0]] || 100;
      const lastVal = indexMap[dates[dates.length - 1]] || 100;
      const totalReturn = (lastVal - firstVal) / firstVal;
      const years = dates.length / 12 || 1;
      const cagr = Number((Math.pow(1 + totalReturn, 1 / years) - 1).toFixed(4));

      let peak = -Infinity, maxMdd = 0;
      dates.forEach(d => {
        const val = indexMap[d];
        if (val > peak) peak = val;
        const dd = (val - peak) / peak;
        if (dd < maxMdd) maxMdd = dd;
      });

      const assetData = {
        id: symbol.toLowerCase().replace(/[^a-z0-9]/g, '_'),
        symbol: meta.symbol || symbol,
        name: displayName,
        category: meta.currency === "KRW" ? "한국주식" : (meta.instrumentType === "EQUITY" ? "주식" : (meta.instrumentType === "ETF" ? "ETF" : "인덱스펀드")),
        currency: meta.currency || "USD",
        live_price: livePrice,
        cagr: cagr,
        volatility: 0.22,
        mdd: { depth: Number(maxMdd.toFixed(4)) },
        index: indexMap
      };

      res.writeHead(200, { "Content-Type": "application/json; charset=utf-8" });
      return res.end(JSON.stringify(assetData));
    } catch (err) {
      res.writeHead(500, { "Content-Type": "application/json; charset=utf-8" });
      return res.end(JSON.stringify({ error: err.message }));
    }
  }

  // 3. 정적 파일 핸들링
  let filePath = path.join(__dirname, pathname === '/' ? 'index.html' : decodeURIComponent(pathname));
  const ext = path.extname(filePath).toLowerCase();
  const contentType = MIME_TYPES[ext] || 'application/octet-stream';

  fs.readFile(filePath, (err, content) => {
    if (err) {
      if (err.code === 'ENOENT') {
        res.writeHead(404, { "Content-Type": "text/plain; charset=utf-8" });
        res.end('404 Not Found');
      } else {
        res.writeHead(500, { "Content-Type": "text/plain; charset=utf-8" });
        res.end('500 Internal Error');
      }
    } else {
      res.writeHead(200, { 'Content-Type': contentType });
      res.end(content, 'utf-8');
    }
  });
});

async function fetchYahooChart(symbol) {
  try {
    const targetUrl = `https://query2.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(symbol)}?range=10y&interval=1mo`;
    const apiRes = await fetch(targetUrl, { headers: { "User-Agent": USER_AGENT } });
    if (!apiRes.ok) return null;
    const data = await apiRes.json();
    return data.chart?.result?.[0] || null;
  } catch (e) {
    return null;
  }
}

function queryClean(str) {
  return str.replace(/\s+/g, '').toLowerCase();
}

server.listen(PORT, () => {
  console.log(`Live API Server (KRX 2,745 stocks integrated) is running on http://localhost:${PORT}`);
});
