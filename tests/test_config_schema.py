from config_schema import validate_config


def test_valid_config_unchanged():
    raw = {"context": 4096, "compact_pct": 50, "kokoro_url": "http://127.0.0.1:7865", "custom_key": "x"}
    cleaned, warnings = validate_config(raw)
    assert warnings == []
    assert cleaned["context"] == 4096 and cleaned["custom_key"] == "x"


def test_bad_value_dropped_rest_kept():
    cleaned, warnings = validate_config({"context": 10, "batch_size": 256})
    assert "context" not in cleaned
    assert cleaned["batch_size"] == 256
    assert any("context" in w for w in warnings)


def test_string_number_coerced():
    cleaned, _ = validate_config({"context": "32768"})
    assert cleaned["context"] == 32768


def test_template_and_url_validated():
    cleaned, warnings = validate_config({"chat_template": "foo", "kokoro_url": "ftp://x"})
    assert "chat_template" not in cleaned and "kokoro_url" not in cleaned
    assert len(warnings) == 2


def test_api_key_never_in_warnings():
    _, warnings = validate_config({"tavily_api_key": 123456789, "context": 1})
    assert not any("123456789" in w for w in warnings)


def test_access_keys_accepted():
    cleaned, warnings = validate_config({"allowed_ips": ["10.0.0.0/8"], "allowed_hosts": ["a"], "allowed_origins": []})
    assert warnings == [] and cleaned["allowed_ips"] == ["10.0.0.0/8"]


def test_non_dict_never_raises():
    cleaned, warnings = validate_config(["nope"])
    assert cleaned == {} and warnings
