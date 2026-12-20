import json
import os
import secrets
from pathlib import Path
from datetime import date, datetime, timedelta, timezone
from typing import Annotated, Any, Literal

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from ask_llm import AiError, AiQuotaError, AiTimeoutError, call_llm, llm_disabled
from ask_logic import answer_question
from explain_logic import explain_forecast
from insight_logic import generate_insights
from konteks_policy import find_private_data
from body_limit import BodyLimitMiddleware
from classify_logic import build_classify_result, build_document_result
from extraction import extract
from forecast_baseline import MAX_HORIZON_DAYS, predict_baseline
from llm_fallback import classify_with_llm
from predict import IntentPredictor
from rag import DocumentError, build_index, load_documents
from telegram_bot import ExpressClient, TelegramConfig, TelegramSender, handle_update

# Read .env before anything reads the environment
load_dotenv()

VALID_APP_ENVS = ("development", "production")
app_env = os.getenv("APP_ENV", "development").strip().lower()
if app_env not in VALID_APP_ENVS:
  raise RuntimeError(f"APP_ENV '{app_env}' is not valid. Use one of: {', '.join(VALID_APP_ENVS)}")

MAX_BODY_BYTES = 2 * 1024 * 1024  # a chat is at most 500 characters, so 2 MB is already generous
MODEL_INTENT_NAME = "svm-calibrated-v1"  # SVM + CalibratedClassifierCV, shown by /health
MODEL_FORECAST_NAME = "baseline-ma3-holt-v1"  # AE stand-in for the DS model, shown by /health

API_DESCRIPTION = """Layanan AI Boja Factory. **Hanya dipanggil oleh Express** (server ke server) dengan header
`X-Internal-Key`. Tidak ada endpoint yang membaca database: Express yang mengambil data dan mengirimnya.

Aturan yang dijaga kode:
- Angka dalam jawaban AI harus ada di data yang dikirim Express. Angka asing → jawaban diganti template.
- Resep tidak pernah dikirim ke atau diolah oleh LLM.
- Teks chat tidak masuk log dan tidak pernah di URL.

Status jawaban: `ok` (LLM merangkai, angka lolos cek), `template` (dirangkai dari data tanpa LLM), `ditolak` (di luar konteks).
Kontrak lengkap: `docs/rencana-teknis.md` A.10 dan A.14."""

API_TAGS = [
  {"name": "sistem", "description": "Pemeriksaan layanan"},
  {"name": "intent", "description": "Menggolongkan pertanyaan dan mengambil entitas dari teks"},
  {"name": "perkiraan", "description": "Perkiraan pesanan dari riwayat"},
  {"name": "jawaban AI", "description": "Kalimat dari LLM yang angkanya dicek kode, dengan template cadangan"},
]

if app_env == "production":
  # No Swagger and no openapi.json on the public internet
  app = FastAPI(title="Boja AE", version="0.1.0", description=API_DESCRIPTION, openapi_tags=API_TAGS,
                docs_url=None, redoc_url=None, openapi_url=None)
else:
  app = FastAPI(title="Boja AE", version="0.1.0", description=API_DESCRIPTION, openapi_tags=API_TAGS)
app.add_middleware(BodyLimitMiddleware, max_bytes=MAX_BODY_BYTES)


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, error: RequestValidationError):
  """422 with where and why, but WITHOUT the rejected input: FastAPI's default echoes it back, which can
  be megabytes (a 20,001-row list) or a chat text. Same {detail: [...]} shape as before."""
  detail = [{"loc": list(item["loc"]), "msg": item["msg"], "type": item["type"]} for item in error.errors()]
  return JSONResponse(status_code=422, content={"detail": detail})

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

# The Telegram bot is optional: all five TELEGRAM_*/EXPRESS_* values or none (a half-set bot stops the server)
try:
  telegram_config = TelegramConfig.from_env(os.environ)
except ValueError as error:
  raise RuntimeError(str(error)) from error

# The guide index for cara_sop is rebuilt at every start (Render's free disk is wiped on restart).
# A guide file that is not allowed (a recipe, an unknown kind) stops the server: fail fast.
guide_dir = os.getenv("GUIDE_DIR", str(Path(__file__).parent / "panduan"))
try:
  guide_index = build_index(load_documents(guide_dir))
except DocumentError as error:
  raise RuntimeError(f"Guide documents are not valid: {error}") from error

class ClassifyRequest(BaseModel):
  model_config = ConfigDict(str_strip_whitespace=True, json_schema_extra={"examples": [{"text": "stok jahe merah berapa"}]})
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

AUTH_RESPONSES = {
  401: {"description": "Header X-Internal-Key hilang atau salah",
        "content": {"application/json": {"example": {"detail": "Unauthorized"}}}},
  413: {"description": "Body lebih dari 2 MB",
        "content": {"application/json": {"example": {"error": {"code": "PAYLOAD_TOO_LARGE"}}}}},
  422: {"description": "Input tidak sesuai kontrak (field kurang, angka negatif, teks terlalu panjang, field asing, dan sebagainya)"},
}


def with_errors(*extra):
  """AUTH_RESPONSES plus endpoint specific error docs (dicts of {status: doc})."""
  merged = dict(AUTH_RESPONSES)
  for item in extra:
    merged.update(item)
  return merged


@app.get("/health", tags=["sistem"], summary="Cek layanan hidup",
         description="Tanpa header kunci. Express memanggilnya saat start dan tiap 10 menit (sekaligus membangunkan layanan di Render). `modelForecast` berisi nama model perkiraan yang aktif.")
def health_check():
  # Shape from rencana-teknis A.14. Express calls this at start and every 10 minutes,
  # which also wakes the service up on Render. modelForecast is the active forecast model.
  return {"ok": True, "modelIntent": MODEL_INTENT_NAME, "modelForecast": MODEL_FORECAST_NAME}

class ClassifyResponse(BaseModel):
  model_config = ConfigDict(json_schema_extra={"examples": [{
    "intent": "data_produksi", "skor": 0.84, "model": "model", "aksi": "jawab", "pilihan": []}]})
  intent: str | None = Field(description="Null bila aksi = tanya_balik")
  skor: float | None = Field(description="Skor model, 0 sampai 1")
  model: str = Field(description="Siapa yang memutuskan: model, llm, atau ask_user")
  aksi: Literal["jawab", "tanya_balik"]
  pilihan: list[str] = Field(description="Pilihan intent untuk ditanyakan balik ke pengguna")


# Same handler under the name used in the Asah project plan; hidden from Swagger on purpose.
@app.post("/intent", dependencies=[Depends(check_token)], response_model=ClassifyResponse,
          include_in_schema=False, responses=with_errors())
@app.post(
  "/classify",
  dependencies=[Depends(check_token)],
  response_model=ClassifyResponse,
  tags=["intent"],
  summary="Golongkan pertanyaan ke satu intent",
  description="Model SVM menjawab bila yakin (skor ≥ 0,70 dan kata asing < 40%); selain itu LLM, lalu bila gagal `aksi = tanya_balik`. Dengan `CLASSIFY_POLICY=document` aturan skor + selisih dipakai tanpa LLM. Teks hanya di body dan tidak masuk log.",
  responses=with_errors(),
)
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

  @model_validator(mode="before")
  @classmethod
  def accept_express_shape(cls, data):
    # Express (FS) sends `hari_ini` and puts produk/pemesan at the top level. Accept both
    # shapes so the live contract test does not 422 on a naming difference.
    if not isinstance(data, dict):
      return data
    data = dict(data)
    if "today" not in data and "hari_ini" in data:
      data["today"] = data.pop("hari_ini")
    if "master" not in data and ("produk" in data or "pemesan" in data):
      data["master"] = {"produk": data.pop("produk", []), "pemesan": data.pop("pemesan", [])}
    return data


class NamedItem(BaseModel):
  id: str
  nama: str


class PeriodItem(BaseModel):
  mulai: date
  selesai: date
  dari: date = Field(description="Sama dengan mulai; nama yang dipakai Express")
  sampai: date = Field(description="Sama dengan selesai; nama yang dipakai Express")
  label: str


class QuantityItem(BaseModel):
  nilai: int
  satuan: str | None


class AmbiguItem(BaseModel):
  jenis: Literal["produk", "pemesan"]
  kandidat: list[str]


class ExtractResponse(BaseModel):
  model_config = ConfigDict(json_schema_extra={"examples": [{
    "produk": [{"id": "KA", "nama": "Kunyit Asam"}],
    "pemesan": [{"id": "P3", "nama": "Pak Joko"}],
    "periode": [{"mulai": "2026-11-01", "selesai": "2026-11-30", "dari": "2026-11-01", "sampai": "2026-11-30",
                 "label": "bulan lalu"}],
    "jumlah": [{"nilai": 40, "satuan": "bungkus"}],
    "ambigu": [],
    "produk_id": "KA", "pemesan_id": "P3", "area": "Solo",
  }]})
  produk: list[NamedItem]
  pemesan: list[NamedItem]
  periode: list[PeriodItem]
  jumlah: list[QuantityItem]
  ambigu: list[AmbiguItem]
  produk_id: str | None = Field(default=None, description="Id produk pertama; null bila tidak ada atau ambigu")
  pemesan_id: str | None = Field(default=None, description="Id pemesan pertama; null bila tidak ada atau ambigu")
  area: str | None = Field(default=None, description="Area pemesan pertama dari master; null bila tidak diketahui")


@app.post("/parse-order", dependencies=[Depends(check_token)], response_model=ExtractResponse,
          include_in_schema=False, responses=with_errors())
@app.post(
  "/extract",
  dependencies=[Depends(check_token)],
  response_model=ExtractResponse,
  tags=["intent"],
  summary="Ambil produk, pemesan, periode, dan jumlah dari teks",
  description="Daftar master dikirim Express di setiap request. Yang ambigu tidak ditebak: masuk `ambigu[]` dengan kandidatnya. Tidak ada pemanggilan LLM.",
  responses=with_errors(),
)
def extract_entities(request: ExtractRequest):
  result = extract(request.text, request.today, request.master.model_dump())
  # Superset for Express: first ids, and dari/sampai next to mulai/selesai.
  for item in result["periode"]:
    item["dari"], item["sampai"] = item["mulai"], item["selesai"]
  result["produk_id"] = result["produk"][0]["id"] if result["produk"] else None
  result["pemesan_id"] = result["pemesan"][0]["id"] if result["pemesan"] else None
  area = None
  if result["pemesan"]:
    area = next((c.area for c in request.master.pemesan if c.id == result["pemesan"][0]["id"]), "") or None
  result["area"] = area
  return result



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
    if find_private_data(value):
      raise ValueError("konteks tidak boleh memuat nomor telepon atau kontak")
    if len(json.dumps(value, ensure_ascii=False)) > MAX_KONTEKS_CHARS:
      raise ValueError(f"konteks lebih dari {MAX_KONTEKS_CHARS} karakter")
    return value


class AskResponse(BaseModel):
  model_config = ConfigDict(json_schema_extra={"examples": [{
    "intent": "data_produksi", "skor": 0.93,
    "jawaban": "Menurut saran produksi, Rempah Pagi perlu dibuat **2.500 sachet** karena stok tinggal 800.",
    "sumber": ["saran-produksi"], "status": "ok", "model": "glm-5.3-flash", "template_guard": False}]})
  intent: str
  skor: float | None
  jawaban: str
  sumber: list[str]
  status: Literal["ok", "template", "ditolak"]
  model: str | None
  template_guard: bool = Field(default=False, description="true bila jawaban LLM dibuang karena angkanya tidak cocok dengan data, lalu diganti template")


def get_llm():
  """Tests replace this with a fake (app.dependency_overrides). With the LLM switched off
  in .env, /ask still works: it answers from the template."""
  return call_llm if llm_enabled else llm_disabled


def get_guide_search():
  """Tests replace this with a fake search."""
  return guide_index.search


@app.post(
  "/ask",
  dependencies=[Depends(check_token)],
  response_model=AskResponse,
  tags=["jawaban AI"],
  summary="Jawab pertanyaan admin dari data yang dikirim Express",
  description="Intent sudah dari `/classify`, tidak diklasifikasi ulang. `luar` → teks tolak tetap, tanpa LLM. `data_resep` → 422 (resep dijawab Express). LLM merangkai kalimat, kode mengecek semua angka; angka asing → coba sekali lagi → template. Kuota habis → 429 (walau template ada, Express yang memutuskan). LLM gagal/lambat → template bila `konteks` berisi data, bila tidak 502/504.",
  responses=with_errors({
    429: {"description": "Kuota LLM habis", "content": {"application/json": {"example": {"error": {"code": "AI_QUOTA"}}}}},
    502: {"description": "LLM gagal dan tidak ada data untuk template", "content": {"application/json": {"example": {"error": {"code": "AI_ERROR"}}}}},
    504: {"description": "LLM terlalu lama dan tidak ada data untuk template", "content": {"application/json": {"example": {"error": {"code": "AI_TIMEOUT"}}}}},
  }),
)
def ask(request: AskRequest, llm=Depends(get_llm), search_guide=Depends(get_guide_search)):
  if request.intent == "data_resep":
    # Recipes are answered by Express from the database. Reaching here is a contract bug.
    raise HTTPException(status_code=422, detail="data_resep dijawab Express, tidak lewat /ask")

  try:
    return answer_question(
      request.pertanyaan, request.halaman, request.intent, request.konteks, llm, skor=request.skor,
      search_guide=search_guide)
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

  @model_validator(mode="before")
  @classmethod
  def accept_express_shape(cls, data):
    # Express sends nama + produk_id + riwayat. The name becomes `produk`; id and history are
    # not used here (the LLM must not see numbers the check cannot verify against the input).
    if not isinstance(data, dict):
      return data
    data = dict(data)
    if "produk" not in data and "nama" in data:
      data["produk"] = data["nama"]
    for key in ("nama", "produk_id", "riwayat"):
      data.pop(key, None)
    return data

  @model_validator(mode="after")
  def check_range(self):
    if not self.bawah <= self.perkiraan <= self.atas:
      raise ValueError("harus bawah <= perkiraan <= atas")
    return self


class ExplainResponse(BaseModel):
  model_config = ConfigDict(json_schema_extra={"examples": [{
    "penjelasan": "Perkiraan Rempah Pagi **4.500 sachet**, kisaran 3.000 sampai 6.000, naik 50% dari biasanya, "
                  "antara lain karena mendekati Lebaran (+12%).",
    "faktor": ["Mendekati Lebaran (3 minggu lagi): +12%"],
    "sumber": ["perkiraan"], "status": "ok", "template_guard": False}]})
  penjelasan: str
  faktor: list[str] = Field(default_factory=list, description="Faktor dari request, apa adanya")
  sumber: list[str]
  status: Literal["ok", "template"]
  template_guard: bool = Field(default=False, description="true bila jawaban LLM dibuang karena angkanya tidak cocok dengan data, lalu diganti template")


@app.post(
  "/explain",
  dependencies=[Depends(check_token)],
  response_model=ExplainResponse,
  tags=["jawaban AI"],
  summary="Jelaskan kenapa angka perkiraan segitu",
  description="Input satu hasil perkiraan. Angka di penjelasan dicek terhadap input. LLM gagal atau lambat tetap 200 dengan `status: template`; hanya kuota habis yang jadi 429.",
  responses=with_errors({429: {"description": "Kuota LLM habis", "content": {"application/json": {"example": {"error": {"code": "AI_QUOTA"}}}}}}),
)
def explain(request: ExplainRequest, llm=Depends(get_llm)):
  try:
    result = explain_forecast(request.model_dump(exclude_none=True), llm)
    return {**result, "faktor": list(request.faktor)}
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
  model_config = ConfigDict(extra="forbid", json_schema_extra={"examples": [{
    "today": "2026-12-20",
    "agregat": [
      {"minggu": "2026-11-16", "produkId": "KA", "nama": "Kunyit Asam", "qty": 100},
      {"minggu": "2026-11-23", "produkId": "KA", "nama": "Kunyit Asam", "qty": 150},
      {"minggu": "2026-11-30", "produkId": "KA", "nama": "Kunyit Asam", "qty": 220},
      {"minggu": "2026-12-07", "produkId": "KA", "nama": "Kunyit Asam", "qty": 300},
    ],
  }]})
  agregat: list[WeeklyRow] = Field(max_length=MAX_AGGREGATE_ROWS)
  today: date

  @model_validator(mode="before")
  @classmethod
  def accept_express_shape(cls, data):
    # Express sends `mingguan` with produk_id and no `today`. Without a date, today is the
    # Jakarta date (UTC+7): the week that holds it is unfinished and is skipped.
    if not isinstance(data, dict):
      return data
    data = dict(data)
    if "agregat" not in data and isinstance(data.get("mingguan"), list):
      data["agregat"] = [
        {("produkId" if key == "produk_id" else key): value for key, value in row.items()}
        if isinstance(row, dict) else row
        for row in data.pop("mingguan")]
    if "today" not in data:
      data["today"] = (datetime.now(timezone.utc) + timedelta(hours=7)).date().isoformat()
    return data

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
  model_config = ConfigDict(json_schema_extra={"examples": [{
    "insight": [{
      "teks": "Pesanan Kunyit Asam naik 3 minggu berturut-turut, dari 100 jadi 300 sachet.",
      "pola": "naik_beruntun", "produkId": "KA", "nama": "Kunyit Asam",
      "angka": {"minggu": 3, "dari": 100, "ke": 300, "persen": 200, "mingguTerakhir": "2026-12-07"}}],
    "ringkasan": "Pesanan Kunyit Asam naik 3 minggu berturut-turut, dari 100 jadi 300 sachet.",
    "temuan": [{"produk_id": "KA", "jenis": "naik",
                "pesan": "Pesanan Kunyit Asam naik 3 minggu berturut-turut, dari 100 jadi 300 sachet."}],
    "status": "ok", "template_guard": False}]})
  insight: list[InsightItem]
  ringkasan: str = Field(default="", description="Kalimat insight yang sudah lolos pengecekan angka, digabung")
  temuan: list[dict] = Field(default_factory=list, description="Bentuk ringkas untuk Express: produk_id, jenis, pesan")
  status: Literal["ok", "template"]
  template_guard: bool = Field(default=False, description="true bila kalimat LLM dibuang karena angkanya tidak cocok dengan pola, lalu diganti template")


@app.post(
  "/insight",
  dependencies=[Depends(check_token)],
  response_model=InsightResponse,
  tags=["jawaban AI"],
  summary="Ringkas pola pesanan mingguan",
  description="Kode yang memilih pola (naik/turun beruntun, lonjakan, anjlok; maksimal 3, tidak ada bila data < 4 minggu berturut-turut); LLM hanya menulis kalimatnya dan angkanya dicek. Kirim `qty: 0` untuk minggu tanpa pesanan, karena minggu yang tidak ada barisnya dianggap putus, bukan nol. Tanpa pola → `insight: []`.",
  responses=with_errors({429: {"description": "Kuota LLM habis", "content": {"application/json": {"example": {"error": {"code": "AI_QUOTA"}}}}}}),
)
def insight(request: InsightRequest, llm=Depends(get_llm)):
  rows = [row.model_dump(exclude_none=True) for row in request.agregat]
  try:
    result = generate_insights(rows, request.today, llm)
    jenis = {"naik_beruntun": "naik", "turun_beruntun": "turun", "lonjakan": "lonjakan", "anjlok": "anjlok"}
    return {**result,
            "ringkasan": " ".join(item["teks"] for item in result["insight"]),
            "temuan": [{"produk_id": item["produkId"], "jenis": jenis[item["pola"]], "pesan": item["teks"]}
                       for item in result["insight"]]}
  except AiQuotaError:
    return JSONResponse(status_code=429, content={"error": {"code": "AI_QUOTA"}})



# ---------------------------------------------------------------------------
# POST /forecast  (contract: docs/rencana-teknis.md 5.4)
# Express sends the orders; the model runs here and nothing is stored. Express saves the
# result to forecast_run/forecast. The model is forecast_baseline.py (AE stand-in for DS).
# ---------------------------------------------------------------------------

MAX_FORECAST_ROWS = 20_000   # ~ 1.5 MB of JSON, under the 2 MB body limit


class OrderRow(BaseModel):
  model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
  tanggal: date
  produk_id: str = Field(min_length=1, max_length=50)
  qty: int = Field(ge=0, le=100_000_000)


class ForecastRequest(BaseModel):
  model_config = ConfigDict(extra="forbid", json_schema_extra={"examples": [{
    "orders": [
      {"tanggal": "2026-10-18", "produk_id": "AL", "qty": 800},
      {"tanggal": "2026-10-25", "produk_id": "AL", "qty": 900},
      {"tanggal": "2026-11-01", "produk_id": "AL", "qty": 850},
      {"tanggal": "2026-11-08", "produk_id": "AL", "qty": 950},
      {"tanggal": "2026-11-15", "produk_id": "AL", "qty": 1000},
      {"tanggal": "2026-11-22", "produk_id": "AL", "qty": 1100},
      {"tanggal": "2026-11-29", "produk_id": "AL", "qty": 1050},
      {"tanggal": "2026-12-06", "produk_id": "AL", "qty": 1200},
      {"tanggal": "2026-12-06", "produk_id": "RP", "qty": 40},
    ],
    "horizon_hari": 30, "model": "auto"}]})
  orders: list[OrderRow] = Field(min_length=1, max_length=MAX_FORECAST_ROWS)
  horizon_hari: int = Field(default=30, ge=1, le=MAX_HORIZON_DAYS)
  model: Literal["auto", "ma3", "holt"] = "auto"


class ForecastItem(BaseModel):
  produk_id: str
  perkiraan: int | None
  bawah: int | None = None
  atas: int | None = None
  mae: int | None = None
  tren: Literal["naik", "turun", "stabil"] | None = None
  status: Literal["ok", "data_kurang"]


class ForecastComparison(BaseModel):
  model: str
  mae: int | None


class ForecastMetrics(BaseModel):
  mae: int | None
  wape: float | None
  pembanding: list[ForecastComparison]


class ForecastResponse(BaseModel):
  model_config = ConfigDict(json_schema_extra={"examples": [{
    "model": "holt", "data_sampai": "2026-12-06",
    "metrik": {"mae": 229, "wape": 0.05, "pembanding": [{"model": "ma3", "mae": 482}]},
    "hasil": [
      {"produk_id": "AL", "perkiraan": 5369, "bawah": 5026, "atas": 5712, "mae": 229, "tren": "naik", "status": "ok"},
      {"produk_id": "RP", "perkiraan": None, "status": "data_kurang"}]}]})
  model: str
  data_sampai: date
  metrik: ForecastMetrics
  hasil: list[ForecastItem]


@app.post(
  "/forecast",
  dependencies=[Depends(check_token)],
  response_model=ForecastResponse,
  response_model_exclude_unset=True,
  tags=["perkiraan"],
  summary="Perkiraan pesanan per produk",
  description="Perkiraan `horizon_hari` hari setelah tanggal pesanan terakhir, per produk, dari total mingguan (MA-3 dan Holt, dipilih lewat backtest satu langkah). Minggu yang belum selesai diabaikan; minggu tanpa pesanan di dalam rentang dihitung nol. Kurang dari 8 minggu data → `status: data_kurang`, `perkiraan: null`. Tidak ada yang disimpan di sini: Express menyimpan hasilnya. Model ini pengganti sementara dari AE sampai model DS siap, dengan kontrak yang sama.",
  responses=with_errors(),
)
def forecast(request: ForecastRequest):
  rows = [row.model_dump() for row in request.orders]
  return predict_baseline(rows, request.horizon_hari, request.model)



# ---------------------------------------------------------------------------
# POST /telegram/webhook  (Tahap N, MS3)
# Telegram calls this with the secret_token header set when the webhook was registered.
# Only registered chat ids get an answer; Express answers (X-Bot-Key), nothing is scheduled.
# ---------------------------------------------------------------------------

def get_telegram():
  """(config, express client, sender) or None when the bot is off. Tests replace this."""
  if telegram_config is None:
    return None
  return telegram_config, ExpressClient(telegram_config), TelegramSender(telegram_config)


@app.post(
  "/telegram/webhook",
  tags=["sistem"],
  summary="Webhook bot Telegram",
  description="Dipanggil Telegram, bukan Express. Dicek lewat header `X-Telegram-Bot-Api-Secret-Token` (bukan `X-Internal-Key`). Selalu `200 {ok: true}` setelah lolos pengecekan, termasuk untuk chat yang tidak terdaftar (diabaikan diam-diam), supaya Telegram tidak mengulang kiriman. Bot mati (env tidak diisi) → `404`.",
  responses={401: {"description": "Header secret token salah"}, 404: {"description": "Bot tidak dikonfigurasi"}},
)
def telegram_webhook(update: dict[str, Any], x_telegram_bot_api_secret_token: str | None = Header(default=None),
                     telegram=Depends(get_telegram)):
  if telegram is None:
    raise HTTPException(status_code=404, detail="Not Found")
  config, express, send = telegram
  if not x_telegram_bot_api_secret_token or not secrets.compare_digest(
      x_telegram_bot_api_secret_token.encode("utf-8"), config.webhook_secret.encode("utf-8")):
    raise HTTPException(status_code=401, detail="Unauthorized")
  handle_update(update, config.allowed_chat_ids, express, send)
  return {"ok": True}
