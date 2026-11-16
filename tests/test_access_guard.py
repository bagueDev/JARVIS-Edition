import asyncio

from access_guard import AccessGuard

CFG = {"allowed_ips": ["192.168.1.0/24"]}


async def _ok_app(scope, receive, send):
    if scope["type"] == "http":
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})
    else:
        await send({"type": "websocket.accept"})


def call(guard, client="192.168.1.20", host="192.168.1.5:7860", origin=None, kind="http"):
    headers = [(b"host", host.encode())] if host else []
    if origin is not None:
        headers.append((b"origin", origin.encode()))
    scope = {"type": kind, "client": (client, 1234), "headers": headers}
    sent = []

    async def send(msg):
        sent.append(msg)

    async def receive():
        return {"type": "http.request"}

    asyncio.run(guard(scope, receive, send))
    return sent


def status(sent):
    return sent[0].get("status") if sent[0]["type"] == "http.response.start" else sent[0]["type"]


def make(cfg=CFG):
    return AccessGuard(_ok_app, cfg)


def test_lan_ip_allowed():
    assert status(call(make())) == 200


def test_loopback_always_allowed():
    assert status(call(make(), client="127.0.0.1", host="localhost:7860")) == 200
    assert status(call(make(), client="::1", host="[::1]:7860")) == 200


def test_foreign_ip_blocked():
    assert status(call(make(), client="8.8.8.8")) == 403
    assert status(call(make(), client="10.0.0.5")) == 403


def test_ipv4_mapped_ipv6_normalized():
    assert status(call(make(), client="::ffff:192.168.1.20")) == 200
    assert status(call(make(), client="::ffff:8.8.8.8")) == 403


def test_unknown_client_blocked():
    assert make().ip_allowed(None) is False
    assert make().ip_allowed("kein-ip") is False


def test_invalid_allowed_ips_warn_and_ignored():
    g = make({"allowed_ips": ["192.168.1.0/24", "quatsch"]})
    assert g.warnings and "quatsch" in g.warnings[0]
    assert status(call(g)) == 200


def test_evil_host_blocked_dns_rebinding():
    assert status(call(make(), host="evil.example.com")) == 403


def test_custom_allowed_host():
    g = make({**CFG, "allowed_hosts": ["jarvis.lan"]})
    assert status(call(g, host="jarvis.lan:7860")) == 200


def test_same_origin_allowed():
    assert status(call(make(), origin="http://192.168.1.5:7860")) == 200


def test_foreign_origin_blocked():
    assert status(call(make(), origin="https://evil.example.com")) == 403


def test_null_origin_blocked():
    assert status(call(make(), origin="null")) == 403


def test_no_origin_only_ip_check():
    assert status(call(make(), origin=None)) == 200


def test_allowed_origin_from_config():
    g = make({**CFG, "allowed_origins": ["https://jarvis.lan/"]})
    assert status(call(g, origin="https://jarvis.lan")) == 200


def test_websocket_blocked_with_1008_and_allowed():
    sent = call(make(), origin="https://evil.example.com", kind="websocket")
    assert sent[0] == {"type": "websocket.close", "code": 1008}
    assert call(make(), origin="http://192.168.1.5:7860", kind="websocket")[0]["type"] == "websocket.accept"


def test_blocked_body_is_json_403():
    sent = call(make(), client="8.8.8.8")
    assert sent[1]["body"] == b'{"detail": "Zugriff verweigert"}'
