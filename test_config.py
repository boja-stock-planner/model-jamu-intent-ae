import os
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent


def run_import_with_env(extra_env):
  # A separate Python process keeps the bad config away from the other tests
  env = {**os.environ, "INTERNAL_API_KEY": "test-key-only-for-pytest", **extra_env}
  return subprocess.run(
    [sys.executable, "-c", "import scratch_api"],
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