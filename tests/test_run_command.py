"""run_command: Pfadprüfung, node-Bestätigung und Tool-Erkennung. Gestartet wird kein echtes Programm."""
import json
import re
import subprocess

import pytest

import backend


@pytest.fixture
def cmd(tmp_path, monkeypatch):
    allowed = tmp_path / "erlaubt"
    allowed.mkdir()
    (allowed / "a.txt").write_text("x")
    (allowed / "raus").symlink_to(tmp_path)
    be = backend.LLMBackend.__new__(backend.LLMBackend)
    be.allowed_base = str(allowed)
    be.tool_mode = "edit"
    be.scan_root = ""
    be._pending_confirms = {}
    be._config_file = str(tmp_path / "config.json")
    started = []

    def fake_run(argv, **kwargs):
        started.append(argv)
        return subprocess.CompletedProcess(argv, 0, "ok", "")

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr(backend, "log_security_event", lambda *a, **k: None)

    def run(command, **extra):
        return be.execute_tool("run_command", {"command": command, **extra})

    run.be, run.started, run.allowed, run.outside = be, started, allowed, tmp_path
    return run


@pytest.mark.parametrize("command", [
    "ls", "ls -la", "ls -la .", "cat a.txt", "cat -n -- a.txt", "mkdir -p neu/unter",
    "rm a.txt", "rm -r neu", 'cat "mit leerzeichen.txt"',
    "ffmpeg -i a.txt -vf scale=1280:-1 -r 30000/1001 out.mp4",
    "ffmpeg -i a.txt -vf drawtext=fontfile=/usr/share/fonts/truetype/x.ttf:text=hi out.mp4",
    "ffmpeg -i a.txt -f null /dev/null",
])
def test_allowed(cmd, command):
    assert cmd(command).startswith("✅"), command
    assert cmd.started


@pytest.mark.parametrize("command", [
    "cat /etc/hostname", "ls /", "ls -la ..", "cat ../config.json", "cat ~/.bashrc",
    "cat raus/config.json", "rm /tmp/irgendwas", "rm -rf ../erlaubt", "rm -rf .", "mkdir ../neu",
    "ls -la | grep a", "cat a.txt > b.txt",
    "lsblk", "catfish", "rmdir x", "/bin/ls", "bash -c ls",
    "ffmpeg -i /etc/hostname out.mp4", "ffmpeg -i a.txt ../out.mp4",
    "ffmpeg -i file:/etc/hostname out.mp4", "ffmpeg -i concat:/etc/hostname|a.txt out.mp4",
    "ffmpeg -i https://example.org/x.mp4 out.mp4", "ffmpeg -i a.txt -f mpegts tcp://1.2.3.4:9",
    "ffmpeg -f lavfi -i movie=/etc/hostname out.mp4", "ffmpeg -f concat -safe 0 -i a.txt out.mp4",
])
def test_blocked(cmd, command):
    assert cmd(command).startswith("❌"), command
    assert not cmd.started, command


def test_workdir_outside_blocked(cmd):
    assert cmd("ls", workdir=str(cmd.outside)).startswith("❌")
    assert not cmd.started


def test_read_only(cmd):
    cmd.be.tool_mode = "read_only"
    assert cmd("ls -la").startswith("✅")
    for command in ("rm a.txt", "mkdir x", "node -e 1", "ffmpeg -i a.txt b.mp4"):
        assert cmd(command).startswith("❌"), command
    assert len(cmd.started) == 1


@pytest.mark.parametrize("command", ["node -e 1", "  node x.js", "n'o'de -e 1", '"node" -v'])
def test_node_needs_confirm(cmd, command):
    answer = cmd(command)
    assert "Bestätigung erforderlich" in answer
    assert not cmd.started
    pid = re.search(r"/confirm (\w+)", answer).group(1)
    # Das Modell selbst darf nicht bestätigen
    assert cmd.be.execute_tool("__confirm__", {"id": pid}).startswith("❌")
    assert not cmd.started
    cmd.be.execute_tool("__confirm__", {"id": pid}, _from_user=True)
    assert cmd.started[0][0] == "node"


class _Resp:
    def __init__(self, data, status=200):
        self.status_code, self._data = status, data
        self.text = json.dumps(data)

    def json(self):
        return self._data


@pytest.mark.parametrize("model,props,expected", [
    ("Nemotron.gguf", {"chat_template_caps": {"supports_tools": True}}, True),
    ("qwen.gguf", {"chat_template_caps": {"supports_tools": False}}, False),
    ("qwen.gguf", {}, True),           # Server ohne Angabe: Name entscheidet
    ("Nemotron.gguf", {}, False),
    ("gemma.gguf", None, True),        # Server nicht erreichbar
])
def test_tool_detection(monkeypatch, model, props, expected):
    be = backend.LLMBackend.__new__(backend.LLMBackend)
    be.llama_server_url, be.llama_model_name = "http://127.0.0.1:1", model

    def fake_get(url, timeout):
        if props is None:
            raise backend.requests.ConnectionError()
        return _Resp(props)

    monkeypatch.setattr(backend.requests, "get", fake_get)
    assert be._model_supports_tools() is expected


def test_500_with_tools_retries_without(monkeypatch):
    be = backend.LLMBackend.__new__(backend.LLMBackend)
    sent = []

    def fake_post(url, json, stream, timeout):
        sent.append("tools" in json)
        return _Resp({}, 500 if "tools" in json else 200)

    monkeypatch.setattr(backend.requests, "post", fake_post)
    payload = {"tools": [{}], "tool_choice": "auto"}
    assert be._post_chat("http://x", payload, [], 100).status_code == 200
    assert sent == [True, False]
