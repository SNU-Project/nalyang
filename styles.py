import streamlit as st

def inject_custom_css():
    st.markdown("""
        <style>
        /* Modern Typography & Font Family */
        @import url('https://fonts.googleapis.com/css2?family=Pretendard:wght@300;400;500;600;700;800&display=swap');
        
        * {
            font-family: 'Pretendard', -apple-system, BlinkMacSystemFont, Roboto, sans-serif;
        }

        /* 1. Default / Light Mode Variables */
        :root {
            --bg-app: #F8FAFC;
            --text-app: #0F172A;
            
            --bg-header: linear-gradient(135deg, #EEF2FF 0%, #E0E7FF 50%, #C7D2FE 100%);
            --border-header: 1px solid #C7D2FE;
            --title-header: #1E1B4B;
            --question-bg: rgba(255, 255, 255, 0.85);
            --question-text: #3730A3;
            --question-border: #4F46E5;
            
            --badge-bg: #E0E7FF;
            --badge-color: #3730A3;
            
            --bg-card: #FFFFFF;
            --border-card: 1px solid #E2E8F0;
            --card-shadow: 0 4px 15px rgba(0, 0, 0, 0.05);
            --border-card-hover: rgba(79, 70, 229, 0.4);
            --label-kpi: #64748B;
            --sub-kpi: #475569;
            
            --bg-sidebar: #F1F5F9;
            --border-sidebar: 1px solid #E2E8F0;
            
            --tab-text: #64748B;
            --tab-active: #4F46E5;
            
            --bg-infobox: #F0F9FF;
            --border-infobox: #0284C7;
            --text-infobox: #0C4A6E;
            
            --color-positive: #059669;
            --color-negative: #E11D48;
            --color-neutral: #0284C7;
            --color-warning: #D97706;
        }

        /* 2. System Dark Mode Preference Override */
        @media (prefers-color-scheme: dark) {
            :root {
                --bg-app: #0F172A;
                --text-app: #F8FAFC;
                
                --bg-header: linear-gradient(135deg, #1E1B4B 0%, #312E81 50%, #4338CA 100%);
                --border-header: 1px solid rgba(99, 102, 241, 0.3);
                --title-header: #FFFFFF;
                --question-bg: rgba(255, 255, 255, 0.08);
                --question-text: #A5B4FC;
                --question-border: #6366F1;
                
                --badge-bg: #4338CA;
                --badge-color: #E0E7FF;
                
                --bg-card: #1E293B;
                --border-card: 1px solid rgba(255, 255, 255, 0.08);
                --card-shadow: 0 4px 15px rgba(0, 0, 0, 0.25);
                --border-card-hover: rgba(99, 102, 241, 0.4);
                --label-kpi: #94A3B8;
                --sub-kpi: #CBD5E1;
                
                --bg-sidebar: #0B1120;
                --border-sidebar: 1px solid rgba(255, 255, 255, 0.05);
                
                --tab-text: #94A3B8;
                --tab-active: #6366F1;
                
                --bg-infobox: rgba(30, 41, 59, 0.7);
                --border-infobox: #38BDF8;
                --text-infobox: #E0F2FE;
                
                --color-positive: #10B981;
                --color-negative: #F43F5E;
                --color-neutral: #38BDF8;
                --color-warning: #F59E0B;
            }
        }

        /* App Background Styling */
        .stApp {
            background-color: var(--bg-app);
            color: var(--text-app);
        }

        /* Header Banner Styling */
        .header-banner {
            background: var(--bg-header);
            border: var(--border-header);
            border-radius: 16px;
            padding: 28px 32px;
            margin-bottom: 24px;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.15);
        }
        .header-title {
            font-size: 2.2rem;
            font-weight: 800;
            color: var(--title-header);
            margin-bottom: 8px;
            letter-spacing: -0.5px;
        }
        .header-question {
            font-size: 1.15rem;
            font-weight: 600;
            color: var(--question-text);
            background: var(--question-bg);
            padding: 10px 16px;
            border-radius: 8px;
            border-left: 4px solid var(--question-border);
            margin-top: 12px;
            display: inline-block;
        }

        /* KPI Card Component */
        .kpi-card {
            background: var(--bg-card);
            border: var(--border-card);
            border-radius: 14px;
            padding: 20px;
            text-align: center;
            box-shadow: var(--card-shadow);
            transition: transform 0.2s ease, border-color 0.2s ease;
        }
        .kpi-card:hover {
            border-color: var(--border-card-hover);
            transform: translateY(-2px);
        }
        .kpi-label {
            font-size: 0.85rem;
            font-weight: 500;
            color: var(--label-kpi);
            margin-bottom: 6px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        .kpi-value {
            font-size: 1.8rem;
            font-weight: 800;
            margin-bottom: 4px;
        }
        .kpi-sub {
            font-size: 0.82rem;
            color: var(--sub-kpi);
        }

        /* Value Status Colors */
        .color-positive { color: var(--color-positive); }
        .color-negative { color: var(--color-negative); }
        .color-neutral  { color: var(--color-neutral); }
        .color-warning  { color: var(--color-warning); }

        /* Badge Pills */
        .badge {
            display: inline-block;
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 0.8rem;
            font-weight: 600;
            background: var(--badge-bg);
            color: var(--badge-color);
        }

        /* Sidebar Customization */
        section[data-testid="stSidebar"] {
            background-color: var(--bg-sidebar) !important;
            border-right: var(--border-sidebar);
        }

        /* Tab Bar Customization */
        button[data-baseweb="tab"] {
            font-size: 1.05rem !important;
            font-weight: 600 !important;
            padding: 12px 24px !important;
            color: var(--tab-text) !important;
        }
        button[aria-selected="true"] {
            color: var(--tab-active) !important;
            border-bottom-color: var(--tab-active) !important;
        }

        /* Custom Box */
        .info-box {
            background: var(--bg-infobox);
            border-left: 4px solid var(--border-infobox);
            color: var(--text-infobox);
            border-radius: 8px;
            padding: 16px;
            margin-top: 16px;
            margin-bottom: 16px;
        }
        </style>
    """, unsafe_allow_html=True)

def render_header():
    st.markdown("""
        <div class="header-banner">
            <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap;">
                <div>
                    <span class="badge">SNU 데이터사이언스대학원 웹 개발 및 시각화_안나량</span>
                    <div class="header-title">🛡️ RealWage 닥터 - 실질소득 방어 포트폴리오</div>
                </div>
            </div>
            <div class="header-question">
                ❓ "내 연봉 인상률은 최신 물가상승률을 이기고 있을까, 부족하다면 어떤 자산 포트폴리오로 채워야 할까?"
            </div>
        </div>
    """, unsafe_allow_html=True)

def render_kpi_card(label: str, value: str, sub_text: str, status: str = "neutral"):
    color_class = f"color-{status}"
    st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value {color_class}">{value}</div>
            <div class="kpi-sub">{sub_text}</div>
        </div>
    """, unsafe_allow_html=True)

