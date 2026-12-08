#!/usr/bin/env python3
"""Worker seat results for claude-worker.

A worker backend (claude or codex) leaves its raw output next to the report.
parse_* turns it into one RunOutcome, so finalize writes the same report,
meta, and ledger row for every backend.

Usage:
  worker_run.py finalize <backend> <raw> <report> <alias> <model_id> <effort>
                <family> <mode> <sandbox> <status> <started> <ended> <dir> <ledger>
"""

import json
import os
import sys
import tempfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

USAGE_KEYS = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
LEDGER_HEADER = ("utc\talias\tmodel_id\tmode\tsucceeded\tduration_s\tturns\tinput_tokens\t"
                 "output_tokens\tcache_read_tokens\tcache_creation_tokens\tdirectory\n")


@dataclass
class Command:
    command: str
    exit_code: int | None


@dataclass
class RunOutcome:
    result: str | None
    is_error: bool
    usage: dict = field(default_factory=lambda: dict.fromkeys(USAGE_KEYS, 0))
    num_turns: int | None = None
    session_id: str | None = None
    # None: the backend does not report its tool calls (claude --output-format json).
    commands: list[Command] | None = None


def _read_lines(path):
    try:
        return Path(path).read_text(encoding="utf-8").splitlines()
    except OSError:
        return []


def parse_claude(raw, _report):
    """claude -p --output-format json: one JSON object on the last line."""
    lines = [line for line in _read_lines(raw) if line.strip()]
    try:
        payload = json.loads(lines[-1]) if lines else {}
    except json.JSONDecodeError:
        payload = {}
    if not isinstance(payload, dict) or not payload:
        return RunOutcome(result=None, is_error=True)
    usage = payload.get("usage") if isinstance(payload.get("usage"), dict) else {}
    return RunOutcome(
        result=payload.get("result") if isinstance(payload.get("result"), str) else None,
        is_error=bool(payload.get("is_error")),
        usage={key: int(usage.get(key) or 0) for key in USAGE_KEYS},
        num_turns=payload.get("num_turns"),
        session_id=payload.get("session_id"),
    )


def parse_codex(raw, report):
    """codex exec --json: JSONL events; -o <report>.last.md holds the last message."""
    outcome = RunOutcome(result=None, is_error=False, num_turns=0, commands=[])
    for line in _read_lines(raw):
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        kind = event.get("type")
        if kind == "thread.started":
            outcome.session_id = event.get("thread_id")
        elif kind == "turn.completed":
            outcome.num_turns += 1
            usage = event.get("usage") or {}
            outcome.usage["input_tokens"] += int(usage.get("input_tokens") or 0)
            outcome.usage["output_tokens"] += int(usage.get("output_tokens") or 0)
            outcome.usage["cache_read_input_tokens"] += int(usage.get("cached_input_tokens") or 0)
        elif kind == "turn.failed":
            outcome.is_error = True
        elif kind == "item.completed":
            item = event.get("item") or {}
            if item.get("type") == "command_execution":
                outcome.commands.append(Command(str(item.get("command", "")), item.get("exit_code")))
            elif item.get("type") == "agent_message" and isinstance(item.get("text"), str):
                outcome.result = item["text"]
    last = Path(report + ".last.md")
    if last.is_file() and last.read_text(encoding="utf-8").strip():
        outcome.result = last.read_text(encoding="utf-8")
    if outcome.num_turns == 0:
        outcome.is_error = True
    return outcome


PARSERS = {"claude": parse_claude, "codex": parse_codex}


def _append_ledger(ledger, row):
    ledger_path = Path(ledger)
    # Seats of one panel finish in parallel. Create the ledger with its header
    # in one atomic step (os.link fails when the file exists), so exactly one
    # header is written. Each row is then one O_APPEND write.
    if not ledger_path.exists():
        fd, temporary = tempfile.mkstemp(dir=ledger_path.parent, prefix=".runs.")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(LEDGER_HEADER)
            os.link(temporary, ledger_path)
        except FileExistsError:
            pass
        finally:
            os.unlink(temporary)
    fd = os.open(ledger_path, os.O_WRONLY | os.O_APPEND)
    try:
        os.write(fd, ("\t".join(row) + "\n").encode("utf-8"))
    finally:
        os.close(fd)


def finalize(backend, raw, report, alias, model_id, effort, family, mode, sandbox,
             status, started, ended, directory, ledger):
    status = int(status)
    outcome = PARSERS[backend](raw, report)
    result = outcome.result
    succeeded = status == 0 and not outcome.is_error and isinstance(result, str) and result.strip() != ""

    report_path = Path(report)
    if isinstance(result, str) and result.strip():
        report_path.write_text(result.rstrip() + "\n", encoding="utf-8")
    else:
        report_path.write_text(
            "**Result**: worker produced no report.\n\n"
            f"Exit status {status}. See {raw} and {report}.stderr.log.\n",
            encoding="utf-8",
        )

    commands = None
    if outcome.commands is not None:
        commands = {
            "total": len(outcome.commands),
            "failed": sum(1 for c in outcome.commands if c.exit_code not in (0, None)),
            "list": [{"command": c.command, "exit_code": c.exit_code} for c in outcome.commands],
        }
    meta = {
        "alias": alias,
        "backend": backend,
        "model_id": model_id,
        "effort": None if effort == "-" else effort,
        "family": family,
        "mode": mode,
        "sandbox": sandbox == "true",
        "exit_status": status,
        "succeeded": succeeded,
        "is_error": outcome.is_error,
        "duration_seconds": int(ended) - int(started),
        "num_turns": outcome.num_turns,
        "usage": outcome.usage,
        "commands": commands,
        "session_id": outcome.session_id,
        "directory": directory,
    }
    Path(report + ".meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

    usage = outcome.usage
    _append_ledger(ledger, [
        datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        alias, model_id, mode, "yes" if succeeded else "no",
        str(meta["duration_seconds"]), str(outcome.num_turns or 0),
        str(usage["input_tokens"]), str(usage["output_tokens"]),
        str(usage["cache_read_input_tokens"]), str(usage["cache_creation_input_tokens"]),
        directory.replace("\t", " "),
    ])
    return 0 if succeeded else 1


def _main(argv):
    if len(argv) == 16 and argv[1] == "finalize":
        if argv[2] not in PARSERS:
            print(f"worker_run.py: unknown backend {argv[2]}", file=sys.stderr)
            return 2
        return finalize(*argv[2:])
    print(__doc__.strip(), file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(_main(sys.argv))
