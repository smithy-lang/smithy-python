<div align="center">

<img alt="Smithy" src="docs/assets/smithy-anvil.svg" width="180">

# Smithy Python

Generate typed Python clients from your [Smithy](https://smithy.io/) model, sync and async.

[**Documentation**](https://smithy-lang.github.io/smithy-python/) ·
[Get started](https://smithy-lang.github.io/smithy-python/quickstart/) ·
[Using clients](https://smithy-lang.github.io/smithy-python/clients/) ·
[API reference](https://smithy-lang.github.io/smithy-python/reference/) ·
[Changelog](packages/smithy-python/CHANGELOG.md)

[![PyPI version](https://img.shields.io/pypi/v/smithy-python.svg)](https://pypi.org/project/smithy-python/)
[![Python versions](https://img.shields.io/pypi/pyversions/smithy-python.svg)](https://pypi.org/project/smithy-python/)
[![CI](https://github.com/smithy-lang/smithy-python/actions/workflows/ci.yml/badge.svg)](https://github.com/smithy-lang/smithy-python/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

</div>

> [!WARNING]
> Smithy Python is in active development. Interfaces may change between releases,
> and we don't recommend it for production use yet.

## Features

- [**Catch mistakes as you type**](https://smithy-lang.github.io/smithy-python/clients/#pass-input): Your editor knows your API, down to each field.
- [**Skip the paging and polling**](https://smithy-lang.github.io/smithy-python/clients/#paginate): Loop over all your results, or wait until something is ready.
- [**Retry what's worth retrying**](https://smithy-lang.github.io/smithy-python/clients/configuration/#retries): Clients retry timeouts, throttling, and server errors. You set the limits.
- [**Hook into any call**](https://smithy-lang.github.io/smithy-python/clients/interceptors/): Read or change requests and responses, for one call or all of them.

You also get [sync and async clients](https://smithy-lang.github.io/smithy-python/clients/#create-a-client),
[auth](https://smithy-lang.github.io/smithy-python/clients/configuration/#authentication), and
[streaming](https://smithy-lang.github.io/smithy-python/clients/#streaming). If you need more, you can
[swap the HTTP client](https://smithy-lang.github.io/smithy-python/clients/configuration/#http-clients) or
[extend the generator](https://smithy-lang.github.io/smithy-python/codegen/extending/).

## Quick start

You need Python 3.12 or later, [uv](https://docs.astral.sh/uv/), and the
[Smithy CLI](https://smithy.io/2.0/guides/smithy-cli/cli_installation.html), version
1.70 or later. To use pip, follow
[Get started](https://smithy-lang.github.io/smithy-python/quickstart/) instead.

Install the generator and create a project:

```bash
uv tool install smithy-python
uv init --bare --python 3.12 cheese-demo
cd cheese-demo
```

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

/// The shop doesn't have the cheese.
@error("client")
structure OutOfStock {
    @required
    message: String
}
```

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

Build the client and add it to your project:

```bash
smithy build
uv add --editable ./build/smithy/client/python-client
```

The client needs a service to call. Save the example
[`server.py`](examples/cheeseshop/server.py) in your project, and run it in a second
terminal with `uv run server.py`.

Then save this as `order.py`, and run it with `uv run order.py`:

```python
from cheeseshop import CheeseShop
from cheeseshop.models import OutOfStock

with CheeseShop(endpoint_uri="http://localhost:8000") as client:
    try:
        order = client.order_cheese(cheese="Red Leicester")
        print(f"Order placed: {order.order_id}")
    except OutOfStock as error:
        print(error.message)  # I'm afraid we're fresh out of Red Leicester.
```

For async code, use `AsyncCheeseShop` with `async with` and `await`.

## Learn more

| Guide | What it covers |
| --- | --- |
| [Generate a client](https://smithy-lang.github.io/smithy-python/codegen/clients/) | Every option, and what's in the package |
| [Generate types](https://smithy-lang.github.io/smithy-python/codegen/types/) | Typed models without a client |
| [Supported traits](https://smithy-lang.github.io/smithy-python/codegen/traits/) | Protocols, auth, and other Smithy traits |
| [Configuration](https://smithy-lang.github.io/smithy-python/clients/configuration/) | Endpoints, retries, timeouts, HTTP clients, and auth |
| [Testing](https://smithy-lang.github.io/smithy-python/clients/testing/) | Test your code without a real service |
| [Designs](https://smithy-lang.github.io/smithy-python/designs/) | How Smithy Python works, and why |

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

You need [uv](https://docs.astral.sh/uv/) and JDK 17.

```bash
make install     # Set up the workspace
make test-unit   # Run the unit tests
make docs-serve  # Preview the documentation
make help        # List every target
```

> [!NOTE]
> The JDK is only for the original Java generator's build in [`codegen`](codegen), which
> `make install` and the protocol tests still use. We plan to remove that generator, and
> the JDK requirement with it. To skip the JDK until then, run
> `uv sync --all-packages --all-extras` instead of `make install`.

Read [CONTRIBUTING.md](CONTRIBUTING.md) before you open a pull request.

## Security

Please report security issues through the
[AWS vulnerability reporting page](https://aws.amazon.com/security/vulnerability-reporting/),
not a public GitHub issue.

## License

This project is licensed under the [Apache-2.0 License](LICENSE).
