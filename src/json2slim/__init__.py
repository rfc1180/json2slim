"""json2slim — Compress huge nested JSON API payloads into compact LLM summaries."""

from .core import (
    SlimStats,
    compute_stats,
    estimate_tokens,
    format_slim_text,
    infer_object_array_schema,
    slim_value,
)

__all__ = [
    "SlimStats",
    "compute_stats",
    "estimate_tokens",
    "format_slim_text",
    "infer_object_array_schema",
    "slim_value",
]
__version__ = "0.1.0"
