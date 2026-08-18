/* ============================================================
   종목 검색 및 다중 자산 선택 모듈 (app_search.js)
   ============================================================ */
(function () {
  "use strict";

  // 동적 시리즈 컬러 팔레트 (기존 6개 + 확장 8개)
  const ASSET_COLORS = [
    "#4b95e8", "#f07d4f", "#2cc98e", "#d9a72c", "#a98bc9", "#e5646e",
    "#20c997", "#fd7e14", "#6610f2", "#e83e8c", "#17a2b8", "#ffc107"
  ];

  let marketData = null;
  const statePicks = new Set(["kodex200", "sp500", "gold"]);
  const assetColorMap = new Map();

  function getColorForAsset(id, idx) {
    if (!assetColorMap.has(id)) {
      assetColorMap.set(id, ASSET_COLORS[assetColorMap.size % ASSET_COLORS.length]);
    }
    return assetColorMap.get(id);
  }

  // 초기화 함수
  async function initSearchModule() {
    try {
      const res = await fetch("data/market_search.json");
      marketData = await res.json();
    } catch (e) {
      console.warn("market_search.json 불러오기 실패, 기본 market.json으로 폴백합니다.", e);
      try {
        const res2 = await fetch("data/market.json");
        marketData = await res2.json();
      } catch (err) {
        console.error("데이터 로드 중 심각한 오류 발생:", err);
        return;
      }
    }

    setupSearchInput();
    renderPicks();
    renderBacktest();
  }

  // 검색창 및 자동완성 바인딩
  function setupSearchInput() {
    const input = document.getElementById("assetSearchInput");
    const dropdown = document.getElementById("searchDropdown");
    if (!input || !dropdown) return;

    let debounceTimer = null;

    input.addEventListener("input", (e) => {
      clearTimeout(debounceTimer);
      const query = e.target.value.trim().toLowerCase();
      
      if (!query) {
        dropdown.hidden = true;
        dropdown.innerHTML = "";
        return;
      }

      debounceTimer = setTimeout(() => {
        const matches = filterAssets(query);
        renderDropdown(matches, dropdown, input);
      }, 200);
    });

    // 검색창 바깥 클릭 시 드롭다운 닫기
    document.addEventListener("click", (e) => {
      if (!input.contains(e.target) && !dropdown.contains(e.target)) {
        dropdown.hidden = true;
      }
    });

    input.addEventListener("focus", () => {
      const query = input.value.trim().toLowerCase();
      if (query) {
        const matches = filterAssets(query);
        renderDropdown(matches, dropdown, input);
      }
    });
  }

  // 종목 필터링 로직
  function filterAssets(query) {
    if (!marketData || !marketData.assets) return [];
    return marketData.assets.filter((a) => {
      const name = (a.name || "").toLowerCase();
      const symbol = (a.symbol || "").toLowerCase();
      const category = (a.category || "").toLowerCase();
      const desc = (a.desc || "").toLowerCase();
      return name.includes(query) || symbol.includes(query) || category.includes(query) || desc.includes(query);
    });
  }

  // 드롭다운 HTML 렌더링
  function renderDropdown(matches, dropdown, input) {
    if (!matches.length) {
      dropdown.innerHTML = `<div class="dropdown-empty">일치하는 종목이 없습니다</div>`;
      dropdown.hidden = false;
      return;
    }

    dropdown.innerHTML = matches.map((asset) => {
      const isPicked = statePicks.has(asset.id);
      return `
        <div class="search-item ${isPicked ? 'is-selected' : ''}" data-id="${asset.id}">
          <div class="search-item-info">
            <span class="search-item-name">${asset.name}</span>
            <span class="search-item-sub">${asset.symbol || ''} · ${asset.category || ''}</span>
          </div>
          <span class="search-item-badge">${isPicked ? '선택됨' : '+ 추가'}</span>
        </div>
      `;
    }).join("");

    dropdown.hidden = false;

    // 아이템 클릭 이벤트
    dropdown.querySelectorAll(".search-item").forEach((el) => {
      el.addEventListener("click", () => {
        const id = el.getAttribute("data-id");
        if (statePicks.has(id)) {
          statePicks.delete(id);
        } else {
          statePicks.add(id);
        }
        input.value = "";
        dropdown.hidden = true;
        renderPicks();
        renderBacktest();
      });
    });
  }

  // 선택된 자산 칩(Chip) 목록 렌더링
  function renderPicks() {
    const container = document.getElementById("assetPicks");
    if (!container || !marketData) return;

    const assetsMap = new Map(marketData.assets.map((a) => [a.id, a]));
    const pickedAssets = Array.from(statePicks).map((id) => assetsMap.get(id)).filter(Boolean);

    container.innerHTML = pickedAssets.map((asset, idx) => {
      const color = getColorForAsset(asset.id, idx);
      return `
        <button type="button" class="pick-chip" data-id="${asset.id}" style="--chip-color: ${color}">
          <span class="chip-dot" style="background:${color}"></span>
          <span class="chip-name">${asset.name}</span>
          <span class="chip-remove" title="삭제">×</span>
        </button>
      `;
    }).join("");

    // 칩 삭제 버튼 이벤트
    container.querySelectorAll(".pick-chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        const id = chip.getAttribute("data-id");
        statePicks.delete(id);
        renderPicks();
        renderBacktest();
      });
    });
  }

  // 백테스트 차트 및 비교 표 렌더링
  function renderBacktest() {
    const tableBody = document.getElementById("timeTableBody");
    const chartBox = document.getElementById("timeChartBox");
    if (!marketData) return;

    const assetsMap = new Map(marketData.assets.map((a) => [a.id, a]));
    const pickedAssets = Array.from(statePicks).map((id) => assetsMap.get(id)).filter(Boolean);

    if (!pickedAssets.length) {
      if (chartBox) chartBox.innerHTML = `<div class="empty-msg">비교할 자산을 최소 1개 이상 선택해 주세요.</div>`;
      if (tableBody) tableBody.innerHTML = `<tr><td colspan="5" class="empty-msg">선택된 자산이 없습니다.</td></tr>`;
      return;
    }

    // 비교 테이블 렌더링
    if (tableBody) {
      tableBody.innerHTML = pickedAssets.map((asset, idx) => {
        const color = getColorForAsset(asset.id, idx);
        const cagrText = asset.cagr != null ? `${(asset.cagr * 100).toFixed(1)}%` : '—';
        const volText = asset.volatility != null ? `${(asset.volatility * 100).toFixed(1)}%` : '—';
        const mddText = asset.mdd && asset.mdd.depth != null ? `${(asset.mdd.depth * 100).toFixed(1)}%` : '—';
        
        // 최신 성과 지수
        const dates = Object.keys(asset.index || {}).sort();
        const latestVal = dates.length ? asset.index[dates[dates.length - 1]] : 100;
        const totalReturn = ((latestVal - 100)).toFixed(1);

        return `
          <tr>
            <td>
              <span class="chip-dot" style="background:${color}"></span>
              <strong>${asset.name}</strong>
              <small class="table-sub">${asset.symbol || ''}</small>
            </td>
            <td class="num ${totalReturn >= 0 ? 'good' : 'bad'}">${totalReturn >= 0 ? '+' : ''}${totalReturn}%</td>
            <td class="num">${cagrText}</td>
            <td class="num">${volText}</td>
            <td class="num critical">${mddText}</td>
          </tr>
        `;
      }).join("");
    }
  }

  // 문서 로드 완료 시 초기화 실행
  document.addEventListener("DOMContentLoaded", initSearchModule);

})();
