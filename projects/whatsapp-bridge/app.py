"""Operator CLI: preparing a request is separate from transmitting it."""
import argparse
import json
import os

from client import CloudClient
from config import Config
from report import render_report
from store import Store
from webhook import make_server


def main():
    parser = argparse.ArgumentParser(description="Ponte — WhatsApp Cloud API integration case")
    parser.add_argument("--db", default=os.getenv("WA_DB", "data/bridge.sqlite"))
    commands = parser.add_subparsers(dest="command", required=True)
    enqueue = commands.add_parser("enqueue", help="Create one template request; does not send")
    for name in ("key", "to", "template", "language", "consent-ref"):
        enqueue.add_argument("--" + name, required=True)
    worker = commands.add_parser("worker", help="Process at most one eligible request")
    worker.add_argument("--allow-live", action="store_true")
    serve = commands.add_parser("serve", help="Webhook listener; never sends messages")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", default=8787, type=int)
    commands.add_parser("status")
    report = commands.add_parser("report")
    report.add_argument("--output", default="data/report.html")
    args = parser.parse_args()
    try:
        config = Config.from_env()
        store = Store(args.db, config)
        if args.command == "enqueue":
            result = {"queued_id": store.enqueue(args.key, args.to, args.template, args.language, args.consent_ref)}
        elif args.command == "worker":
            task = store.run_once(CloudClient(config), allow_live=args.allow_live)
            result = {"id": task["id"], "state": task["state"], "error": task["error"]} if task else {"processed": 0}
        elif args.command == "status":
            result = store.overview()
        elif args.command == "report":
            result = {"report": str(render_report(store, args.output))}
        else:
            server = make_server(config, store, args.host, args.port)
            print(f"Ponte ({config.mode}): webhook listener on {args.host}:{server.server_port}; no outbound automation")
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
            finally:
                server.server_close()
            return
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
