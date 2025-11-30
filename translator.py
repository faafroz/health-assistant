import requests
from transformers import MarianMTModel, MarianTokenizer

# --------------------------------------------------------------
# LANGUAGE CODES USED BY BOTH ONLINE + OFFLINE APPS
# --------------------------------------------------------------

LANG_CODES = {
    "English": "en",
    "Spanish": "es",
    "Hindi": "hi",
    "Chinese": "zh",
    "Arabic": "ar",
    "French": "fr",
    "German": "de"
}

# --------------------------------------------------------------
# 1. ONLINE TRANSLATION (Google / Cloud API)
# --------------------------------------------------------------

def translate_text(text, target_code, src_code="en", online=True):
    """
    Cloud translation.
    You already had this function in your online app.
    This final version adds full safety.
    """

    if not text:
        return ""

    if not online:
        return text

    try:
        # GOOGLE TRANSLATE FREE API (Works without key via gTTS endpoint trick)
        url = "https://translate.googleapis.com/translate_a/single"
        params = {
            "client": "gtx",
            "sl": src_code,
            "tl": target_code,
            "dt": "t",
            "q": text
        }
        response = requests.get(url, params=params)
        result = response.json()[0][0][0]
        return result
    except Exception:
        return text  # fallback if API fails


# --------------------------------------------------------------
# 2. OFFLINE TRANSLATOR (MarianMT English <-> Spanish)
# --------------------------------------------------------------

class OfflineTranslator:
    def __init__(self):
        """
        Offline MarianMT only supports EN<->ES.
        Hindi + Chinese handled through keywords (Option B).
        """
        self.models = {}

        # Safe load for EN -> ES and ES -> EN
        self.models[("en", "es")] = self._load("Helsinki-NLP/opus-mt-en-es")
        self.models[("es", "en")] = self._load("Helsinki-NLP/opus-mt-es-en")

    def _load(self, model_name):
        """Load model safely, fallback to None."""
        try:
            tokenizer = MarianTokenizer.from_pretrained(model_name)
            model = MarianMTModel.from_pretrained(model_name)
            return (tokenizer, model)
        except Exception:
            return None

    def translate(self, text, src_code, tgt_code):
        """
        Offline translator.
        - EN <-> ES works
        - Hindi/Chinese/etc return original text (keyword matching handles intent)
        - Never crashes
        """
        if not text:
            return ""

        # Only supported offline pair
        supported_pairs = {
            ("en", "es"),
            ("es", "en")
        }

        if (src_code, tgt_code) not in supported_pairs:
            return text  # fallback for unsupported languages

        pack = self.models.get((src_code, tgt_code))
        if not pack:
            return text

        tokenizer, model = pack

        try:
            batch = tokenizer([text], return_tensors="pt", truncation=True)
            generated = model.generate(**batch)
            result = tokenizer.batch_decode(generated, skip_special_tokens=True)[0]
            return result
        except Exception:
            return text  # safe fallback
