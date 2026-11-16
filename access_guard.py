"""Zugriffsschutz ohne Login: IP-Freigabeliste + Origin-/Host-Prüfung (reine ASGI-Middleware).

Gilt für HTTP und WebSocket.

1. IP-Freigabe: Standard sind Localhost und die Netze der eigenen Netzwerkschnittstellen
   (also das Heimnetz). Mit `allowed_ips` in config.json (Liste aus IPs/CIDRs) wird die Liste
   ersetzt; Localhost ist immer erlaubt.
2. Origin-Prüfung: Eine Anfrage mit `Origin`-Header muss von derselben Adresse stammen, über die
   Jarvis aufgerufen wird (Origin == Host). So kann eine fremde Webseite im Browser keine Anfragen
   an Jarvis schicken (CSRF / Cross-Site-WebSocket). Weitere Origins: `allowed_origins`.
3. Host-Prüfung: Hostnamen müssen bekannt sein (localhost, IP-Adressen, Rechnername, `allowed_hosts`).
   Das schützt vor DNS-Rebinding.

Anfragen ohne Origin-Header (curl, MCP-Server, Skripte) sind davon nicht betroffen, sie unterliegen
nur der IP-Freigabe.
"""
import ipaddress
import json
import socket
from typing import Iterable, List, Optional, Tuple
from urllib.parse import urlparse


def _to_ip(value: str):
    try:
        ip = ipaddress.ip_address(value)
    except ValueError:
        return None
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        return ip.ipv4_mapped
    return ip


def local_networks() -> List[ipaddress._BaseNetwork]:
    """Netze der eigenen IPv4-Schnittstellen (Heimnetz). Leer, wenn nicht ermittelbar."""
    nets = []
    try:
        import psutil
        for addrs in psutil.net_if_addrs().values():
            for a in addrs:
                if a.family == socket.AF_INET and a.address and a.netmask:
                    try:
                        net = ipaddress.ip_network(f"{a.address}/{a.netmask}", strict=False)
                    except ValueError:
                        continue
                    if not net.is_loopback:
                        nets.append(net)
    except Exception:
        pass
    return nets


def parse_networks(entries: Optional[Iterable[str]]) -> Tuple[list, List[str]]:
    """Wandelt IP-/CIDR-Strings in Netze. Rückgabe: (Netze, ungültige Einträge)."""
    nets, bad = [], []
    for e in entries or []:
        try:
            nets.append(ipaddress.ip_network(str(e).strip(), strict=False))
        except ValueError:
            bad.append(str(e))
    return nets, bad


def _host_only(host_header: str) -> str:
    h = (host_header or "").strip().lower()
    if h.startswith("["):                      # [::1]:7860
        return h[1:h.find("]")] if "]" in h else h
    if h.count(":") == 1:                      # name:port
        return h.rsplit(":", 1)[0]
    return h


class AccessGuard:
    def __init__(self, app, config: Optional[dict] = None):
        self.app = app
        cfg = config or {}
        self.warnings: List[str] = []

        configured = cfg.get("allowed_ips")
        if configured:
            nets, bad = parse_networks(configured)
            if bad:
                self.warnings.append(f"allowed_ips: ungültige Einträge ignoriert: {', '.join(bad)}")
            self.networks = nets
        else:
            self.networks = local_networks()

        self.hosts = {"localhost"}
        try:
            name = socket.gethostname().lower()
            if name:
                self.hosts.update({name, name + ".local"})
        except Exception:
            pass
        self.hosts.update(str(h).strip().lower() for h in (cfg.get("allowed_hosts") or []) if str(h).strip())
        self.origins = {str(o).strip().rstrip("/").lower() for o in (cfg.get("allowed_origins") or []) if str(o).strip()}
        self._logged = set()

    # ---- Prüfungen ----
    def ip_allowed(self, client_host: Optional[str]) -> bool:
        ip = _to_ip(client_host or "")
        if ip is None:
            return False
        if ip.is_loopback:
            return True
        return any(ip in n for n in self.networks)

    def host_allowed(self, host_header: Optional[str]) -> bool:
        if not host_header:
            return True                        # HTTP/1.0 oder Skript ohne Host
        h = _host_only(host_header)
        return _to_ip(h) is not None or h in self.hosts

    def origin_allowed(self, origin: Optional[str], host_header: Optional[str]) -> bool:
        if origin is None:
            return True
        o = origin.strip().rstrip("/").lower()
        if o in self.origins:
            return True
        if o == "null" or not host_header:
            return False
        netloc = urlparse(o).netloc
        return bool(netloc) and netloc == host_header.strip().lower()

    def _reason(self, scope) -> Optional[str]:
        client = scope.get("client")
        client_host = client[0] if client else None
        headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope.get("headers", [])}
        if not self.ip_allowed(client_host):
            return f"IP {client_host} nicht freigegeben"
        if not self.host_allowed(headers.get("host")):
            return f"Host '{headers.get('host')}' nicht erlaubt"
        if not self.origin_allowed(headers.get("origin"), headers.get("host")):
            return f"Origin '{headers.get('origin')}' nicht erlaubt"
        return None

    # ---- ASGI ----
    async def __call__(self, scope, receive, send):
        if scope["type"] not in ("http", "websocket"):
            await self.app(scope, receive, send)
            return
        reason = self._reason(scope)
        if reason is None:
            await self.app(scope, receive, send)
            return

        client = scope.get("client")
        key = (client[0] if client else None, reason)
        if key not in self._logged and len(self._logged) < 200:
            self._logged.add(key)
            print(f"[Zugriffsschutz] ⛔ blockiert: {reason}")

        if scope["type"] == "websocket":
            await send({"type": "websocket.close", "code": 1008})
            return
        body = json.dumps({"detail": "Zugriff verweigert"}).encode()
        await send({"type": "http.response.start", "status": 403,
                    "headers": [(b"content-type", b"application/json"),
                                (b"content-length", str(len(body)).encode())]})
        await send({"type": "http.response.body", "body": body})
