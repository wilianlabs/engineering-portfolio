import concurrent.futures
import copy
import http.client
import json
from pathlib import Path
import sqlite3
import tempfile
import threading
import unittest

from client import CloudClient, DeliveryError, NoRedirect, template_payload
from config import Config
from demo import event, receive
from report import render_report
from store import Store
from webhook import MAX_BODY, accept, make_server, signature


class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.config = Config()
        self.store = Store(Path(self.temp.name) / "test.sqlite", self.config)
        self.client = CloudClient(self.config)

    def enqueue(self, key="request-1"):
        return self.store.enqueue(key, "15555550100", "hello_world", "en_US", "synthetic-consent")

    def live(self, transport):
        config = Config(mode="live", token="synthetic-test-token", app_secret="x" * 32,
                        verify_token="y" * 32, recipients=("15555550100",))
        return CloudClient(config, transport)

    def test_demo_transport_never_calls_network(self):
        def forbidden(*_args):
            self.fail("Demo must not call a transport")
        task = self.enqueue()
        result = self.store.run_once(CloudClient(self.config, forbidden))
        self.assertEqual(result["state"], "accepted")
        self.assertTrue(result["provider_id"].startswith("wamid.demo."))
        self.assertEqual(task, result["id"])

    def test_idempotent_enqueue_and_conflict(self):
        task = self.enqueue()
        self.assertEqual(task, self.enqueue())
        with self.assertRaisesRegex(ValueError, "conflict"):
            self.store.enqueue("request-1", "15555550101", "hello_world", "en_US", "synthetic-consent")
        self.assertEqual(self.store.overview()["counts"], {"queued": 1})

    def test_concurrent_enqueue_and_workers(self):
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            ids = list(pool.map(lambda _: self.enqueue(), range(8)))
        self.assertEqual(len(set(ids)), 1)
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda _: self.store.run_once(self.client), range(4)))
        self.assertEqual(sum(r is not None for r in results), 1)
        self.assertEqual(self.store.get(ids[0])["attempts"], 1)

    def test_signature_rejects_tamper_and_invalid_json(self):
        body = json.dumps(event(self.config, "wamid.synthetic")).encode()
        sig = signature(self.config.app_secret, body)
        self.assertEqual(accept(body + b" ", sig, self.config, self.store)[0], 401)
        self.assertEqual(accept(body, "not-a-signature", self.config, self.store)[0], 401)
        self.assertEqual(accept(b"{", signature(self.config.app_secret, b"{"), self.config, self.store)[0], 400)
        self.assertEqual(self.store.overview()["events"], 0)

    def test_duplicate_and_out_of_order_status(self):
        task = self.enqueue()
        result = self.store.run_once(self.client)
        document = event(self.config, result["provider_id"], "read", task)
        self.assertEqual(receive(self.config, self.store, document), (200, {"stored": 1}))
        self.assertEqual(receive(self.config, self.store, document), (200, {"stored": 0}))
        receive(self.config, self.store, event(self.config, result["provider_id"], "sent", task, "1700000001"))
        receive(self.config, self.store, event(self.config, result["provider_id"], "failed", task, "1700000002"))
        self.assertEqual(self.store.get(task)["state"], "read")

    def test_inbound_privacy_and_cross_account_isolation(self):
        document = event(self.config, "wamid.inbound")
        value = document["entry"][0]["changes"][0]["value"]
        value.pop("statuses")
        value["messages"] = [{"id": "wamid.inbound", "timestamp": "1700000000", "type": "text",
                              "from": "15555550100", "text": {"body": "PRIVATE_SYNTHETIC_TEXT"}}]
        self.assertEqual(receive(self.config, self.store, document)[1]["stored"], 1)
        self.assertEqual(receive(self.config, self.store, document)[1]["stored"], 0)
        wrong = copy.deepcopy(document)
        wrong["entry"][0]["id"] = "999999"
        self.assertEqual(receive(self.config, self.store, wrong)[1]["stored"], 0)
        wrong = copy.deepcopy(document)
        wrong["entry"][0]["changes"][0]["value"]["metadata"]["phone_number_id"] = "999999"
        self.assertEqual(receive(self.config, self.store, wrong)[1]["stored"], 0)
        self.assertNotIn(b"PRIVATE_SYNTHETIC_TEXT", Path(self.store.path).read_bytes())
        self.assertEqual(self.store.overview()["inbound"], 1)

    def test_batch_validation_is_atomic(self):
        document = event(self.config, "wamid.good")
        document["entry"][0]["changes"][0]["value"]["statuses"].append({"id": "bad"})
        self.assertEqual(receive(self.config, self.store, document)[0], 400)
        self.assertEqual(self.store.overview()["events"], 0)

    def test_unknown_fields_acknowledged_without_fabricated_status(self):
        document = event(self.config, "wamid.synthetic", "future-status")
        self.assertEqual(receive(self.config, self.store, document), (200, {"stored": 0}))

    def test_storage_failure_not_acknowledged(self):
        class BrokenStore:
            def ingest(self, _records):
                raise sqlite3.OperationalError("synthetic failure")
        self.assertEqual(receive(self.config, BrokenStore(), event(self.config, "wamid.synthetic"))[0], 503)

    def test_live_contract_and_send_gates(self):
        calls = []
        def transport(url, headers, body):
            calls.append((url, headers, json.loads(body)))
            return 200, b'{"messages":[{"id":"wamid.synthetic-live-contract"}]}'
        client = self.live(transport)
        payload = template_payload("15555550100", "hello_world", "en_US", "request-id")
        with self.assertRaises(DeliveryError):
            client.send(payload)
        denied = dict(payload, to="15555550101")
        with self.assertRaises(DeliveryError):
            client.send(denied, allow_live=True)
        self.assertEqual(calls, [])
        self.assertEqual(client.send(payload, allow_live=True), "wamid.synthetic-live-contract")
        self.assertEqual(calls[0][0], "https://graph.facebook.com/v26.0/100000000000001/messages")
        self.assertEqual(calls[0][1]["Authorization"], "Bearer synthetic-test-token")
        self.assertEqual(calls[0][2]["biz_opaque_callback_data"], "request-id")

    def test_live_error_classification_and_redirect_refusal(self):
        payload = template_payload("15555550100", "hello_world", "en_US", "request-id")
        for status, body, outcome in ((429, b"{}", "retry"), (400, b"{}", "failed"),
                                      (500, b"{}", "uncertain"), (302, b"{}", "uncertain"),
                                      (200, b"{}", "uncertain"), (200, b"null", "uncertain")):
            with self.subTest(status=status, body=body):
                with self.assertRaises(DeliveryError) as caught:
                    self.live(lambda *_: (status, body)).send(payload, allow_live=True)
                self.assertEqual(caught.exception.outcome, outcome)
        self.assertIsNone(NoRedirect().redirect_request(None, None, 302, None, None, "https://example.invalid"))

    def test_retry_budget_and_delay(self):
        class Limited:
            config = self.config
            def send(self, *_args, **_kwargs):
                raise DeliveryError("retry", "http_429")
        task = self.enqueue()
        self.assertEqual(self.store.run_once(Limited(), now=100)["state"], "retry")
        self.assertIsNone(self.store.run_once(Limited(), now=159))
        self.store.run_once(Limited(), now=160)
        self.assertIsNone(self.store.run_once(Limited(), now=279))
        self.assertEqual(self.store.run_once(Limited(), now=280)["state"], "failed")
        self.assertEqual(self.store.get(task)["attempts"], 3)

    def test_uncertain_send_reconciled_by_callback_without_resend(self):
        class Timeout:
            config = self.config
            def send(self, *_args, **_kwargs):
                raise DeliveryError("uncertain", "transport_unknown")
        task = self.enqueue()
        self.assertEqual(self.store.run_once(Timeout())["state"], "uncertain")
        self.assertIsNone(self.store.run_once(self.client))
        receive(self.config, self.store, event(self.config, "wamid.late", "delivered", task))
        self.assertEqual(self.store.get(task)["state"], "delivered")
        self.assertEqual(self.store.get(task)["attempts"], 1)

    def test_callback_before_http_response(self):
        task = self.enqueue()
        outer = self
        class EarlyCallback:
            config = outer.config
            def send(self, *_args, **_kwargs):
                receive(outer.config, outer.store, event(outer.config, "wamid.early", "read", task))
                return "wamid.early"
        self.assertEqual(self.store.run_once(EarlyCallback())["state"], "read")

    def test_crashed_worker_not_requeued_and_db_scope_persists(self):
        task = self.enqueue()
        with self.store.db() as db:
            db.execute("UPDATE outbox SET state='sending',started=10 WHERE id=?", (task,))
        self.assertIsNone(self.store.run_once(self.client, now=100))
        reopened = Store(self.store.path, self.config)
        self.assertEqual(reopened.get(task)["state"], "uncertain")
        with self.assertRaisesRegex(ValueError, "another mode/account"):
            Store(self.store.path, Config(phone_id="99999999"))

    def test_configuration_and_report_do_not_leak_secrets(self):
        with self.assertRaises(ValueError):
            Config(mode="live")
        with self.assertRaises(ValueError):
            template_payload("https://bad.invalid", "hello_world", "en_US", "id")
        self.enqueue()
        output = render_report(self.store, Path(self.temp.name) / "report.html").read_text(encoding="utf-8")
        self.assertNotIn("15555550100", output)
        self.assertNotIn("synthetic-consent", output)
        self.assertNotIn(self.config.app_secret, output)
        self.assertIn("Demonstração local", output)

    def test_http_handshake_signature_size_and_routes(self):
        server = make_server(self.config, self.store, port=0)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        def cleanup():
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)
        self.addCleanup(cleanup)
        def request(method, path, body=None, headers=None):
            conn = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=3)
            try:
                conn.request(method, path, body=body, headers=headers or {})
                response = conn.getresponse()
                return response.status, response.read()
            finally:
                conn.close()
        self.assertEqual(request("GET", "/webhook?hub.mode=subscribe&hub.verify_token=demo-verification-only&hub.challenge=123"), (200, b"123"))
        self.assertEqual(request("GET", "/webhook?hub.mode=subscribe&hub.verify_token=wrong&hub.challenge=123")[0], 403)
        self.assertEqual(request("GET", "/health")[0], 200)
        self.assertEqual(request("GET", "/private.sqlite")[0], 404)
        body = json.dumps(event(self.config, "wamid.http")).encode()
        headers = {"Content-Type": "application/json", "X-Hub-Signature-256": signature(self.config.app_secret, body)}
        self.assertEqual(request("POST", "/webhook", body, headers)[0], 200)
        self.assertEqual(request("POST", "/webhook", body, {"Content-Type": "application/json"})[0], 401)
        self.assertEqual(request("POST", "/webhook", b"x" * (MAX_BODY + 1), headers)[0], 413)


if __name__ == "__main__":
    unittest.main()
