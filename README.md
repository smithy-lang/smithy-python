# <img alt="Smithy" src="https://github.com/smithy-lang/smithy/blob/main/docs/_static/smithy-anvil.svg?raw=true" width="32"> Smithy Python

[![PyPI version](https://img.shields.io/pypi/v/smithy-python.svg)](https://pypi.org/project/smithy-python/)
[![Python versions](https://img.shields.io/pypi/pyversions/smithy-python.svg)](https://pypi.org/project/smithy-python/)
[![CI](https://github.com/smithy-lang/smithy-python/actions/workflows/ci.yml/badge.svg)](https://github.com/smithy-lang/smithy-python/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

Generate typed Python clients from [Smithy](https://smithy.io/) models, with a
code generator written in Python.

[Quick start](#quick-start) ·
[Smithy docs](https://smithy.io/2.0/index.html) ·
[Designs](designs) ·
[Changelog](packages/smithy-python/CHANGELOG.md) ·
[Contributing](CONTRIBUTING.md)

> [!WARNING]
> Smithy Python is under active development. Interfaces may change between
> releases, and we don't recommend it for production use yet.

## Features

- **Sync and async**: Every package includes a sync client and an `asyncio` client.
- **Fully typed**: Inputs, outputs, errors, and config all work with type checkers and editors.
- **Batteries included**: Retries, auth, endpoint resolution, paginators, waiters, and streaming.
- **Customizable**: Swap the HTTP client, add interceptors, or extend the generator itself.

## Installation

You need Python 3.12+ and the
[Smithy CLI](https://smithy.io/2.0/guides/smithy-cli/cli_installation.html).
Install the generator with [uv](https://docs.astral.sh/uv/):

```bash
uv tool install smithy-python
```

Or with pip:

```bash
pip install smithy-python
```

## Quick start

### 1. Define a service

Save this model as `model/cheeseshop.smithy`:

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

@error("client")
structure OutOfStock {
    @required
    message: String
}
```

New to Smithy? Start with the [Smithy quickstart](https://smithy.io/2.0/quickstart.html).

### 2. Configure the build

Add a `smithy-build.json` next to the `model` directory:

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

### 3. Generate and install the client

In your project, build the client and add it with uv:

```bash
smithy build
uv add --editable ./build/smithy/client/python-client
```

Or with pip:

```bash
smithy build
pip install --editable ./build/smithy/client/python-client
```

### 4. Call your service

With your service running at `http://localhost:8000`:

```python
from cheeseshop import CheeseShop
from cheeseshop.models import OutOfStock

with CheeseShop(endpoint_uri="http://localhost:8000") as client:
    try:
        order = client.order_cheese(cheese="Red Leicester")
        print(f"Order placed: {order.order_id}")
    except OutOfStock as error:
        print(error.message)  # e.g. "I'm afraid we're fresh out of Red Leicester."
```

The async client has the same interface:

```python
import asyncio

from cheeseshop import AsyncCheeseShop


async def main() -> None:
    async with AsyncCheeseShop(endpoint_uri="http://localhost:8000") as client:
        order = await client.order_cheese(cheese="Camembert")
        print(f"Order placed: {order.order_id}")


asyncio.run(main())
```

## Supported protocols

The generator picks the protocol from the trait on your service.

| Protocols | Smithy package |
| --- | --- |
| [`rpcv2Cbor`](https://smithy.io/2.0/additional-specs/protocols/smithy-rpc-v2.html), [`rpcv2Json`](https://smithy.io/2.0/additional-specs/protocols/smithy-rpc-v2-json.html) | `smithy-protocol-traits` |
| [`restJson1`, `restXml`, `awsJson1_0`, `awsJson1_1`, `awsQuery`, `ec2Query`](https://smithy.io/2.0/aws/protocols/index.html) | `smithy-aws-traits` |

## Customizing clients

Pass any config field to the client as a keyword argument:

```python
from typing import Any

from cheeseshop import CheeseShop
from smithy_core.interceptors import Interceptor, RequestContext
from smithy_core.retries import RetryStrategyOptions


class LogRequests(Interceptor[Any, Any, Any, Any]):
    def read_before_transmit(self, context: RequestContext[Any, Any]) -> None:
        print(f"Sending {context.request}")


client = CheeseShop(
    endpoint_uri="http://localhost:8000",
    retry_strategy=RetryStrategyOptions(max_attempts=5),
    interceptors=[LogRequests()],
)
```

| Interface | Use it to |
| --- | --- |
| `interceptors` | Read or modify requests and responses at each step of a call. |
| `plugins` | Change config for a whole client, or for a single call. |
| `retry_strategy` | Control retry attempts and backoff. |
| `transport` | Choose the HTTP client: `urllib3` (sync default), `aiohttp` (async default), `awscrt`, or your own. |
| `auth_schemes` | Add or replace the ways requests are authenticated. |

To change the generated code itself, write a
[`CodegenIntegration`](designs/codegen/client.md#integrations).

## Generating only types

Use `generate types` to get a package of typed models without a client. Replace
the `command` in `smithy-build.json` with:

```json
["smithy-python", "generate", "types", "--package", "cheeseshop-types", "--package-version", "0.1.0"]
```

Run `smithy-python generate types --help` to see options for selecting shapes.

## Packages

| Package | Description |
| --- | --- |
| [`smithy-python`](packages/smithy-python) | Code generator for clients and types |
| [`smithy-core`](packages/smithy-core) | Core interfaces, retries, auth, and interceptors |
| [`smithy-http`](packages/smithy-http) | HTTP clients, bindings, and protocols |
| [`smithy-json`](packages/smithy-json), [`smithy-cbor`](packages/smithy-cbor), [`smithy-xml`](packages/smithy-xml) | Serialization formats |
| [`smithy-aws-core`](packages/smithy-aws-core) | AWS credentials, config, endpoints, and protocols |
| [`smithy-aws-event-stream`](packages/smithy-aws-event-stream) | Amazon Event Stream support |
| [`smithy-aws-checksums`](packages/smithy-aws-checksums) | Native checksum algorithms |
| [`aws-sdk-signers`](packages/aws-sdk-signers) | Standalone AWS request signers |
| [`smithy-test`](packages/smithy-test) | Test helpers for generated clients |

Looking for AWS service clients? See the
[AWS SDK for Python](https://github.com/aws/aws-sdk-python).

## Development

You need [uv](https://docs.astral.sh/uv/) and JDK 17+. The JDK is only for the
protocol test build and the original Java generator in [`codegen`](codegen).

```bash
make install    # Set up the workspace
make test-unit  # Run the unit tests
make help       # List every target
```

See [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request, and
[`designs`](designs) for how things work and why.

## Security

Please report security issues through the
[AWS vulnerability reporting page](https://aws.amazon.com/security/vulnerability-reporting/),
not a public GitHub issue.

## License

This project is licensed under the [Apache-2.0 License](LICENSE).
