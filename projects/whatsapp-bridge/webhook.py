"""Webhook protocol: verify, authenticate raw bytes, validate, persist, acknowledge."""
import hashlib
import hmac
import json
import re
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

MAX_BODY = 256 * 1024


def signature(secret, body):
    return "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def parse_records(document, config):
    if not isinstance(document, dict) or document.get("object") != "whatsapp_business_account":
        raise ValueError("Invalid webhook object")
    records = []
    entries = document.get("entry")
    if not isinstance(entries, list) or len(entries) > 1000:
        raise ValueError("Invalid entry batch")
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("Invalid entry")
        if entry.get("id") != config.waba_id:
            continue
        changes = entry.get("changes", [])
        if not isinstance(changes, list):
            raise ValueError("Invalid changes")
        for change in changes:
            if not isinstance(change, dict):
                raise ValueError("Invalid change")
            if change.get("field") != "messages":
                continue
            value = change.get("value")
            if not isinstance(value, dict):
                raise ValueError("Invalid value")
            metadata = value.get("metadata", {})
            if not isinstance(metadata, dict):
                raise ValueError("Invalid metadata")
            if metadata.get("phone_number_id") != config.phone_id:
                continue
            for group, kind in (("messages", "inbound"), ("statuses", "status")):
                items = value.get(group, [])
                if not isinstance(items, list):
                    raise ValueError("Invalid events")
                for item in items:
                    if not isinstance(item, dict):
                        raise ValueError("Invalid event")
                    mid, stamp = item.get("id"), item.get("timestamp")
                    if not isinstance(mid, str) or not mid.startswith("wamid.") or len(mid) > 512:
                        raise ValueError("Invalid message ID")
                    if not isinstance(stamp, str) or not re.fullmatch(r"\d{1,12}", stamp):
                        raise ValueError("Invalid timestamp")
                    status, corr, code = None, None, None
                    if kind == "status":
                        status = item.get("status")
                        if status not in ("sent", "delivered", "read", "failed"):
                            continue
                        corr = item.get("biz_opaque_callback_data")
                        if corr is not None and (not isinstance(corr, str) or len(corr) > 80):
                            raise ValueError("Invalid correlation")
                        errors = item.get("errors", [])
                        if not isinstance(errors, list):
                            raise ValueError("Invalid errors")
                        if errors:
                            if not isinstance(errors[0], dict) or not isinstance(errors[0].get("code"), int):
                                raise ValueError("Invalid error code")
                            code = str(errors[0]["code"])
                    # Inbound: dedup by provider ID, not text or batch shape.
                    identity = [kind, mid] if kind == "inbound" else [kind, mid, status, stamp]
                    key = hashlib.sha256(json.dumps(identity).encode()).hexdigest()
                    records.append((key, kind, mid, status, int(stamp), corr, code))
    return records


def accept(body, header, config, store):
    if len(body) > MAX_BODY:
        return 413, {"error": "body_too_large"}
    expected = signature(config.app_secret, body)
    if not isinstance(header, str) or not hmac.compare_digest(expected.encode(), header.encode()):
        return 401, {"error": "invalid_signature"}
    try:
        records = parse_records(json.loads(body), config)
    except (ValueError, UnicodeError, RecursionError):
        return 400, {"error": "invalid_payload"}
    try:
        count = store.ingest(records)
    except sqlite3.Error:
        return 503, {"error": "storage_unavailable"}
    return 200, {"stored": count}


def make_server(config, store, host="127.0.0.1", port=8787):
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(10)

        def log_message(self, *_args):
            pass  # Request paths can contain verify_token. No raw request logging.

        def reply(self, status, content, media="application/json"):
            data = json.dumps(content).encode() if media == "application/json" else content.encode()
            self.send_response(status)
            self.send_header("Content-Type", media + "; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            url = urlsplit(self.path)
            if url.path == "/health":
                return self.reply(200, {"status": "ok", "mode": config.mode})
            if url.path != "/webhook":
                return self.reply(404, {"error": "not_found"})
            params = parse_qs(url.query)
            token = params.get("hub.verify_token", [""])[0]
            challenge = params.get("hub.challenge", [""])[0]
            valid = (params.get("hub.mode") == ["subscribe"] and len(challenge) <= 512 and bool(challenge)
                     and hmac.compare_digest(token.encode(), config.verify_token.encode()))
            return self.reply(200 if valid else 403, challenge if valid else "Forbidden", "text/plain")

        def do_POST(self):
            if urlsplit(self.path).path != "/webhook":
                return self.reply(404, {"error": "not_found"})
            if self.headers.get("Transfer-Encoding"):
                return self.reply(400, {"error": "use_content_length"})
            try:
                size = int(self.headers.get("Content-Length", "-1"))
            except ValueError:
                size = -1
            if not 0 <= size <= MAX_BODY:
                return self.reply(413 if size > MAX_BODY else 411, {"error": "invalid_length"})
            if self.headers.get_content_type() != "application/json":
                return self.reply(415, {"error": "use_json"})
            try:
                body = self.rfile.read(size)
            except TimeoutError:
                return self.reply(408, {"error": "read_timeout"})
            if len(body) != size:
                return self.reply(400, {"error": "incomplete_body"})
            status, result = accept(body, self.headers.get("X-Hub-Signature-256", ""), config, store)
            self.reply(status, result)

    return ThreadingHTTPServer((host, port), Handler)
