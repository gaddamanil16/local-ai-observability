import requests
import json

LLM_URL = "http://localhost:11434/v1/chat/completions"
MCP_METRICS_URL = "http://localhost:9002"

ENDPOINTS = {
    "p95_latency": "/p95_latency",
    "request_rate": "/request_rate",
    "latency_histogram": "/latency_histogram",
    "query_prometheus": "/query",
}

def call_tool(name: str, arguments: dict) -> str:
    """Execute a tool and return the result as a string."""
    try:
        if name in ENDPOINTS and name != "query_prometheus":
            r = requests.get(f"{MCP_METRICS_URL}{ENDPOINTS[name]}", timeout=10)
        elif name == "query_prometheus":
            q = arguments.get("query", "").strip()
            if not q:
                return json.dumps({"error": "Missing 'query' argument"})
            r = requests.get(f"{MCP_METRICS_URL}/query", params={"query": q}, timeout=10)
        else:
            return json.dumps({"error": f"Unknown tool: {name}"})

        if r.status_code != 200:
            return json.dumps({
                "error": f"Metrics server returned HTTP {r.status_code}",
                "body": r.text[:500] if r.text else "(empty)"
            })
        if not r.text or not r.text.strip():
            return json.dumps({"error": "Empty response from metrics server"})
        return json.dumps(r.json())
    except requests.exceptions.RequestException as e:
        return json.dumps({"error": f"Request failed: {e!s}"})
    except json.JSONDecodeError:
        return json.dumps({
            "error": "Metrics server returned non-JSON",
            "raw": r.text[:500] if r.text else "(empty)"
        })

prompt = """
Checkout latency is spiking in production. Investigate using Prometheus metrics.

Use the available tools to gather:
- Latency percentiles (p95) so we know how bad the tail is
- Request rate to see traffic level
- Optionally latency histogram or custom PromQL for more detail

Then provide a concise report that:
1. States the current metrics (with numbers: p95 in seconds, requests/sec)
2. Interprets what they mean (e.g. "p99 >> p50 indicates slow outliers")
3. Suggests likely causes or next steps (e.g. check for blocking, DB, or resource limits)
"""

tools = [
    {
        "type": "function",
        "function": {
            "name": "p95_latency",
            "description": "95th percentile checkout latency in seconds.",
            "parameters": {}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "request_rate",
            "description": "Checkout requests per second (rate over last 5 minutes).",
            "parameters": {}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "latency_histogram",
            "description": "Histogram bucket counts for checkout latency (distribution over buckets).",
            "parameters": {}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "query_prometheus",
            "description": "Run a custom PromQL query. Use for other metrics or different time ranges (e.g. rate(...[1m]) or [15m]).",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "PromQL expression, e.g. rate(checkout_latency_seconds_count[5m])"
                    }
                },
                "required": ["query"]
            }
        }
    },
]

messages = [{"role": "user", "content": prompt}]
max_turns = 10

for _ in range(max_turns):
    response = requests.post(LLM_URL, json={
        "model": "qwen2.5:3b-instruct-q4_K_M",
        "messages": messages,
        "tools": tools,
    })
    data = response.json()

    if "error" in data:
        print(json.dumps(data, indent=2))
        break

    choice = data["choices"][0]
    msg = choice["message"]
    finish_reason = choice.get("finish_reason", "")

    messages.append({
        "role": "assistant",
        "content": msg.get("content") or "",
        "tool_calls": msg.get("tool_calls"),
    })

    if finish_reason == "stop":
        # Final answer
        print(msg.get("content", ""))
        break

    if finish_reason == "tool_calls" and msg.get("tool_calls"):
        # Run tools and add results to conversation
        for tc in msg["tool_calls"]:
            tid = tc["id"]
            name = tc["function"]["name"]
            args = json.loads(tc["function"].get("arguments") or "{}")
            result = call_tool(name, args)
            messages.append({
                "role": "tool",
                "tool_call_id": tid,
                "content": result,
            })
    else:
        print(msg.get("content", ""))
        break
else:
    print("Max turns reached; ending without final answer.")

