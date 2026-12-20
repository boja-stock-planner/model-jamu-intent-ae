import logging

import pytest

from telegram_bot import (BOT_BUSY_TEXT, HELP_TEXT, TOO_LONG_TEXT, ExpressError, TelegramConfig, handle_update,
                          parse_command)

ALLOWED = {111, 222}


class FakeExpress:
  def __init__(self, ringkas="Ringkasan hari ini.", tanya="Jawaban dari Express.", error=None):
    self.calls = []
    self._ringkas, self._tanya, self._error = ringkas, tanya, error

  def ringkas(self, chat_id):
    self.calls.append(("ringkas", chat_id))
    if self._error:
      raise self._error
    return self._ringkas

  def tanya(self, chat_id, pertanyaan):
    self.calls.append(("tanya", chat_id, pertanyaan))
    if self._error:
      raise self._error
    return self._tanya


def update(text, chat_id=111, kind="message"):
  return {"update_id": 1, kind: {"message_id": 5, "chat": {"id": chat_id, "type": "private"}, "text": text}}


def run(upd, express=None, allowed=ALLOWED):
  sent = []
  express = express or FakeExpress()
  handle_update(upd, allowed, express, lambda chat_id, text: sent.append((chat_id, text)))
  return sent, express


@pytest.mark.parametrize("text, expected", [
  ("/ringkas", ("ringkas", None)),
  ("/ringkas@BojaBot", ("ringkas", None)),
  ("/ringkas  ", ("ringkas", None)),
  ("/tanya stok jahe berapa", ("tanya", "stok jahe berapa")),
  ("/tanya@BojaBot stok jahe berapa", ("tanya", "stok jahe berapa")),
  ("/tanya   stok   jahe  ", ("tanya", "stok jahe")),
  ("/tanya", ("bantuan", None)),
  ("/tanya    ", ("bantuan", None)),
  ("/start", ("bantuan", None)),
  ("/bantuan", ("bantuan", None)),
  ("/hapussemua", ("bantuan", None)),
  ("halo", None),
  ("stok jahe berapa", None),
  ("", None),
  ("/tanyastok", ("bantuan", None)),
], ids=["ringkas", "ringkas_bot", "ringkas_space", "tanya", "tanya_bot", "tanya_spaces", "tanya_empty",
        "tanya_blank", "start", "bantuan", "unknown_command", "plain_text", "plain_question", "empty", "glued"])
def test_parse_command(text, expected):
  assert parse_command(text) == expected


def test_registered_chat_gets_the_ringkas_answer():
  sent, express = run(update("/ringkas"))
  assert sent == [(111, "Ringkasan hari ini.")]
  assert express.calls == [("ringkas", 111)]


def test_registered_chat_gets_the_tanya_answer_and_express_sees_the_chat_id():
  sent, express = run(update("/tanya stok jahe berapa", chat_id=222))
  assert sent == [(222, "Jawaban dari Express.")]
  assert express.calls == [("tanya", 222, "stok jahe berapa")]


def test_unregistered_chat_is_ignored_without_any_reply_or_express_call(caplog):
  with caplog.at_level(logging.INFO):
    sent, express = run(update("/tanya omzet rahasia", chat_id=999))
  assert sent == [] and express.calls == []
  assert "999" in caplog.text            # the chat id is logged (checklist), the text never
  assert "rahasia" not in caplog.text


@pytest.mark.parametrize("upd", [
  {"update_id": 1},
  {"update_id": 1, "message": {"chat": {"id": 111}}},                      # no text
  {"update_id": 1, "message": {"text": "/ringkas"}},                       # no chat
  {"update_id": 1, "message": {"chat": {}, "text": "/ringkas"}},
  {"update_id": 1, "message": "bukan objek"},
  {"update_id": 1, "message": {"chat": {"id": "111"}, "text": "/ringkas"}},   # id must be a number
  {"update_id": 1, "message": {"chat": {"id": True}, "text": "/ringkas"}},
  update("/ringkas", kind="edited_message"),                                # edits are not new questions
  update("/ringkas", kind="channel_post"),
], ids=["no_message", "no_text", "no_chat", "empty_chat", "string_message", "string_id", "bool_id",
        "edited", "channel"])
def test_odd_updates_are_ignored_not_crashes(upd):
  sent, express = run(upd)
  assert sent == [] and express.calls == []


def test_plain_text_gets_no_reply_in_a_registered_chat():
  assert run(update("halo"))[0] == []


def test_help_for_unknown_or_empty_commands():
  assert run(update("/tanya"))[0] == [(111, HELP_TEXT)]
  assert run(update("/start"))[0] == [(111, HELP_TEXT)]


def test_a_too_long_question_is_refused_without_calling_express():
  sent, express = run(update("/tanya " + "x" * 501))
  assert sent == [(111, TOO_LONG_TEXT)] and express.calls == []


def test_500_characters_is_still_fine():
  sent, express = run(update("/tanya " + "x" * 500))
  assert express.calls and sent[0][1] == "Jawaban dari Express."


def test_express_failure_gives_a_fixed_apology_that_leaks_nothing(caplog):
  with caplog.at_level(logging.DEBUG):
    sent, _ = run(update("/tanya stok rahasia"), express=FakeExpress(error=ExpressError("500 secret-host.internal")))
  assert sent == [(111, BOT_BUSY_TEXT)]
  assert "secret-host" not in sent[0][1]
  assert "rahasia" not in caplog.text and "secret-host" not in caplog.text


def test_empty_answer_from_express_is_not_sent_as_blank():
  sent, _ = run(update("/ringkas"), express=FakeExpress(ringkas="   "))
  assert sent == [(111, BOT_BUSY_TEXT)]


def test_a_long_answer_is_cut_to_the_telegram_limit():
  sent, _ = run(update("/ringkas"), express=FakeExpress(ringkas="a" * 5000))
  assert len(sent[0][1]) <= 4096


def test_config_parses_allowed_ids():
  config = TelegramConfig.from_env({
    "TELEGRAM_BOT_TOKEN": "t", "TELEGRAM_WEBHOOK_SECRET": "s", "TELEGRAM_ALLOWED_CHAT_IDS": " 111, 222 ,",
    "EXPRESS_BASE_URL": "https://express.example/", "EXPRESS_BOT_KEY": "k"})
  assert config.allowed_chat_ids == {111, 222}
  assert config.express_base_url == "https://express.example"


def test_config_is_none_when_nothing_is_set():
  assert TelegramConfig.from_env({}) is None


@pytest.mark.parametrize("missing", ["TELEGRAM_BOT_TOKEN", "TELEGRAM_WEBHOOK_SECRET", "TELEGRAM_ALLOWED_CHAT_IDS",
                                     "EXPRESS_BASE_URL", "EXPRESS_BOT_KEY"])
def test_partly_set_config_fails_fast(missing):
  env = {"TELEGRAM_BOT_TOKEN": "t", "TELEGRAM_WEBHOOK_SECRET": "s", "TELEGRAM_ALLOWED_CHAT_IDS": "111",
         "EXPRESS_BASE_URL": "https://express.example", "EXPRESS_BOT_KEY": "k"}
  del env[missing]
  with pytest.raises(ValueError):
    TelegramConfig.from_env(env)


@pytest.mark.parametrize("ids", ["abc", "111,abc", "", " , "])
def test_bad_chat_ids_fail_fast(ids):
  env = {"TELEGRAM_BOT_TOKEN": "t", "TELEGRAM_WEBHOOK_SECRET": "s", "TELEGRAM_ALLOWED_CHAT_IDS": ids,
         "EXPRESS_BASE_URL": "https://express.example", "EXPRESS_BOT_KEY": "k"}
  with pytest.raises(ValueError):
    TelegramConfig.from_env(env)
