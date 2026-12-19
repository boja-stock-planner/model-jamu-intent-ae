import os
import secrets

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from classify_logic import build_classify_result, build_document_result
from llm_fallback import classify_with_llm
from predict import IntentPredictor

app = FastAPI()
load_dotenv()

if not os.getenv("INTERNAL_API_KEY"):
  raise RuntimeError("INTERNAL_API_KEY not set in environment variables")

VALID_POLICIES = ("model_llm", "document")

def no_llm(chat):
  return None

classify_policy = os.getenv("CLASSIFY_POLICY", "model_llm").strip().lower()
if classify_policy not in VALID_POLICIES:
  raise RuntimeError(
    f"CLASSIFY_POLICY '{classify_policy}' is not valid. Use one of: {', '.join(VALID_POLICIES)}"
  )

llm_enabled = os.getenv("LLM_FALLBACK_ENABLED", "true").strip().lower() != "false"

if classify_policy == "document":
  # The document rules never use the LLM
  llm_classifier = no_llm
  result_builder = build_document_result
else:
  llm_classifier = classify_with_llm if llm_enabled else no_llm
  result_builder = build_classify_result

intent_predictor = IntentPredictor(llm_classifier=llm_classifier)

class ClassifyRequest(BaseModel):
  model_config = ConfigDict(str_strip_whitespace=True)
  text: str = Field(min_length=1, max_length=1000, description="Teks untuk mengklasifikasikan intent")

def check_token(x_internal_key: str | None = Header(default=None)):
  expected = os.getenv("INTERNAL_API_KEY")
  
  if not x_internal_key:
    raise HTTPException(status_code=401, detail="Unauthorized")

  is_valid = secrets.compare_digest(
      x_internal_key.encode("utf-8"),
      expected.encode("utf-8"),
  )
  if not is_valid:
    raise HTTPException(status_code=401, detail="Unauthorized")

@app.get("/health")
def health_check():
  return {"status": "ok"}

@app.post("/classify", dependencies=[Depends(check_token)])
def classify(request: ClassifyRequest):
  prediction = intent_predictor.predict(request.text)
  return result_builder(prediction)
