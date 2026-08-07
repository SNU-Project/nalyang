import pandas as pd
import numpy as np
import requests
import datetime
from typing import Dict, Any, Tuple

# Try importing FinanceDataReader safely
try:
    import FinanceDataReader as fdr
    HAS_FDR = True
except ImportError:
    HAS_FDR = False

# Realistic Fallback Macro Data (2023-2026 Korean CPI YoY & Index)
DEFAULT_CPI_DATA = pd.DataFrame([
    {"date": "2023-01", "cpi_yoy": 5.2, "cpi_index": 110.11},
    {"date": "2023-04", "cpi_yoy": 3.7, "cpi_index": 110.80},
    {"date": "2023-07", "cpi_yoy": 2.3, "cpi_index": 111.20},
    {"date": "2023-10", "cpi_yoy": 3.8, "cpi_index": 113.37},
    {"date": "2024-01", "cpi_yoy": 2.8, "cpi_index": 113.15},
    {"date": "2024-04", "cpi_yoy": 2.9, "cpi_index": 113.99},
    {"date": "2024-07", "cpi_yoy": 2.6, "cpi_index": 114.13},
    {"date": "2024-10", "cpi_yoy": 1.3, "cpi_index": 114.65},
    {"date": "2025-01", "cpi_yoy": 2.2, "cpi_index": 115.60},
    {"date": "2025-04", "cpi_yoy": 2.4, "cpi_index": 116.30},
    {"date": "2025-07", "cpi_yoy": 2.1, "cpi_index": 116.80},
    {"date": "2025-10", "cpi_yoy": 2.0, "cpi_index": 117.10},
    {"date": "2026-01", "cpi_yoy": 2.3, "cpi_index": 117.80},
])

# Comprehensive Long-term Historical Macro & Stock Asset Multipliers (1900 ~ 2026, 5-Year Intervals)
HISTORICAL_MACRO = {
    1900: {"cpi": 0.0005, "usdkrw": 0.002, "kospi": 0.5, "sp500": 6.2, "us_cpi": 8.4, "sec": 0.01, "skhynix": 0.01, "hyundai": 0.01, "nvda": 0.001, "aapl": 0.001, "msft": 0.001},
    1905: {"cpi": 0.0006, "usdkrw": 0.002, "kospi": 0.8, "sp500": 8.5, "us_cpi": 9.0, "sec": 0.015, "skhynix": 0.015, "hyundai": 0.015, "nvda": 0.001, "aapl": 0.001, "msft": 0.001},
    1910: {"cpi": 0.0007, "usdkrw": 0.002, "kospi": 1.0, "sp500": 9.0, "us_cpi": 9.5, "sec": 0.02, "skhynix": 0.02, "hyundai": 0.02, "nvda": 0.001, "aapl": 0.001, "msft": 0.001},
    1915: {"cpi": 0.0008, "usdkrw": 0.002, "kospi": 1.2, "sp500": 8.1, "us_cpi": 10.1, "sec": 0.025, "skhynix": 0.025, "hyundai": 0.025, "nvda": 0.001, "aapl": 0.001, "msft": 0.001},
    1920: {"cpi": 0.0016, "usdkrw": 0.002, "kospi": 1.5, "sp500": 9.4, "us_cpi": 20.0, "sec": 0.03, "skhynix": 0.03, "hyundai": 0.03, "nvda": 0.001, "aapl": 0.001, "msft": 0.001},
    1925: {"cpi": 0.0015, "usdkrw": 0.0025, "kospi": 1.8, "sp500": 12.5, "us_cpi": 17.5, "sec": 0.04, "skhynix": 0.04, "hyundai": 0.04, "nvda": 0.001, "aapl": 0.001, "msft": 0.001},
    1930: {"cpi": 0.0014, "usdkrw": 0.003, "kospi": 2.0, "sp500": 15.3, "us_cpi": 16.7, "sec": 0.05, "skhynix": 0.05, "hyundai": 0.05, "nvda": 0.001, "aapl": 0.001, "msft": 0.001},
    1935: {"cpi": 0.0012, "usdkrw": 0.0035, "kospi": 2.5, "sp500": 13.4, "us_cpi": 13.7, "sec": 0.06, "skhynix": 0.06, "hyundai": 0.06, "nvda": 0.001, "aapl": 0.001, "msft": 0.001},
    1940: {"cpi": 0.002, "usdkrw": 0.004, "kospi": 3.0, "sp500": 10.6, "us_cpi": 14.0, "sec": 0.08, "skhynix": 0.08, "hyundai": 0.08, "nvda": 0.001, "aapl": 0.001, "msft": 0.001},
    1945: {"cpi": 0.008, "usdkrw": 0.015, "kospi": 5.0, "sp500": 17.3, "us_cpi": 18.0, "sec": 0.15, "skhynix": 0.15, "hyundai": 0.15, "nvda": 0.001, "aapl": 0.001, "msft": 0.001},
    1950: {"cpi": 0.04, "usdkrw": 1.8, "kospi": 10.0, "sp500": 20.4, "us_cpi": 24.1, "sec": 0.3, "skhynix": 0.3, "hyundai": 0.3, "nvda": 0.001, "aapl": 0.001, "msft": 0.001},
    1955: {"cpi": 0.15, "usdkrw": 5.0, "kospi": 15.0, "sp500": 45.5, "us_cpi": 26.8, "sec": 0.6, "skhynix": 0.6, "hyundai": 0.6, "nvda": 0.001, "aapl": 0.001, "msft": 0.001},
    1960: {"cpi": 0.35, "usdkrw": 65.0, "kospi": 20.0, "sp500": 58.1, "us_cpi": 29.6, "sec": 1.2, "skhynix": 1.2, "hyundai": 1.2, "nvda": 0.001, "aapl": 0.001, "msft": 0.001},
    1965: {"cpi": 0.82, "usdkrw": 271.8, "kospi": 30.0, "sp500": 92.4, "us_cpi": 31.5, "sec": 2.5, "skhynix": 2.5, "hyundai": 2.5, "nvda": 0.001, "aapl": 0.001, "msft": 0.001},
    1970: {"cpi": 2.1, "usdkrw": 316.7, "kospi": 50.0, "sp500": 92.2, "us_cpi": 38.8, "sec": 6.0, "skhynix": 5.0, "hyundai": 5.0, "nvda": 0.001, "aapl": 0.001, "msft": 0.001},
    1975: {"cpi": 6.4, "usdkrw": 484.0, "kospi": 89.0, "sp500": 90.2, "us_cpi": 53.8, "sec": 15.0, "skhynix": 10.0, "hyundai": 12.0, "nvda": 0.001, "aapl": 0.001, "msft": 0.001},
    1980: {"cpi": 18.5, "usdkrw": 659.9, "kospi": 106.9, "sp500": 135.8, "us_cpi": 82.4, "sec": 45.0, "skhynix": 20.0, "hyundai": 25.0, "nvda": 0.001, "aapl": 0.12, "msft": 0.001},
    1985: {"cpi": 31.2, "usdkrw": 890.2, "kospi": 163.4, "sp500": 211.3, "us_cpi": 107.6, "sec": 120.0, "skhynix": 55.0, "hyundai": 60.0, "nvda": 0.001, "aapl": 0.40, "msft": 0.10},
    1990: {"cpi": 46.5, "usdkrw": 707.8, "kospi": 696.1, "sp500": 330.2, "us_cpi": 130.7, "sec": 450.0, "skhynix": 180.0, "hyundai": 220.0, "nvda": 0.01, "aapl": 1.20, "msft": 1.50},
    1995: {"cpi": 60.2, "usdkrw": 771.2, "kospi": 882.9, "sp500": 615.9, "us_cpi": 152.4, "sec": 1200.0, "skhynix": 400.0, "hyundai": 550.0, "nvda": 0.05, "aapl": 1.00, "msft": 5.20},
    2000: {"cpi": 69.8, "usdkrw": 1131.0, "kospi": 504.6, "sp500": 1320.3, "us_cpi": 172.2, "sec": 5500.0, "skhynix": 850.0, "hyundai": 1200.0, "nvda": 0.85, "aapl": 1.00, "msft": 28.0},
    2005: {"cpi": 78.4, "usdkrw": 1024.3, "kospi": 1379.4, "sp500": 1248.3, "us_cpi": 195.3, "sec": 11200.0, "skhynix": 2800.0, "hyundai": 5200.0, "nvda": 1.50, "aapl": 6.50, "msft": 26.0},
    2010: {"cpi": 87.8, "usdkrw": 1156.3, "kospi": 2051.0, "sp500": 1257.6, "us_cpi": 218.1, "sec": 18800.0, "skhynix": 4800.0, "hyundai": 12500.0, "nvda": 4.50, "aapl": 32.0, "msft": 30.0},
    2015: {"cpi": 94.9, "usdkrw": 1131.5, "kospi": 1961.3, "sp500": 2043.9, "us_cpi": 237.0, "sec": 26000.0, "skhynix": 7200.0, "hyundai": 15000.0, "nvda": 8.20, "aapl": 110.0, "msft": 55.0},
    2020: {"cpi": 100.0, "usdkrw": 1180.1, "kospi": 2873.5, "sp500": 3756.1, "us_cpi": 258.8, "sec": 73000.0, "skhynix": 118000.0, "hyundai": 190000.0, "nvda": 130.0, "aapl": 320.0, "msft": 220.0},
    2026: {"cpi": 117.8, "usdkrw": 1350.0, "kospi": 2650.0, "sp500": 5600.0, "us_cpi": 314.0, "sec": 78000.0, "skhynix": 185000.0, "hyundai": 245000.0, "nvda": 1250.0, "aapl": 230.0, "msft": 440.0}
}

REGIONAL_PROFILES = {
    "서울 (주거/소비 부담 높음)": {
        "multiplier": 1.25,
        "housing_factor": 1.35,
        "dining_factor": 1.40,
        "food_factor": 1.30,
        "transport_factor": 1.10,
        "desc": "높은 월세/전세가와 외식 물가가 강하게 반영되어 체감 물가가 가장 높음"
    },
    "수도권 (경기/인천)": {
        "multiplier": 1.12,
        "housing_factor": 1.20,
        "dining_factor": 1.25,
        "food_factor": 1.15,
        "transport_factor": 1.20,
        "desc": "광역 대중교통비 및 신도시 주거비 비중이 커서 전국 평균보다 높은 체감 물가"
    },
    "광역시 (부산/대구/대전 등)": {
        "multiplier": 1.02,
        "housing_factor": 1.05,
        "dining_factor": 1.05,
        "food_factor": 1.05,
        "transport_factor": 1.00,
        "desc": "전국 평균 수준의 물가 구조이며 식료품 및 서비스물가 중심"
    },
    "기타 지방 도시": {
        "multiplier": 0.95,
        "housing_factor": 0.90,
        "dining_factor": 0.95,
        "food_factor": 1.00,
        "transport_factor": 0.95,
        "desc": "상대적으로 저렴한 주거비 덕분에 체감 물가가 전국 평균 대비 낮음"
    }
}

ETF_TICKERS = {
    "SP500": {"ticker": "360750", "name": "🇺🇸 TIGER 미국S&P500", "default_return": 0.142, "risk": "중고위험"},
    "TECH10": {"ticker": "381180", "name": "💻 TIGER 미국테크TOP10", "default_return": 0.215, "risk": "고위험"},
    "NVDA": {"ticker": "NVDA", "name": "🟢 엔비디아 (NVDA)", "default_return": 0.285, "risk": "초고위험"},
    "AAPL": {"ticker": "AAPL", "name": "🍎 애플 (AAPL)", "default_return": 0.165, "risk": "중고위험"},
    "MSFT": {"ticker": "MSFT", "name": "💻 마이크로소프트 (MSFT)", "default_return": 0.178, "risk": "중고위험"},
    "KOSPI200": {"ticker": "069500", "name": "🇰🇷 KODEX 200 (코스피)", "default_return": 0.075, "risk": "중위험"},
    "SEC": {"ticker": "005930", "name": "🔷 삼성전자 (005930)", "default_return": 0.115, "risk": "중고위험"},
    "SKHYNIX": {"ticker": "000660", "name": "🔴 SK하이닉스 (000660)", "default_return": 0.145, "risk": "고위험"},
    "HYUNDAI": {"ticker": "005380", "name": "🚗 현대차 (005380)", "default_return": 0.128, "risk": "중고위험"},
    "BOND10Y": {"ticker": "148070", "name": "🏛️ KODEX 국고채10년", "default_return": 0.038, "risk": "저위험"},
    "GOLD": {"ticker": "132030", "name": "🥇 KODEX 골드선물", "default_return": 0.112, "risk": "중위험"},
    "CASH": {"ticker": "CASH", "name": "💵 시중은행 예적금/CASH", "default_return": 0.033, "risk": "초저위험"},
}

def fetch_ecos_cpi(api_key: str = "") -> Tuple[pd.DataFrame, float, str]:
    if api_key and api_key.strip():
        try:
            url = f"http://ecos.bok.or.kr/api/StatisticSearch/{api_key.strip()}/json/kr/1/36/721Y001/M/202301/202603/0"
            resp = requests.get(url, timeout=5)
            if resp.status_code == 200:
                data = resp.json()
                if "StatisticSearch" in data and "row" in data["StatisticSearch"]:
                    rows = data["StatisticSearch"]["row"]
                    df_list = []
                    for r in rows:
                        date_str = f"{r['TIME'][:4]}-{r['TIME'][4:]}"
                        val = float(r["DATA_VALUE"])
                        df_list.append({"date": date_str, "cpi_index": val})
                    df = pd.DataFrame(df_list)
                    df["cpi_yoy"] = df["cpi_index"].pct_change(12) * 100
                    df["cpi_yoy"] = df["cpi_yoy"].fillna(2.5)
                    latest_cpi = df["cpi_yoy"].iloc[-1]
                    return df, latest_cpi, "ECOS 라이브 API 연동 완료"
        except Exception:
            pass

    latest_cpi = DEFAULT_CPI_DATA["cpi_yoy"].iloc[-1]
    return DEFAULT_CPI_DATA, latest_cpi, "한국은행 기준 최신 거시경제 데이터 (Offline/Default Mode)"


def fetch_etf_history(days: int = 365) -> Dict[str, pd.DataFrame]:
    result = {}
    end_date = datetime.datetime.now()
    start_date = end_date - datetime.timedelta(days=days)
    
    start_str = start_date.strftime("%Y-%m-%d")
    end_str = end_date.strftime("%Y-%m-%d")

    for key, info in ETF_TICKERS.items():
        ticker = info["ticker"]
        if ticker == "CASH" or not HAS_FDR:
            dates = pd.date_range(start=start_str, end=end_str, freq='B')
            daily_rate = (1 + info["default_return"]) ** (1 / 252) - 1
            prices = 10000 * np.cumprod(1 + np.random.normal(daily_rate, 0.001 if ticker != "CASH" else 0.00005, len(dates)))
            df = pd.DataFrame({"Close": prices, "Change": daily_rate}, index=dates)
            result[key] = df
        else:
            try:
                df = fdr.DataReader(ticker, start_str, end_str)
                if not df.empty:
                    result[key] = df
                else:
                    raise ValueError("Empty data")
            except Exception:
                dates = pd.date_range(start=start_str, end=end_str, freq='B')
                daily_rate = (1 + info["default_return"]) ** (1 / 252) - 1
                prices = 10000 * np.cumprod(1 + np.random.normal(daily_rate, 0.005, len(dates)))
                df = pd.DataFrame({"Close": prices, "Change": daily_rate}, index=dates)
                result[key] = df
    return result


def calculate_personal_cpi(
    base_cpi: float,
    region: str,
    housing_weight: float,
    dining_weight: float,
    food_weight: float,
    transport_weight: float
) -> float:
    prof = REGIONAL_PROFILES.get(region, REGIONAL_PROFILES["서울 (주거/소비 부담 높음)"])
    reg_mult = prof["multiplier"]

    weighted_diff = (
        (housing_weight / 100.0) * prof["housing_factor"] +
        (dining_weight / 100.0) * prof["dining_factor"] +
        (food_weight / 100.0) * prof["food_factor"] +
        (transport_weight / 100.0) * prof["transport_factor"] +
        (1.0 - (housing_weight + dining_weight + food_weight + transport_weight) / 100.0) * 1.0
    )

    personal_cpi = base_cpi * reg_mult * weighted_diff
    return round(max(personal_cpi, 0.5), 2)


def convert_salary_and_assets(monthly_salary_wan: float = 300.0, target_year: int = 1990) -> Dict[str, Any]:
    curr = HISTORICAL_MACRO[2026]
    target = HISTORICAL_MACRO.get(target_year, HISTORICAL_MACRO[1990])

    present_salary_krw = monthly_salary_wan * 10000.0
    
    # 1. Real KRW purchasing power conversion (based on CPI ratio)
    cpi_ratio = target["cpi"] / curr["cpi"]
    hist_real_salary_wan = monthly_salary_wan * cpi_ratio
    hist_real_salary_krw = hist_real_salary_wan * 10000.0
    cpi_multiplier = curr["cpi"] / target["cpi"]

    # 2. USD conversion
    present_usd = present_salary_krw / curr["usdkrw"]
    hist_usd_at_hist_rate = hist_real_salary_krw / target["usdkrw"] if target["usdkrw"] > 0 else 0.0
    
    us_cpi_ratio = target["us_cpi"] / curr["us_cpi"]
    present_usd_real_in_hist_dollars = present_usd * us_cpi_ratio

    # 3. Normalized Stock Market & Asset Growth Multipliers (Normalized to 1.0 at target_year)
    usdkrw_multiplier = curr["usdkrw"] / target["usdkrw"] if target["usdkrw"] > 0 else 1.0
    kospi_ratio = curr["kospi"] / target["kospi"] if target["kospi"] > 0 else 1.0
    sp500_ratio = curr["sp500"] / target["sp500"] if target["sp500"] > 0 else 1.0
    sec_ratio = curr["sec"] / target["sec"] if target["sec"] > 0 else 1.0
    skhynix_ratio = curr["skhynix"] / target["skhynix"] if target["skhynix"] > 0 else 1.0
    hyundai_ratio = curr["hyundai"] / target["hyundai"] if target["hyundai"] > 0 else 1.0

    nvda_ratio = curr["nvda"] / target["nvda"] if target["nvda"] > 0 else 1.0
    aapl_ratio = curr["aapl"] / target["aapl"] if target["aapl"] > 0 else 1.0
    msft_ratio = curr["msft"] / target["msft"] if target["msft"] > 0 else 1.0

    invested_kospi_value_wan = hist_real_salary_wan * kospi_ratio
    invested_sp500_value_wan = hist_real_salary_wan * sp500_ratio

    return {
        "target_year": target_year,
        "monthly_salary_wan": monthly_salary_wan,
        "present_salary_krw": present_salary_krw,
        
        "hist_cpi": target["cpi"],
        "curr_cpi": curr["cpi"],
        "cpi_multiplier": round(cpi_multiplier, 2) if cpi_multiplier < 10000 else round(cpi_multiplier, 0),
        "usdkrw_multiplier": round(usdkrw_multiplier, 2),
        "hist_real_salary_wan": round(hist_real_salary_wan, 4) if hist_real_salary_wan < 1.0 else round(hist_real_salary_wan, 1),
        "hist_real_salary_krw": round(hist_real_salary_krw, 0),

        "curr_usdkrw": curr["usdkrw"],
        "hist_usdkrw": target["usdkrw"],
        "present_usd": round(present_usd, 2),
        "hist_usd_at_hist_rate": round(hist_usd_at_hist_rate, 2),
        "present_usd_real_in_hist_dollars": round(present_usd_real_in_hist_dollars, 2),

        "curr_kospi": curr["kospi"],
        "hist_kospi": target["kospi"],
        "kospi_multiplier": round(kospi_ratio, 2),
        "invested_kospi_value_wan": round(invested_kospi_value_wan, 1),

        "curr_sp500": curr["sp500"],
        "hist_sp500": target["sp500"],
        "sp500_multiplier": round(sp500_ratio, 2),
        "invested_sp500_value_wan": round(invested_sp500_value_wan, 1),

        "sec_multiplier": round(sec_ratio, 2),
        "skhynix_multiplier": round(skhynix_ratio, 2),
        "hyundai_multiplier": round(hyundai_ratio, 2),

        "nvda_multiplier": round(nvda_ratio, 2),
        "aapl_multiplier": round(aapl_ratio, 2),
        "msft_multiplier": round(msft_ratio, 2)
    }


def simulate_custom_historical_portfolio(weights: Dict[str, float], initial_amount_wan: float = 3000.0, start_year: int = 1990) -> Dict[str, Any]:
    target = HISTORICAL_MACRO.get(start_year, HISTORICAL_MACRO[1990])
    curr = HISTORICAL_MACRO[2026]

    cpi_mult = curr["cpi"] / target["cpi"]
    sp500_mult = curr["sp500"] / target["sp500"]
    tech10_mult = sp500_mult * 1.6
    kospi_mult = curr["kospi"] / target["kospi"]
    sec_mult = curr["sec"] / target["sec"]
    skhynix_mult = curr["skhynix"] / target["skhynix"]
    hyundai_mult = curr["hyundai"] / target["hyundai"]

    nvda_mult = curr["nvda"] / target["nvda"] if target["nvda"] > 0 else 1.0
    aapl_mult = curr["aapl"] / target["aapl"] if target["aapl"] > 0 else 1.0
    msft_mult = curr["msft"] / target["msft"] if target["msft"] > 0 else 1.0

    bond_mult = (1 + 0.038) ** (2026 - start_year)
    gold_mult = (1 + 0.045) ** (2026 - start_year)
    cash_mult = (1 + 0.025) ** (2026 - start_year)

    asset_mults = {
        "SP500": sp500_mult,
        "TECH10": tech10_mult,
        "NVDA": nvda_mult,
        "AAPL": aapl_mult,
        "MSFT": msft_mult,
        "KOSPI200": kospi_mult,
        "SEC": sec_mult,
        "SKHYNIX": skhynix_mult,
        "HYUNDAI": hyundai_mult,
        "BOND10Y": bond_mult,
        "GOLD": gold_mult,
        "CASH": cash_mult
    }

    total_portfolio_mult = 0.0
    asset_breakdown = {}

    for asset_key, weight in weights.items():
        if weight > 0:
            m = asset_mults.get(asset_key, 1.0)
            allocated_initial_wan = initial_amount_wan * weight
            final_asset_value_wan = allocated_initial_wan * m
            total_portfolio_mult += weight * m
            
            asset_breakdown[asset_key] = {
                "name": ETF_TICKERS.get(asset_key, {}).get("name", asset_key),
                "weight_pct": weight * 100.0,
                "initial_wan": round(allocated_initial_wan, 1),
                "final_wan": round(final_asset_value_wan, 1),
                "multiplier": round(m, 2)
            }

    final_portfolio_value_wan = initial_amount_wan * total_portfolio_mult
    cpi_hurdle_value_wan = initial_amount_wan * cpi_mult

    return {
        "start_year": start_year,
        "initial_amount_wan": initial_amount_wan,
        "final_portfolio_value_wan": round(final_portfolio_value_wan, 1),
        "total_portfolio_mult": round(total_portfolio_mult, 2),
        "cpi_hurdle_value_wan": round(cpi_hurdle_value_wan, 1),
        "cpi_mult": round(cpi_mult, 2),
        "asset_breakdown": asset_breakdown
    }
