import httpx
import pytest
from openai import APITimeoutError, RateLimitError

from ask_llm import AiError, AiQuotaError, AiTimeoutError, LlmAnswer, call_llm, llm_disabled
from llm_fallback import Provider

REQUEST = httpx.Request("POST", "http://example.invalid/v1/chat/completions")
MESSAGES = [{"role": "user", "content": "halo"}]


def quota_error():
  return RateLimitError("limit", response=httpx.Response(429, request=REQUEST), body=None)


def timeout_error():
  return APITimeoutError(request=REQUEST)


class FakeCompletions:
  def __init__(self, outcome):
    self.outcome = outcome
    self.calls = 0

  def create(self, **kwargs):
    self.calls += 1
    if isinstance(self.outcome, Exception):
      raise self.outcome
    message = type("Message", (), {"content": self.outcome})()
    return type("Response", (), {"choices": [type("Choice", (), {"message": message})()]})()


def make_factory(outcomes):
  """outcomes: provider name -> text or exception. Returns the factory and the fake clients."""
  clients = {}

  def factory(provider):
    clients[provider.name] = type("Client", (), {})()
    clients[provider.name].chat = type("Chat", (), {})()
    clients[provider.name].chat.completions = FakeCompletions(outcomes[provider.name])
    return clients[provider.name]
  return factory, clients


@pytest.fixture
def providers(monkeypatch):
  monkeypatch.setenv("TEST_KEY_A", "x")
  monkeypatch.setenv("TEST_KEY_B", "x")
  return [
    Provider(name="a", base_url="http://a", model="model-a", key_env="TEST_KEY_A"),
    Provider(name="b", base_url="http://b", model="model-b", key_env="TEST_KEY_B"),
  ]


def test_first_provider_answers(providers):
  factory, clients = make_factory({"a": " Halo dari A ", "b": "Halo dari B"})
  assert call_llm(MESSAGES, providers, factory) == LlmAnswer("Halo dari A", "model-a")
  assert "b" not in clients


def test_quota_on_first_provider_falls_to_the_second(providers):
  factory, _ = make_factory({"a": quota_error(), "b": "Halo dari B"})
  assert call_llm(MESSAGES, providers, factory) == LlmAnswer("Halo dari B", "model-b")


def test_all_providers_out_of_quota_raises_quota(providers):
  factory, _ = make_factory({"a": quota_error(), "b": quota_error()})
  with pytest.raises(AiQuotaError):
    call_llm(MESSAGES, providers, factory)


def test_slow_provider_raises_timeout(providers):
  factory, _ = make_factory({"a": timeout_error(), "b": timeout_error()})
  with pytest.raises(AiTimeoutError):
    call_llm(MESSAGES, providers, factory)


def test_quota_then_timeout_is_a_timeout(providers):
  factory, _ = make_factory({"a": quota_error(), "b": timeout_error()})
  with pytest.raises(AiTimeoutError):
    call_llm(MESSAGES, providers, factory)


def test_other_errors_raise_a_plain_ai_error(providers):
  factory, _ = make_factory({"a": RuntimeError("boom"), "b": ValueError("boom")})
  with pytest.raises(AiError) as caught:
    call_llm(MESSAGES, providers, factory)
  assert type(caught.value) is AiError


def test_empty_answer_moves_on_to_the_next_provider(providers):
  factory, _ = make_factory({"a": "   ", "b": "Halo dari B"})
  assert call_llm(MESSAGES, providers, factory).text == "Halo dari B"


def test_provider_without_key_is_skipped_and_nothing_usable_is_an_error(providers, monkeypatch):
  monkeypatch.delenv("TEST_KEY_A")
  monkeypatch.delenv("TEST_KEY_B")
  factory, clients = make_factory({"a": "x", "b": "x"})
  with pytest.raises(AiError):
    call_llm(MESSAGES, providers, factory)
  assert clients == {}


def test_failed_provider_is_paused_so_the_next_request_skips_it(providers):
  factory, clients = make_factory({"a": timeout_error(), "b": "Halo dari B"})
  call_llm(MESSAGES, providers, factory)
  call_llm(MESSAGES, providers, factory)
  assert clients["a"].chat.completions.calls == 1


def test_disabled_llm_raises_ai_error():
  with pytest.raises(AiError):
    llm_disabled(MESSAGES)
