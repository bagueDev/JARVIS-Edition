import json
import zipfile

import pytest

CHATGPT = [{
    "title": "Rezept", "conversation_id": "abc-1", "create_time": 1700000000, "current_node": "n3",
    "mapping": {
        "n1": {"parent": None, "message": {"author": {"role": "system"}, "content": {"parts": ["sys"]}}},
        "n2": {"parent": "n1", "message": {"author": {"role": "user"}, "content": {"parts": ["Wie koche ich Reis?"]}}},
        "n3": {"parent": "n2", "message": {"author": {"role": "assistant"}, "content": {"parts": ["Mit Wasser."]}}},
    }}]
CLAUDE = [{"uuid": "u-1", "name": "Code", "created_at": "2025-03-04T10:00:00Z",
           "chat_messages": [{"sender": "human", "text": "Hi"},
                             {"sender": "assistant", "text": "", "content": [{"type": "text", "text": "Hallo!"}]}]}]


def test_parse_chatgpt(be):
    provider, convs = be._parse_chat_export(CHATGPT)
    assert provider == "ChatGPT" and convs[0]["id"] == "abc-1"
    assert convs[0]["text"] == "User: Wie koche ich Reis?\n\nAssistant: Mit Wasser."
    assert "system" not in convs[0]["text"].lower().replace("assistant", "")


def test_parse_claude(be):
    provider, convs = be._parse_chat_export(CLAUDE)
    assert provider == "Claude" and convs[0]["date"] == "2025-03-04"
    assert convs[0]["text"] == "User: Hi\n\nAssistant: Hallo!"


def test_parse_cycle_does_not_hang(be):
    data = json.loads(json.dumps(CHATGPT))
    data[0]["mapping"]["n1"]["parent"] = "n3"
    _, convs = be._parse_chat_export(data)
    assert convs


@pytest.mark.parametrize("bad", [[], {}, "x", [1], [{"foo": 1}]])
def test_parse_unknown_format_raises(be, bad):
    with pytest.raises(ValueError):
        be._parse_chat_export(bad)


def test_load_json_and_zip(be, tmp_path):
    p = tmp_path / "conversations.json"
    p.write_text(json.dumps(CLAUDE))
    assert be._load_chat_export_json(str(p)) == CLAUDE
    z = tmp_path / "export.zip"
    with zipfile.ZipFile(z, "w") as zf:
        zf.writestr("sub/conversations.json", json.dumps(CHATGPT))
    assert be._load_chat_export_json(str(z)) == CHATGPT
    empty = tmp_path / "leer.zip"
    with zipfile.ZipFile(empty, "w") as zf:
        zf.writestr("andere.txt", "x")
    with pytest.raises(ValueError):
        be._load_chat_export_json(str(empty))


def test_start_import_bad_file_reports_error(be, tmp_path):
    p = tmp_path / "x.json"
    p.write_text("[]")
    assert be.start_chat_import(str(p)).startswith("❌")
