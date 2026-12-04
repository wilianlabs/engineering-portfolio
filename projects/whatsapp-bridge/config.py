"""Configuration is explicit; importing modules never sends network requests."""
import os
import re
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Config:
    mode: str = "demo"
    version: str = "v26.0"
    phone_id: str = "100000000000001"
    waba_id: str = "100000000000002"
    token: str = field(default="", repr=False)
    app_secret: str = field(default="demo-only-not-a-secret", repr=False)
    verify_token: str = field(default="demo-verification-only", repr=False)
    recipients: tuple = ()

    def __post_init__(self):
        if self.mode not in ("demo", "live"):
            raise ValueError("WA_MODE must be demo or live")
        if not re.fullmatch(r"v\d{2,3}\.0", self.version):
            raise ValueError("Invalid Graph API version")
        if not self.phone_id.isdigit() or not self.waba_id.isdigit():
            raise ValueError("Phone ID and WABA ID must contain digits")
        if self.mode == "live" and (
            not self.token or len(self.app_secret) < 24 or len(self.verify_token) < 24
            or self.app_secret.startswith("demo-") or self.verify_token.startswith("demo-")
            or not self.recipients
        ):
            raise ValueError("Live mode requires token, private secrets and recipient allowlist")
        if any(not re.fullmatch(r"[1-9]\d{7,14}", x) for x in self.recipients):
            raise ValueError("Allowlist: international digits only, 8-15 digits")

    @classmethod
    def from_env(cls):
        demo = os.getenv("WA_MODE", "demo") == "demo"
        return cls(
            mode=os.getenv("WA_MODE", "demo"),
            version=os.getenv("WA_API_VERSION", "v26.0"),
            phone_id=os.getenv("WA_PHONE_NUMBER_ID", "100000000000001" if demo else ""),
            waba_id=os.getenv("WA_WABA_ID", "100000000000002" if demo else ""),
            token=os.getenv("WA_ACCESS_TOKEN", ""),
            app_secret=os.getenv("WA_APP_SECRET", "demo-only-not-a-secret" if demo else ""),
            verify_token=os.getenv("WA_VERIFY_TOKEN", "demo-verification-only" if demo else ""),
            recipients=tuple(x.strip() for x in os.getenv("WA_ALLOWED_RECIPIENTS", "").split(",") if x.strip()),
        )
