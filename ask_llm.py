"""Calls the LLM for /ask. Same providers and timeout as llm_fallback.py, but it tells the
caller WHY nothing came back: quota is not the same as slow, and the API answers differently.

Nothing here logs the question or the konteks (rule: chat text never goes in a log)."""
import logging
from dataclasses import dataclass

from openai import APITimeoutError, RateLimitError

from llm_fallback import PROVIDERS, make_client
from prompts import MAX_ANSWER_TOKENS

logger = logging.getLogger(__name__)


class AiError(Exception):
  """No provider gave a usable answer (and it was not clearly quota or timeout)."""


class AiQuotaError(AiError):
  """Every provider that was tried is out of quota."""


class AiTimeoutError(AiError):
  """A provider was too slow and none of the others answered."""


@dataclass(frozen=True)
class LlmAnswer:
  text: str
  model: str


def error_kind(error):
  if isinstance(error, RateLimitError):
    return "quota"
  if isinstance(error, APITimeoutError):
    return "timeout"
  return "other"


def call_llm(messages, providers=None, client_factory=make_client):
  providers = PROVIDERS if providers is None else providers
  failures = []

  for provider in providers:
    if not provider.has_key() or provider.is_paused():
      continue

    try:
      client = client_factory(provider)
      response = client.chat.completions.create(
        model=provider.model,
        messages=messages,
        max_tokens=MAX_ANSWER_TOKENS,
        **provider.extra_args,
      )
      text = response.choices[0].message.content
    except Exception as error:
      logger.warning("%s failed (%s), trying the next provider", provider.name, type(error).__name__)
      failures.append(error_kind(error))
      provider.pause()
      continue

    if text and text.strip():
      return LlmAnswer(text.strip(), provider.model)
    logger.warning("%s gave an empty answer, trying the next provider", provider.name)
    failures.append("other")

  if failures and all(kind == "quota" for kind in failures):
    raise AiQuotaError("all providers are out of quota")
  if "timeout" in failures:
    raise AiTimeoutError("a provider was too slow")
  raise AiError("no provider could answer")


def llm_disabled(messages):
  """Used when LLM_FALLBACK_ENABLED=false: /ask then always falls back to the template."""
  raise AiError("LLM is switched off")
