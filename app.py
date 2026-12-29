"""price-service: serves hourly electricity prices for one day."""

import json
import os

from flask import Flask, jsonify

PRICES_FILE = os.environ.get(
    "PRICES_FILE", os.path.join(os.path.dirname(os.path.abspath(__file__)), "prices.json")
)

app = Flask(__name__)


def load_prices():
    with open(PRICES_FILE, encoding="utf-8") as f:
        return json.load(f)


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.get("/prices")
def prices():
    return jsonify(load_prices())


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    app.run(host="0.0.0.0", port=port)
