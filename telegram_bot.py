import logging
import re
from dataclasses import dataclass

import httpx

# Telegram bot (Tahap N, MS3). It only relays: Express answers (it owns the data, the AI call
# and ai_riwayat), the bot just carries text between Telegram and Express. Rules from the
# checklist: only registered chat ids get a reply, the webhook secret is checked in main.py,
# the bot calls Express with its own key, nothing is sent on a schedule, and message text and
# Express error details never go to a log or back to the chat.

logger = logging.getLogger(__name__)
# httpx logs every request URL at INFO, and Telegram's URL contains the bot token
logging.getLogger("httpx").setLevel(logging.WARNING)

MAX_QUESTION_CHARS = 500          # same limit as /classify and Express
TELEGRAM_MESSAGE_LIMIT = 4096
HELP_TEXT = ("Perintah yang tersedia:\n"
             "/ringkas - ringkasan hari ini dan besok\n"
             "/tanya <pertanyaan> - tanya soal perkiraan, gudang, produksi, atau penjualan")
TOO_LONG_TEXT = f"Pertanyaannya terlalu panjang. Maksimal {MAX_QUESTION_CHARS} huruf."
BOT_BUSY_TEXT = "Maaf, layanan sedang bermasalah. Coba lagi sebentar lagi."

COMMAND_PATTERN = re.compile(r"^/(\w+)(?:@\w+)?(?:\s+(.*))?$", re.DOTALL)
CONFIG_NAMES = ("TELEGRAM_BOT_TOKEN", "TELEGRAM_WEBHOOK_SECRET", "TELEGRAM_ALLOWED_CHAT_IDS",
                "EXPRESS_BASE_URL", "EXPRESS_BOT_KEY")


class ExpressError(Exception):
  """Express did not give a usable answer. The message is for developers and is never shown or logged with chat text."""


@dataclass(frozen=True)
class TelegramConfig:
  bot_token: str
  webhook_secret: str
  allowed_chat_ids: frozenset
  express_base_url: str
  express_bot_key: str

  @classmethod
  def from_env(cls, env):
    """None when the bot is not configured at all. All five values or none: a half-set bot is a mistake."""
    values = {name: (env.get(name) or "").strip() for name in CONFIG_NAMES}
    if not any(env.get(name) for name in CONFIG_NAMES):
      return None
    missing = [name for name, value in values.items() if not value]
    if missing:
      raise ValueError("Telegram bot is half configured, missing: " + ", ".join(missing))
    try:
      ids = {int(part) for part in values["TELEGRAM_ALLOWED_CHAT_IDS"].split(",") if part.strip()}
    except ValueError as error:
      raise ValueError("TELEGRAM_ALLOWED_CHAT_IDS must be numbers separated by commas") from error
    if not ids:
      raise ValueError("TELEGRAM_ALLOWED_CHAT_IDS has no chat id")
    return cls(values["TELEGRAM_BOT_TOKEN"], values["TELEGRAM_WEBHOOK_SECRET"], frozenset(ids),
               values["EXPRESS_BASE_URL"].rstrip("/"), values["EXPRESS_BOT_KEY"])


def parse_command(text):
  """("ringkas", None) | ("tanya", question) | ("bantuan", None) | None for text that is not a command."""
  match = COMMAND_PATTERN.match(text.strip())
  if not match:
    return None
  name, rest = match.group(1).lower(), " ".join((match.group(2) or "").split())
  if name == "ringkas":
    return ("ringkas", None)
  if name == "tanya" and rest:
    return ("tanya", rest)
  return ("bantuan", None)


def read_message(update):
  """(chat_id, text) from a normal new message, else None. Edits, channel posts and odd shapes are skipped."""
  message = update.get("message") if isinstance(update, dict) else None
  if not isinstance(message, dict) or not isinstance(message.get("text"), str):
    return None
  chat = message.get("chat")
  chat_id = chat.get("id") if isinstance(chat, dict) else None
  if not isinstance(chat_id, int) or isinstance(chat_id, bool):
    return None
  return chat_id, message["text"]


def handle_update(update, allowed_chat_ids, express, send):
  """Handle one Telegram update. send(chat_id, text) sends the reply. Returns nothing."""
  read = read_message(update)
  if read is None:
    return
  chat_id, text = read
  if chat_id not in allowed_chat_ids:
    logger.warning("ignored a message from unregistered chat_id=%s", chat_id)   # the id only, never the text
    return

  command = parse_command(text)
  if command is None:
    return
  kind, question = command
  if kind == "bantuan":
    send(chat_id, HELP_TEXT)
    return
  if kind == "tanya" and len(question) > MAX_QUESTION_CHARS:
    send(chat_id, TOO_LONG_TEXT)
    return

  try:
    answer = express.ringkas(chat_id) if kind == "ringkas" else express.tanya(chat_id, question)
  except ExpressError:
    logger.warning("express call failed for command=%s", kind)
    send(chat_id, BOT_BUSY_TEXT)
    return
  if not answer or not answer.strip():
    send(chat_id, BOT_BUSY_TEXT)
    return
  send(chat_id, answer.strip()[:TELEGRAM_MESSAGE_LIMIT])


class ExpressClient:
  """Calls Express with the bot's own key (not an admin cookie). Paths follow FS: EXPRESS_BASE_URL ends in /api/v1."""

  def __init__(self, config, client=None):
    self.config = config
    self.client = client or httpx.Client(timeout=15)

  def headers(self, chat_id):
    return {"X-Bot-Key": self.config.express_bot_key, "X-Telegram-Chat-Id": str(chat_id)}

  def call(self, method, path, chat_id, **kwargs):
    try:
      response = self.client.request(method, self.config.express_base_url + path,
                                     headers=self.headers(chat_id), **kwargs)
      response.raise_for_status()
      body = response.json()
      # Express wraps every success body as { "data": {...} }
      return body["data"] if isinstance(body, dict) and isinstance(body.get("data"), dict) else body
    except (httpx.HTTPError, ValueError) as error:
      # Only the type: the message of an httpx error can hold the URL
      raise ExpressError(type(error).__name__) from None

  def ringkas(self, chat_id):
    return self.call("GET", "/bot/ringkas", chat_id).get("ringkasan")

  def tanya(self, chat_id, pertanyaan):
    return self.call("POST", "/bot/tanya", chat_id, json={"pertanyaan": pertanyaan}).get("jawaban")


class TelegramSender:
  """Sends a reply with sendMessage. The token is part of Telegram's URL, so it is never logged."""

  def __init__(self, config, client=None):
    self.config = config
    self.client = client or httpx.Client(timeout=10)

  def __call__(self, chat_id, text):
    try:
      self.client.post(f"https://api.telegram.org/bot{self.config.bot_token}/sendMessage",
                       json={"chat_id": chat_id, "text": text}).raise_for_status()
    except httpx.HTTPError as error:
      logger.warning("telegram sendMessage failed: %s", type(error).__name__)
