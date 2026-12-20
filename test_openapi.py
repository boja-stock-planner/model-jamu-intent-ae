import os

os.environ["INTERNAL_API_KEY"] = "test-key-only-for-pytest"
os.environ["CLASSIFY_POLICY"] = "model_llm"
os.environ["LLM_FALLBACK_ENABLED"] = "false"  # tests must never call the real LLM

import pytest
from fastapi.testclient import TestClient

from ask_llm import LlmAnswer
from main import app, get_llm

client = TestClient(app)
HEADERS = {"X-Internal-Key": "test-key-only-for-pytest"}
SCHEMA = app.openapi()
POST_PATHS = ["/classify", "/extract", "/ask", "/explain", "/insight", "/forecast"]


def schema_name(operation, where):
  if where == "request":
    ref = operation["requestBody"]["content"]["application/json"]["schema"]["$ref"]
  else:
    ref = operation["responses"]["200"]["content"]["application/json"]["schema"]["$ref"]
  return ref.rsplit("/", 1)[1]


def example_of(operation, where):
  return SCHEMA["components"]["schemas"][schema_name(operation, where)]["examples"][0]


def without_nulls(value):
  if isinstance(value, dict):
    return {key: without_nulls(item) for key, item in value.items() if item is not None}
  if isinstance(value, list):
    return [without_nulls(item) for item in value]
  return value


@pytest.fixture(autouse=True)
def reset_override():
  yield
  app.dependency_overrides.pop(get_llm, None)


@pytest.mark.parametrize("path", POST_PATHS)
def test_every_endpoint_is_documented(path):
  operation = SCHEMA["paths"][path]["post"]
  assert operation["summary"] and operation["description"] and operation["tags"]
  for status in ("401", "413", "422"):
    assert operation["responses"][status]["description"]
  assert example_of(operation, "request")
  assert example_of(operation, "response")


@pytest.mark.parametrize("path", ["/ask", "/explain", "/insight"])
def test_quota_error_is_documented_with_its_real_body(path):
  documented = SCHEMA["paths"][path]["post"]["responses"]["429"]["content"]["application/json"]["example"]
  assert documented == {"error": {"code": "AI_QUOTA"}}


def test_ask_documents_all_its_errors():
  responses = SCHEMA["paths"]["/ask"]["post"]["responses"]
  assert {"429", "502", "504"} <= set(responses)


def test_health_and_title_are_documented():
  assert SCHEMA["info"]["title"] == "Boja AE" and SCHEMA["info"]["description"]
  assert SCHEMA["paths"]["/health"]["get"]["summary"]


@pytest.mark.parametrize("path", POST_PATHS)
def test_documented_401_matches_the_real_body(path):
  documented = SCHEMA["paths"][path]["post"]["responses"]["401"]["content"]["application/json"]["example"]
  response = client.post(path, json=example_of(SCHEMA["paths"][path]["post"], "request"))
  assert response.status_code == 401 and response.json() == documented


def test_documented_413_matches_the_real_body():
  documented = SCHEMA["paths"]["/ask"]["post"]["responses"]["413"]["content"]["application/json"]["example"]
  response = client.post("/ask", content=b"x" * (2 * 1024 * 1024 + 1), headers=HEADERS)
  assert response.status_code == 413 and response.json() == documented


@pytest.mark.parametrize("path", POST_PATHS)
def test_request_example_is_accepted_and_the_response_follows_the_documented_shape(path):
  operation = SCHEMA["paths"][path]["post"]
  example_response = example_of(operation, "response")
  # A fake LLM that answers with the documented sentence(s)
  if path == "/ask":
    text = example_response["jawaban"]
  elif path == "/explain":
    text = example_response["penjelasan"]
  elif path == "/insight":
    text = "\n".join(f"{n}. {item['teks']}" for n, item in enumerate(example_response["insight"], start=1))
  else:
    text = ""   # /classify, /extract and /forecast never use get_llm
  app.dependency_overrides[get_llm] = lambda: (lambda messages: LlmAnswer(text, "glm-5.3-flash"))

  response = client.post(path, json=example_of(operation, "request"), headers=HEADERS)
  assert response.status_code == 200
  actual = response.json()
  assert set(actual) == set(example_response)
  if path == "/classify":
    assert actual["aksi"] in ("jawab", "tanya_balik")
  else:
    # The documented example is a real answer, not an invention
    # OpenAPI drops null values from examples, so null is compared as "absent" (test_forecast_api checks the nulls)
    assert without_nulls(actual) == example_response
