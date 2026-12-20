import os
import secrets
from datetime import date
from typing import Literal

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from classify_logic import build_classify_result, build_document_result
from extraction import extract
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



# ---------------------------------------------------------------------------
# POST /extract  (contract: docs/rencana-teknis.md A.14)
# The master lists come from Express in every request, so AE never touches a database.
# The chat text is only in the JSON body, and nothing in this endpoint logs it.
# ---------------------------------------------------------------------------

class ProductMasterItem(BaseModel):
  model_config = ConfigDict(str_strip_whitespace=True)
  id: str = Field(min_length=1, max_length=64)
  nama: str = Field(min_length=1, max_length=100)
  alias: list[str] = Field(default_factory=list, max_length=20)


class CustomerMasterItem(BaseModel):
  model_config = ConfigDict(str_strip_whitespace=True)
  id: str = Field(min_length=1, max_length=64)
  nama: str = Field(min_length=1, max_length=100)
  area: str = Field(default="", max_length=100)


class ExtractMaster(BaseModel):
  produk: list[ProductMasterItem] = Field(default_factory=list, max_length=500)
  pemesan: list[CustomerMasterItem] = Field(default_factory=list, max_length=2000)


class ExtractRequest(BaseModel):
  model_config = ConfigDict(
    str_strip_whitespace=True,
    json_schema_extra={"examples": [{
      "text": "pesanan pak joko kunyit asam 40 bks bulan lalu",
      "today": "2026-12-20",
      "master": {
        "produk": [{"id": "KA", "nama": "Kunyit Asam", "alias": ["ka"]}],
        "pemesan": [{"id": "P3", "nama": "Pak Joko", "area": "Solo"}],
      },
    }]},
  )
  text: str = Field(min_length=1, max_length=500, description="Chat user. Hanya di body, tidak pernah di URL")
  today: date = Field(description="Tanggal hari ini (YYYY-MM-DD), dipakai untuk periode relatif")
  master: ExtractMaster = Field(default_factory=ExtractMaster)


class NamedItem(BaseModel):
  id: str
  nama: str


class PeriodItem(BaseModel):
  mulai: date
  selesai: date
  label: str


class QuantityItem(BaseModel):
  nilai: int
  satuan: str | None


class AmbiguItem(BaseModel):
  jenis: Literal["produk", "pemesan"]
  kandidat: list[str]


class ExtractResponse(BaseModel):
  produk: list[NamedItem]
  pemesan: list[NamedItem]
  periode: list[PeriodItem]
  jumlah: list[QuantityItem]
  ambigu: list[AmbiguItem]


@app.post("/extract", dependencies=[Depends(check_token)], response_model=ExtractResponse)
def extract_entities(request: ExtractRequest):
  return extract(request.text, request.today, request.master.model_dump())
