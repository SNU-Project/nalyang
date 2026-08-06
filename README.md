# 🛡️ RealWage(실질임금) 닥터 - 실질소득 방어 포트폴리오 대시보드

서울대학교 데이터사이언스대학원 **<웹 개발 및 시각화>** 과목 기획안 및 평가 기준에 맞춰 개발된 **Streamlit + Plotly 대시보드** 프로젝트입니다.

---

## 📌 1. 한 문장 핵심 질문 (Core Question)
> **"내 연봉 인상률은 최신 물가상승률을 이기고 있을까, 부족하다면 어떤 자산 포트폴리오로 채워야 할까?"**

---

## 🚀 2. 주요 기능 (Key Features)

1. **📊 실질임금 정밀 진단 (Real Wage Diagnosis)**
   - 사용자 세전 연봉, 연봉 인상 예정률(% ), 거주 지역 및 4대 지출 비중(주거/외식/식료품/교통) 반영.
   - 한국은행 CPI 물가상승률 기반 **개인 맞춤 체감 물가상승률(Personal Inflation Rate)** 자동 산출.
   - 연간 및 월별 실질 소득 손감분(Deficit/Surplus) 정밀 계산.

2. **💼 실질소득 방어 포트폴리오 추천 (Portfolio Recommendation & Backtest)**
   - 투자 위험 성향별(안정형 / 균형형 / 적극형) 3대 자산배금 전략 제안.
   - **FinanceDataReader** 연동으로 KOSPI200, S&P500, 미국테크, 국채10년, 골드 ETF 수익률 실시간 연동.
   - 1년/3년 백테스팅 누적 수익률 그래프 및 물가상승 허들선(Hurdle Line) 시각화.

3. **🛠️ 나만의 맞춤 자산배분 샌드박스 (Custom Portfolio Simulator)**
   - 6개 핵심 자산 비중 커스텀 슬라이더 제공.
   - 실시간 **포트폴리오 예상 연 수익률** 및 **실질소득 방어 점수 (100점 만점)** 조율.
   - 투자 예정 금액 입력 시 연간/월간 수동 소득(Passive Income) 창출액 시뮬레이션.

4. **📖 수업 평가 기준 & 데이터 소스 매핑 (Data Sources & Spec)**
   - 한국은행 ECOS API (소비자물가상승률) 연동 (Offline Cache / API Key 겸용).
   - FinanceDataReader 금융 데이터 백테스팅 모듈 연동.

---

## 💻 3. 실행 방법 (How to Run)

### 1) 프로젝트 디렉토리 이동 및 가상환경 활성화
```bash
cd "시각화 웹개발/realwage_doctor"
source venv/bin/activate
```

### 2) Streamlit 대시보드 실행
```bash
streamlit run app.py
```

브라우저에서 `http://localhost:8501` 접속하여 대시보드를 바로 확인하실 수 있습니다.

---

## 📂 4. 디렉토리 구조 (Folder Structure)

```
realwage_doctor/
├── app.py                 # Streamlit 메인 대시보드 엔트리포인트 및 4대 탭 레이아웃
├── data_loader.py         # ECOS API, FinanceDataReader, 맞춤 CPI 계산 로직
├── portfolio_engine.py    # 포트폴리오 프리셋, 기대수익률, 백테스팅, 부족분 계산 엔진
├── styles.py              # Modern CSS, Glassmorphism, Custom Header, KPI 카드
├── requirements.txt       # 의존성 패키지 목록
├── README.md              # 프로젝트 소개 및 매뉴얼
└── venv/                  # Python 가상환경
```
