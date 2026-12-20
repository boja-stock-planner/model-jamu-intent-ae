# Thresholds from the team document (section 6.2b)
MIN_SCORE = 0.60
MIN_GAP = 0.15
# Same limit as model_llm: a chat full of words the model never saw (regional language)
# gets confident but unreliable scores, so ask back instead of guessing
MAX_UNKNOWN_WORD_RATIO = 0.40

def build_classify_result(prediction):
  if prediction.intent:
    action = "jawab"
    options = []
  else:
    action = "tanya_balik"
    options = [label for label, _ in prediction.top_choices]
    
  return {
    "intent": prediction.intent,
    "skor": prediction.model_confidence,
    "model": prediction.source,
    "aksi": action,
    "pilihan": options
  }

def build_document_result(prediction):
  # top_choices is sorted: best guess first, second guess next
  (best_intent, best_score), (_, second_score) = prediction.top_choices
  gap = best_score - second_score

  if best_score >= MIN_SCORE and gap >= MIN_GAP and prediction.unknown_word_ratio < MAX_UNKNOWN_WORD_RATIO:
    intent = best_intent
    action = "jawab"
    options = []
  else:
    intent = None
    action = "tanya_balik"
    options = [label for label, _ in prediction.top_choices]

  return {
    "intent": intent,
    "skor": best_score,
    "model": "model",
    "aksi": action,
    "pilihan": options
  }
