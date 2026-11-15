"""Mock telecom backends for the Ikanos PoC (Python standard library only).

  Legacy subscriber API (XML)  -> http://localhost:8081   header  X-Api-Key: <legacy key>
      GET /subscribers/{id}
  Billing API (JSON)           -> http://localhost:8082   header  Authorization: Bearer <billing token>
      GET /billing             (all billing records)
      GET /billing/{id}

Secrets are read from ../secrets.yaml (same file Ikanos binds), so both sides always agree.
Run:  python mocks\\mock_server.py
"""
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))


def load_secrets():
    secrets = {}
    path = os.path.join(HERE, "..", "secrets.yaml")
    if not os.path.exists(path):
        sys.exit("secrets.yaml not found. Run: copy secrets.example.yaml secrets.yaml")
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and ":" in line:
                k, v = line.split(":", 1)
                secrets[k.strip()] = v.strip().strip('"').strip("'")
    return secrets


SECRETS = load_secrets()
_missing = [k for k in ("legacy-api-key", "billing-api-token") if not SECRETS.get(k)]
if _missing:
    sys.exit(f"Missing in secrets.yaml: {', '.join(_missing)}")
LEGACY_KEY = SECRETS["legacy-api-key"]
BILLING_TOKEN = SECRETS["billing-api-token"]

SUBSCRIBERS = {
    "SUB-1001": {"name": "Alice Example", "plan": "Fiber 1G", "status": "active"},
    "SUB-1002": {"name": "Bob Example", "plan": "Mobile 5G Unlimited", "status": "suspended"},
    "SUB-1003": {"name": "Carol Example", "plan": "ADSL 20M", "status": "active"},
}

BILLING = [
    {"subscriberId": "SUB-1001", "balance": 0.0,
     "lastInvoice": {"invoiceId": "INV-88001", "amount": 49.99, "currency": "EUR", "date": "2026-10-31"}},
    {"subscriberId": "SUB-1002", "balance": 120.5,
     "lastInvoice": {"invoiceId": "INV-88002", "amount": 35.0, "currency": "EUR", "date": "2026-10-31"}},
    {"subscriberId": "SUB-1003", "balance": 12.75,
     "lastInvoice": {"invoiceId": "INV-88003", "amount": 24.9, "currency": "EUR", "date": "2026-10-31"}},
]


class Base(BaseHTTPRequestHandler):
    def send(self, code, body, ctype):
        data = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt, *args):
        print(f"[{self.server.label}] {self.command} {self.path} -> {args[1] if len(args) > 1 else ''}")


class LegacyXml(Base):
    def do_GET(self):
        if self.headers.get("X-Api-Key") != LEGACY_KEY:
            return self.send(401, "<error><message>invalid api key</message></error>", "application/xml")
        parts = self.path.split("?")[0].strip("/").split("/")
        if len(parts) == 2 and parts[0] == "subscribers" and parts[1] in SUBSCRIBERS:
            s = SUBSCRIBERS[parts[1]]
            xml = (
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                "<subscriber>"
                f"<id>{escape(parts[1])}</id>"
                f"<name>{escape(s['name'])}</name>"
                f"<plan>{escape(s['plan'])}</plan>"
                f"<status>{escape(s['status'])}</status>"
                "</subscriber>"
            )
            return self.send(200, xml, "application/xml")
        return self.send(404, "<error><message>subscriber not found</message></error>", "application/xml")


class BillingJson(Base):
    def do_GET(self):
        if self.headers.get("Authorization") != f"Bearer {BILLING_TOKEN}":
            return self.send(401, json.dumps({"error": "invalid token"}), "application/json")
        parts = self.path.split("?")[0].strip("/").split("/")
        if parts == ["billing"]:
            return self.send(200, json.dumps(BILLING), "application/json")
        if len(parts) == 2 and parts[0] == "billing":
            for b in BILLING:
                if b["subscriberId"] == parts[1]:
                    return self.send(200, json.dumps(b), "application/json")
        return self.send(404, json.dumps({"error": "billing record not found"}), "application/json")


def start(port, handler, label):
    srv = ThreadingHTTPServer(("127.0.0.1", port), handler)
    srv.label = label
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    print(f"{label} mock listening on http://localhost:{port}")
    return srv


if __name__ == "__main__":
    start(8081, LegacyXml, "legacy-xml")
    start(8082, BillingJson, "billing-json")
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        print("stopped")
