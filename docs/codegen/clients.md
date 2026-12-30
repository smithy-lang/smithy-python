---
description: Options for generating a client, and what the package contains.
---

# Generate a client

`smithy-python generate client` writes a package with a sync and an async client
for one service. [Get started](../quickstart.md) walks through a full example.

## Options

| Option | Required | Purpose |
| --- | --- | --- |
| `--package` | Yes | The package name. Dashes become underscores in the import name. |
| `--package-version` | Yes | The package version, such as `0.1.0`. |
| `--package-description` | No | The description in `pyproject.toml`. |
| `--service` | If the model has several | The service's shape ID, such as `example.cheeseshop#CheeseShop`. |
| `--protocol` | No | The protocol's shape ID, for a service that has more than one. |
| `--model` | No | The JSON AST file to read. Defaults to standard input. |
| `--output` | Outside `smithy build` | The directory to write to. |

Don't pass `--model` or `--output` inside `smithy build`. It sets both.

## What's in the package

For the cheese shop, the generator writes:

```text
python-client/
├── pyproject.toml
├── README.md
├── src/cheeseshop/
│   ├── __init__.py       # Exports the clients and configs
│   ├── client.py         # CheeseShop
│   ├── config.py         # Config
│   ├── models.py         # Inputs, outputs, errors, and other shapes
│   ├── models.pyi        # Types for editors and type checkers
│   ├── aio/
│   │   ├── client.py     # AsyncCheeseShop
│   │   └── config.py     # AsyncConfig
│   └── _private/         # Schemas and endpoint rules
└── tests/                # Tests generated from the model
```

Import from the package itself or from `models`. Anything under `_private` can
change whenever you regenerate.

!!! warning "Don't edit generated files"

    The next build replaces them. To change the output, change the model or
    [extend the generator](extending.md).

## How names map to Python

| Smithy | Python |
| --- | --- |
| `service CheeseShop` | `CheeseShop` and `AsyncCheeseShop` |
| `operation OrderCheese` | `client.order_cheese()` |
| Input and output of `OrderCheese` | `OrderCheeseInput` and `OrderCheeseOutput` |
| `clientToken: String` | `client_token: str` |
| `@paginated` operation `ListCheeses` | `client.paginate_list_cheeses()` |
| `@waitable` waiter `OrderReady` | `client.wait_until_order_ready()` |
| `@error` structure `OutOfStock` | `OutOfStock`, a subclass of `ServiceError` |

## Clients for AWS services

A service with the `aws.api#service` trait gets a client built for AWS:

- The clients are named after the SDK ID, such as `DynamoDBClient` and
  `AsyncDynamoDBClient`.
- Config comes from environment variables and shared AWS config files. Create one
  with `resolve()`.
- Requests are signed with SigV4 and the default credentials chain. A client
  whose service supports SigV4a uses it when `auth_scheme_preference` or the
  endpoint picks it.

If you want a client for an AWS service, use the
[AWS SDK for Python](https://github.com/aws/aws-sdk-python), which publishes them
ready to install.
