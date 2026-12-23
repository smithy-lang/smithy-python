# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
# --8<-- [start:server]
"""A pretend cheese shop to call. It only needs the standard library."""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer

CHEESES = ["Brie", "Camembert", "Gouda", "Red Leicester", "Wensleydale"]
OUT_OF_STOCK = {"Red Leicester"}

orders = {}  # Order IDs by client token, so a retry doesn't order twice.
checks = {}  # How many times each order's status was checked.


def list_cheeses(request):
    start = int(request.get("nextToken") or 0)
    end = start + (request.get("maxResults") or 2)
    page = {"cheeses": CHEESES[start:end]}
    return 200, page | ({"nextToken": str(end)} if end < len(CHEESES) else {})


def order_cheese(request):
    cheese = request["cheese"]
    if cheese not in CHEESES or cheese in OUT_OF_STOCK:
        message = f"I'm afraid we're fresh out of {cheese}."
        return 400, {"__type": "example.cheeseshop#OutOfStock", "message": message}
    order_id = orders.setdefault(request["clientToken"], f"order-{len(orders) + 1}")
    return 200, {"orderId": order_id}


def get_order(request):
    order_id = request["orderId"]
    checks[order_id] = checks.get(order_id, 0) + 1
    return 200, {"status": "READY" if checks[order_id] > 1 else "WRAPPING"}


OPERATIONS = {
    "/service/CheeseShop/operation/ListCheeses": list_cheeses,
    "/service/CheeseShop/operation/OrderCheese": order_cheese,
    "/service/CheeseShop/operation/GetOrder": get_order,
}


class CheeseShopHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        status, response = OPERATIONS[self.path](json.loads(body or b"{}"))
        payload = json.dumps(response).encode()
        self.send_response(status)
        self.send_header("Smithy-Protocol", "rpc-v2-json")
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


if __name__ == "__main__":
    print("The cheese shop is open at http://localhost:8000")
    HTTPServer(("localhost", 8000), CheeseShopHandler).serve_forever()
# --8<-- [end:server]
