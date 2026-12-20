import os

os.environ["INTERNAL_API_KEY"] = "test-key-only-for-pytest"
os.environ["CLASSIFY_POLICY"] = "model_llm"
os.environ["LLM_FALLBACK_ENABLED"] = "false"

import logging

import httpx
import pytest
from fastapi.testclient import TestClient

from main import app, get_telegram
from telegram_bot import BOT_BUSY_TEXT, ExpressClient, TelegramConfig, TelegramSender

client = TestClient(app)
SECRET = {"X-Telegram-Bot-Api-Secret-Token": "webhook-secret"}
CONFIG = TelegramConfig("123:BOT-TOKEN", "webhook-secret", frozenset({111}), "https://express.test", "bot-key")


def message(text, chat_id=111):
  return {"update_id": 1, "message": {"message_id": 1, "chat": {"id": chat_id}, "text": text}}


def install(express_handler):
  """Real ExpressClient and TelegramSender, with the network replaced by mock transports."""
  sent, express_calls = [], []

  def telegram_handler(request):
    sent.append(request)
    return httpx.Response(200, json={"ok": True})

  def wrapped(request):
    express_calls.append(request)
    return express_handler(request)

  express = ExpressClient(CONFIG, httpx.Client(transport=httpx.MockTransport(wrapped)))
  sender = TelegramSender(CONFIG, httpx.Client(transport=httpx.MockTransport(telegram_handler)))
  app.dependency_overrides[get_telegram] = lambda: (CONFIG, express, sender)
  return sent, express_calls


@pytest.fixture(autouse=True)
def reset():
  yield
  app.dependency_overrides.pop(get_telegram, None)


def test_bot_off_is_404():
  assert client.post("/telegram/webhook", json=message("/ringkas"), headers=SECRET).status_code == 404


@pytest.mark.parametrize("headers", [{}, {"X-Telegram-Bot-Api-Secret-Token": "salah"},
                                     {"X-Internal-Key": "test-key-only-for-pytest"}], ids=["none", "wrong", "internal_key"])
def test_wrong_or_missing_secret_is_401_and_nothing_happens(headers):
  sent, calls = install(lambda r: httpx.Response(200, json={}))
  assert client.post("/telegram/webhook", json=message("/ringkas"), headers=headers).status_code == 401
  assert sent == [] and calls == []


def test_tanya_goes_to_express_with_the_bot_key_and_the_answer_goes_back_to_telegram():
  sent, calls = install(lambda r: httpx.Response(200, json={"jawaban": "Stok jahe 300 sachet."}))
  response = client.post("/telegram/webhook", json=message("/tanya stok jahe berapa"), headers=SECRET)
  assert response.status_code == 200 and response.json() == {"ok": True}
  assert calls[0].url == "https://express.test/bot/tanya"
  assert calls[0].headers["X-Bot-Key"] == "bot-key" and calls[0].headers["X-Telegram-Chat-Id"] == "111"
  assert "Authorization" not in calls[0].headers and "Cookie" not in calls[0].headers
  assert httpx.Request("POST", "http://x", content=calls[0].content).content == b'{"pertanyaan":"stok jahe berapa"}'
  assert sent[0].url == "https://api.telegram.org/bot123:BOT-TOKEN/sendMessage"
  assert b"Stok jahe 300 sachet." in sent[0].content and b'"chat_id":111' in sent[0].content.replace(b" ", b"")


def test_ringkas_uses_get():
  sent, calls = install(lambda r: httpx.Response(200, json={"ringkasan": "Hari ini 2 pesanan."}))
  client.post("/telegram/webhook", json=message("/ringkas"), headers=SECRET)
  assert calls[0].method == "GET" and calls[0].url == "https://express.test/bot/ringkas"
  assert b"Hari ini 2 pesanan." in sent[0].content


def test_unregistered_chat_gets_200_and_silence():
  sent, calls = install(lambda r: httpx.Response(200, json={"jawaban": "x"}))
  response = client.post("/telegram/webhook", json=message("/tanya omzet", chat_id=999), headers=SECRET)
  assert response.status_code == 200 and sent == [] and calls == []


@pytest.mark.parametrize("express_response", [
  httpx.Response(500, json={"error": "boom"}),
  httpx.Response(200, text="bukan json"),
  httpx.Response(200, json={"jawaban": ""}),
  httpx.Response(200, json={}),
], ids=["http_500", "not_json", "empty", "missing_key"])
def test_express_trouble_gives_the_fixed_apology_and_still_200(express_response):
  sent, _ = install(lambda r: express_response)
  response = client.post("/telegram/webhook", json=message("/tanya stok jahe"), headers=SECRET)
  assert response.status_code == 200
  assert BOT_BUSY_TEXT.encode() in sent[0].content


def test_express_unreachable_gives_the_fixed_apology():
  def unreachable(request):
    raise httpx.ConnectError("secret-host.internal refused")

  sent, _ = install(unreachable)
  client.post("/telegram/webhook", json=message("/tanya stok jahe"), headers=SECRET)
  assert BOT_BUSY_TEXT.encode() in sent[0].content and b"secret-host" not in sent[0].content


def test_telegram_failure_does_not_break_the_webhook(caplog):
  _, _ = install(lambda r: httpx.Response(200, json={"jawaban": "ok"}))
  failing = TelegramSender(CONFIG, httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(502))))
  express = ExpressClient(CONFIG, httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json={"jawaban": "ok"}))))
  app.dependency_overrides[get_telegram] = lambda: (CONFIG, express, failing)
  with caplog.at_level(logging.DEBUG):
    response = client.post("/telegram/webhook", json=message("/tanya x"), headers=SECRET)
  assert response.status_code == 200
  assert "BOT-TOKEN" not in caplog.text


def test_the_bot_token_and_the_question_never_reach_the_log(caplog):
  install(lambda r: httpx.Response(200, json={"jawaban": "Jawaban."}))
  with caplog.at_level(logging.DEBUG):
    client.post("/telegram/webhook", json=message("/tanya pertanyaan rahasia sekali"), headers=SECRET)
  assert "BOT-TOKEN" not in caplog.text and "rahasia" not in caplog.text


def test_garbage_body_is_422_not_500():
  install(lambda r: httpx.Response(200, json={}))
  assert client.post("/telegram/webhook", content=b"bukan json", headers={**SECRET, "Content-Type": "application/json"}).status_code == 422
  assert client.post("/telegram/webhook", json=[1, 2], headers=SECRET).status_code == 422
