"""Reproducible synthetic scenario. Does not load live environment credentials."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from client import CloudClient, DeliveryError
from config import Config
from report import render_report
from store import Store
from webhook import accept, signature


def event(config, mid, status="delivered", correlation=None, stamp="1700000000"):
    item = {"id": mid, "status": status, "timestamp": stamp}
    if correlation:
        item["biz_opaque_callback_data"] = correlation
    return {"object": "whatsapp_business_account", "entry": [{"id": config.waba_id, "changes": [
        {"field": "messages", "value": {"messaging_product": "whatsapp",
         "metadata": {"phone_number_id": config.phone_id}, "statuses": [item]}}]}]}


def receive(config, store, document):
    body = json.dumps(document).encode()
    return accept(body, signature(config.app_secret, body), config, store)


def main():
    config = Config()
    with TemporaryDirectory(prefix="ponte-demo-") as directory:
        store = Store(Path(directory) / "demo.sqlite", config)
        client = CloudClient(config)
        for i, status in enumerate(("read", "delivered", "sent")):
            task_id = store.enqueue(f"demo-{i}", "15555550100", "hello_world", "en_US", "synthetic-consent")
            task = store.run_once(client)
            receipt = event(config, task["provider_id"], status, task_id)
            receive(config, store, receipt)
            receive(config, store, receipt)  # redelivery is not a second event
            receive(config, store, event(config, task["provider_id"], "sent", task_id, "1699999999"))
        class TimeoutClient:
            def __init__(self):
                self.config = config
            def send(self, *_args, **_kwargs):
                raise DeliveryError("uncertain", "transport_unknown")
        store.enqueue("demo-timeout", "15555550100", "hello_world", "en_US", "synthetic-consent")
        store.run_once(TimeoutClient())
        store.enqueue("demo-queued", "15555550100", "hello_world", "en_US", "synthetic-consent")
        output = render_report(store, "data/demo-report.html")
        print(json.dumps(store.overview(), ensure_ascii=False, indent=2))
        print(f"Synthetic report: {output.resolve()}")


if __name__ == "__main__":
    main()
