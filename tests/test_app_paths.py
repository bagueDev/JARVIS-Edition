"""Einstellungen und Daten: aus dem Quellcode im Programmordner, im App-Modus in eigenen Ordnern."""
import json
import os
import subprocess
import sys

from conftest import ROOT

import app_paths

PROBE = """
import json, sys
sys.path.insert(0, sys.argv[1])
import app_paths, backend, server, stt
be = server.backend
print(json.dumps({
    "app_mode": app_paths.APP_MODE,
    "config": [server._CONFIG_PATH, be._config_file],
    "data": [backend.CHAT_DIR, be.chroma_path, stt.MODEL_DIR, server.LLAMA_LOG, backend.SECURITY_LOG,
             be.default_model_dir, be.allowed_base],
}))
"""


def test_source_mode_keeps_everything_in_the_program_folder():
    assert not app_paths.APP_MODE          # die Tests laufen aus dem Quellcode
    assert app_paths.CONFIG_DIR == app_paths.DATA_DIR == ROOT


def test_app_mode_uses_own_folders(tmp_path):
    home, data = tmp_path / "config", tmp_path / "data"
    env = {k: v for k, v in os.environ.items() if not k.startswith("JARVIS_")}
    env.update(JARVIS_HOME=str(home), JARVIS_DATA=str(data), HOME=str(tmp_path))
    out = subprocess.run([sys.executable, "-B", "-c", PROBE, ROOT], cwd=tmp_path, env=env,
                         capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr[-2000:]
    paths = json.loads(out.stdout.strip().splitlines()[-1])
    assert paths["app_mode"]
    assert paths["config"] == [str(home / "config.json")] * 2
    for path in paths["data"]:
        assert path.startswith(str(data) + os.sep), path
    assert (data / "arbeit").is_dir()      # eigener Arbeitsordner statt des Programmordners
