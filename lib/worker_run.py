#!/usr/bin/env python3
"""Worker seat results for claude-worker.

A worker backend (claude or codex) leaves its raw output next to the report.
parse_* turns it into one RunOutcome, so finalize writes the same report,
meta, and ledger row for every backend, and eval scores every seat the same
way.

Usage:
  worker_run.py finalize <backend> <raw> <report> <alias> <model_id> <effort>
                <family> <mode> <sandbox> <status> <started> <ended> <dir> <ledger>
                <isolation> <sandbox_name>
  worker_run.py eval <report.md>...
"""

import json
import os
import re
import subprocess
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
             status, started, ended, directory, ledger, isolation, sandbox_name):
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
        # codex-sandbox (every codex seat), claude-code-sandbox (read-only
        # claude seat), sbx (claude write seat in a Docker Sandboxes microVM),
        # or none (claude write seat on the host).
        "isolation": isolation,
        "sandbox_name": sandbox_name or None,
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


# --- eval -------------------------------------------------------------------
#
# A deterministic score of one brief -> worker -> report exchange. Every check
# reads files and Git state only; no model judges. A check is pass, fail, or
# n/a (the backend does not expose the data it needs).

REPORT_SECTIONS = ("Result", "Evidence", "Changed files", "Open points")
ABSOLUTE_PATH = re.compile(r"(?<![\w.:/-])(/(?:[\w.@+-]+/)*[\w.@+-]+)")


def _section(report_text, name):
    """Text of a contract section: from its bold or heading label to the next one."""
    # The number may sit outside or inside the bold label: "1. **Result**" or "**1. Result**".
    number = r"(?:\d+\.\s*)?"
    pattern = re.compile(
        rf"^\s*{number}(?:\*\*{number}{re.escape(name)}\*\*|#+\s*{number}{re.escape(name)})\s*:?(.*?)"
        rf"(?=^\s*{number}(?:\*\*{number}[A-Z][^*\n]*\*\*|#+\s)|\Z)",
        re.MULTILINE | re.DOTALL | re.IGNORECASE,
    )
    match = pattern.search(report_text)
    return match.group(1) if match else None


def _git_changed_paths(directory):
    try:
        output = subprocess.run(
            ["git", "-C", directory, "status", "--porcelain", "--untracked-files=all"],
            check=True, capture_output=True, text=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        return None
    paths = set()
    for line in output.splitlines():
        path = line[3:]
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        paths.add(path.strip('"'))
    return paths


def _command_words(command):
    # codex reports the shell wrapper (bash -lc '...'); score on the inner text.
    inner = re.sub(r"^\S*(?:ba|z)?sh\s+-l?c\s+", "", command).strip("'\"")
    return inner.strip()


def evaluate(report):
    report_path = Path(report)
    meta = json.loads(Path(report + ".meta.json").read_text(encoding="utf-8"))
    text = report_path.read_text(encoding="utf-8")
    brief = report_path.parent / "brief.md"
    checks = []

    def check(name, verdict, detail=""):
        checks.append({"check": name, "verdict": verdict, "detail": detail})

    check("run succeeded", "pass" if meta.get("succeeded") else "fail",
          f"exit {meta.get('exit_status')}")

    if brief.is_file():
        missing = sorted({p for p in ABSOLUTE_PATH.findall(brief.read_text(encoding="utf-8"))
                          if not os.path.exists(p)})
        check("every absolute path in the brief exists", "fail" if missing else "pass",
              ", ".join(missing))
    else:
        check("every absolute path in the brief exists", "n/a", "no brief.md next to the report")

    absent = [name for name in REPORT_SECTIONS if _section(text, name) is None]
    check("report has the contract sections", "fail" if absent else "pass",
          "missing: " + ", ".join(absent) if absent else "")

    claimed_section = _section(text, "Changed files") or ""
    actual = _git_changed_paths(meta["directory"]) if meta.get("mode") == "write" else None
    if actual is None:
        check("claimed changed files match the worktree", "n/a",
              "read-only seat" if meta.get("mode") != "write" else "not a Git worktree")
    else:
        unclaimed = sorted(p for p in actual if p not in claimed_section)
        check("claimed changed files match the worktree", "fail" if unclaimed else "pass",
              "not in the report: " + ", ".join(unclaimed) if unclaimed else "")

    commands = meta.get("commands")
    evidence = _section(text, "Evidence") or ""
    if commands is None:
        check("evidence names a command that ran", "n/a", "backend does not report its commands")
        check("no failed command is left unexplained", "n/a", "backend does not report its commands")
    else:
        ran = [_command_words(c["command"]) for c in commands["list"]]
        cited = [c for c in ran if c and c in evidence]
        check("evidence names a command that ran",
              "pass" if cited else ("fail" if ran else "n/a"),
              f"{len(cited)} of {len(ran)} commands cited")
        failed = [c for c in commands["list"] if c["exit_code"] not in (0, None)]
        last_failed = bool(failed) and commands["list"][-1]["exit_code"] not in (0, None)
        check("no failed command is left unexplained",
              "fail" if last_failed and "not verified" not in text.lower() else "pass",
              f"{len(failed)} failed of {commands['total']}")

    usage = meta.get("usage") or {}
    return {
        "report": str(report_path),
        "alias": meta.get("alias"),
        "backend": meta.get("backend", "claude"),
        "mode": meta.get("mode"),
        "score": f"{sum(c['verdict'] == 'pass' for c in checks)}/"
                 f"{sum(c['verdict'] != 'n/a' for c in checks)}",
        "passed": all(c["verdict"] != "fail" for c in checks),
        "cost": {
            "duration_seconds": meta.get("duration_seconds"),
            "turns": meta.get("num_turns"),
            "commands": None if commands is None else commands["total"],
            "input_tokens": usage.get("input_tokens", 0),
            "output_tokens": usage.get("output_tokens", 0),
            "cache_read_input_tokens": usage.get("cache_read_input_tokens", 0),
        },
        "checks": checks,
    }


def _main(argv):
    if len(argv) == 18 and argv[1] == "finalize":
        if argv[2] not in PARSERS:
            print(f"worker_run.py: unknown backend {argv[2]}", file=sys.stderr)
            return 2
        return finalize(*argv[2:])
    if len(argv) >= 3 and argv[1] == "eval":
        results = [evaluate(path) for path in argv[2:]]
        for result in results:
            Path(result["report"] + ".eval.json").write_text(json.dumps(result, indent=2) + "\n",
                                                             encoding="utf-8")
            print(f"{'PASS' if result['passed'] else 'FAIL'}  {result['score']}  "
                  f"{result['alias']} ({result['backend']}, {result['mode']})  {result['report']}")
            for item in result["checks"]:
                print(f"      {item['verdict']:<4}  {item['check']}"
                      + (f"  [{item['detail']}]" if item["detail"] else ""))
            cost = result["cost"]
            print(f"      cost  {cost['duration_seconds']}s, {cost['turns']} turns, "
                  f"{cost['commands'] if cost['commands'] is not None else 'n/a'} commands, "
                  f"{cost['input_tokens']} in / {cost['output_tokens']} out tokens "
                  f"({cost['cache_read_input_tokens']} cached)")
        return 0 if all(r["passed"] for r in results) else 1
    print(__doc__.strip(), file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(_main(sys.argv))
