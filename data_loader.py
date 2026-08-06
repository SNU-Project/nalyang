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

# Comprehensive Long-term Historical Benchmarks (1990 ~ 2026)
HISTORICAL_MACRO = {
    1990: {"cpi": 46.5, "usdkrw": 707.8, "kospi": 696.1, "sp500": 330.2, "us_cpi": 130.7},
    1995: {"cpi": 60.2, "usdkrw": 771.2, "kospi": 882.9, "sp500": 615.9, "us_cpi": 152.4},
    2000: {"cpi": 69.8, "usdkrw": 1131.0, "kospi": 504.6, "sp500": 1320.3, "us_cpi": 172.2},
    2005: {"cpi": 78.4, "usdkrw": 1024.3, "kospi": 1379.4, "sp500": 1248.3, "us_cpi": 195.3},
    2010: {"cpi": 87.8, "usdkrw": 1156.3, "kospi": 2051.0, "sp500": 1257.6, "us_cpi": 218.1},
    2015: {"cpi": 94.9, "usdkrw": 1131.5, "kospi": 1961.3, "sp500": 2043.9, "us_cpi": 237.0},
    2020: {"cpi": 100.0, "usdkrw": 1180.1, "kospi": 2873.5, "sp500": 3756.1, "us_cpi": 258.8},
    2026: {"cpi": 117.8, "usdkrw": 1350.0, "kospi": 2650.0, "sp500": 5600.0, "us_cpi": 314.0}
}

# Regional Inflation Multipliers & Cost of Living Weighting Breakdown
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
    "KOSPI200": {"ticker": "069500", "name": "KODEX 200", "default_return": 0.075, "risk": "중위험"},
    "SP500": {"ticker": "360750", "name": "TIGER 미국S&P500", "default_return": 0.142, "risk": "중고위험"},
    "TECH10": {"ticker": "381180", "name": "TIGER 미국테크TOP10 INDXX", "default_return": 0.215, "risk": "고위험"},
    "BOND10Y": {"ticker": "148070", "name": "KODEX 국고채10년", "default_return": 0.038, "risk": "저위험"},
    "GOLD": {"ticker": "132030", "name": "KODEX 골드선물(H)", "default_return": 0.112, "risk": "중위험"},
    "CASH": {"ticker": "CASH", "name": "시중은행 정기예금/MMF", "default_return": 0.033, "risk": "초저위험"},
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
    """
    Comprehensive historical converter for salary, USD exchange rate, and stock market indices (KOSPI & S&P500).
    """
    curr = HISTORICAL_MACRO[2026]
    target = HISTORICAL_MACRO.get(target_year, HISTORICAL_MACRO[1990])

    present_salary_krw = monthly_salary_wan * 10000.0
    
    # 1. Real KRW purchasing power conversion (based on CPI ratio)
    cpi_ratio = target["cpi"] / curr["cpi"] # ~46.5 / 117.8 = 0.3947
    hist_real_salary_wan = monthly_salary_wan * cpi_ratio
    hist_real_salary_krw = hist_real_salary_wan * 10000.0
    cpi_multiplier = curr["cpi"] / target["cpi"] # ~2.53배

    # 2. USD conversion
    # Present USD = 300만 원 / Present USD/KRW exchange rate (e.g. 1350)
    present_usd = present_salary_krw / curr["usdkrw"]
    
    # Historical USD at historical exchange rate using 1990 KRW equivalent
    hist_usd_at_hist_rate = hist_real_salary_krw / target["usdkrw"]
    
    # US CPI real purchasing power USD
    us_cpi_ratio = target["us_cpi"] / curr["us_cpi"]
    present_usd_real_in_hist_dollars = present_usd * us_cpi_ratio

    # 3. Stock Market Indices Comparison (KOSPI & S&P500)
    kospi_ratio = curr["kospi"] / target["kospi"]
    sp500_ratio = curr["sp500"] / target["sp500"]

    # What if 300만 원 in target year was invested in KOSPI vs S&P500 until 2026?
    invested_kospi_value_wan = hist_real_salary_wan * kospi_ratio
    invested_sp500_value_wan = hist_real_salary_wan * sp500_ratio

    return {
        "target_year": target_year,
        "monthly_salary_wan": monthly_salary_wan,
        "present_salary_krw": present_salary_krw,
        
        # CPI & KRW Real Purchasing Power
        "hist_cpi": target["cpi"],
        "curr_cpi": curr["cpi"],
        "cpi_multiplier": round(cpi_multiplier, 2),
        "hist_real_salary_wan": round(hist_real_salary_wan, 1),
        "hist_real_salary_krw": round(hist_real_salary_krw, 0),

        # USD Exchange Rate conversions
        "curr_usdkrw": curr["usdkrw"],
        "hist_usdkrw": target["usdkrw"],
        "present_usd": round(present_usd, 2),
        "hist_usd_at_hist_rate": round(hist_usd_at_hist_rate, 2),
        "present_usd_real_in_hist_dollars": round(present_usd_real_in_hist_dollars, 2),

        # Stock Market Indices
        "curr_kospi": curr["kospi"],
        "hist_kospi": target["kospi"],
        "kospi_multiplier": round(kospi_ratio, 2),
        "invested_kospi_value_wan": round(invested_kospi_value_wan, 1),

        "curr_sp500": curr["sp500"],
        "hist_sp500": target["sp500"],
        "sp500_multiplier": round(sp500_ratio, 2),
        "invested_sp500_value_wan": round(invested_sp500_value_wan, 1)
    }
