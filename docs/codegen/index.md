---
description: How Smithy Python turns a model into a Python package.
---

# Code generation

`smithy-python` reads a Smithy model and writes an installable Python package.
It's a normal Python command, and you only need it while generating. The
packages it writes never depend on it.

```mermaid
flowchart LR
    model[Smithy model] -->|smithy build| generator[smithy-python]
    generator --> package[Python package]
```

The Smithy CLI loads and validates your model, then passes it to `smithy-python`
as JSON. The generated package holds what's specific to your service, and gets
everything else from the shared [runtime packages](../reference/index.md).

## Choose what to generate

| Command | Writes | Use it when |
| --- | --- | --- |
| [`generate client`](clients.md) | Sync and async clients, with their models | You want to call a service |
| [`generate types`](types.md) | Models only | You want typed data with no service calls |

## Two ways to run it

=== "From smithy build"

    Add a `run` plugin to `smithy-build.json`, and `smithy build` runs the
    generator for you. We recommend this for most projects.

    ```json
    "plugins": {
        "run::python-client": {
            "command": [
                "smithy-python", "generate", "client",
                "--package", "cheeseshop",
                "--package-version", "0.1.0"
            ]
        }
    }
    ```

    The name after `run::` is yours to choose. The package goes in
    `build/smithy/<projection>/<name>`.

=== "Directly"

    Use this in scripts and other build tools. `smithy ast` converts the model
    to JSON AST, Smithy's JSON format for models.

    ```bash
    smithy ast model > model.json
    smithy-python generate client \
        --model model.json \
        --output cheeseshop-client \
        --package cheeseshop \
        --package-version 0.1.0
    ```

    `smithy ast` reads its dependencies from `smithy-build.json`. Leave out
    `--model` to read the model from standard input.

## Set up a shared project

To give everyone the same generator version, run it with `uvx`, which comes with uv:

```json
"command": [
    "uvx", "smithy-python@0.9.0", "generate", "client",
    "--package", "cheeseshop",
    "--package-version", "0.1.0"
]
```

`smithy build` then downloads that version if it needs to, so nobody has to install
the generator. If you don't commit the generated client, run `smithy build` in a new
clone before `uv sync` or `uv run`, which need the client to exist.

## Next steps

- [Generate a client](clients.md)
- [Generate types](types.md)
- [Supported traits](traits.md)
- [Extend the generator](extending.md)
