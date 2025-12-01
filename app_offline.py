import streamlit as st
import sqlite3
from translator import LANG_CODES   # only need language list
from transformers import MarianMTModel, MarianTokenizer
import torch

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
Offline · MarianMT Translation · Keyword Intent Matching (Text Output)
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


# ---------------------- MARIANMT TRANSLATION -----------------------

@st.cache_resource(show_spinner=False)
def load_marian(model_name: str):
    """
    Cache MarianMT model + tokenizer so they are loaded once.
    """
    tokenizer = MarianTokenizer.from_pretrained(model_name)
    model = MarianMTModel.from_pretrained(model_name)
    return tokenizer, model


def marian_translate(text: str, src_lang: str, tgt_lang: str) -> str:
    """
    Offline translate using MarianMT (Helsinki-NLP).
    We build model name as opus-mt-SRC-TGT based on LANG_CODES values.
    If anything fails, we fall back to original English text.
    """
    if not text or src_lang == tgt_lang:
        return text

    src_code = LANG_CODES.get(src_lang, "en")
    tgt_code = LANG_CODES.get(tgt_lang, "en")

    # If still same, nothing to do
    if src_code == tgt_code:
        return text

    model_name = f"Helsinki-NLP/opus-mt-{src_code}-{tgt_code}"

    try:
        tokenizer, model = load_marian(model_name)
    except Exception:
        # Model not available / not downloaded → fallback
        return text

    try:
        batch = tokenizer([text], return_tensors="pt", padding=True, truncation=True)
        with torch.no_grad():
            generated = model.generate(
                **batch,
                max_length=256,
                num_beams=4,
                early_stopping=True
            )
        out = tokenizer.batch_decode(generated, skip_special_tokens=True)
        return out[0] if out else text
    except Exception:
        return text


# ------------------------------------------------------------
# INPUT SECTION
# ------------------------------------------------------------
st.subheader("Ask a health question (offline mode)")

user_question = st.text_input("Enter your question:")

# Keep language dropdowns from LANG_CODES for UI consistency
input_lang = st.selectbox("Input language:", list(LANG_CODES.keys()), index=0)
output_lang = st.selectbox("Response language:", list(LANG_CODES.keys()), index=0)

# ------------------------------------------------------------
# OFFLINE LANGUAGE HANDLING (HONEST & SIMPLE)
# ------------------------------------------------------------
if input_lang != "English":
    st.info(
        f"Your question will be translated offline from {input_lang} → English "
        "using MarianMT before matching the health intent."
    )

if output_lang != "English":
    st.info(
        f"The selected answer will be translated offline from English → {output_lang} "
        "using MarianMT. If translation fails, you'll see the English answer."
    )

# Effective logic language is always English in offline mode
effective_input_lang = "English"
effective_output_lang = "English"

# ------------------------------------------------------------
# MAIN LOGIC
# ------------------------------------------------------------
if user_question:

    st.info(
        f"💬 Pipeline: Input = {input_lang} → English (intent match) → Output = {output_lang}."
    )

    # 1️⃣ Translate user question to English for intent matching (if needed)
    if input_lang == "English":
        user_input_en = user_question
    else:
        user_input_en = marian_translate(user_question, input_lang, "English")

    # 2️⃣ Keyword-based intent matching in English
    intents = match_intents(user_input_en)

    # 3️⃣ For each intent, translate answer/disclaimer to requested output language
    for r in intents:
        answer_en = r["answer"]        # stored in DB as English
        disclaimer_en = r["disclaimer"]

        if output_lang == "English":
            ans_out = answer_en
            disc_out = disclaimer_en
        else:
            ans_out = marian_translate(answer_en, "English", output_lang)
            disc_out = marian_translate(disclaimer_en, "English", output_lang)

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
st.caption("Offline mode · MarianMT translation · English keyword intent matching")

st.markdown("""
<hr>
<p style="text-align:center; color:gray; font-size:14px;">
© 2025 Fareeha Afroz — All Rights Reserved
</p>
""", unsafe_allow_html=True)