import streamlit as st
import yfinance as yf
import pandas as pd
import datetime
import os
from dotenv import load_dotenv
import google.generativeai as genai

# 환경변수 로드
load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

# 페이지 설정 (다크모드 및 모바일 사이즈 중심 화면 적용)
st.set_page_config(page_title="글로벌 금융시장 데일리 브리핑", layout="centered", initial_sidebar_state="collapsed")

# 커스텀 CSS를 통한 다크모드/데이터 강조 테마 설정
st.markdown("""
<style>
    /* 모바일 사이즈 뷰포트 강제 (최대 너비 500px) */
    .block-container {
        max-width: 500px !important;
        padding-top: 2rem !important;
    }

    /* 배경 및 기본 텍스트 색상 (다크 테마) */
    .stApp {
        background-color: #0E1117;
        color: #FAFAFA;
    }
    
    /* 타이틀 및 헤딩 색상 강조 */
    h1, h2, h3, h4, h5, h6 {
        color: #E2E8F0 !important;
        font-family: 'Malgun Gothic', 'Apple SD Gothic Neo', sans-serif;
    }
    
    /* 버튼 스타일 디자인 */
    div.stButton > button {
        background-color: #2D3748;
        color: #F7FAFC;
        border: 1px solid #4A5568;
        border-radius: 8px;
        font-weight: bold;
        transition: all 0.3s ease;
        padding: 5px 15px;
    }
    div.stButton > button:hover {
        background-color: #4A5568;
        color: #63B3ED;
        border: 1px solid #63B3ED;
        box-shadow: 0 4px 12px rgba(99, 179, 237, 0.4);
    }
    
    /* 구역별 박스 디자인 (카드형태) */
    .report-card {
        background-color: #1A202C;
        padding: 25px;
        border-radius: 12px;
        border: 1px solid #2D3748;
        box-shadow: 0 8px 16px rgba(0,0,0,0.6);
        margin-top: 20px;
        margin-bottom: 20px;
        font-size: 1.05em;
        line-height: 1.7;
    }
    
    /* 투자 판단 강조 색상 */
    .bullish {
        color: #48BB78 !important;
        font-weight: 800;
        text-shadow: 0 0 5px rgba(72, 187, 120, 0.3);
    }
    .bearish {
        color: #F56565 !important;
        font-weight: 800;
        text-shadow: 0 0 5px rgba(245, 101, 101, 0.3);
    }
    .neutral {
        color: #A0AEC0 !important;
        font-weight: 800;
        text-shadow: 0 0 5px rgba(160, 174, 192, 0.3);
    }
    
    /* 수치 및 하이라이트 디자인 */
    .data-hl {
        color: #F6E05E;
        font-weight: bold;
    }
    hr {
        border-color: #4A5568;
    }
</style>
""", unsafe_allow_html=True)

st.title("📊 데일리 시황 리포트")
st.markdown("YFinance 당일/전일 종료 시세와 Gemini AI를 결합하여 전문적인 금융시장 마감 브리핑을 작성합니다.")

# 화면 여백 조정 및 버튼 (가운데 정렬, 한줄 표시)
generate_btn = st.button("🚀 오늘의 시황 리포트 생성", use_container_width=True)

# 세션 상태 관리
if 'report_html' not in st.session_state:
    st.session_state.report_html = ""

if generate_btn:
    if not GEMINI_API_KEY:
        st.error("GEMINI_API_KEY가 환경 변수(.env)에 설정되어 있지 않습니다.")
    else:
        with st.spinner("해외 주요 금융지표 데이터를 수집 후 분석 리포트 작성 중입니다... (약 10~20초 소요)"):
            try:
                # 1. Yfinance 데이터 수집
                symbols = {
                    "S&P500": "^GSPC",
                    "Nasdaq": "^IXIC",
                    "Dow": "^DJI",
                    "US 10Y": "^TNX",
                    "Dollar Index": "DX-Y.NYB",
                    "WTI": "CL=F",
                    "Gold": "GC=F"
                }
                
                market_details = []
                for name, symbol in symbols.items():
                    try:
                        ticker = yf.Ticker(symbol)
                        hist = ticker.history(period="5d")
                        if len(hist) >= 2:
                            prev_close = hist['Close'].iloc[-2]
                            last_close = hist['Close'].iloc[-1]
                            change = last_close - prev_close
                            change_pct = (change / prev_close) * 100
                            
                            sign = "+" if change > 0 else ""
                            market_details.append(
                                f"- {name}: {last_close:.2f} (전일비 {sign}{change:.2f}, {sign}{change_pct:.2f}%)"
                            )
                    except Exception as e:
                        market_details.append(f"- {name}: 데이터 수집 불가")

                # 특징주 (Top Gainers / Losers) 데이터 수집
                try:
                    import urllib.request
                    import pandas as pd
                    
                    req_g = urllib.request.Request('https://finance.yahoo.com/gainers', headers={'User-Agent': 'Mozilla/5.0'})
                    g_df = pd.read_html(urllib.request.urlopen(req_g).read())[0].head(5)
                    g_list = []
                    for _, row in g_df.iterrows():
                        pct = row.get('% Change', '+0%')
                        g_list.append(f"{row.get('Symbol', '')}({pct})")
                    g_str = ", ".join(g_list)
                    
                    req_l = urllib.request.Request('https://finance.yahoo.com/losers', headers={'User-Agent': 'Mozilla/5.0'})
                    l_df = pd.read_html(urllib.request.urlopen(req_l).read())[0].head(5)
                    l_list = []
                    for _, row in l_df.iterrows():
                        pct = row.get('% Change', '-0%')
                        l_list.append(f"{row.get('Symbol', '')}({pct})")
                    l_str = ", ".join(l_list)
                    
                    top_movers = f"\n\n[특징주 (전일 변동폭 Top 5)]\n- 상승: {g_str}\n- 하락: {l_str}"
                except Exception as e:
                    top_movers = f"\n\n[특징주 - 수집 실패]"

                market_data_summary = "\n".join(market_details) + top_movers
                
                # 뉴스 데이터 수집 (블룸버그 아시아 주요 뉴스 - Google News RSS 우회 활용)
                try:
                    import urllib.request
                    import urllib.parse
                    from bs4 import BeautifulSoup
                    from difflib import SequenceMatcher
                    
                    # 금융/경제/시장 관련 블룸버그 뉴스 검색 (영문 원본 수집 후 AI가 번역하도록)
                    query = urllib.parse.quote('Bloomberg Asia (finance OR markets OR economy OR stocks) when:1d')
                    url = f"https://news.google.com/rss/search?q={query}&hl=en-US&gl=US&ceid=US:en"
                    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
                    html = urllib.request.urlopen(req).read()
                    soup = BeautifulSoup(html, 'xml')
                    
                    items = soup.find_all('item')
                    parsed_news = []
                    seen_titles = []
                    
                    for item in items:
                        if len(parsed_news) >= 5:
                            break
                            
                        title = item.title.text if item.title else '제목 없음'
                        # 뒤에 붙은 출처명 깔끔하게 제거
                        title = title.replace(' - Bloomberg', '').replace(' - Bloomberg.com', '').strip()
                        link = item.link.text if item.link else '링크 없음'
                        
                        # 중복(유사도 60% 이상) 뉴스 걸러내기
                        is_duplicate = False
                        for seen in seen_titles:
                            if SequenceMatcher(None, title.lower(), seen.lower()).ratio() > 0.6:
                                is_duplicate = True
                                break
                                
                        if not is_duplicate:
                            seen_titles.append(title)
                            parsed_news.append(f"{len(parsed_news)+1}. 제목: {title}\n   링크: {link}")
                    
                    news_text = "\n".join(parsed_news)
                    if not parsed_news:
                        news_text = "최신 관련 뉴스가 없습니다."
                except Exception as e:
                    news_text = "블룸버그 아시아 최신 뉴스 수집 실패"
                
                # 2. 제미나이 리포트 요약 지시 (프롬프트 설계)
                model_name = "gemini-3.1-flash-lite-preview"
                try: 
                    model = genai.GenerativeModel(model_name)
                except Exception:
                    # 라이브러리 버전에 따라 모델명이 다를 수 있으므로 기본 모델로 폴백
                    model = genai.GenerativeModel("gemini-1.5-flash")

                today_str = datetime.datetime.now().strftime('%Y년 %m월 %d일')
                
                prompt = f"""
당신은 월스트리트의 탑 금융 애널리스트이자 퀀트 분석가입니다.
아래 제공된 [전일 글로벌 지표 변화율]과 당신의 최신 관련 지식을 결합하여, 독자(투자자)에게 명확하고 설득력 있는 아침 글로벌 시황 리포트를 한국어로 작성해주세요.

[최신 야후 파이낸스 지표 실시간 데이터]
{market_data_summary}

[최신 주요 뉴스 헤드라인 및 링크]
{news_text}

[작성 가이드라인 - 매우 중요]
- 아래의 [리포트 출력 포맷] 항목 제목과 번호를 글자 하나 틀리지 말고 그대로 지켜주세요.
- **핵심 문체 지시**: 트렌디한 미국 주식 뉴스레터 스타일로 작성하세요. "A → B: 시장 반응 😅" 처럼 이모지를 적극 활용하고 위트/유머러스한 코멘트를 달아주세요.
  (예: "Oh fantastic 😭", "Why did Google have to invent math? 🤖💔" 같은 캐주얼하고 찰진 말투를 반영)
- 줄글(서술형) 작성을 지양하고, 위트 있는 "팩트 → 영향" 구조를 직관적으로 표현하세요.
  (잘못된 예: 미국 10년물 국채 금리가 4.42%로 급등하며 증시 밸류에이션 부담을 가중시켰고, 안전자산인 금은 1.40% 상승하며 헤지 수요를 증명했습니다.)
  (올바른 예:
   미국 10년물 국채금리 +4.42% 급등 
   금 +1.40% 상승
   → 증시 밸류에이션 부담 가중 및 헤지 수요 증명)
- 전체 내용을 작성할 때 가급적 줄글을 피하고 위와 같은 **팩트 나열 후 → 영향 요약** 방식을 적극 사용하세요.
- 단순 뉴스 요약이 아닙니다. 이 지표가 투자자에게 의미하는 바를 가치 판단 언어인 "Bullish", "Bearish", "Neutral" 원문 그대로 (영어로만) 포함시켜 명시하세요.
- 각 변화에 명확한 수치를 꼭 포함시켜주세요. (예: "+1.2% 상승", "4.21% 마감")
- 마크다운 조판(볼드체, 표 등)을 적극 활용하여 가독성을 높여주세요.
- 데이터에 'US 2Y' 항목이 없다면 당신의 최근 지식을 활용하여 2년물 금리 동향을 요약하거나 10년물과 연계해서 설명하세요.

[리포트 출력 포맷]
**📅 {today_str} 글로벌 금융시장 데일리 브리핑**

**[1] 🧭 Market Wrap**
(위 가이드라인의 '올바른 예' 처럼 주요 팩트 1~2줄 기재 후 → 화살표로 전체 시장의 리스크 온/오프 판단 및 영향을 요약, 가급적 3줄 이내)

**[2] 🔥 Key Drivers**
1. [이슈 제목]
   * 무엇이 있었나:
   * 시장 반응:
   * 투자 영향: (가치 판단 기재: Bullish / Bearish / Neutral 중 1개 기재)
2. [이슈 제목] ...

**[3] 📊 Asset Moves (주요 자산 요약)**
(아래 자산들에 대해 마크다운 '표(Table)' 형식으로 한눈에 보기 좋게 작성해주세요. 컬럼 구성: 자산군 | 자산명 | 등락/변화)
- 관련 자산: Equity (S&P500, Nasdaq, Dow), Rates (US 2Y, US 10Y), FX (Dollar Index), Commodities (WTI, Gold)

**[4] 🧩 Sector / Theme**
* 강세 섹터:
* 약세 섹터:
* 특징적인 테마 (AI, 반도체, 에너지 등):
* 특징주 : 전일 변동폭이 큰(상승 및 하락) 5개 종목을 종목명(전일대비변동%)으로 기재

**[5] 👀 What Matters Next**
(전일자 주요 경제지표, 연준 관련 이벤트, 기업 이벤트 등 전일 일어났던 핵심 이벤트 팩트를 기재하고, 오늘/향후 체크포인트를 요약해주세요)

**[6] 💡 Investment News (주요 뉴스)**
(제공된 [최신 주요 뉴스 헤드라인 및 링크]의 5개 뉴스를 빠짐없이 다음과 같은 정확한 마크다운 링크 형식으로 출력하세요. 절대 생략하지 마세요:
1. [블룸버그 뉴스 헤드라인 한국어 번역](실제 링크 URL)
2. [블룸버그 뉴스 헤드라인 한국어 번역](실제 링크 URL)
...)

**[7] 💡 Investment Takeaway (핵심 전략)**
* 오늘 시장 대응 전략 1~2줄 요약

**[8] 🧠 한줄 인사이트**
* "시장 한 줄 해석"
"""
                # 양식과 내용이 매번 바뀌지 않도록 temperature 극강 하향 (0.1)
                generation_config = {"temperature": 0.1, "top_p": 0.8}
                response = model.generate_content(prompt, generation_config=generation_config)
                
                # HTML과 같이 렌더링하기 위해 스타일 태그 주입
                content = response.text
                
                # Bullish, Bearish, Neutral 등의 텍스트를 HTML <span>으로 교체하여 색상 강조 적용
                # 구문 매칭을 위해 여백이나 괄호가 포함될 수 있어 간단한 정규표현식이나 직접 대체를 씁니다.
                content = content.replace("Bullish", "<span class='bullish'>Bullish</span>")
                content = content.replace("Bearish", "<span class='bearish'>Bearish</span>")
                content = content.replace("Neutral", "<span class='neutral'>Neutral</span>")
                content = content.replace("BULLISH", "<span class='bullish'>Bullish</span>")
                content = content.replace("BEARISH", "<span class='bearish'>Bearish</span>")
                content = content.replace("NEUTRAL", "<span class='neutral'>Neutral</span>")

                # 숫자 강조 (+% 나 -% 형태)는 너무 많아질 수 있으므로 제외하거나 필요한 곳에 CSS만 주도록 생략
                
                st.session_state.report_raw = response.text
                st.session_state.report_html = f"<div class='report-card'>{content}</div>"
                
            except Exception as e:
                import traceback
                error_msg = traceback.format_exc()
                st.error(f"오류가 발생했습니다: {str(e)}\n\n{error_msg}")

# 결과 출력 부분 (마크다운 사용시 HTML 태그 파싱 허용 위해 unsafe_allow_html=True)
if st.session_state.report_html:
    st.markdown("---")
    # Streamlit의 st.markdown은 외부 스타일과 부분적 지원만 하므로, 
    # 여러 줄의 마크다운 안에 HTML <span>을 섞어 쓰려면 다음과 같이 처리.
    st.markdown(st.session_state.report_html, unsafe_allow_html=True)

    if 'report_raw' in st.session_state:
        st.markdown("---")
        st.markdown("### 📋 리포트 텍스트 복사하기")
        st.markdown("우측 상단의 `복사(Copy)` 아이콘을 누르시면 전체 텍스트가 복사됩니다.")
        st.code(st.session_state.report_raw, language="markdown")

