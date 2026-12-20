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


def test_gemini_is_first_provider_and_reads_key_from_env():
  first = llm_fallback.PROVIDERS[0]
  assert first.name == "gemini"
  assert first.key_env == "GEMINI_API_KEY"
  assert first.base_url.startswith("https://generativelanguage.googleapis.com/")


def test_old_providers_stay_as_fallback():
  names = [p.name for p in llm_fallback.PROVIDERS]
  assert names[1:] == ["router-glm", "groq"]


def test_provider_without_key_is_skipped(monkeypatch):
  monkeypatch.delenv("GEMINI_API_KEY", raising=False)
  assert not llm_fallback.PROVIDERS[0].has_key()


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
