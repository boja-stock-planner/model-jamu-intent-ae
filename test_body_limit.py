import asyncio

from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from body_limit import BodyLimitMiddleware

LIMIT = 100


def make_client():
  app = FastAPI()
  app.add_middleware(BodyLimitMiddleware, max_bytes=LIMIT)

  @app.post("/echo")
  async def echo(request: Request):
    return {"size": len(await request.body())}

  @app.get("/ping")
  def ping():
    return {"ok": True}

  return TestClient(app)


def test_small_body_passes():
  assert make_client().post("/echo", content=b"x" * 10).json() == {"size": 10}


def test_body_of_exactly_the_limit_passes():
  assert make_client().post("/echo", content=b"x" * LIMIT).json() == {"size": LIMIT}


def test_one_byte_over_is_413():
  response = make_client().post("/echo", content=b"x" * (LIMIT + 1))
  assert response.status_code == 413
  assert response.json() == {"error": {"code": "PAYLOAD_TOO_LARGE"}}


def test_a_body_without_content_length_is_counted_while_it_streams():
  def chunks():
    for _ in range(5):
      yield b"x" * 40   # 200 bytes in total, sent in pieces, no Content-Length

  response = make_client().post("/echo", content=chunks())
  assert response.status_code == 413
  assert response.json() == {"error": {"code": "PAYLOAD_TOO_LARGE"}}


def test_a_streamed_body_under_the_limit_passes():
  def chunks():
    for _ in range(3):
      yield b"x" * 30

  assert make_client().post("/echo", content=chunks()).json() == {"size": 90}


def test_requests_without_a_body_are_not_affected():
  assert make_client().get("/ping").json() == {"ok": True}


def run_asgi(middleware, scope):
  async def go():
    await middleware(scope, None, None)
  asyncio.run(go())


def test_a_non_numeric_content_length_is_ignored_by_the_limit():
  reached = []

  async def inner(scope, receive, send):
    reached.append(True)

  run_asgi(BodyLimitMiddleware(inner, max_bytes=LIMIT), {"type": "http", "headers": [(b"content-length", b"abc")]})
  assert reached == [True]


def test_non_http_scopes_pass_straight_through():
  reached = []

  async def inner(scope, receive, send):
    reached.append(scope["type"])

  run_asgi(BodyLimitMiddleware(inner, max_bytes=LIMIT), {"type": "lifespan"})
  assert reached == ["lifespan"]
