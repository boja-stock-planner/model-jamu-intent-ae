# Thresholds from the team document (section 6.2b)
MIN_SCORE = 0.60
MIN_GAP = 0.15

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

  if best_score >= MIN_SCORE and gap >= MIN_GAP:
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
