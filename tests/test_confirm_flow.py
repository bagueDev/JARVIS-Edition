"""Rückfrage vor Aktionen im Chat: erst fragen mit Vorschau, nur nach ausdrücklichem Ja ausführen,
danach arbeitet das Modell weiter."""
import json

import pytest

import chat_fakes

YES = {"approved": True}
NO = {"approved": False}


def patch(old="eins", new="1", path="a.py"):
    return ("patch_file", {"path": path, "search_text": old, "new_content": new})


def write(path="b.py", content="neu\n"):
    return ("write_file", {"path": path, "content": content})


def setup(tmp_path, monkeypatch, rounds, confirm=True):
    be, llm = chat_fakes.make_backend(tmp_path, monkeypatch, rounds, confirm=confirm)
    (tmp_path / "a.py").write_text("eins\nzwei\n", encoding="utf-8")
    return be, llm


def read(tmp_path, name="a.py"):
    return (tmp_path / name).read_text(encoding="utf-8")


def tool_messages(llm, request_index):
    return [m["content"] for m in llm.requests[request_index]["messages"] if m.get("role") == "tool"]


def test_asks_with_diff_before_anything_changes(tmp_path, monkeypatch):
    be, llm = setup(tmp_path, monkeypatch, [[patch()]])
    seen = []

    def decide(request):
        seen.append(read(tmp_path))
        return YES

    history, requests = chat_fakes.run_chat(be, decide)
    assert seen == ["eins\nzwei\n"]
    request = requests[0]
    assert request["kind"] == "diff" and request["target"] == str(tmp_path / "a.py")
    assert "-eins\n+1\n" in request["detail"]
    assert read(tmp_path) == "1\nzwei\n"
    assert len(llm.requests) == 2, "das Modell arbeitet nach der Entscheidung weiter"
    assert "Gespeichert" in tool_messages(llm, 1)[0]
    assert "Fertig." in history[-1]["content"]


def test_rejection_reaches_the_model_and_nothing_changes(tmp_path, monkeypatch):
    be, llm = setup(tmp_path, monkeypatch, [[patch()]])
    history, _ = chat_fakes.run_chat(be, lambda r: {"approved": False, "note": "erst die Tests"})
    assert read(tmp_path) == "eins\nzwei\n"
    answer = tool_messages(llm, 1)[0]
    assert "abgelehnt" in answer and "erst die Tests" in answer
    assert "🛑 nicht ausgeführt" in history[-1]["content"]


@pytest.mark.parametrize("decision", [None, {}, {"approved": "true"}, {"approved": 1}])
def test_only_a_real_yes_executes(tmp_path, monkeypatch, decision):
    be, _ = setup(tmp_path, monkeypatch, [[patch()]])
    _, requests = chat_fakes.run_chat(be, (lambda r: decision) if decision is not None else None)
    assert len(requests) == 1
    assert read(tmp_path) == "eins\nzwei\n"


def test_later_rounds_ask_too_and_rejection_is_not_marked_untrusted(tmp_path, monkeypatch):
    rounds = [[("read_file", {"path": str(tmp_path / "a.py")})], [write()]]
    be, llm = setup(tmp_path, monkeypatch, rounds)
    _, requests = chat_fakes.run_chat(be, lambda r: NO)
    assert [r["tool"] for r in requests] == ["write_file"]
    assert not (tmp_path / "b.py").exists()
    assert tool_messages(llm, 2)[-1].startswith("🛑 Vom Benutzer abgelehnt")


def test_switch_off_does_not_ask(tmp_path, monkeypatch):
    be, _ = setup(tmp_path, monkeypatch, [[patch()]], confirm=False)
    _, requests = chat_fakes.run_chat(be)
    assert requests == [] and read(tmp_path) == "1\nzwei\n"


def test_node_asks_even_when_switch_is_off(tmp_path, monkeypatch):
    call = ("run_command", {"command": "node -e \"require('fs').writeFileSync('n.txt','x')\""})
    be, _ = setup(tmp_path, monkeypatch, [[call]], confirm=False)
    _, requests = chat_fakes.run_chat(be, lambda r: NO)
    assert requests[0]["title"] == "Befehl ausführen" and "writeFileSync" in requests[0]["detail"]
    assert not (tmp_path / "n.txt").exists()


def test_reading_commands_do_not_ask(tmp_path, monkeypatch):
    be, llm = setup(tmp_path, monkeypatch, [[("run_command", {"command": "cat a.py"})]])
    _, requests = chat_fakes.run_chat(be)
    assert requests == [] and "zwei" in tool_messages(llm, 1)[0]


def test_read_only_mode_rejects_without_asking(tmp_path, monkeypatch):
    be, llm = setup(tmp_path, monkeypatch, [[patch()]])
    be.tool_mode = "read_only"
    _, requests = chat_fakes.run_chat(be)
    assert requests == [] and "read-only" in tool_messages(llm, 1)[0]


def test_call_that_would_fail_goes_back_to_the_model_without_asking(tmp_path, monkeypatch):
    be, llm = setup(tmp_path, monkeypatch, [[patch(old="gibt es nicht")]])
    _, requests = chat_fakes.run_chat(be)
    assert requests == []
    assert "nicht in Datei gefunden" in tool_messages(llm, 1)[0]


def test_no_preview_outside_the_allowed_folder(tmp_path, monkeypatch):
    work = tmp_path / "work"
    work.mkdir()
    secret = tmp_path / "geheim.txt"
    secret.write_text("streng geheim", encoding="utf-8")
    be, llm = setup(tmp_path, monkeypatch, [[("delete_file", {"path": str(secret)})]])
    be.allowed_base = be.scan_root = str(work)
    _, requests = chat_fakes.run_chat(be, lambda r: YES)
    assert requests == [] and secret.exists()
    assert "streng geheim" not in tool_messages(llm, 1)[0]


def test_file_changed_while_waiting_is_not_overwritten(tmp_path, monkeypatch):
    be, llm = setup(tmp_path, monkeypatch, [[write("a.py")]])

    def decide(request):
        (tmp_path / "a.py").write_text("von Hand geändert\n", encoding="utf-8")
        return YES

    chat_fakes.run_chat(be, decide)
    assert read(tmp_path) == "von Hand geändert\n"
    assert "geändert" in tool_messages(llm, 1)[0]


def test_stop_while_waiting_executes_nothing(tmp_path, monkeypatch):
    be, _ = setup(tmp_path, monkeypatch, [[patch()]])
    gen = chat_fakes.start_chat(be)
    for item in gen:
        if len(item) > 4:
            break
    gen.close()
    assert read(tmp_path) == "eins\nzwei\n"


def test_allow_edits_covers_further_edits_but_not_delete_or_run(tmp_path, monkeypatch):
    rounds = [[patch()], [write()], [("delete_file", {"path": "b.py"})], [("run_python", {"code": "print(1)"})]]
    be, _ = setup(tmp_path, monkeypatch, rounds)
    _, requests = chat_fakes.run_chat(
        be, lambda r: {"approved": True, "allow_edits": True} if r["tool"] == "patch_file" else NO)
    assert [r["tool"] for r in requests] == ["patch_file", "delete_file", "run_python"]
    assert [r["can_allow_edits"] for r in requests] == [True, False, False]
    assert read(tmp_path, "b.py") == "neu\n"


def test_allow_edits_ends_with_the_task(tmp_path, monkeypatch):
    be, llm = setup(tmp_path, monkeypatch, [[patch()]])
    chat_fakes.run_chat(be, lambda r: {"approved": True, "allow_edits": True})
    llm.rounds = [[patch("zwei", "2")]]
    _, requests = chat_fakes.run_chat(be, lambda r: NO)
    assert len(requests) == 1


def test_allow_edits_never_covers_config_or_other_folders(tmp_path, monkeypatch):
    work = tmp_path / "work"
    work.mkdir()
    be, _ = setup(tmp_path, monkeypatch, [])
    be.allowed_base = be.scan_root = str(tmp_path)
    approvals = {"edits": True}
    assert not be._asks_first("write_file", {"path": "a.py"}, approvals)
    assert be._asks_first("write_file", {"path": "config.json", "content": "{}"}, approvals)
    (tmp_path / "link.json").symlink_to(tmp_path / "config.json")
    assert be._asks_first("patch_file", {"path": "link.json"}, approvals)
    be.allowed_base = be.scan_root = str(work)
    assert be._asks_first("write_file", {"path": str(tmp_path / "a.py")}, approvals)
    assert be._asks_first("write_file", {"path": "../a.py"}, approvals)


@pytest.mark.parametrize("tool,args", [
    ("write_file", {"path": "x.py", "content": "x"}), ("save_file", {"path": "x.py", "content": "x"}),
    ("download_file", {"filename": "x.py", "content": "x"}), ("create_directory", {"path": "d"}),
    ("create_diagram", {"diagram_type": "flowchart", "description": "a", "save_to": "d.mmd"}),
    ("delete_memory", {"key": "x"}), ("delete_skill", {"name": "x"}), ("clear_project_rag", {}),
    ("browser_click", {"selector": "a"}), ("auto_click", {}), ("browser_type", {"text": "x"}),
])
def test_writing_tools_need_confirmation_only_when_switched_on(tmp_path, monkeypatch, tool, args):
    be, _ = setup(tmp_path, monkeypatch, [])
    assert be._needs_confirm(tool, args)
    (tmp_path / "config.json").write_text(json.dumps({"confirm_tools": False}), encoding="utf-8")
    assert not be._needs_confirm(tool, args)


def test_diagram_without_file_does_not_ask(tmp_path, monkeypatch):
    be, _ = setup(tmp_path, monkeypatch, [])
    assert not be._needs_confirm("create_diagram", {"diagram_type": "flowchart", "description": "a"})


def test_preview_of_new_file_delete_and_long_content(tmp_path, monkeypatch):
    be, _ = setup(tmp_path, monkeypatch, [])
    new = be._preview_action("write_file", {"path": "neu.docx", "content": "Hallo"})
    assert "neue Datei" in new["title"] and "+Hallo" in new["detail"]
    gone = be._preview_action("delete_file", {"path": "a.py"})
    assert "löschen" in gone["title"] and "zwei" in gone["detail"] and "10 Bytes" in gone["detail"]
    long = be._preview_action("write_file", {"path": "lang.txt", "content": "x" * 200_000})
    assert len(long["detail"]) < be.PREVIEW_LIMIT + 200 and "gekürzt" in long["detail"]
    assert not (tmp_path / "neu.docx").exists() and not (tmp_path / "lang.txt").exists()
    assert read(tmp_path) == "eins\nzwei\n"


def test_status_lines_do_not_go_back_to_the_model(tmp_path, monkeypatch):
    be, llm = setup(tmp_path, monkeypatch, [[patch()]])
    history, _ = chat_fakes.run_chat(be, lambda r: YES)
    shown = history[-1]["content"]
    assert "_⏸️ patch_file: Bestätigung angefragt_" in shown
    assert be._strip_ui_markup(shown) == "Fertig."
