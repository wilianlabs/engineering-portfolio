"""Official Graph /messages adapter. Demo transport cannot reach the network."""
import hashlib
import json
import re
import urllib.error
import urllib.request


class DeliveryError(Exception):
    def __init__(self, outcome, code):
        super().__init__(code)
        self.outcome, self.code = outcome, code


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def https_post(url, headers, body):
    """Fixed provider host, TLS verification, no credential forwarding on redirects."""
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    opener = urllib.request.build_opener(NoRedirect())
    try:
        with opener.open(req, timeout=15) as response:
            return response.status, response.read(262144)
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read(262144)
    except (urllib.error.URLError, TimeoutError, OSError):
        raise DeliveryError("uncertain", "transport_unknown") from None


def template_payload(recipient, template, language, correlation):
    if not re.fullmatch(r"[1-9]\d{7,14}", recipient):
        raise ValueError("Recipient must be international digits, 8-15 digits")
    if not re.fullmatch(r"[a-z][a-z0-9_]{0,127}", template):
        raise ValueError("Invalid template name")
    if not re.fullmatch(r"[a-z]{2,3}(?:_[A-Z]{2})?", language):
        raise ValueError("Invalid language")
    return {"messaging_product": "whatsapp", "to": recipient, "type": "template",
            "template": {"name": template, "language": {"code": language}},
            "biz_opaque_callback_data": correlation}


class CloudClient:
    def __init__(self, config, transport=https_post):
        self.config, self.transport = config, transport

    def send(self, payload, allow_live=False):
        if self.config.mode == "demo":
            digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:24]
            return "wamid.demo." + digest
        if not allow_live:
            raise DeliveryError("failed", "live_send_not_enabled")
        if payload["to"] not in self.config.recipients:
            raise DeliveryError("failed", "recipient_not_allowlisted")
        status, body = self.transport(
            f"https://graph.facebook.com/{self.config.version}/{self.config.phone_id}/messages",
            {"Authorization": "Bearer " + self.config.token, "Content-Type": "application/json"},
            json.dumps(payload).encode(),
        )
        # A POST may have succeeded before an ambiguous response. Never auto-retry it.
        if status == 429:
            raise DeliveryError("retry", "http_429")
        if status >= 500 or 300 <= status < 400:
            raise DeliveryError("uncertain", f"http_{status}")
        if status >= 400:
            raise DeliveryError("failed", f"http_{status}")
        try:
            result = json.loads(body)
            mid = result["messages"][0]["id"]
            if not isinstance(mid, str) or not mid.startswith("wamid.") or len(mid) > 512:
                raise ValueError()
            return mid
        except (ValueError, KeyError, IndexError, TypeError):
            raise DeliveryError("uncertain", "invalid_success_response") from None
