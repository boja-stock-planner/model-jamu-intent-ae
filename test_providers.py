"""Provider order and the endpoint aliases promised in the Asah project plan."""
import os

os.environ["INTERNAL_API_KEY"] = "test-key-only-for-pytest"
os.environ["CLASSIFY_POLICY"] = "model_llm"
os.environ["LLM_FALLBACK_ENABLED"] = "false"

import pytest
from fastapi.testclient import TestClient

import llm_fallback
import main

GOOD = {"X-Internal-Key": "test-key-only-for-pytest"}


def test_default_order_is_glm_then_gemini_then_groq():
  assert [p.name for p in llm_fallback.PROVIDERS] == ["router-glm", "gemini", "groq"]


def test_gemini_reads_its_key_from_env_and_uses_googles_openai_endpoint():
  gemini = next(p for p in llm_fallback.PROVIDERS if p.name == "gemini")
  assert gemini.key_env == "GEMINI_API_KEY"
  assert gemini.base_url.startswith("https://generativelanguage.googleapis.com/")


@pytest.mark.parametrize("order, expected", [
  (None, ["router-glm", "gemini", "groq"]),
  ("", ["router-glm", "gemini", "groq"]),
  ("gemini,router-glm,groq", ["gemini", "router-glm", "groq"]),
  (" gemini , groq ", ["gemini", "groq"]),            # leaving one out switches it off
  ("groq", ["groq"]),
])
def test_order_can_be_set_by_env(order, expected):
  assert [p.name for p in llm_fallback.order_providers(order)] == expected


@pytest.mark.parametrize("bad", ["gemin", "gemini,gemini", "router-glm;groq", ",,"])
def test_a_wrong_order_fails_fast(bad):
  with pytest.raises(RuntimeError):
    llm_fallback.order_providers(bad)


def test_provider_without_key_is_skipped(monkeypatch):
  monkeypatch.delenv("GEMINI_API_KEY", raising=False)
  assert not next(p for p in llm_fallback.PROVIDERS if p.name == "gemini").has_key()


def test_gemini_model_can_be_changed_by_env(monkeypatch):
  monkeypatch.setenv("GEMINI_MODEL", "gemini-test-model")
  assert llm_fallback.default_gemini_model() == "gemini-test-model"
  monkeypatch.delenv("GEMINI_MODEL")
  assert llm_fallback.default_gemini_model() == "gemini-2.5-flash"


@pytest.mark.parametrize("alias, original", [("/intent", "/classify"), ("/parse-order", "/extract")])
def test_alias_requires_the_same_key(alias, original):
  client = TestClient(main.app)
  assert client.post(alias, json={}).status_code == client.post(original, json={}).status_code == 401


@pytest.mark.parametrize("alias, original", [("/intent", "/classify"), ("/parse-order", "/extract")])
def test_alias_rejects_bad_body_like_original(alias, original):
  client = TestClient(main.app)
  a = client.post(alias, json={}, headers=GOOD)
  b = client.post(original, json={}, headers=GOOD)
  assert a.status_code == b.status_code
  assert a.json() == b.json()


def test_aliases_are_hidden_from_swagger():
  paths = main.app.openapi()["paths"]
  assert "/intent" not in paths and "/parse-order" not in paths
