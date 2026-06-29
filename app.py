import os
import json
import streamlit as st
import pdfplumber
from groq import Groq

# 設定網頁標題與樣式
st.set_page_config(page_title="實習履歷與職缺適配度分析系統", layout="wide")

# 📥 注入企業級進階 CSS 樣式 (極簡科技感、去除簡陋感)
st.markdown("""
    <style>
    /* 全域背景與底色優化 */
    html, body, [data-testid="stAppViewContainer"] {
        font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", Roboto, "Helvetica Neue", Arial, "Microsoft JhengHei", sans-serif;
        background-color: #f1f5f9 !important;
        color: #0f172a !important;
    }
    [data-testid="stHeader"] { background-color: rgba(0,0,0,0) !important; }
    
    /* 標題區塊區隔化 */
    .main-title-container {
        background-color: #ffffff;
        padding: 2.5rem;
        border-radius: 12px;
        box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.05);
        margin-bottom: 2rem;
        border: 1px solid #e2e8f0;
    }
    .main-title-container h1 {
        color: #0f172a !important;
        font-size: 2.25rem !important;
        font-weight: 800 !important;
        margin-bottom: 0.5rem !important;
        letter-spacing: -0.05em !important;
    }
    .main-title-container p {
        color: #64748b !important;
        font-size: 1rem !important;
        margin: 0 !important;
    }
    
    /* Tab 標籤頁字體強化 */
    button[data-testid="stMarkdownContainer"] p {
        font-weight: 600 !important;
    }
    
    /* 白色卡片區塊 */
    div[data-testid="stColumn"], .custom-card {
        background-color: #ffffff;
        padding: 2rem !important;
        border-radius: 12px !important;
        border: 1px solid #e2e8f0 !important;
        box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.02) !important;
        margin-bottom: 1rem;
    }
    
    /* 欄位標題與輸入框 */
    h3 {
        color: #1e293b !important;
        font-size: 1.25rem !important;
        font-weight: 700 !important;
        margin-bottom: 1rem !important;
        border-left: 4px solid #2563eb;
        padding-left: 0.5rem;
    }
    textarea {
        border-radius: 8px !important;
        border: 1px solid #cbd5e1 !important;
        background-color: #f8fafc !important;
        transition: all 0.2s ease !important;
    }
    textarea:focus {
        border-color: #2563eb !important;
        background-color: #ffffff !important;
        box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.1) !important;
    }
    
    /* 中央執行按鈕 */
    div.stButton > button:first-child {
        background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%) !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 8px !important;
        padding: 0.75rem 2.5rem !important;
        font-size: 1.1rem !important;
        font-weight: 600 !important;
        width: 100% !important;
        margin-top: 1rem !important;
        transition: all 0.2s ease-in-out !important;
        box-shadow: 0 4px 6px -1px rgba(15, 23, 42, 0.15) !important;
    }
    div.stButton > button:first-child:hover {
        background: linear-gradient(135deg, #334155 0%, #1e293b 100%) !important;
        box-shadow: 0 10px 15px -3px rgba(15, 23, 42, 0.25) !important;
        transform: translateY(-2px) !important;
    }
    
    /* 得分看板 */
    .score-banner {
        background-color: #0f172a;
        color: #ffffff;
        padding: 1.5rem;
        border-radius: 8px;
        text-align: center;
        margin-bottom: 1.5rem;
    }
    div[data-testid="stProgress"] > div > div > div > div { background-color: #3b82f6 !important; }
    
    /* 狀態字卡去扁平化 */
    div[data-testid="stNotification"] {
        border-radius: 8px !important;
        border: none !important;
        font-weight: 500 !important;
        padding: 1rem !important;
        box-shadow: 0 2px 4px 0 rgba(0, 0, 0, 0.02) !important;
    }
    div[style*="background-color: rgb(240, 248, 255)"] { background-color: #eff6ff !important; color: #1e40af !important; border-left: 4px solid #3b82f6 !important; }
    div[style*="background-color: rgb(240, 253, 244)"] { background-color: #f0fdf4 !important; color: #166534 !important; border-left: 4px solid #22c55e !important; }
    div[style*="background-color: rgb(254, 242, 242)"] { background-color: #fef2f2 !important; color: #991b1b !important; border-left: 4px solid #ef4444 !important; }
    div[style*="background-color: rgb(255, 251, 235)"] { background-color: #fffbeb !important; color: #92400e !important; border-left: 4px solid #f59e0b !important; }

    /* 摺疊面板 */
    div[data-testid="stExpander"] {
        background-color: #ffffff !important;
        border: 1px solid #e2e8f0 !important;
        border-radius: 8px !important;
        margin-bottom: 1rem !important;
        box-shadow: 0 1px 2px 0 rgba(0, 0, 0, 0.02) !important;
    }
    div[data-testid="stExpander"] summary { font-weight: 600 !important; color: #334155 !important; }
    </style>
""", unsafe_allow_html=True)

# 1. 初始化 Groq 客戶端
GROQ_API_KEY = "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"
client = Groq(api_key=GROQ_API_KEY)

# 2. 核心分析函式：職缺適配度分析 (Tab 1)
def analyze_resume_matching(resume_text, job_description):
    prompt = f"""
    你是一位在科技業與外商公司有多年經驗的資深高階人資主管(HR Director)，精通中英文履歷審查與選才指標。
    請針對以下【求職者履歷】與【目標職缺描述(JD)】進行深度的適配度審查與語意分析。
    
    【評估準則與說明】：
    1. 履歷或 JD 可能是中文、英文、或中英混雜。請進行「跨語言語意理解」。
    2. 無論輸入的履歷是哪種語言，回傳的 JSON 內容一律使用「繁體中文(zh-TW)」撰寫。
    3. 技術專有名詞請保留英文原本的大小寫。

    【求職者履歷】：
    {resume_text}

    【目標職缺描述】：
    {job_description}

    請嚴格按照以下 JSON 格式回傳分析結果，不要包含任何額外的說明或 Markdown 標籤。
    {{
      "match_score": 75,
      "skills_analysis": {{
        "matched_hard_skills": ["Python"],
        "semantic_matched_skills": [
          {{"jd_skill": "資料庫管理", "resume_skill": "Database schema design", "reason": "說明"}}
        ],
        "missing_hard_skills": ["Git"],
        "soft_skills_match": ["溝通能力良好"]
      }},
      "resume_diagnostics": {{
        "advantages": ["優勢描述1"],
        "weaknesses": ["劣勢描述1"]
      }},
      "actionable_suggestions": [
        {{
          "original_text": "原本的經歷敘述",
          "suggested_text": "建議修改後的經歷敘述",
          "why": "人資視角的修正理由與效益說明"
        }}
      ]
    }}
    """
    completion = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": "你是一位客觀、專業的 HR 主管，一律使用標準 JSON 格式回覆，確保編碼為 UTF-8。"},
            {"role": "user", "content": prompt}
        ],
        response_format={"type": "json_object"},
        temperature=0.3
    )
    return json.loads(completion.choices[0].message.content)

# 3. 分析函式：實習類型定向推薦 (Tab 2)
def recommend_internship_type(resume_text):
    prompt = f"""
    你是一位精通台灣網際網路、半導體與外商新創圈的資深人才發展專家。
    請針對以下【求職者履歷】進行核心潛能與技術堆疊分析，評估其最適合投遞哪一種類型的實習職缺。
    
    請從以下常見資管職類中，挑選出最適合的「前兩項」進行深度分析：
    [後端開發實習生, 前端開發實習生, 數據分析實習生, 產品經理(PM)實習生, 系統分析(SA)實習生, 資訊安全實習生, 雲端架構實習生]

    【求職者履歷】：
    {resume_text}

    請嚴格按照以下 JSON 格式回傳分析結果，不要包含任何額外的說明或 Markdown 標籤。回傳一律使用「繁體中文(zh-TW)」。
    {{
      "recommended_roles": [
        {{
          "role_name": "後端開發實習生",
          "suitability_score": 90,
          "core_match_reason": "求職者具備資料庫設計實務與 Python 開發經驗，專案成果明確。",
          "strength_evidence": ["熟稔關聯式資料庫 schema 設計", "具備實作 RESTful API 之專案經歷"],
          "upskilling_path": "建議補強 Docker 容器化技術以及 CI/CD 自動化部署流程，以契合當前外商架構需求。"
        }}
      ],
      "overall_market_position": "該履歷在技術實作層面表現紮實，屬於典型的技術導向人才，建議鎖定強調工程實務的科技新創公司。"
    }}
    """
    completion = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": "你是一位專業的職涯發展專家，一律使用標準 JSON 格式回覆，確保編碼為 UTF-8。"},
            {"role": "user", "content": prompt}
        ],
        response_format={"type": "json_object"},
        temperature=0.3
    )
    return json.loads(completion.choices[0].message.content)


# 4. Streamlit 網頁主視覺
st.markdown("""
    <div class="main-title-container">
        <h1>實習履歷與目標職缺適配度深度分析系統</h1>
        <p>資管系自然語言處理應用專案 — 基於大規模語言模型之多維度求職輔助平台</p>
    </div>
""", unsafe_allow_html=True)

# 共同的履歷輸入區
st.markdown('<div class="custom-card">', unsafe_allow_html=True)
st.markdown("### 履歷檔案配置")
uploaded_file = st.file_uploader("上傳個人 PDF 格式履歷", type=["pdf"])
resume_input = st.text_area("或在此貼上履歷文字內容（支援中英文）", height=200, placeholder="請輸入或貼上您的經歷...")

if uploaded_file is not None:
    with pdfplumber.open(uploaded_file) as pdf:
        resume_input = "".join([page.extract_text() for page in pdf.pages])
        st.success("PDF 履歷解析成功")
st.markdown('</div>', unsafe_allow_html=True)

# 建立兩個主要功能分頁 (Tabs)
tab1, tab2 = st.tabs(["職缺適配度精準分析", "實習類型定向推薦"])

# ────────────────────────────────────────────────────────
# TAB 1: 職缺適配度精準分析
# ────────────────────────────────────────────────────────
with tab1:
    st.write("")
    jd_input = st.text_area(
        "輸入目標投遞之職缺要求內容 (Job Description)", 
        height=250, 
        placeholder="請貼上您想投遞的實習 JD..."
    )
    
    if st.button("執行適配度語意分析", type="primary", key="btn_match"):
        if not resume_input or not jd_input:
            st.error("請確認履歷內容與職缺描述皆已輸入。")
        else:
            with st.spinner("系統正在進行跨語言語意分析與履歷診斷..."):
                try:
                    result = analyze_resume_matching(resume_input, jd_input)
                    st.success("分析流程完成")
                    
                    score = result.get("match_score", 0)
                    st.markdown(f"""
                        <div class="score-banner">
                            <span style="font-size: 1.1rem; color: #94a3b8; display: block; margin-bottom: 0.25rem;">綜合適配度得分</span>
                            <span style="font-size: 2.5rem; font-weight: 800; color: #ffffff;">{score} <span style="font-size: 1.2rem; color: #64748b;">/ 100</span></span>
                        </div>
                    """, unsafe_allow_html=True)
                    st.progress(score / 100)
                    
                    sa_col1, sa_col2 = st.columns(2)
                    with sa_col1:
                        st.markdown("**履歷已具備核心技術 (Matched Hard Skills)**")
                        for s in result.get("skills_analysis", {}).get("matched_hard_skills", []):
                            st.info(f"符合: {s}")
                        st.markdown("**核心特質與軟實力 (Soft Skills Match)**")
                        for s in result.get("skills_analysis", {}).get("soft_skills_match", []):
                            st.caption(f"匹配: {s}")
                    with sa_col2:
                        st.markdown("**職缺要求但履歷未提及 (Missing Hard Skills)**")
                        for s in result.get("skills_analysis", {}).get("missing_hard_skills", []):
                            st.error(f"缺乏: {s}")
                        st.markdown("**跨語言與同義詞語意判定 (Semantic Matches)**")
                        for s in result.get("skills_analysis", {}).get("semantic_matched_skills", []):
                            st.warning(f"職缺要求: **{s['jd_skill']}** ↔ 履歷經歷: **{s['resume_skill']}**\n\n*({s['reason']})*")

                    st.write("---")
                    diag_col1, diag_col2 = st.columns(2)
                    with diag_col1:
                        st.markdown("#### 履歷競爭優勢 (Advantages)")
                        for adv in result.get("resume_diagnostics", {}).get("advantages", []):
                            st.success(adv)
                    with diag_col2:
                        st.markdown("#### 潛在弱點與扣分項 (Weaknesses)")
                        for weak in result.get("resume_diagnostics", {}).get("weaknesses", []):
                            st.warning(weak)

                    st.write("---")
                    st.write("### 履歷客製化重寫與優化建議")
                    for idx, sug in enumerate(result.get("actionable_suggestions", [])):
                        with st.expander(f"優化項目 #{idx+1}：針對「{sug['original_text'][:15]}...」的修改建議"):
                            st.markdown(f"**原始描述：** `{sug['original_text']}`")
                            st.markdown(f"**建議重寫內容：** \n> **{sug['suggested_text']}**")
                            st.markdown(f"**修改理由與核心效益：** {sug['why']}")
                except Exception as e:
                    st.error(f"分析過程中發生錯誤: {e}")

# ────────────────────────────────────────────────────────
# TAB 2: 實習類型定向推薦 (新功能)
# ────────────────────────────────────────────────────────
with tab2:
    st.write("")
    st.write("### 職涯發展定位說明")
    st.write("本模組將依據您上方輸入的履歷內文，與市場上主流的資管實習職缺進行矩陣匹配，精確分析您的潛力歸屬與技術發展路徑。")
    
    if st.button("啟動實習類型定向推薦", type="primary", key="btn_recommend"):
        if not resume_input:
            st.error("請確認上方已輸入履歷文字或上傳 PDF 履歷檔案。")
        else:
            with st.spinner("人才發展專家模型正在評估您的履歷定位..."):
                try:
                    rec_result = recommend_internship_type(resume_input)
                    st.success("定位推薦完成")
                    
                    st.markdown(f"""
                        <div class="custom-card" style="background-color: #0f172a; color: #ffffff; border: none;">
                            <span style="font-size: 0.9rem; color: #94a3b8;">市場綜合定位綜述 (Market Position)</span>
                            <p style="font-size: 1.1rem; line-height: 1.6; margin-top: 0.5rem; color: #e2e8f0;">{rec_result.get('overall_market_position', '')}</p>
                        </div>
                    """, unsafe_allow_html=True)
                    
                    roles = rec_result.get("recommended_roles", [])
                    r_col1, r_col2 = st.columns(2)
                    
                    cols = [r_col1, r_col2]
                    for idx, role in enumerate(roles[:2]):
                        with cols[idx]:
                            st.markdown(f"### 推薦職類 #{idx+1}：{role.get('role_name')}")
                            
                            score = role.get("suitability_score", 0)
                            st.markdown(f"**適配機率：** `{score}%`")
                            st.progress(score / 100)
                            
                            st.info(f"**核心推薦理由：**\n{role.get('core_match_reason')}")
                            
                            st.markdown("**現有優勢證據 (Strength Evidence)**")
                            for evidence in role.get("strength_evidence", []):
                                st.caption(f"✓ {evidence}")
                                
                            st.markdown("**技術技能補強路徑 (Upskilling Path)**")
                            st.warning(role.get("upskilling_path"))
                            
                except Exception as e:
                    st.error(f"定向推薦過程中發生錯誤: {e}")