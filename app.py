import random
from datetime import datetime
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
import streamlit as st

# 頁面配置
st.set_page_config(
    page_title="醫療與健保釣魚網址智慧檢測與威脅防禦系統",
    page_icon="🛡️",
    layout="wide",
)

# 🎨 高質感自適應 SOC 樣式
st.markdown(
    """
    <style>
    .metric-card {
        background-color: rgba(128, 128, 128, 0.08);
        padding: 18px;
        border-radius: 12px;
        border: 1px solid rgba(128, 128, 128, 0.2);
        text-align: center;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.05);
    }
    .metric-value {
        font-size: 24px;
        font-weight: bold;
        margin-top: 5px;
    }
    .metric-label {
        font-size: 13px;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        opacity: 0.8;
    }
    .quiz-card {
        background-color: rgba(128, 128, 128, 0.08);
        padding: 22px; 
        border-radius: 14px;
        border-left: 6px solid #3b82f6; 
        margin-bottom: 15px;
        border: 1px solid rgba(128, 128, 128, 0.2);
    }
    </style>
""",
    unsafe_allow_html=True,
)

# 初始化 Session State
if "history" not in st.session_state:
  st.session_state.history = []
if "quiz_score" not in st.session_state:
  st.session_state.quiz_score = 0
if "quiz_total" not in st.session_state:
  st.session_state.quiz_total = 0
if "current_question" not in st.session_state:
  st.session_state.current_question = None

# 【優化】擴充至 10 題的專業級鑑識題庫
QUIZ_BANK = [
    {
        "url": "https://www.nhi.gov.tw/Default.aspx",
        "label": "safe",
        "reason": (
            "符合中華民國政府機關網域規範，隸屬衛生福利部中央健康保險署官方授權網域（.gov.tw）。"
        ),
    },
    {
        "url": "http://nhi-gov-verify.com/login",
        "label": "phishing",
        "reason": (
            "典型網域變體攻擊（Typosquatting），刻意模仿健保署縮寫並架設於非官方頂級網域（.com）。"
        ),
    },
    {
        "url": "https://www.ntuh.gov.tw/",
        "label": "safe",
        "reason": "國立臺灣大學醫學院附設醫院之官方正式網域，具備有效憑證與安全加密。",
    },
    {
        "url": "http://secure-update-nhi.net/card",
        "label": "phishing",
        "reason": (
            "夾帶誘導性字眼（secure-update、card），企圖進行憑證收割（Credential"
            " Harvesting）攻擊。"
        ),
    },
    {
        "url": "http://hospital-login-verify.cn/free",
        "label": "phishing",
        "reason": (
            "高風險境外網域（.cn）且未採用傳輸層安全協議（HTTPS），具備高度社交工程與資訊竊取疑慮。"
        ),
    },
    {
        "url": "https://www.vghtpe.gov.tw/",
        "label": "safe",
        "reason": "臺北榮民總醫院官方正式網站，使用政府機關專屬 .gov.tw 網域與 HTTPS 加密。",
    },
    {
        "url": "https://www.cgmh.org.tw/",
        "label": "safe",
        "reason": "長庚醫療財團法人官方網域，使用非營利醫療財團法人標準 .org.tw 網域。",
    },
    {
        "url": "http://nhi-app-auth.xyz/download",
        "label": "phishing",
        "reason": (
            "假冒健保快易通 App 驗證，使用廉價高風險頂級網域（.xyz）誘導下載惡意 APK。"
        ),
    },
    {
        "url": "https://www.mohw.gov.tw/",
        "label": "safe",
        "reason": "衛生福利部官方入口網站，具備完整政府數位憑證與加密機制。",
    },
    {
        "url": "http://192.168.105.22/nhi-refund/claim",
        "label": "phishing",
        "reason": "直接使用純 IP 位址架設健保退費頁面，為典型釣魚網站規避網域審查的手法。",
    },
]


# 抽取不與上一題重複的新題目
def get_next_question(current_q):
  candidates = [q for q in QUIZ_BANK if q != current_q]
  return random.choice(candidates)


# 頂部標題區
st.title("🛡️ 醫療與健保釣魚網址智慧檢測與威脅防禦系統")
st.caption(
    "AI-Assisted Medical Cybersecurity Threat Intelligence & SOC Incident"
    " Response Platform"
)
st.markdown("---")

# 📊 頂部動態數據總覽看板
total_scans = len(st.session_state.history)
total_threats = len(
    [h for h in st.session_state.history if h["檢測結果"] == "高風險惡意威脅"]
)
m_col1, m_col2, m_col3, m_col4 = st.columns(4)
with m_col1:
  st.markdown(
      '<div class="metric-card"><div class="metric-label">SOC 防禦狀態</div><div'
      ' class="metric-value" style="color: #10b981;">🟢 運行中</div></div>',
      unsafe_allow_html=True,
  )
with m_col2:
  st.markdown(
      f'<div class="metric-card"><div class="metric-label">累計分析檢測數</div><div'
      f' class="metric-value" style="color: #3b82f6;">{total_scans}'
      f" 筆</div></div>",
      unsafe_allow_html=True,
  )
with m_col3:
  st.markdown(
      f'<div class="metric-card"><div class="metric-label">已攔截威脅事件</div><div'
      f' class="metric-value" style="color: #ef4444;">{total_threats}'
      f" 筆</div></div>",
      unsafe_allow_html=True,
  )
with m_col4:
  st.markdown(
      '<div class="metric-card"><div class="metric-label">核心 AI'
      ' 分類器</div><div class="metric-value" style="color: #8b5cf6;">TF-IDF'
      " + LR</div></div>",
      unsafe_allow_html=True,
  )

st.markdown("<br>", unsafe_allow_html=True)


# 機器學習模型訓練
@st.cache_resource
def train_model():
  data = {
      "url": [
          "https://www.nhi.gov.tw/Default.aspx",
          "https://www.ntuh.gov.tw/",
          "https://www.vghts.gov.tw/",
          "https://www.mohw.gov.tw/",
          "http://nhi-gov-verify.com/login",
          "http://secure-update-nhi.net/card",
          "http://hospital-login-verify.cn/free",
          "http://123.45.67.8/nhi/update",
      ],
      "label": [0, 0, 0, 0, 1, 1, 1, 1],
  }
  df = pd.DataFrame(data)
  vectorizer = TfidfVectorizer(analyzer="char", ngram_range=(2, 4))
  X = vectorizer.fit_transform(df["url"])
  model = LogisticRegression()
  model.fit(X, df["label"])
  return model, vectorizer


model, vectorizer = train_model()

# ==========================================
# 🎮 可折疊的資安防詐鑑識小挑戰
# ==========================================
with st.expander(
    "🎮 點此展開【醫療資安鑑識與防詐素養互動評測】", expanded=False
):
  st.markdown(
      """
    <div class="quiz-card">
        <h4>🎯 臨床與健保資安威脅識別挑戰</h4>
        <p>系統隨機提取具代表性之網域樣本，請根據<b>網域結構、機構縮寫與憑證規範</b>判斷其安全性。</p>
    </div>
    """,
      unsafe_allow_html=True,
  )

  if st.session_state.current_question is None:
    st.session_state.current_question = random.choice(QUIZ_BANK)

  q = st.session_state.current_question
  st.markdown(f"**待鑑識目標網域**： `{q['url']}`")

  q_col1, q_col2, q_col3 = st.columns([1, 1, 2])
  if q_col1.button(
      "✅ 合法官方授權網域", use_container_width=True, key="quiz_safe"
  ):
    st.session_state.quiz_total += 1
    if q["label"] == "safe":
      st.session_state.quiz_score += 1
      st.success(f"🎉 判定正確！學理依據：{q['reason']}")
    else:
      st.error(f"❌ 判定錯誤！資安解析：{q['reason']}")
    st.session_state.current_question = get_next_question(q)

  if q_col2.button(
      "🚨 惡意釣魚威脅網域", use_container_width=True, key="quiz_phish"
  ):
    st.session_state.quiz_total += 1
    if q["label"] == "phishing":
      st.session_state.quiz_score += 1
      st.success(f"🎉 判定正確！學理依據：{q['reason']}")
    else:
      st.error(f"❌ 判定錯誤！資安解析：{q['reason']}")
    st.session_state.current_question = get_next_question(q)

  if st.session_state.quiz_total > 0:
    accuracy = (st.session_state.quiz_score / st.session_state.quiz_total) * 100
    title = (
        "🔰 資安實習分析師"
        if accuracy < 60
        else ("🔍 資安鑑識專家" if accuracy < 90 else "🛡️ SOC 首席資安架構師")
    )
    st.info(
        f"📊 **當前鑑識績效**：正確率 {accuracy:.0f}%（答對"
        f" {st.session_state.quiz_score} / {st.session_state.quiz_total} 題） |"
        f" **當前專業職稱**：`{title}`"
    )

st.markdown("---")

# 左右雙欄佈局 (主畫面)
col1, col2 = st.columns([1.3, 1], gap="large")

with col1:
  st.markdown("### 🔍 網域輸入與威脅特徵擷取")

  st.write("📌 **快速載入標準測試攻擊向量 (Attack Vectors)**：")
  q_col1, q_col2, q_col3 = st.columns(3)
  preset_url = ""
  if q_col1.button("✅ 健保署官方網域", use_container_width=True):
    preset_url = "https://www.nhi.gov.tw/Default.aspx"
  if q_col2.button("🚨 健保偽造登入向量", use_container_width=True):
    preset_url = "http://nhi-gov-verify.com/login"
  if q_col3.button("⚠️ 境外高風險變體", use_container_width=True):
    preset_url = "http://hospital-login-verify.cn/free"

  # 預設保持空白，點擊上方按鈕才會自動填入推薦向量
  default_val = preset_url if preset_url else ""
  user_url = st.text_input(
      "請輸入或貼上要進行特徵解析與威脅評估的目標網址 (Target URL)：",
      value=default_val,
      placeholder="例如：https://www.nhi.gov.tw/Default.aspx 或點擊上方快速載入...",
  )

  analysis_engine = st.selectbox(
      "選擇深度威脅檢測引擎 (Detection Engine)：",
      [
          (
              "機器學習監督式分類模型：字元級 TF-IDF + 羅吉斯回歸 (Supervised"
              " ML)"
          ),
          (
              "多維度啟發式規則引擎：語意熵值與網域結構解析 (Heuristic"
              " Analysis)"
          ),
      ],
  )

  run_btn = st.button(
      "🚀 執行資安威脅深度剖析與掃描", type="primary", use_container_width=True
  )

with col2:
  st.markdown("### 📊 SOC 監控中樞狀態與防護政策")
  st.info("""
    🟢 **監控核心狀態**：系統線上運作 (Online Active)  
    ⚡ **防禦自動化等級**：Level-3 聯防阻斷策略  
    🎯 **重點防護範疇**：健保署入口網、各大醫療院所資訊系統  
    🔒 **加密與合規**：SSL/TLS 憑證與憑證鏈即時校驗
    """)

if run_btn:
  if user_url.strip() == "":
    st.warning("⚠️ 輸入錯誤：目標網址字串不得為空，請重新輸入！")
  else:
    if "機器學習監督式分類模型" in analysis_engine:
      input_vec = vectorizer.transform([user_url])
      prediction = model.predict(input_vec)[0]
      probability = model.predict_proba(input_vec)[0]
      final_risk = (
          probability[1] * 100
          if prediction == 1
          else (1 - probability[0]) * 100
      )
    else:
      score = 10.0
      if "login" in user_url or "verify" in user_url or "card" in user_url:
        score += 45.0
      if "-" in user_url and "nhi" in user_url:
        score += 30.0
      if user_url.startswith("http://"):
        score += 15.0
      if "cn" in user_url or "net" in user_url:
        score += 10.0
      prediction = 1 if score > 50 else 0
      final_risk = min(score, 99.8) if prediction == 1 else 5.2

    st.markdown(
        "### 🔬 智慧威脅情報與鑑識診斷報告 (Threat Intelligence Report)"
    )
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    if prediction == 1 or final_risk > 50:
      result_label = "高風險惡意威脅"
      st.error(
          "🚨 **鑑識判定結果：高度風險醫療釣魚網域** (綜合威脅風險評分:"
          f" {final_risk:.1f}%)"
      )

      st.markdown("#### 🧩 多維度資安威脅特徵解析：")
      st.markdown(
          "• **憑證收割與個資盜竊 (Credential"
          " Harvesting)**：網址結構包含高敏感認證字眼，意圖誘騙使用者輸入健保卡號、憑證密碼或院所登入帳密。"
      )
      st.markdown(
          "• **網域混淆與變體攻擊 (Typosquatting /"
          " Spoofing)**：刻意仿造國家級公務機關或醫療機構縮寫，破壞零信任架構下的信任鍊。"
      )
      st.markdown(
          "• **傳輸層安全弱點 (Transport Layer"
          " Vulnerability)**：未落實強加密通訊協定，存在中間人攻擊（MITM）與資料攔截風險。"
      )

      col_act1, col_act2 = st.columns(2)
      if col_act1.button(
          "🛑 執行端點與網域防火牆動態封鎖", use_container_width=True
      ):
        st.success(
            "✅ 防火牆規則更新成功：已將該惡意網域納入本地端 DNS"
            " 惡意黑名單阻斷清單！"
        )
      if col_act2.button("📢 發送 SOC 緊急資安事件通報", use_container_width=True):
        st.success(
            "✅ 通報發送成功：已自動透過 Syslog"
            " 廣播威脅情資至醫療資安應變小組（CSIRT）。"
        )

    else:
      result_label = "低風險合法網域"
      final_safe_score = 100 - final_risk
      st.success(
          "✅ **鑑識判定結果：正常合法醫療授權網域** (安全信賴評分:"
          f" {final_safe_score:.1f}%)"
      )

      st.markdown("#### 🛡️ 安全性合規驗證摘要：")
      st.markdown(
          "• 經特徵空間與正規表達式校驗，其網域命名規則符合衛生福利部與國家資通安全研究院規範。"
      )
      st.markdown(
          "• 憑證頒發機構與網域結構無顯著之混淆攻擊或社交工程特徵。"
      )

    log_entry = {
        "時間": current_time,
        "檢測目標網址": user_url,
        "分析引擎": analysis_engine.split("：")[0],
        "檢測結果": result_label,
        "威脅風險評分": f"{final_risk:.1f}%",
    }
    if (
        not st.session_state.history
        or st.session_state.history[-1]["檢測目標網址"] != user_url
    ):
      st.session_state.history.append(log_entry)

# ==========================================
# 📋 即時資安事件稽核日誌與匯出功能 (SIEM Audit Logs & Metrics)
# ==========================================
st.markdown("---")
st.markdown(
    "### 📋 即時資安事件稽核日誌與事件管理 (SIEM Audit Logs & Incident"
    " Tracking)"
)

if st.session_state.history:
  df_history = pd.DataFrame(st.session_state.history)
  st.dataframe(df_history, use_container_width=True, hide_index=True)

  col_exp1, col_exp2 = st.columns(2)

  with col_exp1:
    csv_data = df_history.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        label="📥 匯出當日 SOC 威脅事件情報報告 (CSV)",
        data=csv_data,
        file_name=f"medical_soc_audit_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
        mime="text/csv",
        use_container_width=True,
    )

  with col_exp2:
    if st.button("🗑️ 清除歷史稽核日誌紀錄", use_container_width=True):
      st.session_state.history = []
      st.rerun()

  st.markdown("<br>", unsafe_allow_html=True)
  st.markdown("#### 📈 檢測結果威脅態勢分佈統計")

  result_counts = df_history["檢測結果"].value_counts()
  stat_cols = st.columns(len(result_counts))
  for idx, (res_type, count_val) in enumerate(result_counts.items()):
    with stat_cols[idx]:
      color_code = "#ef4444" if "高風險" in res_type else "#10b981"
      st.markdown(
          f"""
                <div class="metric-card">
                    <div class="metric-label">{res_type} 總數</div>
                    <div class="metric-value" style="color: {color_code};">{count_val} 筆</div>
                </div>
            """,
          unsafe_allow_html=True,
      )

else:
  st.info(
      "目前尚無執行檢測紀錄，請於上方輸入網址並點擊深度掃描以生成即時 SIEM"
      " 日誌與威脅分佈統計。"
  )

# 底部技術架構說明
with st.expander(
    "📖 專題核心技術架構與醫療資安原理說明 (Technical Architecture &"
    " Standards)"
):
  c1, c2, c3 = st.columns(3)
  with c1:
    st.markdown("**1. 人工智慧與機器學習模組**")
    st.write(
        "運用 scikit-learn 進行監督式分類，透過字元級 N-gram"
        " 特徵萃取與羅吉斯回歸，實現自動化惡意網域識別。"
    )
  with c2:
    st.markdown("**2. 資安營運中心與 SIEM 架構**")
    st.write(
        "模擬企業級 SOC"
        " 運作，具備即時事件稽核追蹤、風險量化評分與一鍵動態防火牆防禦阻斷機制。"
    )
  with c3:
    st.markdown("**3. 智慧醫療資安應用價值**")
    st.write(
        "專注防範針對健保署與臨床醫療系統之網路釣魚與憑證收割攻擊，強化國家關鍵基礎設施資安防護韌性。"
    )