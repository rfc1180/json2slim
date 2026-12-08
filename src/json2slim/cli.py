"""Command-line interface for json2slim."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional, Sequence

from .core import compute_stats, format_slim_text, slim_value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="json2slim",
        description="Compress huge nested JSON API payloads into compact, token-efficient LLM summaries.",
    )
    parser.add_argument(
        "source",
        nargs="?",
        default="-",
        help="Input JSON file path or '-' for stdin (default: '-').",
    )
    parser.add_argument(
        "--max-items",
        type=int,
        default=2,
        help="Maximum sample items to keep per array (default: 2).",
    )
    parser.add_argument(
        "--max-str",
        type=int,
        default=120,
        help="Maximum character length for strings before truncation (default: 120).",
    )
    parser.add_argument(
        "--max-depth",
        type=int,
        default=4,
        help="Maximum nesting depth before summarizing containers (default: 4).",
    )
    parser.add_argument(
        "--format",
        choices=["text", "json"],
        default="text",
        dest="output_format",
        help="Output format: compact text or JSON (default: text).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Shortcut for --format json.",
    )
    parser.add_argument(
        "--stats",
        action="store_true",
        help="Print token and character savings summary (to stderr in text mode, or alongside output in JSON mode).",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.max_items < 0 or args.max_str < 0 or args.max_depth < 0:
        print("Error: --max-items, --max-str, and --max-depth must be non-negative.", file=sys.stderr)
        return 2

    try:
        if args.source == "-":
            raw = sys.stdin.read()
        else:
            raw = Path(args.source).read_text(encoding="utf-8")
        parsed = json.loads(raw)
    except Exception as exc:
        print(f"Error reading JSON input: {exc}", file=sys.stderr)
        return 1

    slimmed = slim_value(
        parsed,
        max_items=args.max_items,
        max_str=args.max_str,
        max_depth=args.max_depth,
    )

    use_json = args.as_json or args.output_format == "json"
    if use_json:
        rendered = json.dumps(slimmed, ensure_ascii=False, separators=(",", ":"))
        stats = compute_stats(raw, rendered)
        if args.stats:
            envelope = {"data": slimmed, "stats": stats.to_dict()}
            print(json.dumps(envelope, ensure_ascii=False, indent=2))
        else:
            print(rendered)
    else:
        rendered = format_slim_text(slimmed)
        print(rendered)
        if args.stats:
            stats = compute_stats(raw, rendered)
            print(
                f"[json2slim] chars: {stats.input_chars} -> {stats.output_chars} "
                f"(-{stats.reduction_pct}%) | est tokens: {stats.input_tokens_est} -> {stats.output_tokens_est} "
                f"(saved ~{stats.saved_tokens_est})",
                file=sys.stderr,
            )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
