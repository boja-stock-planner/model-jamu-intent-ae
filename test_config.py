import os
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent


def run_import_with_env(extra_env, code="import main"):
  # A separate Python process keeps the bad config away from the other tests
  env = {**os.environ, "INTERNAL_API_KEY": "test-key-only-for-pytest", **extra_env}
  return subprocess.run(
    [sys.executable, "-c", code],
    cwd=PROJECT_ROOT,
    env=env,
    capture_output=True,
    text=True,
  )


def test_invalid_classify_policy_stops_the_server_from_starting():
  result = run_import_with_env({"CLASSIFY_POLICY": "ngawur"})
  assert result.returncode != 0
  assert "CLASSIFY_POLICY 'ngawur' is not valid" in result.stderr


def test_valid_classify_policy_starts_fine():
  result = run_import_with_env({"CLASSIFY_POLICY": "document", "LLM_FALLBACK_ENABLED": "false"})
  assert result.returncode == 0


def test_invalid_app_env_stops_the_server_from_starting():
  result = run_import_with_env({"APP_ENV": "produksi"})
  assert result.returncode != 0
  assert "APP_ENV 'produksi' is not valid" in result.stderr


def test_production_has_no_swagger_and_no_openapi_file():
  code = "import main; print(main.app.docs_url, main.app.redoc_url, main.app.openapi_url)"
  result = run_import_with_env({"APP_ENV": "production", "LLM_FALLBACK_ENABLED": "false"}, code)
  assert result.returncode == 0
  assert result.stdout.split() == ["None", "None", "None"]


def test_development_keeps_swagger():
  code = "import main; print(main.app.docs_url, main.app.openapi_url)"
  result = run_import_with_env({"APP_ENV": "development", "LLM_FALLBACK_ENABLED": "false"}, code)
  assert result.stdout.split() == ["/docs", "/openapi.json"]


def test_missing_app_env_means_development():
  code = "import main; print(main.app.docs_url)"
  env = {k: v for k, v in os.environ.items() if k != "APP_ENV"}
  result = subprocess.run([sys.executable, "-c", code], cwd=PROJECT_ROOT, capture_output=True, text=True,
                          env={**env, "INTERNAL_API_KEY": "test-key-only-for-pytest", "LLM_FALLBACK_ENABLED": "false"})
  assert result.stdout.split() == ["/docs"]


def test_a_recipe_in_the_guide_folder_stops_the_server_from_starting(tmp_path):
  (tmp_path / "a.md").write_text("---\njudul: Resep jamu\njenis: sop\n---\nJahe 5 kg.\n", encoding="utf-8")
  result = run_import_with_env({"GUIDE_DIR": str(tmp_path), "LLM_FALLBACK_ENABLED": "false"})
  assert result.returncode != 0
  assert "Guide documents are not valid" in result.stderr


def test_an_empty_guide_folder_stops_the_server_from_starting(tmp_path):
  result = run_import_with_env({"GUIDE_DIR": str(tmp_path), "LLM_FALLBACK_ENABLED": "false"})
  assert result.returncode != 0
  assert "no .md guide files" in result.stderr


def test_a_half_configured_telegram_bot_stops_the_server_from_starting():
  result = run_import_with_env({"TELEGRAM_BOT_TOKEN": "t", "LLM_FALLBACK_ENABLED": "false"})
  assert result.returncode != 0
  assert "half configured" in result.stderr


def test_a_fully_configured_telegram_bot_starts_fine():
  result = run_import_with_env({
    "TELEGRAM_BOT_TOKEN": "t", "TELEGRAM_WEBHOOK_SECRET": "s", "TELEGRAM_ALLOWED_CHAT_IDS": "111",
    "EXPRESS_BASE_URL": "https://express.example", "EXPRESS_BOT_KEY": "k", "LLM_FALLBACK_ENABLED": "false"})
  assert result.returncode == 0
