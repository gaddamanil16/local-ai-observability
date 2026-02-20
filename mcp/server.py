from flask import Flask, jsonify, request
import requests

app = Flask(__name__)

PROM_URL = "http://prometheus:9090/api/v1/query"

def run_prometheus_query(promql):
    r = requests.get(PROM_URL, params={"query": promql}, timeout=10)
    return r.json()


@app.route("/p95_latency")
def p95_latency():
    """95th percentile checkout latency in seconds."""
    data = run_prometheus_query(
        "histogram_quantile(0.95, rate(checkout_latency_seconds_bucket[5m]))"
    )
    return jsonify(data)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=9002)
