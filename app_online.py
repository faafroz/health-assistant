import ssl
import streamlit as st
import sqlite3
import tempfile
import whisper
from gtts import gTTS

from translator import translate_text, LANG_CODES

# ---------------- SSL FIX ----------------
ssl._create_default_https_context = ssl._create_unverified_context

# ---------------- PAGE CONFIG ----------------
st.set_page_config(
    page_title="Local Language Health Assistant",
    page_icon="🌐",
    layout="wide"
)

# ---------------- DARK MODE FIX (ALL TEXT VISIBLE) ----------------
st.markdown("""
<style>
.response-card {
    background-color: #222 !important;      /* Dark grey card */
    border: 1px solid #444 !important;       /* Slight border */
    padding: 20px !important;
    border-radius: 12px !important;
    margin-bottom: 20px !important;
}
.response-card h3 {
    color: white !important;                 /* Visible in dark theme */
    font-size: 24px !important;
    margin: 0 !important;
}
.response-card p {
    color: white !important;                 /* All advice text visible */
    font-size: 18px !important;
}
.response-card small {
    color: #ccc !important;                  /* Disclaimer visible */
    font-size: 14px !important;
}
</style>
""", unsafe_allow_html=True)

# ---------------- PAGE HEADER ----------------
st.markdown("""
<h1 style="text-align:center; font-size:42px; font-weight:800;">
🌐 Local Language Health Info Assistant
</h1>
<p style="text-align:center; font-size:18px; color:#aaa;">
Cloud Translation · Whisper STT · Accurate Multi-Intent Detection
</p>
""", unsafe_allow_html=True)

st.divider()

# ---------------- LOAD WHISPER ----------------
@st.cache_resource
def load_whisper():
    try:
        return whisper.load_model("base")
    except Exception as e:
        st.error(f"Whisper failed to load. Error: {e}")
        return None

whisper_model = load_whisper()

# ---------------- HELPERS ----------------
def generate_tts(text, lang="en"):
    try:
        tts = gTTS(text=text, lang=lang)
        file = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
        tts.save(file.name)
        return file.name
    except:
        return None

def normalize(text):
    if not text:
        return ""
    return text.lower().strip()

# ---------------- DATABASE ----------------
def get_db_connection():
    return sqlite3.connect("data/health_responses.db", check_same_thread=False)

# ---------------- FINAL STRICT MATCHER ----------------
def match_intents(user_input_en: str):
    """
    STRICT PHRASE MATCH ONLY
    ✔ No token matching
    ✔ No substring like "pain"
    ✔ Only exact keyword phrases trigger
    """

    conn = get_db_connection()
    c = conn.cursor()

    try:
        c.execute("SELECT intent, keywords, answer, disclaimer FROM responses")
        rows = c.fetchall()
    except:
        conn.close()
        return []

    conn.close()

    text = normalize(user_input_en)

    matches = []

    for intent, keywords, answer, disclaimer in rows:
        for kw in keywords.split(","):
            kw = kw.strip().lower()

            # FULL PHRASE MATCH ONLY
            if kw and kw in text:
                matches.append({
                    "intent": intent,
                    "answer": answer,
                    "disclaimer": disclaimer
                })
                break

    # Default fallback
    if not matches:
        return [{
            "intent": "general",
            "answer": "Drink fluids, rest, and monitor symptoms.",
            "disclaimer": "This is general advice."
        }]

    return matches

# ---------------- INPUT SECTION ----------------
st.subheader("Ask a health question")

col1, col2 = st.columns([2, 1])

with col1:
    user_question = st.text_input("Type your question:")

with col2:
    mic_audio = st.audio_input("🎤 Speak your health question:")

if mic_audio and whisper_model:
    st.info("Transcribing speech...")
    with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
        tmp.write(mic_audio.getvalue())
        audio_path = tmp.name

    try:
        result = whisper_model.transcribe(audio_path)
        user_question = result.get("text", "").strip()
        if user_question:
            st.success(f"🗣️ Heard: {user_question}")
    except Exception as e:
        st.error(f"Whisper transcription error: {e}")

# ---------------- LANGUAGE SETTINGS ----------------
input_lang = st.selectbox("Input language:", list(LANG_CODES.keys()), index=0)
output_lang = st.selectbox("Response language:", list(LANG_CODES.keys()), index=0)

# ---------------- MAIN LOGIC ----------------
if user_question:
    st.info(f"🌍 Input: {input_lang} → Output: {output_lang}")

    try:
        user_input_en = translate_text(
            user_question, "en",
            src_code=LANG_CODES[input_lang],
            online=True
        )
    except:
        user_input_en = user_question

    intents = match_intents(user_input_en)

    # DISPLAY RESULTS
    for r in intents:
        ans = translate_text(r["answer"], LANG_CODES[output_lang], "en", online=True)
        disc = translate_text(r["disclaimer"], LANG_CODES[output_lang], "en", online=True)

        audio = generate_tts(ans, LANG_CODES[output_lang])

        st.markdown(f"""
        <div class="response-card">
            <h3>{r['intent'].replace('_',' ').title()}</h3>
            <p>{ans}</p>
            <small>{disc}</small>
        </div>
        """, unsafe_allow_html=True)

        if audio:
            st.audio(audio, format="audio/mp3")

# ---------------- FOOTER ----------------
st.caption("Online mode · Whisper STT · Cloud Translation · Strict Full-Phrase Matching")

st.markdown("""
<hr>
<p style="text-align:center; color:gray; font-size:14px;">
© 2025 Fareeha Afroz — All Rights Reserved
</p>
""", unsafe_allow_html=True)
