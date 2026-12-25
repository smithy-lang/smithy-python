---
description: Install Smithy Python, generate a client, and call a service.
---

# Get started

In this guide you'll describe a small cheese shop in Smithy, generate a Python
client for it, and place an order.

??? tip "Why a cheese shop?"

    Python is named after Monty Python, and PyPI is nicknamed the Cheese Shop after
    [their sketch](https://en.wikipedia.org/wiki/Cheese_Shop_sketch) about a shop with
    no cheese. Ours has some, just not Red Leicester.
    { #why-cheese }

## Install the tools

You need:

- Python 3.12 or later
- [uv](https://docs.astral.sh/uv/getting-started/installation/), or pip
- The [Smithy CLI](https://smithy.io/2.0/guides/smithy-cli/cli_installation.html),
  version 1.70 or later

Install the generator and create a project:

=== "uv"

    ```bash
    uv tool install smithy-python
    uv init --bare --python 3.12 cheese-demo
    cd cheese-demo
    ```

=== "pip"

    ```bash
    mkdir cheese-demo && cd cheese-demo
    python3 -m venv .venv
    source .venv/bin/activate
    pip install smithy-python
    ```

## Write the model

Save this as `model/cheeseshop.smithy`:

```smithy
$version: "2.0"

namespace example.cheeseshop

use smithy.protocols#rpcv2Json

/// Purveyors of fine cheese.
@rpcv2Json
service CheeseShop {
    version: "1972-11-30"
    operations: [OrderCheese]
}

/// Orders a cheese, if there is any.
operation OrderCheese {
    input := {
        @required
        cheese: String

        @idempotencyToken
        clientToken: String
    }

    output := {
        @required
        orderId: String
    }

    errors: [OutOfStock]
}

/// The shop doesn't have the cheese.
@error("client")
structure OutOfStock {
    @required
    message: String
}
```

The `@rpcv2Json` trait sets the [protocol](codegen/traits.md#protocols), the
format of requests and responses. The client fills in `clientToken` for you, so
a service can tell a retry from a second order.

!!! tip "New to Smithy?"

    Everything you define in a model is a *shape*: services, operations,
    structures, and more. The
    [Smithy quickstart](https://smithy.io/2.0/quickstart.html) explains them.

## Generate the client

Save this as `smithy-build.json`, next to the `model` directory:

```json
{
    "version": "1.0",
    "sources": ["model"],
    "maven": {
        "dependencies": ["software.amazon.smithy:smithy-protocol-traits:1.70.0"]
    },
    "projections": {
        "client": {
            "plugins": {
                "run::python-client": {
                    "command": [
                        "smithy-python", "generate", "client",
                        "--package", "cheeseshop",
                        "--package-version", "0.1.0"
                    ]
                }
            }
        }
    }
}
```

`client` is a *projection*, which is a named build of your model. Its `run` plugin
runs the generator, and `python-client` names the output directory.

Build the model and install the client:

=== "uv"

    ```bash
    smithy build
    uv add --editable ./build/smithy/client/python-client
    ```

=== "pip"

    ```bash
    smithy build
    pip install --editable ./build/smithy/client/python-client
    ```

`smithy` is the Smithy CLI. It checks your model, then runs `smithy-python` to write
the client. `--editable` means that when you change the model, you only need to build again.

## Start a service

The client needs something to call. Save this example service as `server.py`:

???+ example "server.py"

    ```python
    --8<-- "examples/cheeseshop/server.py:server"
    ```

In a second terminal, run it from the `cheese-demo` directory:

=== "uv"

    ```bash
    uv run server.py
    ```

=== "pip"

    ```bash
    python3 server.py
    ```

## Call it

Save this as `order.py`:

=== "Sync"

    ```python
    from cheeseshop import CheeseShop
    from cheeseshop.models import OutOfStock

    with CheeseShop(endpoint_uri="http://localhost:8000") as client:
        order = client.order_cheese(cheese="Wensleydale")
        print(f"Order placed: {order.order_id}")

        try:
            client.order_cheese(cheese="Red Leicester")
        except OutOfStock as error:
            print(error.message)
    ```

=== "Async"

    ```python
    import asyncio

    from cheeseshop import AsyncCheeseShop
    from cheeseshop.models import OutOfStock


    async def main() -> None:
        async with AsyncCheeseShop(endpoint_uri="http://localhost:8000") as client:
            order = await client.order_cheese(cheese="Wensleydale")
            print(f"Order placed: {order.order_id}")

            try:
                await client.order_cheese(cheese="Red Leicester")
            except OutOfStock as error:
                print(error.message)


    asyncio.run(main())
    ```

Run it:

=== "uv"

    ```bash
    uv run order.py
    ```

=== "pip"

    ```bash
    python order.py
    ```

You should see:

```text
Order placed: order-1
I'm afraid we're fresh out of Red Leicester.
```

## Next steps

- [Use the client](clients/index.md): inputs, errors, paginators, and waiters.
- [Configure the client](clients/configuration.md): retries, timeouts, and auth.
- [Generate a client](codegen/clients.md): every option, and what's in the package.
