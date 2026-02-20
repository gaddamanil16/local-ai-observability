# Local AI Observability Demo

This repo demonstrates how to use a **local LLM + MCP-style tooling** to investigate a production incident using **real metrics**.

## What This Shows

- A buggy checkout service with latency spikes (Flask app + Prometheus metrics)
- Prometheus scraping metrics from the checkout service
- An MCP-style metrics server exposing safe observability queries (p50/p95/p99, request rate, custom PromQL)
- A local LLM (via Ollama) that calls those tools and reasons about the incident

No cloud. No SaaS. No data leaves your machine.

---

## Prerequisites

- **Docker** and **Docker Compose**
- **Ollama** (or another OpenAI-compatible local LLM) with a tool-capable model (e.g. `qwen2.5:3b-instruct-q4_K_M`)
- **Python 3.9+** and `requests` (for the `ask_llm` scripts)

---

## Project Structure

```
local-ai-observability/
├── docker-compose.yml      # checkout, prometheus, mcp-metrics
├── prometheus.yml         # Prometheus scrape config (checkout:8000)
├── requirements.txt      # requests (for ask_llm scripts)
├── ask_llm.py             # LLM agent loop: tools + multi-turn chat
├── ask_llm_advanced.py    # Same as ask_llm.py (alternate entrypoint)
│
├── services/
│   └── checkout/
│       ├── app.py         # Flask app + prometheus_client metrics on :8000
│       └── requirements.txt
│
└── mcp/
    ├── server.py         # Metrics API: p50/p95/p99, request_rate, query (PromQL)
    └── requirements.txt
```

---

## Quick Start

1. **Start the stack** (checkout, Prometheus, mcp-metrics):

   ```bash
   docker compose up -d
   ```

2. **Generate some traffic** (so Prometheus has data):

   ```bash
    watch -n 5 curl localhost:8080/checkout (Queries checkout every 5 seconds)
   ```

3. **Run the LLM investigator** (requires Ollama running with a tool-capable model):

   ```bash
   pip install -r requirements.txt
   python ask_llm.py
   ```

   The script will call the metrics tools (p50, p95, p99, request rate, etc.) and print a short report.

---

## Services & Ports

| Service      | Port(s)      | Description |
|-------------|--------------|-------------|
| **checkout** | 8080 (app), 8000 (metrics) | Flask app; Prometheus scrapes `:8000/metrics` |
| **prometheus** | 9090 | Prometheus UI and API |
| **mcp-metrics** | 9002 | HTTP API for latency percentiles and PromQL queries |

---

## Metrics API (mcp-metrics)


- `GET /p95_latency` – 95th percentile
- `GET /request_rate` – requests per second
- `GET /latency_histogram` – bucket distribution
- `GET /query?query=<PromQL>` – custom PromQL query

These are used by the LLM via the tool-calling flow in `ask_llm.py` / `ask_llm_advanced.py`.
