import pandas as pd
import numpy as np
from typing import Dict, Any, List
from data_loader import ETF_TICKERS

# Standard Presets for Defense Portfolios
PORTFOLIO_PRESETS = {
    "안정형 (Conservative)": {
        "description": "원금 보존 및 예적금/채권 위주의 안전한 물가 방어 전략",
        "weights": {
            "CASH": 0.40,
            "BOND10Y": 0.30,
            "KOSPI200": 0.15,
            "GOLD": 0.15,
            "SP500": 0.0,
            "TECH10": 0.0
        },
        "target_risk": "저위험",
        "badge_color": "#10B981"
    },
    "균형형 (Balanced)": {
        "description": "글로벌 대표 지수 + 채권 + 금의 올웨더 형태 실질소득 방어 전략",
        "weights": {
            "SP500": 0.30,
            "KOSPI200": 0.20,
            "BOND10Y": 0.20,
            "GOLD": 0.15,
            "CASH": 0.15,
            "TECH10": 0.0
        },
        "target_risk": "중위험",
        "badge_color": "#4F46E5"
    },
    "적극형 (Aggressive)": {
        "description": "미국 테크 & S&P500 중심의 물가상승률 초과 실질 자산 증대 전략",
        "weights": {
            "TECH10": 0.30,
            "SP500": 0.35,
            "KOSPI200": 0.15,
            "GOLD": 0.10,
            "BOND10Y": 0.10,
            "CASH": 0.0
        },
        "target_risk": "고위험",
        "badge_color": "#F59E0B"
    }
}

def calculate_salary_gap(current_salary_wan: float, raise_rate_pct: float, personal_cpi_pct: float) -> Dict[str, Any]:
    """
    Calculates nominal salary growth, inflation loss, real wage growth rate, and annual gap in Man-won (10,000 KRW).
    """
    salary_krw = current_salary_wan * 10000.0
    nominal_increase_krw = salary_krw * (raise_rate_pct / 100.0)
    inflation_loss_krw = salary_krw * (personal_cpi_pct / 100.0)
    
    real_wage_growth_pct = raise_rate_pct - personal_cpi_pct
    annual_gap_krw = nominal_increase_krw - inflation_loss_krw
    monthly_gap_krw = annual_gap_krw / 12.0

    # Deficit is positive when real wage growth is negative
    deficit_krw = abs(annual_gap_krw) if annual_gap_krw < 0 else 0.0
    deficit_wan = deficit_krw / 10000.0

    return {
        "current_salary_wan": current_salary_wan,
        "nominal_increase_wan": nominal_increase_krw / 10000.0,
        "inflation_loss_wan": inflation_loss_krw / 10000.0,
        "real_wage_growth_pct": round(real_wage_growth_pct, 2),
        "annual_gap_wan": round(annual_gap_krw / 10000.0, 1),
        "monthly_gap_wan": round(monthly_gap_krw / 10000.0, 1),
        "deficit_wan": round(deficit_wan, 1),
        "is_deficit": annual_gap_krw < 0
    }

def calculate_portfolio_yield(weights: Dict[str, float], custom_returns: Dict[str, float] = None) -> float:
    """
    Calculates expected portfolio annualized return based on asset weights.
    """
    total_yield = 0.0
    for asset, weight in weights.items():
        if weight > 0:
            if custom_returns and asset in custom_returns:
                ret = custom_returns[asset]
            else:
                ret = ETF_TICKERS[asset]["default_return"]
            total_yield += weight * ret
    return round(total_yield, 4)

def simulate_backtest(weights: Dict[str, float], etf_histories: Dict[str, pd.DataFrame], initial_amount_wan: float = 1000.0) -> pd.DataFrame:
    """
    Simulates portfolio cumulative return over historical daily data.
    """
    # Align dates across assets
    common_dates = None
    for asset, weight in weights.items():
        if weight > 0 and asset in etf_histories:
            df = etf_histories[asset]
            if common_dates is None:
                common_dates = df.index
            else:
                common_dates = common_dates.intersection(df.index)
    
    if common_dates is None or len(common_dates) == 0:
        # Fallback synthetic timeline
        dates = pd.date_range(end=pd.Timestamp.now(), periods=252, freq='B')
        expected_ret = calculate_portfolio_yield(weights)
        daily_ret = (1 + expected_ret) ** (1 / 252) - 1
        cum_returns = (1 + daily_ret) ** np.arange(len(dates))
        res_df = pd.DataFrame({"Portfolio": initial_amount_wan * cum_returns}, index=dates)
        return res_df

    portfolio_series = pd.Series(0.0, index=common_dates)
    for asset, weight in weights.items():
        if weight > 0 and asset in etf_histories:
            close_prices = etf_histories[asset].loc[common_dates, "Close"]
            normalized_prices = close_prices / close_prices.iloc[0]
            portfolio_series += weight * normalized_prices

    res_df = pd.DataFrame({
        "Portfolio_Value": initial_amount_wan * portfolio_series,
        "Cumulative_Return_Pct": (portfolio_series - 1.0) * 100.0
    }, index=common_dates)

    return res_df

def recommend_portfolio_coverage(gap_info: Dict[str, Any], risk_preference: str) -> Dict[str, Any]:
    """
    Generates recommended portfolio, required investment capital, and gap coverage breakdown.
    """
    preset_name = {
        "안정형": "안정형 (Conservative)",
        "균형형": "균형형 (Balanced)",
        "적극형": "적극형 (Aggressive)"
    }.get(risk_preference, "균형형 (Balanced)")

    preset = PORTFOLIO_PRESETS[preset_name]
    weights = preset["weights"]
    expected_yield = calculate_portfolio_yield(weights)
    
    deficit_wan = gap_info["deficit_wan"]
    
    # Capital needed to cover the annual deficit via portfolio returns
    if deficit_wan > 0 and expected_yield > 0:
        required_capital_wan = deficit_wan / expected_yield
    else:
        required_capital_wan = 0.0

    return {
        "preset_name": preset_name,
        "description": preset["description"],
        "target_risk": preset["target_risk"],
        "badge_color": preset["badge_color"],
        "weights": weights,
        "expected_yield_pct": round(expected_yield * 100.0, 2),
        "required_capital_wan": round(required_capital_wan, 0),
        "annual_income_generated_wan": round(required_capital_wan * expected_yield, 1),
        "monthly_income_generated_wan": round((required_capital_wan * expected_yield) / 12.0, 1)
    }
