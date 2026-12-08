"""Core JSON slimming, schema inference, and token savings estimation."""

from __future__ import annotations

import dataclasses
import json
import math
from typing import Any, Dict, List, Set


@dataclasses.dataclass
class SlimStats:
    """Before/after size and estimated token savings."""

    input_chars: int
    output_chars: int
    input_tokens_est: int
    output_tokens_est: int
    saved_chars: int
    saved_tokens_est: int
    reduction_pct: float

    def to_dict(self) -> Dict[str, Any]:
        return dataclasses.asdict(self)


def estimate_tokens(text: str) -> int:
    """Fast dependency-free LLM token estimate (~4 chars/token)."""
    if not text:
        return 0
    return max(1, math.ceil(len(text) / 4))


def _type_name(val: Any) -> str:
    if val is None:
        return "null"
    if isinstance(val, bool):
        return "bool"
    if isinstance(val, int):
        return "int"
    if isinstance(val, float):
        return "float"
    if isinstance(val, str):
        return "str"
    if isinstance(val, list):
        return "array"
    if isinstance(val, dict):
        return "object"
    return type(val).__name__


def infer_object_array_schema(items: List[Dict[str, Any]]) -> Dict[str, str]:
    """Infer a compact field -> type(s) schema across a list of dicts."""
    field_types: Dict[str, Set[str]] = {}
    field_order: List[str] = []
    for obj in items:
        for k, v in obj.items():
            if k not in field_types:
                field_types[k] = set()
                field_order.append(k)
            field_types[k].add(_type_name(v))
    return {k: "|".join(sorted(field_types[k])) for k in field_order}


def _truncate_str(value: str, max_str: int) -> str:
    if max_str <= 0 or len(value) <= max_str:
        return value
    omitted = len(value) - max_str
    return f"{value[:max_str]}... [+{omitted} chars]"


def _is_object_array(value: List[Any]) -> bool:
    return len(value) > 0 and all(isinstance(x, dict) for x in value)


def slim_value(
    value: Any,
    max_items: int = 2,
    max_str: int = 120,
    max_depth: int = 4,
    _depth: int = 0,
) -> Any:
    """Recursively compress a JSON-compatible value for LLM consumption."""
    if value is None or isinstance(value, (bool, int, float)):
        return value

    if isinstance(value, str):
        return _truncate_str(value, max_str)

    if isinstance(value, dict):
        if _depth >= max_depth:
            return f"<object with {len(value)} keys: {', '.join(list(value.keys())[:5])}{'...' if len(value) > 5 else ''}>"
        return {
            str(k): slim_value(v, max_items=max_items, max_str=max_str, max_depth=max_depth, _depth=_depth + 1)
            for k, v in value.items()
        }

    if isinstance(value, list):
        if _depth >= max_depth:
            return f"<array len={len(value)}>"
        if len(value) == 0:
            return []

        if _is_object_array(value) and len(value) > max_items:
            schema = infer_object_array_schema(value)
            sample = [
                slim_value(item, max_items=max_items, max_str=max_str, max_depth=max_depth, _depth=_depth + 1)
                for item in value[:max_items]
            ]
            return {
                "_type": "collapsed_object_array",
                "_count": len(value),
                "_omitted": len(value) - len(sample),
                "_schema": schema,
                "_sample": sample,
            }

        slimmed = [
            slim_value(item, max_items=max_items, max_str=max_str, max_depth=max_depth, _depth=_depth + 1)
            for item in value[:max_items]
        ]
        if len(value) > max_items:
            slimmed.append(f"... (+{len(value) - max_items} more items)")
        return slimmed

    return _truncate_str(str(value), max_str)


def format_slim_text(value: Any, indent: int = 0) -> str:
    """Render a slimmed structure into compact human/LLM-readable indented text."""
    pad = "  " * indent
    if isinstance(value, dict):
        if value.get("_type") == "collapsed_object_array":
            schema_str = ", ".join(f"{k}: {t}" for k, t in value["_schema"].items())
            lines = [f"{pad}[array: {value['_count']} objects | schema: {{{schema_str}}}]"]
            for idx, item in enumerate(value["_sample"]):
                lines.append(f"{pad}  [{idx}]:")
                lines.append(format_slim_text(item, indent + 2))
            if value["_omitted"] > 0:
                lines.append(f"{pad}  ... (+{value['_omitted']} more objects)")
            return "\n".join(lines)
        if not value:
            return f"{pad}{{}}"
        lines = []
        for k, v in value.items():
            if isinstance(v, (dict, list)) and v:
                lines.append(f"{pad}{k}:")
                lines.append(format_slim_text(v, indent + 1))
            else:
                lines.append(f"{pad}{k}: {json.dumps(v, ensure_ascii=False)}")
        return "\n".join(lines)

    if isinstance(value, list):
        if not value:
            return f"{pad}[]"
        lines = []
        for item in value:
            if isinstance(item, (dict, list)) and item:
                lines.append(f"{pad}-")
                lines.append(format_slim_text(item, indent + 1))
            else:
                lines.append(f"{pad}- {json.dumps(item, ensure_ascii=False)}")
        return "\n".join(lines)

    return f"{pad}{json.dumps(value, ensure_ascii=False)}"


def compute_stats(raw_input: str, rendered_output: str) -> SlimStats:
    """Compute character and estimated token savings."""
    in_chars = len(raw_input)
    out_chars = len(rendered_output)
    in_tok = estimate_tokens(raw_input)
    out_tok = estimate_tokens(rendered_output)
    saved_chars = max(0, in_chars - out_chars)
    saved_tok = max(0, in_tok - out_tok)
    pct = round((saved_chars / in_chars) * 100.0, 2) if in_chars > 0 else 0.0
    return SlimStats(
        input_chars=in_chars,
        output_chars=out_chars,
        input_tokens_est=in_tok,
        output_tokens_est=out_tok,
        saved_chars=saved_chars,
        saved_tokens_est=saved_tok,
        reduction_pct=pct,
    )
