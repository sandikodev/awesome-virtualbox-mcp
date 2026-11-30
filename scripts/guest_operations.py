#!/usr/bin/env python3
"""Contract-only scaffold for approved guest/host operation steps.

This script never executes a command. It validates a step from a disk-expansion
plan and prints a machine-readable contract that a separate, consent-gated
executor could consume. No execution layer is enabled here.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from plan_disk_expansion import plan_digest

FORBIDDEN_ARGUMENT_TERMS = ("password", "secret", "token", "credential")


def load_plan(path: Path) -> dict[str, Any]:
    plan = json.loads(path.read_text(encoding="utf-8"))
    stored = plan.get("planHash")
    if not stored or plan_digest(plan) != stored:
        raise ValueError("plan hash mismatch; refusing to build a contract")
    return plan


def find_step(plan: dict[str, Any], step_id: str) -> dict[str, Any]:
    for step in plan.get("steps", []):
        if step.get("id") == step_id:
            return step
    raise ValueError(f"unknown step: {step_id}")


def build_contract(plan: dict[str, Any], step: dict[str, Any]) -> dict[str, Any]:
    if step.get("mutation") is not True or step.get("requiresApproval") is not True:
        raise ValueError(f"step {step.get('id')} is not an approval-gated mutation")
    if not step.get("approvalId"):
        raise ValueError(f"step {step.get('id')} has no approvalId")

    serialized = json.dumps(step.get("command", [])).lower()
    found = [term for term in FORBIDDEN_ARGUMENT_TERMS if term in serialized]
    if found:
        raise ValueError(
            f"refusing to build a contract with credential-like argument terms: {', '.join(found)}"
        )

    return {
        "generatedAt": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "planId": plan["id"],
        "planHash": plan["planHash"],
        "stepId": step["id"],
        "approvalId": step["approvalId"],
        "layer": step.get("layer"),
        "phase": step.get("phase"),
        "risk": step.get("risk"),
        "mutation": True,
        "executable": False,
        "reason": "Execution is not enabled in this repository; this is a contract only.",
        "commandTemplate": step.get("command", []),
        "preconditions": [
            "The operator reviewed the diagnosis and the plan hash.",
            "The approval token matches the step approvalId exactly.",
            "A rollback checkpoint exists and was reviewed.",
        ],
        "rollbackApprovalId": f"{step['approvalId']}-rollback",
        "credentialsInArguments": False,
        "guestVerificationRequired": True,
        "nextCheck": "Re-read host capacity and guest filesystem space before declaring success.",
    }


def contract(args: argparse.Namespace) -> int:
    plan = load_plan(Path(args.plan))
    step = find_step(plan, args.step)
    contract_data = build_contract(plan, step)
    if args.approve != contract_data["approvalId"]:
        raise ValueError("approval token must equal the step approvalId")
    text = json.dumps(contract_data, indent=2) + "\n"
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"Contract: {args.out}")
    else:
        print(text, end="")
    return 0


def execute(args: argparse.Namespace) -> int:
    plan = load_plan(Path(args.plan))
    step = find_step(plan, args.step)
    if args.approve != step.get("approvalId"):
        raise ValueError("approval token must equal the step approvalId")
    raise ValueError(
        "execution layer is not implemented; use the contract only until a secure guest channel is selected"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    contract_cmd = sub.add_parser("contract", help="print a validated contract without executing")
    contract_cmd.add_argument("--plan", required=True)
    contract_cmd.add_argument("--step", required=True, help="step id, for example h1 or g2")
    contract_cmd.add_argument("--approve", help="must equal the step approvalId")
    contract_cmd.add_argument("--out", help="optional output path for the contract JSON")

    execute_cmd = sub.add_parser("execute", help="reserved; always refused until explicitly designed")
    execute_cmd.add_argument("--plan", required=True)
    execute_cmd.add_argument("--step", required=True)
    execute_cmd.add_argument("--approve")

    args = parser.parse_args()
    handlers = {"contract": contract, "execute": execute}
    try:
        return handlers[args.command](args)
    except Exception as error:  # noqa: BLE001 - refusal must be explicit
        print(f"REFUSED: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
