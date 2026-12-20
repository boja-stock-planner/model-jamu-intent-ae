import json
import os
import secrets
from datetime import date
from typing import Annotated, Any, Literal

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from ask_llm import AiError, AiQuotaError, AiTimeoutError, call_llm, llm_disabled
from ask_logic import answer_question
from explain_logic import explain_forecast
from insight_logic import generate_insights
from body_limit import BodyLimitMiddleware
from classify_logic import build_classify_result, build_document_result
from extraction import extract
from llm_fallback import classify_with_llm
from predict import IntentPredictor

# Read .env before anything reads the environment
load_dotenv()

VALID_APP_ENVS = ("development", "production")
app_env = os.getenv("APP_ENV", "development").strip().lower()
if app_env not in VALID_APP_ENVS:
  raise RuntimeError(f"APP_ENV '{app_env}' is not valid. Use one of: {', '.join(VALID_APP_ENVS)}")

MAX_BODY_BYTES = 2 * 1024 * 1024  # a chat is at most 500 characters, so 2 MB is already generous
MODEL_INTENT_NAME = "svm-calibrated-v1"  # SVM + CalibratedClassifierCV, shown by /health

if app_env == "production":
  # No Swagger and no openapi.json on the public internet
  app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
else:
  app = FastAPI()
app.add_middleware(BodyLimitMiddleware, max_bytes=MAX_BODY_BYTES)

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
  text: str = Field(min_length=1, max_length=500, description="Teks untuk mengklasifikasikan intent")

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
  # Shape from rencana-teknis A.14. Express calls this at start and every 10 minutes,
  # which also wakes the service up on Render. modelForecast is null until Tahap F.
  return {"ok": True, "modelIntent": MODEL_INTENT_NAME, "modelForecast": None}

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



# ---------------------------------------------------------------------------
# POST /ask  (contract: docs/rencana-teknis.md A.10 and A.14)
# Express already classified the question and fetched the data, so FastAPI only
# writes the sentences (LLM), checks every number against the konteks, and falls
# back to a template. The question and konteks are never logged.
# ---------------------------------------------------------------------------

MAX_KONTEKS_CHARS = 20_000  # a runaway konteks costs tokens and money


def find_recipe_keys(value):
  """Keys with "resep" anywhere in the konteks. Recipes never go to the LLM (project rule 2)."""
  if isinstance(value, dict):
    found = [key for key in value if "resep" in str(key).lower()]
    for item in value.values():
      found += find_recipe_keys(item)
    return found
  if isinstance(value, list):
    return [key for item in value for key in find_recipe_keys(item)]
  return []


class AskRequest(BaseModel):
  model_config = ConfigDict(
    str_strip_whitespace=True,
    json_schema_extra={"examples": [{
      "pertanyaan": "Kenapa Rempah Pagi harus dibuat 2.500?",
      "halaman": "beranda",
      "intent": "data_produksi",
      "skor": 0.93,
      "konteks": {"saran": [{"produk": "Rempah Pagi", "buat": 2500, "satuan": "sachet", "stok": 800}]},
    }]},
  )
  pertanyaan: str = Field(min_length=1, max_length=500)
  halaman: str | None = Field(default=None, max_length=50)
  intent: Literal["data_produksi", "data_perkiraan", "data_bisnis", "cara_sop", "data_resep", "luar"] = Field(
    description="Hasil /classify. Tidak diklasifikasi ulang di sini")
  skor: float | None = Field(default=None, ge=0, le=1, description="Skor dari /classify, hanya dikembalikan apa adanya")
  konteks: dict[str, Any] = Field(default_factory=dict, description="Hanya field untuk intent ini (rencana-teknis 6.2c)")

  @field_validator("konteks")
  @classmethod
  def check_konteks(cls, value):
    if find_recipe_keys(value):
      raise ValueError("konteks tidak boleh memuat resep")
    if len(json.dumps(value, ensure_ascii=False)) > MAX_KONTEKS_CHARS:
      raise ValueError(f"konteks lebih dari {MAX_KONTEKS_CHARS} karakter")
    return value


class AskResponse(BaseModel):
  intent: str
  skor: float | None
  jawaban: str
  sumber: list[str]
  status: Literal["ok", "template", "ditolak"]
  model: str | None


def get_llm():
  """Tests replace this with a fake (app.dependency_overrides). With the LLM switched off
  in .env, /ask still works: it answers from the template."""
  return call_llm if llm_enabled else llm_disabled


@app.post(
  "/ask",
  dependencies=[Depends(check_token)],
  response_model=AskResponse,
  responses={
    429: {"description": "Kuota LLM habis", "content": {"application/json": {"example": {"error": {"code": "AI_QUOTA"}}}}},
    502: {"description": "LLM gagal dan tidak ada data untuk template", "content": {"application/json": {"example": {"error": {"code": "AI_ERROR"}}}}},
    504: {"description": "LLM terlalu lama dan tidak ada data untuk template", "content": {"application/json": {"example": {"error": {"code": "AI_TIMEOUT"}}}}},
  },
)
def ask(request: AskRequest, llm=Depends(get_llm)):
  if request.intent == "data_resep":
    # Recipes are answered by Express from the database. Reaching here is a contract bug.
    raise HTTPException(status_code=422, detail="data_resep dijawab Express, tidak lewat /ask")

  try:
    return answer_question(
      request.pertanyaan, request.halaman, request.intent, request.konteks, llm, skor=request.skor)
  except AiQuotaError:
    return JSONResponse(status_code=429, content={"error": {"code": "AI_QUOTA"}})
  except AiTimeoutError:
    return JSONResponse(status_code=504, content={"error": {"code": "AI_TIMEOUT"}})
  except AiError:
    return JSONResponse(status_code=502, content={"error": {"code": "AI_ERROR"}})



# ---------------------------------------------------------------------------
# POST /explain  (contract proposal: docs/rencana-teknis.md A.14)
# "Kenapa angkanya segini?" for one forecast. Same grounding as /ask. A failing LLM
# gives a template (200), so only quota is an error.
# ---------------------------------------------------------------------------

class Trend(BaseModel):
  model_config = ConfigDict(extra="forbid")
  arah: Literal["naik", "turun", "stabil"]
  persen: float | None = Field(default=None, ge=0, le=100_000)
  label: str | None = Field(default=None, max_length=100)


class ExplainRequest(BaseModel):
  model_config = ConfigDict(
    extra="forbid",
    str_strip_whitespace=True,
    json_schema_extra={"examples": [{
      "produk": "Rempah Pagi", "perkiraan": 4500, "bawah": 3000, "atas": 6000, "mae": 1300,
      "tren": {"arah": "naik", "persen": 50}, "faktor": ["Mendekati Lebaran (3 minggu lagi): +12%"],
    }]},
  )
  produk: str = Field(min_length=1, max_length=100)
  perkiraan: int | float = Field(ge=0)
  bawah: int | float = Field(ge=0)
  atas: int | float = Field(ge=0)
  mae: int | float | None = Field(default=None, ge=0)
  tren: Trend | None = None
  faktor: list[Annotated[str, Field(max_length=200)]] = Field(default_factory=list, max_length=10)

  @model_validator(mode="after")
  def check_range(self):
    if not self.bawah <= self.perkiraan <= self.atas:
      raise ValueError("harus bawah <= perkiraan <= atas")
    return self


class ExplainResponse(BaseModel):
  penjelasan: str
  sumber: list[str]
  status: Literal["ok", "template"]


@app.post(
  "/explain",
  dependencies=[Depends(check_token)],
  response_model=ExplainResponse,
  responses={429: {"description": "Kuota LLM habis", "content": {"application/json": {"example": {"error": {"code": "AI_QUOTA"}}}}}},
)
def explain(request: ExplainRequest, llm=Depends(get_llm)):
  try:
    return explain_forecast(request.model_dump(exclude_none=True), llm)
  except AiQuotaError:
    return JSONResponse(status_code=429, content={"error": {"code": "AI_QUOTA"}})



# ---------------------------------------------------------------------------
# POST /insight  (contract proposal: docs/rencana-teknis.md A.14)
# Express sends weekly totals per product. The CODE finds the patterns (insight_patterns.py);
# the LLM only words them, and a template covers every failure except quota.
# ---------------------------------------------------------------------------

MAX_AGGREGATE_ROWS = 2000   # ~ 40 products x 52 weeks


class WeeklyRow(BaseModel):
  model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
  minggu: date = Field(description="Tanggal awal minggu")
  produkId: str = Field(min_length=1, max_length=50)
  nama: str | None = Field(default=None, max_length=100)
  qty: int = Field(ge=0, le=100_000_000)


class InsightRequest(BaseModel):
  model_config = ConfigDict(extra="forbid")
  agregat: list[WeeklyRow] = Field(max_length=MAX_AGGREGATE_ROWS)
  today: date

  @model_validator(mode="after")
  def check_duplicates(self):
    seen = set()
    for row in self.agregat:
      key = (row.produkId, row.minggu)
      if key in seen:
        raise ValueError(f"dua baris untuk {row.produkId} pada minggu {row.minggu}")
      seen.add(key)
    return self


class InsightItem(BaseModel):
  teks: str
  pola: Literal["naik_beruntun", "turun_beruntun", "lonjakan", "anjlok"]
  produkId: str
  nama: str
  angka: dict[str, int | str]


class InsightResponse(BaseModel):
  insight: list[InsightItem]
  status: Literal["ok", "template"]


@app.post(
  "/insight",
  dependencies=[Depends(check_token)],
  response_model=InsightResponse,
  responses={429: {"description": "Kuota LLM habis", "content": {"application/json": {"example": {"error": {"code": "AI_QUOTA"}}}}}},
)
def insight(request: InsightRequest, llm=Depends(get_llm)):
  rows = [row.model_dump(exclude_none=True) for row in request.agregat]
  try:
    return generate_insights(rows, request.today, llm)
  except AiQuotaError:
    return JSONResponse(status_code=429, content={"error": {"code": "AI_QUOTA"}})
