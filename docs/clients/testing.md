---
description: Test code that uses a generated client without a network.
---

# Testing

`smithy-http` includes a mock HTTP client, so you can test code that uses a
generated client without a server.

Queue the responses you want, and pass the mock as the client's `transport`:

=== "Sync"

    ```python title="test_orders.py"
    from cheeseshop import CheeseShop
    from smithy_http.testing import MockHTTPClient


    def test_order_cheese() -> None:
        http = MockHTTPClient()
        http.add_response(
            status=200,
            headers=[("smithy-protocol", "rpc-v2-json")],
            body=b'{"orderId": "order-1"}',
        )

        with CheeseShop(endpoint_uri="https://test", transport=http) as client:
            order = client.order_cheese(cheese="Brie")

        assert order.order_id == "order-1"
        assert http.call_count == 1
    ```

=== "Async"

    ```python title="test_orders.py"
    from cheeseshop import AsyncCheeseShop
    from smithy_http.aio.testing import AsyncMockHTTPClient


    async def test_order_cheese() -> None:
        http = AsyncMockHTTPClient()
        http.add_response(
            status=200,
            headers=[("smithy-protocol", "rpc-v2-json")],
            body=b'{"orderId": "order-1"}',
        )

        async with AsyncCheeseShop(endpoint_uri="https://test", transport=http) as client:
            order = await client.order_cheese(cheese="Brie")

        assert order.order_id == "order-1"
        assert http.call_count == 1
    ```

    Async tests need [pytest-asyncio](https://pytest-asyncio.readthedocs.io/) with
    `asyncio_mode = "auto"`.

The headers and body must match your service's protocol. These are for RPCv2 JSON.

## Check what was sent

The mock keeps each request, in order:

```python
request = http.captured_requests[0]
assert request.destination.path == "/service/CheeseShop/operation/OrderCheese"
```

## Test an error

Queue the error the way the service would send it:

```python
import pytest
from cheeseshop import CheeseShop
from cheeseshop.models import OutOfStock
from smithy_http.testing import MockHTTPClient


def test_out_of_stock() -> None:
    http = MockHTTPClient()
    http.add_response(
        status=400,
        headers=[("smithy-protocol", "rpc-v2-json")],
        body=b'{"__type": "example.cheeseshop#OutOfStock", "message": "No Brie"}',
    )

    with CheeseShop(endpoint_uri="https://test", transport=http) as client:
        with pytest.raises(OutOfStock, match="No Brie"):
            client.order_cheese(cheese="Brie")
```

A request with no queued response raises a `SmithyError`, with a
[`MockHTTPClientError`][smithy_http.testing.MockHTTPClientError] as its cause.
