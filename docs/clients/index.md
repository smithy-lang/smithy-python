---
description: Call operations, handle errors, paginate, wait, and stream.
---

# Using clients

This guide covers what you can do with a generated client. The examples use the
full cheese shop in
[`examples/cheeseshop`](https://github.com/smithy-lang/smithy-python/tree/develop/examples/cheeseshop),
which has more operations than the one in [Get started](../quickstart.md).

To run them, start with your project from Get started. Replace its `model`
directory, `smithy-build.json`, and `server.py` with the ones from
`examples/cheeseshop`. Then build the client again and restart the server:

=== "uv"

    ```bash
    smithy build
    uv run server.py
    ```

=== "pip"

    ```bash
    smithy build
    python3 server.py
    ```

## Create a client

Use a client as a context manager, so its connections are closed when you're
done:

=== "Sync"

    ```python
    from cheeseshop import CheeseShop

    with CheeseShop(endpoint_uri="http://localhost:8000") as client:
        order = client.order_cheese(cheese="Brie")
    ```

=== "Async"

    ```python
    import asyncio

    from cheeseshop import AsyncCheeseShop


    async def main() -> None:
        async with AsyncCheeseShop(endpoint_uri="http://localhost:8000") as client:
            order = await client.order_cheese(cheese="Brie")


    asyncio.run(main())
    ```

In a long-running app, create one client, share it, and call `client.close()`
when the app stops. The rest of this page uses the sync client. The async
client has the same methods. Use `await` to call them, and `async for` to paginate.

## Pass input

Pass an operation's input as keyword arguments. Nested structures can be models or
dictionaries:

```python
from cheeseshop.models import OrderCheeseInput, Wrapping

client.order_cheese(cheese="Brie", wrapping={"paper": "brown"})
client.order_cheese(cheese="Brie", wrapping=Wrapping(paper="brown"))
```

You can also pass the whole input as one model or dictionary:

```python
client.order_cheese(OrderCheeseInput(cheese="Brie"))
client.order_cheese({"cheese": "Brie"})
```

Your type checker checks all of these forms.

## Handle errors

Each error in the model is a Python exception in the package's `models` module:

```python
from cheeseshop.models import OutOfStock, ServiceError
from smithy_core.exceptions import (
    ClientConnectionError,
    ClientTimeoutError,
    SmithyError,
)

try:
    client.order_cheese(cheese="Red Leicester")
except OutOfStock as error:
    print(error.message)
except ServiceError as error:
    print("Another error from the model:", error)
except ClientConnectionError:
    print("Couldn't connect, or the connection was lost")
except ClientTimeoutError:
    print("No answer in time")
except SmithyError as error:
    print("Anything else that went wrong:", error)
```

Catch a class higher in this tree to handle more errors:

```text
SmithyError                        Everything Smithy Python raises
└── CallError                      A call that failed
    ├── ClientTransportError       Couldn't send the request or read the response
    │   ├── ClientConnectionError  Couldn't connect, or the connection was lost
    │   └── ClientTimeoutError     No answer in time
    └── ModeledError
        └── ServiceError           Any error in this service's model
            └── OutOfStock         One specific error
```

!!! warning "Needs smithy-core newer than 0.16.0"

    Version 0.16.0 doesn't have `ClientTransportError` or `ClientConnectionError`. A
    failed connection raises `ClientTimeoutError` in sync clients, and `SmithyError` in
    async ones.

Setup problems, such as a missing token or endpoint, raise other `SmithyError`
subclasses. Invalid input, such as a missing required member, raises `TypeError`.

Outputs and errors both have `response_metadata`, with the HTTP status and the
request ID, if the service sends one.

## Paginate

A `paginate_*` method requests pages as you iterate:

```python
for page in client.paginate_list_cheeses():
    print(page.cheeses)
```

If the model names the list inside each page, `items()` goes straight to it:

```python
for cheese in client.paginate_list_cheeses(max_results=2).items():
    print(cheese)
```

## Wait for something

A `wait_until_*` method polls until a resource is in the state you want.
`max_wait_time` is required, in seconds:

```python
from smithy_core.exceptions import WaiterTimeoutError

order = client.order_cheese(cheese="Gouda")

try:
    client.wait_until_order_ready(order_id=order.order_id, max_wait_time=30)
    print("Ready to collect")
except WaiterTimeoutError:
    print("Still wrapping")
```

A `WaiterFailureError` means the resource can no longer reach that state, or a
request failed.

## Streaming

**Large bodies.** An operation can stream a large body, such as a file. Pass
`bytes` or a file-like object as input. Read the output in pieces.

**Event streams.** An operation can send or receive a series of typed events over
one connection:

| Client | Send events | Receive events |
| --- | --- | --- |
| Async | Yes | Yes |
| Sync | No | Yes |

See the [event streams design](../designs/event-streams.md) for the interfaces.

## Next steps

- [Configuration](configuration.md)
- [Interceptors and plugins](interceptors.md)
- [Testing](testing.md)
