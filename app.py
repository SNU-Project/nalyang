import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from typing import Dict, Any

from data_loader import (
    fetch_ecos_cpi, fetch_etf_history, calculate_personal_cpi,
    convert_salary_and_assets, simulate_custom_historical_portfolio,
    REGIONAL_PROFILES, HISTORICAL_MACRO, ETF_TICKERS
)
from portfolio_engine import (
    calculate_salary_gap, calculate_portfolio_yield, simulate_backtest,
    recommend_portfolio_coverage, PORTFOLIO_PRESETS
)
from styles import inject_custom_css, render_header, render_kpi_card

# Page Config
st.set_page_config(
    page_title="RealWage 닥터 - 실질소득 방어 대시보드",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Apply CSS
inject_custom_css()

# --- SIDEBAR INPUTS ---
st.sidebar.markdown("### ⚙️ 사용자 조건 입력 (User Inputs)")
st.sidebar.markdown("---")

# 1. Salary Inputs
st.sidebar.markdown("##### 1️⃣ 연봉 및 월급 정보")
monthly_salary_wan = st.sidebar.number_input(
    "현재 월급 (단위: 만 원)",
    min_value=100,
    max_value=3000,
    value=300,
    step=10,
    help="세전 기준 월급을 입력하세요. (기본값: 300만 원)"
)

current_salary_wan = monthly_salary_wan * 12.0

raise_rate_pct = st.sidebar.slider(
    "내년 연봉 인상 예정률 (%)",
    min_value=-5.0,
    max_value=20.0,
    value=3.5,
    step=0.1,
    help="회사에서 예상되거나 협상된 인상률을 입력하세요."
)

st.sidebar.markdown("---")

# 2. Personal Inflation & Spending Profile
st.sidebar.markdown("##### 2️⃣ 체감 물가 및 소비 성향")
region = st.sidebar.selectbox(
    "주요 거주/활동 지역",
    list(REGIONAL_PROFILES.keys()),
    index=0
)

col_sp1, col_sp2 = st.sidebar.columns(2)
with col_sp1:
    housing_weight = st.slider("주거비 비중 (%)", 0, 50, 30, 5)
    dining_weight = st.slider("외식비 비중 (%)", 0, 50, 25, 5)
with col_sp2:
    food_weight = st.slider("식료품 비중 (%)", 0, 50, 20, 5)
    transport_weight = st.slider("교통비 비중 (%)", 0, 30, 15, 5)

st.sidebar.markdown("---")

# 3. Investment Risk Profile
st.sidebar.markdown("##### 3️⃣ 투자 성향 선택")
risk_preference = st.sidebar.radio(
    "포트폴리오 리스크 선호도",
    ["안정형", "균형형", "적극형"],
    index=1,
    help="안정형: 원금보존/채권위주 | 균형형: 올웨더/지수분산 | 적극형: 테크/성장주중심"
)

st.sidebar.markdown("---")

# 4. ECOS API Key Setting (Optional)
st.sidebar.markdown("##### 🔑 Data API 설정")
ecos_api_key = st.sidebar.text_input(
    "한국은행 ECOS API 키 (선택)",
    value="",
    type="password",
    help="API 키 입력 시 실시간 ECOS CPI를 수집합니다. 없어도 최신 기준 데이터로 자동 동작합니다."
)

# --- LOAD DATA ---
@st.cache_data(ttl=3600)
def load_cached_data(api_key: str):
    cpi_df, latest_cpi, status_msg = fetch_ecos_cpi(api_key)
    etf_hist = fetch_etf_history(days=365)
    return cpi_df, latest_cpi, status_msg, etf_hist

cpi_df, base_cpi, data_status_msg, etf_histories = load_cached_data(ecos_api_key)

# Personal CPI Calculation
personal_cpi_pct = calculate_personal_cpi(
    base_cpi=base_cpi,
    region=region,
    housing_weight=housing_weight,
    dining_weight=dining_weight,
    food_weight=food_weight,
    transport_weight=transport_weight
)

# Salary Gap & Income Defense Calculations
gap_info = calculate_salary_gap(current_salary_wan, raise_rate_pct, personal_cpi_pct)
rec_portfolio = recommend_portfolio_coverage(gap_info, risk_preference)

# --- RENDER TOP HEADER ---
render_header()

# Data Status Banner
st.caption(f"ℹ️ **데이터 소스 상태**: {data_status_msg} | 한국은행 기준 CPI: **{base_cpi:.2f}%** | 사용자 맞춤 체감 CPI: **{personal_cpi_pct:.2f}%** ({region})")

# --- MAIN TABS ---
tab1, tab2, tab3, tab4 = st.tabs([
    "📊 실질임금 진단 & 물가 분석",
    "💼 실질소득 방어 포트폴리오",
    "🛠️ 나만의 자산배분 시뮬레이터",
    "📖 데이터 소스 및 기획안"
])

# ==========================================
# TAB 1: REAL WAGE DIAGNOSIS
# ==========================================
with tab1:
    st.subheader("1. 내 연봉 vs 물가상승률 실질임금 진단")
    st.markdown("명목 연봉 상승분에서 물가상승 손실분을 제외한 **'진짜 내 소득의 변화'**를 정밀 측정합니다.")
    
    # 4 KPI Cards
    col_kpi1, col_kpi2, col_kpi3, col_kpi4 = st.columns(4)
    
    with col_kpi1:
        render_kpi_card(
            label="내년 명목 인상률",
            value=f"+{raise_rate_pct:.1f}%",
            sub_text=f"연 +{gap_info['nominal_increase_wan']:.0f}만 원 증가",
            status="neutral"
        )
    with col_kpi2:
        render_kpi_card(
            label="내 맞춤 체감 물가상승률",
            value=f"{personal_cpi_pct:.2f}%",
            sub_text=f"국가 CPI ({base_cpi:.1f}%) + 가중치 보정",
            status="warning"
        )
    with col_kpi3:
        status_c3 = "positive" if gap_info['real_wage_growth_pct'] >= 0 else "negative"
        sign_c3 = "+" if gap_info['real_wage_growth_pct'] >= 0 else ""
        render_kpi_card(
            label="실질임금 성장률",
            value=f"{sign_c3}{gap_info['real_wage_growth_pct']:.2f}%",
            sub_text="명목 인상률 - 체감 물가상승률",
            status=status_c3
        )
    with col_kpi4:
        gap_val = gap_info['annual_gap_wan']
        status_c4 = "positive" if gap_val >= 0 else "negative"
        prefix_c4 = "+" if gap_val >= 0 else ""
        render_kpi_card(
            label="연간 실질소득 손익",
            value=f"{prefix_c4}{gap_val:,.1f}만 원",
            sub_text=f"월평균 {gap_info['monthly_gap_wan']:,.1f}만 원 변동",
            status=status_c4
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # REGIONAL INFLATION EXPLANATION CARD
    reg_info = REGIONAL_PROFILES[region]
    with st.expander(f"📌 [지역별 분석] '{region}' 선택 시 출력값이 어떻게 달라지나요?", expanded=False):
        st.markdown(f"""
        - **지역 특성 요약**: {reg_info['desc']}
        - **지역 물가 가중 배율**: `x{reg_info['multiplier']:.2f}` (전국 평균 대비)
        - **세부 항목별 물가 상승 계수**:
          - 주거비 계수: `x{reg_info['housing_factor']:.2f}` (설정 비중: {housing_weight}%)
          - 외식비 계수: `x{reg_info['dining_factor']:.2f}` (설정 비중: {dining_weight}%)
          - 식료품 계수: `x{reg_info['food_factor']:.2f}` (설정 비중: {food_weight}%)
          - 교통비 계수: `x{reg_info['transport_factor']:.2f}` (설정 비중: {transport_weight}%)
        """)

    st.markdown("---")

    # FEATURE: 1900~2026 5-Year Interval Purchasing Power, USD, & Stock Market Converter
    st.markdown("### 🕰️ 1900년~2026년 역사적 타임머신: 월급, 달러 환율 및 미/한 주요 종목 5년 단위 정밀 비교")
    st.markdown(f"현재 **월급 {monthly_salary_wan:,.0f}만 원**이 1900년대부터 5년 단위 시대별로 얼마의 구매력과 달러 및 증시/개별주 가치를 가졌는지 시각화합니다.")

    year_options = list(range(1900, 2025, 5))
    target_year = st.selectbox(
        "비교 대상 과거 연도 선택 (1900년 ~ 2020년, 5년 단위)",
        year_options,
        index=18 # Default 1990
    )

    conv = convert_salary_and_assets(monthly_salary_wan, target_year=target_year)

    # 4 Conversion KPI Cards
    col_c1, col_c2, col_c3, col_c4 = st.columns(4)
    with col_c1:
        st.metric(f"현재 2026년 월급", f"{monthly_salary_wan:,.0f}만 원")
    with col_c2:
        val_str = f"약 {conv['hist_real_salary_wan']:,.1f}만 원" if conv['hist_real_salary_wan'] >= 1.0 else f"약 {conv['hist_real_salary_krw']:,.0f}원"
        st.metric(f"{target_year}년 환산 실질 월급", val_str, delta=f"물가 {conv['cpi_multiplier']}배 상승", delta_color="inverse")
    with col_c3:
        st.metric(f"2026년 현재 달러 환산", f"${conv['present_usd']:,.0f} USD", help=f"현재 환율 1달러 = {conv['curr_usdkrw']:,.0f}원 기준")
    with col_c4:
        st.metric(f"{target_year}년 당대 달러 환산", f"${conv['hist_usd_at_hist_rate']:,.0f} USD", help=f"{target_year}년 당대 환율 1달러 = {conv['hist_usdkrw']}원 기준")

    st.markdown("<br>", unsafe_allow_html=True)

    # CHECKBOX SELECTION FOR TAB 1 TIME MACHINE COMPARISON (INCLUDING US MEGA CAPS)
    st.markdown(f"##### ☑️ {target_year}년 vs 2026년 타임머신 비교 대상 지표 & 미/한 주요 대표 개별 종목 선택")
    
    col_t1_chk1, col_t1_chk2, col_t1_chk3 = st.columns(3)
    
    with col_t1_chk1:
        chk_cpi = st.checkbox("소비자물가지수 (CPI)", value=True, key="tm_chk_cpi")
        chk_usdkrw = st.checkbox("원/달러 환율 (KRW/USD)", value=True, key="tm_chk_usdkrw")
        chk_kospi = st.checkbox("KOSPI 지수", value=True, key="tm_chk_kospi")
        chk_sp500 = st.checkbox("S&P 500 지수", value=True, key="tm_chk_sp500")
    with col_t1_chk2:
        st.markdown("**🇰🇷 한국 주요 종목**")
        chk_sec = st.checkbox("삼성전자 (005930)", value=True, key="tm_chk_sec")
        chk_skhynix = st.checkbox("SK하이닉스 (000660)", value=True, key="tm_chk_skhynix")
        chk_hyundai = st.checkbox("현대차 (005380)", value=False, key="tm_chk_hyundai")
    with col_t1_chk3:
        st.markdown("**🇺🇸 미국 유사 주요 종목**")
        chk_nvda = st.checkbox("🟢 엔비디아 (NVDA - AI/반도체)", value=True, key="tm_chk_nvda")
        chk_aapl = st.checkbox("🍎 애플 (AAPL - 스마트폰/IT)", value=True, key="tm_chk_aapl")
        chk_msft = st.checkbox("💻 마이크로소프트 (MSFT - AI/소프트웨어)", value=False, key="tm_chk_msft")

    st.markdown("<br>", unsafe_allow_html=True)

    # Build Comparative Chart & Info based on NORMALIZED MULTIPLIERS (Base = 1.0x in target_year)
    selected_tm_categories = []
    selected_y_hist = []
    selected_y_curr = []

    if chk_cpi:
        selected_tm_categories.append("CPI 물가")
        selected_y_hist.append(1.0)
        selected_y_curr.append(conv["cpi_multiplier"])
    if chk_usdkrw:
        selected_tm_categories.append("원/달러 환율")
        selected_y_hist.append(1.0)
        selected_y_curr.append(conv["usdkrw_multiplier"])
    if chk_kospi:
        selected_tm_categories.append("KOSPI")
        selected_y_hist.append(1.0)
        selected_y_curr.append(conv["kospi_multiplier"])
    if chk_sp500:
        selected_tm_categories.append("S&P 500")
        selected_y_hist.append(1.0)
        selected_y_curr.append(conv["sp500_multiplier"])

    if chk_sec:
        selected_tm_categories.append("삼성전자")
        selected_y_hist.append(1.0)
        selected_y_curr.append(conv["sec_multiplier"])
    if chk_skhynix:
        selected_tm_categories.append("SK하이닉스")
        selected_y_hist.append(1.0)
        selected_y_curr.append(conv["skhynix_multiplier"])
    if chk_hyundai:
        selected_tm_categories.append("현대차")
        selected_y_hist.append(1.0)
        selected_y_curr.append(conv["hyundai_multiplier"])

    if chk_nvda:
        selected_tm_categories.append("엔비디아(NVDA)")
        selected_y_hist.append(1.0)
        selected_y_curr.append(conv["nvda_multiplier"])
    if chk_aapl:
        selected_tm_categories.append("애플(AAPL)")
        selected_y_hist.append(1.0)
        selected_y_curr.append(conv["aapl_multiplier"])
    if chk_msft:
        selected_tm_categories.append("MSFT")
        selected_y_hist.append(1.0)
        selected_y_curr.append(conv["msft_multiplier"])

    col_stock_chart, col_stock_info = st.columns([1.2, 1])

    with col_stock_chart:
        st.markdown(f"##### 📈 {target_year}년(=1.0배) 대비 2026년 미/한 주요 종목 누적 성장 배수")
        if selected_tm_categories:
            fig_stock = go.Figure()
            fig_stock.add_trace(go.Bar(
                name=f"{target_year}년 기준점",
                x=selected_tm_categories,
                y=selected_y_hist,
                marker_color="#94A3B8",
                text=[f"{v:.1f}배" for v in selected_y_hist],
                textposition="auto"
            ))
            fig_stock.add_trace(go.Bar(
                name="2026년 현재 배수",
                x=selected_tm_categories,
                y=selected_y_curr,
                marker_color="#6366F1",
                text=[f"{v:.1f}배" for v in selected_y_curr],
                textposition="auto"
            ))

            fig_stock.update_layout(
                barmode="group",
                template="plotly_dark",
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                height=400,
                margin=dict(l=20, r=20, t=30, b=20),
                yaxis_title="누적 상승 배수 (배)",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
            )
            st.plotly_chart(fig_stock, use_container_width=True)
        else:
            st.warning("비교할 지표/종목을 최소 1개 이상 체크해 주세요.")

    with col_stock_info:
        hist_sal_wan = conv['hist_real_salary_wan']
        st.info(f"""
        💡 **미국 대표주 vs 한국 대표주 성과 비교 요약 ({target_year}년 = 1.0배 기준)**:

        - **🟢 엔비디아 (NVDA)**: {target_year}년 대비 **`{conv['nvda_multiplier']}배`** 상승 (SK하이닉스 대응 AI/반도체)
        - **🍎 애플 (AAPL)**: {target_year}년 대비 **`{conv['aapl_multiplier']}배`** 상승 (삼성전자 대응 빅테크)
        - **💻 마이크로소프트 (MSFT)**: {target_year}년 대비 **`{conv['msft_multiplier']}배`** 상승
        - **🔷 삼성전자**: {target_year}년 대비 **`{conv['sec_multiplier']}배`** 상승
        - **🔴 SK하이닉스**: {target_year}년 대비 **`{conv['skhynix_multiplier']}배`** 상승
        - **🇺🇸 S&P 500**: {target_year}년 대비 **`{conv['sp500_multiplier']}배`** 상승

        ---

        💰 **{target_year}년 실질 월급({hist_sal_wan:,.1f}만 원) 주요 주식 몰빵 시 현재 자산**:
        - **엔비디아 (NVDA)**: 현재 **`{hist_sal_wan * conv['nvda_multiplier']:,.1f}만 원`**
        - **애플 (AAPL)**: 현재 **`{hist_sal_wan * conv['aapl_multiplier']:,.1f}만 원`**
        - **삼성전자 (005930)**: 현재 **`{hist_sal_wan * conv['sec_multiplier']:,.1f}만 원`**
        - **S&P 500 지수**: 현재 **`{hist_sal_wan * conv['sp500_multiplier']:,.1f}만 원`**
        """)

    st.markdown("---")

    col_chart1, col_chart2 = st.columns(2)
    
    with col_chart1:
        st.markdown("##### 📈 인상률 vs 물가상승률 비교")
        fig_bar = go.Figure()
        fig_bar.add_trace(go.Bar(
            x=["명목 연봉 인상률", "국가 CPI 물가", "내 체감 물가상승률"],
            y=[raise_rate_pct, base_cpi, personal_cpi_pct],
            marker_color=["#6366F1", "#94A3B8", "#F43F5E"],
            text=[f"{raise_rate_pct:.1f}%", f"{base_cpi:.1f}%", f"{personal_cpi_pct:.2f}%"],
            textposition="auto"
        ))
        fig_bar.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            height=340,
            margin=dict(l=20, r=20, t=30, b=20),
            yaxis_title="비율 (%)"
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    with col_chart2:
        st.markdown("##### 📉 한국은행 CPI 추이 (ECOS 연동)")
        fig_line = px.line(
            cpi_df,
            x="date",
            y="cpi_yoy",
            labels={"date": "연월", "cpi_yoy": "CPI 물가상승률 (YoY %)"},
            title=""
        )
        fig_line.add_hline(y=personal_cpi_pct, line_dash="dash", line_color="#F43F5E", annotation_text="내 체감 물가")
        fig_line.update_traces(line_color="#38BDF8", line_width=3)
        fig_line.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            height=340,
            margin=dict(l=20, r=20, t=30, b=20)
        )
        st.plotly_chart(fig_line, use_container_width=True)

# ==========================================
# TAB 2: DEFENSE PORTFOLIO
# ==========================================
with tab2:
    st.subheader(f"2. {rec_portfolio['preset_name']} 추천 포트폴리오")
    st.markdown(f"**전략 설명**: {rec_portfolio['description']}")

    col_pf1, col_pf2, col_pf3 = st.columns(3)
    with col_pf1:
        st.info(f"🎯 **목표 기대 수익률**: `연 {rec_portfolio['expected_yield_pct']:.2f}%`")
    with col_pf2:
        st.warning(f"💡 **부족분 메우기 필요 투자액**: `약 {rec_portfolio['required_capital_wan']:,.0f}만 원`")
    with col_pf3:
        st.success(f"💰 **예상 창출 수익**: `연 {rec_portfolio['annual_income_generated_wan']:,.1f}만 원 (월 {rec_portfolio['monthly_income_generated_wan']:,.1f}만 원)`")

    st.markdown("<br>", unsafe_allow_html=True)

    col_pie, col_backtest = st.columns([1, 1])

    with col_pie:
        st.markdown("##### 🍩 포트폴리오 자산 배분 비중")
        asset_labels = [ETF_TICKERS[k]["name"] for k, v in rec_portfolio["weights"].items() if v > 0]
        asset_values = [v * 100 for k, v in rec_portfolio["weights"].items() if v > 0]
        
        fig_donut = go.Figure(data=[go.Pie(
            labels=asset_labels,
            values=asset_values,
            hole=.5,
            marker_colors=["#4F46E5", "#10B981", "#F59E0B", "#38BDF8", "#EC4899", "#94A3B8"]
        )])
        fig_donut.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            height=360,
            margin=dict(l=20, r=20, t=30, b=20)
        )
        st.plotly_chart(fig_donut, use_container_width=True)

    with col_backtest:
        st.markdown("##### 📊 1년 시뮬레이션 백테스팅 (FinanceDataReader ETF 데이터)")
        bt_df = simulate_backtest(rec_portfolio["weights"], etf_histories, initial_amount_wan=1000.0)
        
        fig_bt = px.line(
            bt_df,
            y="Cumulative_Return_Pct",
            labels={"index": "날짜", "Cumulative_Return_Pct": "누적 수익률 (%)"}
        )
        fig_bt.update_traces(line_color="#10B981", line_width=2.5)
        fig_bt.add_hline(y=personal_cpi_pct, line_dash="dash", line_color="#F43F5E", annotation_text="물가상승 허들")
        fig_bt.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            height=360,
            margin=dict(l=20, r=20, t=30, b=20)
        )
        st.plotly_chart(fig_bt, use_container_width=True)

    # Asset Table Details
    st.markdown("##### 📋 세부 구성 자산 및 ETF 종목 명세")
    table_rows = []
    for k, weight in rec_portfolio["weights"].items():
        if weight > 0:
            info = ETF_TICKERS[k]
            table_rows.append({
                "자산군": k,
                "종목명 / 상품": info["name"],
                "티커/코드": info["ticker"],
                "위험도": info["risk"],
                "배분 비중 (%)": f"{weight * 100:.1f}%",
                "기대 수익률": f"{info['default_return']*100:.1f}%"
            })
    st.dataframe(pd.DataFrame(table_rows), use_container_width=True, hide_index=True)

# ==========================================
# TAB 3: CUSTOM SANDBOX SIMULATOR WITH US MEGA CAPS
# ==========================================
with tab3:
    st.subheader("3. 🛠️ 나만의 자산배분 샌드박스 & 1900년~역사적 타임머신 시뮬레이터")
    st.markdown("포함하고 싶은 자산을 **체크박스로 직접 선택**하고 비중을 조절하여 기대 수익률과 역사적 성과를 실시간 계산하세요.")

    ASSET_OPTIONS = {
        "SP500": "🇺🇸 TIGER 미국S&P500",
        "TECH10": "💻 TIGER 미국테크TOP10",
        "NVDA": "🟢 엔비디아 (NVDA - AI/반도체)",
        "AAPL": "🍎 애플 (AAPL - 빅테크)",
        "MSFT": "💻 마이크로소프트 (MSFT)",
        "KOSPI200": "🇰🇷 KODEX 200 (코스피 지수)",
        "SEC": "🔷 삼성전자 (005930)",
        "SKHYNIX": "🔴 SK하이닉스 (000660)",
        "HYUNDAI": "🚗 현대차 (005380)",
        "BOND10Y": "🏛️ KODEX 국고채10년",
        "GOLD": "🥇 KODEX 골드선물",
        "CASH": "💵 시중은행 예적금/CASH"
    }

    st.markdown("##### ☑️ 1. 포트폴리오에 포함할 자산 선택 (미국 빅테크 & 한국 대표주 체크리스트)")
    
    selected_asset_keys = []
    col_chk1, col_chk2, col_chk3 = st.columns(3)
    
    default_checked = ["SP500", "TECH10", "NVDA", "KOSPI200", "SEC", "BOND10Y", "CASH"]

    keys_list = list(ASSET_OPTIONS.keys())
    with col_chk1:
        for k in keys_list[:4]:
            if st.checkbox(ASSET_OPTIONS[k], value=(k in default_checked), key=f"chk_{k}"):
                selected_asset_keys.append(k)
    with col_chk2:
        for k in keys_list[4:8]:
            if st.checkbox(ASSET_OPTIONS[k], value=(k in default_checked), key=f"chk_{k}"):
                selected_asset_keys.append(k)
    with col_chk3:
        for k in keys_list[8:]:
            if st.checkbox(ASSET_OPTIONS[k], value=(k in default_checked), key=f"chk_{k}"):
                selected_asset_keys.append(k)

    st.markdown("<br>", unsafe_allow_html=True)

    if not selected_asset_keys:
        st.warning("⚠️ 최소 1개 이상의 자산을 체크박스로 선택해 주세요!")
        custom_weights = {k: 0.0 for k in ASSET_OPTIONS.keys()}
    else:
        st.markdown(f"##### 🎛️ 2. 선택된 {len(selected_asset_keys)}개 자산의 비중 조절 (총합 100%)")
        
        default_weight_per_asset = max(int(100 / len(selected_asset_keys)), 5)
        
        custom_weights = {}
        col_sliders1, col_sim_results = st.columns([1.2, 1])

        with col_sliders1:
            raw_weights = {}
            for k in selected_asset_keys:
                label_name = ASSET_OPTIONS[k]
                raw_weights[k] = st.slider(
                    f"{label_name} 비중 (%)",
                    min_value=0,
                    max_value=100,
                    value=default_weight_per_asset,
                    step=5,
                    key=f"slider_{k}"
                )
            
            for k in ASSET_OPTIONS.keys():
                if k not in selected_asset_keys:
                    raw_weights[k] = 0

            total_weight = sum(raw_weights.values())
            if total_weight != 100:
                st.warning(f"⚠️ 현재 설정된 비중의 합이 **{total_weight}%** 입니다. (100%가 되도록 슬라이더를 조정해 주세요)")
            else:
                st.success("✅ 선택된 자산의 비중 합계 100% 정상")

            custom_weights = {k: v / 100.0 for k, v in raw_weights.items()}

        custom_yield = calculate_portfolio_yield(custom_weights)
        defense_score = min(round((custom_yield * 100 / max(personal_cpi_pct, 0.1)) * 50, 1), 100.0)

        with col_sim_results:
            st.markdown("##### ⚡ 선택 자산 포트폴리오 분석 결과")
            
            st.metric("포트폴리오 예상 연 수익률", f"{custom_yield * 100:.2f}%")
            st.metric("실질소득 방어 점수", f"{defense_score} / 100점")

            invest_amount_wan = st.number_input("투자 시뮬레이션 금액 (만 원)", min_value=100, max_value=50000, value=3000, step=500, key="cust_inv_val")
            annual_passive_wan = (invest_amount_wan * custom_yield)
            monthly_passive_wan = annual_passive_wan / 12.0

            st.info(
                f"💵 **{invest_amount_wan:,.0f}만 원** 투자 시:\n\n"
                f"- **연간 예상 방어 수익**: `+{annual_passive_wan:,.1f}만 원`\n"
                f"- **월평균 예상 방어 수익**: `+{monthly_passive_wan:,.1f}만 원`"
            )

            active_weights = {k: v for k, v in custom_weights.items() if v > 0}
            if active_weights:
                fig_cust = px.pie(
                    values=list(active_weights.values()),
                    names=[ETF_TICKERS[k]["name"] for k in active_weights.keys()],
                    hole=0.4,
                    color_discrete_sequence=px.colors.qualitative.Bold
                )
                fig_cust.update_layout(
                    template="plotly_dark",
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    height=260,
                    margin=dict(l=10, r=10, t=20, b=10)
                )
                st.plotly_chart(fig_cust, use_container_width=True)

        # ----------------------------------------------------
        # 1900s~2026 HISTORICAL TIME MACHINE FOR SELECTED ASSETS
        # ----------------------------------------------------
        st.markdown("---")
        st.markdown("### 🕰️ 1900년~2026년 내 선택 자산 포트폴리오 타임머신 백테스트")
        st.markdown("위에서 선택하고 설정한 자산 구성으로 **1900년대부터 과거 특정 시점에 투자했다면 현재 얼마가 되었을지** 백테스팅합니다.")

        col_tm_opt1, col_tm_opt2 = st.columns(2)
        with col_tm_opt1:
            hist_start_year = st.selectbox(
                "타임머신 투자 시작 연도 선택 (1900년 ~ 2020년, 5년 단위)",
                list(range(1900, 2025, 5)),
                index=18, # Default 1990
                key="tab3_hist_year_chk"
            )
        with col_tm_opt2:
            hist_init_capital_wan = st.number_input(
                f"{hist_start_year}년 당시 초기 투자 금액 (단위: 만 원)",
                min_value=10,
                max_value=100000,
                value=3000,
                step=500,
                key="tab3_hist_cap_chk"
            )

        # CHECKBOX FILTER FOR LOWER TABLE & CHART VISUALIZATION & KPI RECALCULATION
        st.markdown(f"##### ☑️ 하단 표 및 바 차트 시각화 대상 자산 선택 (체크리스트)")
        
        all_breakdown_keys = [k for k, v in custom_weights.items() if v > 0]
        if not all_breakdown_keys:
            all_breakdown_keys = selected_asset_keys

        table_selected_keys = []
        
        col_tb_chk1, col_tb_chk2, col_tb_chk3 = st.columns(3)
        for idx, ak in enumerate(all_breakdown_keys):
            asset_display_name = ETF_TICKERS.get(ak, {}).get("name", ak)
            col_target = [col_tb_chk1, col_tb_chk2, col_tb_chk3][idx % 3]
            with col_target:
                if st.checkbox(asset_display_name, value=True, key=f"tbl_chk_{ak}"):
                    table_selected_keys.append(ak)

        st.markdown("<br>", unsafe_allow_html=True)

        # Dynamic weight re-normalization based ONLY on checked assets in the checklist
        filtered_weights = {}
        if table_selected_keys:
            sum_sel = sum(custom_weights[k] for k in table_selected_keys if k in custom_weights)
            if sum_sel > 0:
                filtered_weights = {k: (custom_weights[k] / sum_sel) for k in table_selected_keys}
            else:
                filtered_weights = {k: (1.0 / len(table_selected_keys)) for k in table_selected_keys}
        else:
            filtered_weights = custom_weights

        # Run Historical Custom Portfolio Simulation ONLY for checked assets
        hist_sim = simulate_custom_historical_portfolio(
            weights=filtered_weights,
            initial_amount_wan=hist_init_capital_wan,
            start_year=hist_start_year
        )

        col_h1, col_h2, col_h3 = st.columns(3)
        with col_h1:
            st.metric(f"{hist_start_year}년 초기 투자금", f"{hist_init_capital_wan:,.0f}만 원")
        with col_h2:
            st.metric("2026년 현재 커스텀 자산 가치", f"약 {hist_sim['final_portfolio_value_wan']:,.1f}만 원", delta=f"{hist_sim['total_portfolio_mult']}배 불어남")
        with col_h3:
            st.metric("동 기간 단순 물가상승 허들(CPI)", f"약 {hist_sim['cpi_hurdle_value_wan']:,.1f}만 원", delta=f"물가 {hist_sim['cpi_mult']}배 상승", delta_color="inverse")

        st.markdown("<br>", unsafe_allow_html=True)

        # Breakdown Graph & Table Filtered by Checkbox Selection
        st.markdown(f"##### 📊 {hist_start_year}년 대비 선택 자산별 복리 성장 및 불어난 자산 금액 명세")
        
        breakdown_data = []
        filtered_asset_breakdown = {}
        for k in table_selected_keys:
            if k in hist_sim["asset_breakdown"]:
                info = hist_sim["asset_breakdown"][k]
                filtered_asset_breakdown[k] = info
                breakdown_data.append({
                    "자산명": info["name"],
                    "설정 비중 (%)": f"{info['weight_pct']:.1f}%",
                    f"{hist_start_year}년 초기 배분금": f"{info['initial_wan']:,.1f}만 원",
                    "현재 자산 가치": f"{info['final_wan']:,.1f}만 원",
                    "상승 배수": f"{info['multiplier']}배"
                })
        
        if breakdown_data:
            col_break_table, col_break_bar = st.columns([1.1, 1])
            with col_break_table:
                st.dataframe(pd.DataFrame(breakdown_data), use_container_width=True, hide_index=True)

            with col_break_bar:
                df_bd = pd.DataFrame(filtered_asset_breakdown).T
                fig_bd_bar = px.bar(
                    df_bd,
                    x="name",
                    y="final_wan",
                    labels={"name": "자산명", "final_wan": "2026년 자산 가치 (만 원)"},
                    color="multiplier",
                    color_continuous_scale="Viridis"
                )
                fig_bd_bar.update_layout(
                    template="plotly_dark",
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    height=320,
                    margin=dict(l=10, r=10, t=20, b=10)
                )
                st.plotly_chart(fig_bd_bar, use_container_width=True)
        else:
            st.warning("하단 표 및 차트에 시각화할 자산을 최소 1개 이상 체크해 주세요.")

# ==========================================
# TAB 4: DATA SOURCES & PROJECT SPECS
# ==========================================
with tab4:
    st.subheader("4. 📖 데이터 출처 및 수업 평가 기준 매핑 기획서")
    
    st.markdown("""
    ### 🎯 프로젝트 개요
    - **과목명**: 서울대학교 데이터사이언스대학원 <웹 개발 및 시각화>
    - **프로젝트명**: RealWage(실질소득) 닥터 - 실질소득 방어 포트폴리오
    - **한 문장 핵심 질문**: 
      > *"내 연봉 인상률은 최신 물가상승률을 이기고 있을까, 부족하다면 어떤 자산 포트폴리오로 채워야 할까?"*

    ---

    ### 📊 활용 데이터 소스 (Data Sources & Official API Links)
    | 지표 / 데이터 | 데이터 제공 기관 | 활용 방식 | 데이터 출처 및 API 다운로드 링크 |
    | :--- | :--- | :--- | :--- |
    | **한국 소비자물가지수 (CPI)** | 통계청 (KOSIS), 한국은행 (ECOS) | 1900~2026년 (5년 단위) 및 실시간 CPI 물가상승률 | [통계청 KOSIS](https://kosis.kr), [한국은행 ECOS API](https://ecos.bok.or.kr) |
    | **원/달러 환율 (USD/KRW)** | 한국은행 (ECOS), Yahoo Finance | 1900~2026년 역사적 원/달러 Exchange Rate | [한국은행 ECOS 731Y001](https://ecos.bok.or.kr) / `FinanceDataReader` |
    | **미국 소비자물가지수 (US CPI)** | 미국 노동통계국 (BLS), FRED | 1900~2026년 미국 달러 실질 구매력 지수 | [FRED US CPI](https://fred.stlouisfed.org) |
    | **주식 시장 지수 & 대표 개별주** | 한국거래소 (KRX), S&P Dow Jones Indices | KOSPI, S&P500, 삼성전자, SK하이닉스, 현대차 백테스팅 | [한국거래소 정보데이터시스템](https://data.krx.co.kr) / `FinanceDataReader` |
    | **미국 주요 대표주 (Mega Caps)** | NASDAQ, NYSE | 엔비디아(NVDA), 애플(AAPL), 마이크로소프트(MSFT) 비교 | `FinanceDataReader` / Yahoo Finance |
    | **ETF & 예적금 수익률** | 한국거래소, 금융감독원 | 자산 배분 포트폴리오 백테스트 | [금융상품통합비교공시](https://finlife.fss.or.kr) / `FinanceDataReader` |

    ---

    ### 🗓️ 발표 준비 주차별 스케줄 (~ 8월 21일 발표)
    1. **세션 3 (인터랙티브 시각화 & Streamlit)**: Plotly 대시보드 레이아웃 구축 완료.
    2. **세션 4 (백엔드 & 데이터 API)**: 한국은행 ECOS API 및 FinanceDataReader 데이터 백테스팅 모듈 개발.
    3. **세션 5 (배포 및 QA)**: Streamlit Community Cloud 배포 및 모바일/PC 반응형 UX 점검.
    4. **세션 6 (8월 21일 발표)**: 배포 라이브 URL 링크를 통한 라이브 데모 진행.
    """)
