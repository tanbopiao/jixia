"""Command-line interface for jixia."""
import argparse
import json
import sys

from jixia import core


def main(argv=None):
    parser = argparse.ArgumentParser(prog="jixia", description="稷下: 面向智能体的内容发布协议：草稿先过质量门，通过后进入只增不覆盖的发布账本（哈希链防篡改）。")
    sub = parser.add_subparsers(dest="command", required=True)
    p_pub = sub.add_parser("publish", help="publish content through the gate")
    p_pub.add_argument("--title", required=True)
    p_pub.add_argument("--body", required=True)
    p_pub.add_argument("--author", required=True)
    p_pub.add_argument("--ledger", default="ledger.jsonl")
    p_pub.set_defaults(func=cmd_jixia_publish)

    p_ver = sub.add_parser("verify", help="verify ledger chain integrity")
    p_ver.add_argument("--ledger", default="ledger.jsonl")
    p_ver.set_defaults(func=cmd_jixia_verify)
    args = parser.parse_args(argv)
    try:
        return args.func(args) or 0
    except Exception as exc:  # noqa: BLE001
        print("error: %s" % exc, file=sys.stderr)
        return 1


def cmd_jixia_publish(args):
    record = core.ContentRecord(title=args.title, body=args.body, author=args.author)
    verdict = core.publish(record, core.RuleGate(), core.Ledger(args.ledger))
    print(json.dumps({"approved": verdict.approved, "reason": verdict.reason,
                      "content_id": record.content_id, "status": record.status},
                     ensure_ascii=False))


def cmd_jixia_verify(args):
    ok = core.Ledger(args.ledger).verify()
    print(json.dumps({"ledger": args.ledger, "chain_ok": ok}))


if __name__ == "__main__":
    sys.exit(main())
