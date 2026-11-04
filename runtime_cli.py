"""Runtime audit commands, including deterministic LLM decision-log summaries."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence, TextIO

from arf_rt.temporal.decision_log import LLMDecisionLog, summarize_entries


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="runtime_cli")
    commands = parser.add_subparsers(dest="command", required=True)
    decision_log = commands.add_parser(
        "decision-log", help="Summarize an LLM decision JSONL file"
    )
    decision_log.add_argument("path", nargs="?", type=Path)
    decision_log.add_argument("--file", dest="file_option", type=Path)
    decision_log.add_argument("--format", choices=("human", "json"), default="human")
    decision_log.add_argument("--json", action="store_true", help="Emit JSON summary")
    return parser


def render_human(summary: dict) -> str:
    lines = [
        "LLM decision log",
        f"Total: {summary['total']}",
        f"Recorded: {summary['recorded']}",
        f"Rejected: {summary['rejected']}",
        f"Fallback used: {summary['fallback_used']}",
    ]
    for title, key in (
        ("Reason codes", "by_reason_code"),
        ("Action types", "by_action_type"),
        ("Models", "by_model"),
    ):
        values = summary[key]
        lines.append(f"{title}:")
        if values:
            lines.extend(f"  {name}: {count}" for name, count in values.items())
        else:
            lines.append("  none")
    return "\n".join(lines) + "\n"


def decision_log_command(
    path: Path,
    *,
    output_format: str = "human",
    stdout: TextIO | None = None,
) -> int:
    stdout = stdout or sys.stdout
    entries = LLMDecisionLog.read_jsonl(path)
    summary = summarize_entries(entries)
    if output_format == "json":
        stdout.write(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    else:
        stdout.write(render_human(summary))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "decision-log":
        path = args.file_option or args.path
        if path is None:
            parser.error("decision-log requires a JSONL path")
        try:
            return decision_log_command(
                path,
                output_format="json" if args.json else args.format,
            )
        except (OSError, ValueError) as exc:
            print(f"decision-log: {exc}", file=sys.stderr)
            return 2
    parser.error(f"Unsupported command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
