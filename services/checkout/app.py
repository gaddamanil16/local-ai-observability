import time
import random
from flask import Flask
from prometheus_client import Histogram, start_http_server

app = Flask(__name__)

LATENCY = Histogram(
    "checkout_latency_seconds",
    "Checkout request latency"
)

@app.route("/checkout")
def checkout():
    with LATENCY.time():
        # Intentional bug
        if random.random() < 0.3:
            time.sleep(2)
        else:
            time.sleep(0.1)

    return "ok\n"

if __name__ == "__main__":
    start_http_server(8000, addr="0.0.0.0")
    app.run(host="0.0.0.0", port=8080, threaded=True)

