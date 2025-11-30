import streamlit as st
import sqlite3
from translator import LANG_CODES   # only need language list, NOT OfflineTranslator

# ------------------------------------------------------------
# PAGE CONFIG
# ------------------------------------------------------------
st.set_page_config(
    page_title="Offline Health Assistant",
    page_icon="💻",
    layout="wide"
)

# ---------------- DARK MODE SAFE CARD STYLING ---------------------
st.markdown("""
<style>
.response-card {
    background-color: #222 !important; 
    border: 1px solid #444 !important;
    padding: 20px !important;
    border-radius: 12px !important;
    margin-bottom: 20px !important;
}
.response-card h3 {
    color: white !important;
    font-size: 24px !important;
    margin: 0 !important;
}
.response-card p {
    color: white !important;
    font-size: 18px !important;
    margin-top: 10px !important;
}
.response-card small {
    color: #ccc !important;
    font-size: 14px !important;
}
</style>
""", unsafe_allow_html=True)

# ------------------------------------------------------------
# HEADER
# ------------------------------------------------------------
st.markdown("""
<h1 style="text-align:center; font-size:42px; font-weight:800;">
💻 Local Language Health Info Assistant (Offline)
</h1>
<p style="text-align:center; font-size:18px; color:#aaa;">
Offline (English-only logic) · Keyword Intent Matching (Text Output)
</p>
""", unsafe_allow_html=True)

st.divider()

# ------------------------------------------------------------
# HELPERS
# ------------------------------------------------------------
def normalize(text: str) -> str:
    if not text:
        return ""
    text = text.lower().strip()
    for end in ["ing", "es", "s"]:
        if text.endswith(end) and len(text) > len(end):
            text = text[:-len(end)]
    return text


def get_db_connection():
    return sqlite3.connect("data/health_responses.db", check_same_thread=False)


def match_intents(user_input_en: str):
    """
    Offline mode → return ONLY the best intent based on English text.
    """
    conn = get_db_connection()
    c = conn.cursor()

    try:
        c.execute("SELECT intent, keywords, answer, disclaimer FROM responses")
        rows = c.fetchall()
    except Exception:
        conn.close()
        return [{
            "intent": "general",
            "answer": "Drink fluids, rest, and monitor symptoms.",
            "disclaimer": "This is general advice."
        }]

    conn.close()

    text = normalize(user_input_en)
    text_tokens = set(text.split())

    best = None
    best_score = 0

    for intent, keywords, answer, disclaimer in rows:
        score = 0

        for kw in keywords.split(","):
            kw = kw.strip().lower()
            if not kw:
                continue

            kw_tokens = set(kw.split())

            # Strongest: all tokens present
            if kw_tokens.issubset(text_tokens):
                score += 3
            # Medium: any token present
            elif any(token in text_tokens for token in kw_tokens):
                score += 2
            # Weak: substring fallback
            elif kw in text:
                score += 1

        if score > best_score:
            best_score = score
            best = {
                "intent": intent,
                "answer": answer,
                "disclaimer": disclaimer
            }

    if not best:
        return [{
            "intent": "general",
            "answer": "Drink fluids, rest, and monitor symptoms.",
            "disclaimer": "This is general advice."
        }]

    return [best]

# ------------------------------------------------------------
# INPUT SECTION
# ------------------------------------------------------------
st.subheader("Ask a health question (offline mode)")

user_question = st.text_input("Enter your question:")

# Keep language dropdowns from LANG_CODES for UI consistency
input_lang = st.selectbox("Input language:", list(LANG_CODES.keys()), index=0)
output_lang = st.selectbox("Response language:", list(LANG_CODES.keys()), index=0)

# ------------------------------------------------------------
# OFFLINE LANGUAGE LIMITATION (HONEST & SIMPLE)
# ------------------------------------------------------------
if input_lang != "English":
    st.warning(
        "⚠️ Offline mode currently understands questions in English only. "
        "Please type your question in English. Your input will be processed as English text."
    )

if output_lang != "English":
    st.warning(
        "⚠️ Offline mode currently generates responses in English only. "
        "The answer below will be shown in English."
    )

# Effective logic language is always English in offline mode
effective_input_lang = "English"
effective_output_lang = "English"

# ------------------------------------------------------------
# MAIN LOGIC
# ------------------------------------------------------------
if user_question:

    st.info(
        f"💬 Selected: Input = {input_lang}, Output = {output_lang} "
        "(offline processing runs in English)."
    )

    # We assume the user types in English for offline mode
    user_input_en = user_question

    intents = match_intents(user_input_en)

    for r in intents:
        ans_out = r["answer"]        # already English
        disc_out = r["disclaimer"]   # already English

        st.markdown(f"""
        <div class="response-card">
            <h3>{r['intent'].replace('_',' ').title()}</h3>
            <p>{ans_out}</p>
            <small>{disc_out}</small>
        </div>
        """, unsafe_allow_html=True)

# ------------------------------------------------------------
# FOOTER
# ------------------------------------------------------------
st.caption("Offline mode · English-only logic · Local Keyword Intent Matcher (Text Only)")

st.markdown("""
<hr>
<p style="text-align:center; color:gray; font-size:14px;">
© 2025 Fareeha Afroz — All Rights Reserved
</p>
""", unsafe_allow_html=True)
