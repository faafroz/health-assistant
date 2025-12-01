import langid
from transformers import MarianTokenizer
import ctranslate2

LANG_CODES = {
    "English": "en",
    "Hindi": "hi",
    "Chinese": "zh"
}

class OfflineTranslator:
    def __init__(self):

        # Tokenizers load from HF model folders
        self.tokenizers = {
            ("zh", "en"): MarianTokenizer.from_pretrained("models/zh-en"),
            ("en", "zh"): MarianTokenizer.from_pretrained("models/en-zh"),
            ("hi", "en"): MarianTokenizer.from_pretrained("models/hi-en"),
            ("en", "hi"): MarianTokenizer.from_pretrained("models/en-hi"),
        }

        # CT2 models load from converted folders
        self.models = {
            ("zh", "en"): ctranslate2.Translator("ct2/zh-en", device="cpu"),
            ("en", "zh"): ctranslate2.Translator("ct2/en-zh", device="cpu"),
            ("hi", "en"): ctranslate2.Translator("ct2/hi-en", device="cpu"),
            ("en", "hi"): ctranslate2.Translator("ct2/en-hi", device="cpu"),
        }

    def detect_language(self, text: str) -> str:
        lang, _ = langid.classify(text)
        return lang[:2]

    def translate_pair(self, text: str, src: str, tgt: str) -> str:
        key = (src, tgt)
        if key not in self.models:
            return text

        tok = self.tokenizers[key]
        model = self.models[key]

        # tokenize
        tokens = tok.encode(text)

        # run CT2 translation
        results = model.translate_batch([tokens])

        # decode
        output_tokens = results[0]["tokens"]
        return tok.decode(output_tokens)

    def translate(self, text: str, target_lang: str) -> str:
        if not text:
            return text

        src = self.detect_language(text)

        # Step 1: any → English
        if src != "en":
            text = self.translate_pair(text, src, "en")

        # Step 2: English → target
        if target_lang != "en":
            text = self.translate_pair(text, "en", target_lang)

        return text
