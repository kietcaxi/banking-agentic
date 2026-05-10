"""
CLI test cho pipeline: chạy thẳng các sample request trong examples/sample_requests.json.

Cách dùng:
    python test_pipeline.py                # chạy hết examples
    python test_pipeline.py --idx 2        # chạy 1 example theo index
    python test_pipeline.py --message "I lost my card"  # chạy với message tự nhập
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from app.agent.orchestrator import BankingAgent


def pretty(resp) -> str:
    out = []
    out.append("=" * 70)
    out.append(f"DECISION : {resp.decision.value}")
    out.append(f"INTENT   : {resp.intent.intent} (conf={resp.intent.confidence:.2f})")
    out.append(f"PRIORITY : {resp.priority.level.value} — {resp.priority.reason}")
    out.append(f"POLICY   : {resp.policy.title}")
    out.append(f"VALID    : {resp.validation.is_valid}  issues={resp.validation.issues}")
    out.append("-" * 70)
    out.append("FINAL MESSAGE:")
    out.append(resp.final_message)
    out.append("=" * 70)
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--idx", type=int, default=None,
                        help="Chạy 1 example theo index (0-based)")
    parser.add_argument("--message", type=str, default=None,
                        help="Chạy với message tự nhập")
    args = parser.parse_args()

    agent = BankingAgent()

    if args.message:
        msgs = [args.message]
    else:
        path = Path(__file__).resolve().parent / "examples" / "sample_requests.json"
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if args.idx is not None:
            data = [data[args.idx]]
        msgs = [x["message"] for x in data]

    for i, m in enumerate(msgs):
        print(f"\n>>> Example #{i}: {m}")
        resp = agent.run(m)
        print(pretty(resp))


if __name__ == "__main__":
    main()
