"""Mehrere Tool-Aufrufe in EINER Modellantwort müssen alle ausgeführt werden (wichtig beim Refactoring)."""
import json

import pytest

import chat_fakes


def test_all_native_calls_of_one_answer_run(tmp_path, monkeypatch):
    calls = [("patch_file", {"path": "a.py", "search_text": "eins", "new_content": "1"}),
             ("patch_file", {"path": "a.py", "search_text": "zwei", "new_content": "2"}),
             ("write_file", {"path": "b.py", "content": "neu\n"})]
    be, llm = chat_fakes.make_backend(tmp_path, monkeypatch, [calls])
    (tmp_path / "a.py").write_text("eins\nzwei\n", encoding="utf-8")
    chat_fakes.run_chat(be)
    assert (tmp_path / "a.py").read_text(encoding="utf-8") == "1\n2\n"
    assert (tmp_path / "b.py").read_text(encoding="utf-8") == "neu\n"
    # jeder Aufruf hat seine eigene Antwort an das Modell
    tool_messages = [m for m in llm.requests[1]["messages"] if m.get("role") == "tool"]
    assert len(tool_messages) == 3
    assert len({m["tool_call_id"] for m in tool_messages}) == 3


def test_identical_calls_run_only_once(tmp_path, monkeypatch):
    call = ("append_to_file", {"path": "a.txt", "content": "x\n"})
    be, llm = chat_fakes.make_backend(tmp_path, monkeypatch, [[call, call]])
    (tmp_path / "a.txt").write_text("", encoding="utf-8")
    chat_fakes.run_chat(be)
    assert (tmp_path / "a.txt").read_text(encoding="utf-8") == "x\n"
