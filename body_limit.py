import json


class BodyTooLarge(Exception):
  pass


class BodyLimitMiddleware:
  """Refuses a request body bigger than max_bytes with 413, before FastAPI reads it all.

  Two checks: the Content-Length header (cheap, rejects at once) and a running count while
  the body streams in (a client can send no header, or a wrong one). Pure ASGI on purpose:
  the usual BaseHTTPMiddleware would have to read the whole body first.
  """

  def __init__(self, app, max_bytes):
    self.app = app
    self.max_bytes = max_bytes

  async def __call__(self, scope, receive, send):
    if scope["type"] != "http":
      await self.app(scope, receive, send)
      return

    headers = dict(scope.get("headers") or [])
    declared = headers.get(b"content-length", b"")
    if declared.isdigit() and int(declared) > self.max_bytes:
      await self.too_large(send)
      return

    received = 0
    response_started = False

    async def limited_receive():
      nonlocal received
      message = await receive()
      if message["type"] == "http.request":
        received += len(message.get("body", b""))
        if received > self.max_bytes:
          raise BodyTooLarge()
      return message

    async def tracking_send(message):
      nonlocal response_started
      if message["type"] == "http.response.start":
        response_started = True
      await send(message)

    try:
      await self.app(scope, limited_receive, tracking_send)
    except BodyTooLarge:
      if response_started:
        raise  # too late to change the status, let the server close the connection
      await self.too_large(send)

  async def too_large(self, send):
    body = json.dumps({"error": {"code": "PAYLOAD_TOO_LARGE"}}).encode()
    await send({"type": "http.response.start", "status": 413,
                "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())]})
    await send({"type": "http.response.body", "body": body})
