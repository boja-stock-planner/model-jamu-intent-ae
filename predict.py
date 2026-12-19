"""Predicts the intent of one chat: trained model first, LLM when the model is unsure."""
from dataclasses import dataclass
from pathlib import Path

import joblib

from llm_fallback import classify_with_llm
from preprocessing import Preprocessor

MODEL_PATH = Path(__file__).parent / "model_intent.joblib"
CONFIDENCE_THRESHOLD = 0.70
UNKNOWN_WORD_LIMIT = 0.40  # if this share of words is unknown, do not trust the model


@dataclass(frozen=True)
class Prediction:
    clean_text: str
    intent: str | None     # None means: nobody is sure, ask the user
    source: str            # "model", "llm" or "ask_user"
    provider: str | None   # which LLM answered, if source == "llm"
    model_confidence: float
    unknown_word_ratio: float
    top_choices: list      # the model's two best guesses: [(intent, probability), ...]
    probabilities: dict


class IntentPredictor:
    def __init__(self, model_path=MODEL_PATH, llm_classifier=classify_with_llm):
        self.preprocessor = Preprocessor.dari_file()
        self.model = joblib.load(model_path)
        self.llm_classifier = llm_classifier

    def unknown_word_ratio(self, clean_text):
        """Share of words that are neither valid Indonesian words nor in the slang dictionary."""
        words = [word for word in clean_text.split() if word.isalpha()]
        if not words:
            return 0.0
        valid_words = self.preprocessor.normalizer.valid
        unknown_count = sum(word not in valid_words for word in words)
        return unknown_count / len(words)

    def predict(self, chat):
        clean_text = self.preprocessor.preprocess(chat)
        probabilities = dict(zip(self.model.classes_, self.model.predict_proba([clean_text])[0]))
        top_choices = sorted(probabilities.items(), key=lambda pair: pair[1], reverse=True)[:2]
        best_intent, confidence = top_choices[0]
        unknown_ratio = self.unknown_word_ratio(clean_text)

        def build(intent, source, provider=None):
            return Prediction(clean_text, intent, source, provider, confidence, unknown_ratio, top_choices, probabilities)

        # The model is often very sure about sentences it has never seen anything like,
        # so many unknown words overrule its confidence.
        model_is_trustworthy = confidence >= CONFIDENCE_THRESHOLD and unknown_ratio < UNKNOWN_WORD_LIMIT
        if model_is_trustworthy:
            return build(best_intent, "model")

        llm_result = self.llm_classifier(chat)
        if llm_result:
            return build(llm_result.intent, "llm", llm_result.provider)

        return build(None, "ask_user")


if __name__ == "__main__":
    prediction = IntentPredictor().predict(input("Chat: "))
    print(prediction.intent, prediction.source, f"{prediction.model_confidence:.0%}")
