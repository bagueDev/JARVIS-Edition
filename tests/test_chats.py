import os

H = [{"role": "user", "content": "Hallo Jarvis, wie geht es dir heute?"},
     {"role": "assistant", "content": "Gut."}]


def test_save_load_roundtrip_and_title(be):
    be._save_chat_to_disk(H, "a", "")
    assert be.list_chats() == ["a.json"]
    assert [m["role"] for m in be.load_chat("a.json")] == ["user", "assistant"]
    meta = be.list_chats_meta()[0]
    assert meta["title"].startswith("Hallo Jarvis")


def test_rename_survives_resave(be):
    be._save_chat_to_disk(H, "a.json", "")
    assert be.rename_chat("a.json", "  Mein   Titel ") is True
    be._save_chat_to_disk(H + [{"role": "user", "content": "mehr"}], "a.json", "")
    assert be.list_chats_meta()[0]["title"] == "Mein Titel"


def test_rename_rejects_empty_and_missing(be):
    be._save_chat_to_disk(H, "a.json", "")
    assert be.rename_chat("a.json", "   ") is False
    assert be.rename_chat("gibts-nicht.json", "x") is False


def test_delete(be):
    be._save_chat_to_disk(H, "a.json", "")
    be._save_chat_to_disk(H, "b.json", "")
    assert sorted(be.delete_chat("a.json")) == ["b.json"]


def test_traversal_protected(be, tmp_path):
    outside = tmp_path / "geheim.json"
    outside.write_text('{"messages": [{"role": "user", "content": "x"}]}')
    assert be.load_chat("../geheim.json") == []
    be.delete_chat("../geheim.json")
    assert outside.exists()
    be._save_chat_to_disk(H, "../../evil", "")
    assert not (tmp_path / "evil.json").exists()
    assert "evil.json" in be.list_chats()


def test_load_missing_or_broken(be):
    assert be.load_chat("") == [] and be.load_chat("nix.json") == []
    with open(be._chat_path("kaputt.json"), "w") as f:
        f.write("{kein json")
    assert be.load_chat("kaputt.json") == []


def test_title_from_list_content_and_empty(be):
    t = be._generate_chat_title([{"role": "user", "content": [{"type": "text", "text": "Bild bitte"}]}])
    assert t == "Bild bitte"
    assert be._generate_chat_title([]) == "Leerer Chat"
    assert be._generate_chat_title([{"role": "user", "content": "x" * 100}]).endswith("…")
