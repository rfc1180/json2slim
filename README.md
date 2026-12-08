# json2slim

[![CI](https://github.com/rfc1180/json2slim/actions/workflows/ci.yml/badge.svg)](https://github.com/rfc1180/json2slim/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Compress huge nested JSON API payloads into compact, token-efficient summaries for LLMs — with automatic object-array schema collapsing, string truncation, nesting depth caps, and token savings stats.

## Problem & Solution

Pasting a 100 KB API response into an LLM prompt wastes thousands of tokens on repetitive array items, base64 blobs, and deeply nested metadata.

`json2slim` shrinks JSON payloads in one pipe:
- Collapses repetitive arrays of objects into an inferred field-type schema plus `--max-items` sample records
- Truncates long strings at `--max-str` with exact omitted character counts
- Caps nesting at `--max-depth` so deep subtrees become concise summaries
- Reports character and estimated token savings via `--stats`

## Installation

```bash
# Try instantly without installing (requires uv)
uvx --from git+https://github.com/rfc1180/json2slim.git json2slim --help

# Or install permanently
pip install git+https://github.com/rfc1180/json2slim.git@v0.1.0
```

## Quick Start

```bash
# Pipe a large API response from stdin
curl -s https://api.example.com/events | json2slim --max-items 2 --max-str 80 --stats

# Slim a local file into compact JSON with stats
json2slim response.json --max-items 2 --max-depth 4 --json --stats
```

## Options

| Option | Default | Description |
| --- | --- | --- |
| `source` | `-` | Input JSON file path or `-` for stdin. |
| `--max-items N` | `2` | Maximum sample items to retain per array. |
| `--max-str N` | `120` | Maximum string length before truncation. |
| `--max-depth N` | `4` | Maximum nesting depth before summarizing containers. |
| `--format text\|json` | `text` | Render compact indented text or minified JSON. |
| `--json` | `false` | Shortcut for `--format json`. |
| `--stats` | `false` | Show character and estimated token reduction statistics. |

## Development

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## Related

- [logslim](https://github.com/rfc1180/logslim) — compress noisy build logs & stack traces for LLM context windows
- [jsonlkit](https://github.com/rfc1180/jsonlkit) — streaming CLI to inspect, filter, sample & validate JSONL files

## License

MIT
