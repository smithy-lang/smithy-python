<div align="center">

<img alt="Smithy" src="https://smithy-lang.github.io/smithy-python/assets/smithy-anvil.svg" width="140">

# smithy-python

Generate typed Python clients from your Smithy model, sync and async.

[**Documentation**](https://smithy-lang.github.io/smithy-python/) ·
[Get started](https://smithy-lang.github.io/smithy-python/quickstart/) ·
[GitHub](https://github.com/smithy-lang/smithy-python) ·
[Changelog](https://github.com/smithy-lang/smithy-python/blob/develop/packages/smithy-python/CHANGELOG.md)

</div>

[Smithy](https://smithy.io/) is a language for describing services and their data.
`smithy-python` turns that description into a Python package you can install and call.

**Smithy Python is in active development.** Interfaces may change between releases, and
we don't recommend it for production use yet.

## Install

You need Python 3.12 or later, and the
[Smithy CLI](https://smithy.io/2.0/guides/smithy-cli/cli_installation.html), version 1.70
or later.

```bash
uv tool install smithy-python
```

Or use pip, in a virtual environment that's active when you run `smithy build`:

```bash
pip install smithy-python
```

## Generate a client

New to Smithy? [Get started](https://smithy-lang.github.io/smithy-python/quickstart/) has
a model to copy and a service to call.

If you already have a model, add this projection to your `smithy-build.json`:

```json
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
```

Build the client and add it to your project:

```bash
smithy build
uv add --editable ./build/smithy/client/python-client
```

With pip, use `pip install --editable` instead of `uv add --editable`. Then call your
service:

```python
from cheeseshop import CheeseShop

with CheeseShop(endpoint_uri="http://localhost:8000") as client:
    order = client.order_cheese(cheese="Wensleydale")
    print(order.order_id)
```

Generated clients don't need `smithy-python` to run. They use smaller runtime packages,
such as `smithy-core` and `smithy-http`.

To get typed models without a client, use
[`generate types`](https://smithy-lang.github.io/smithy-python/codegen/types/) instead.

## Supported protocols

- Smithy RPC v2 CBOR and JSON
- AWS JSON 1.0 and 1.1
- AWS REST JSON and REST XML
- AWS Query and EC2 Query

See [supported traits](https://smithy-lang.github.io/smithy-python/codegen/traits/) for
auth, pagination, waiters, and everything else the generator reads from your model.

Looking for AWS service clients? See the
[AWS SDK for Python](https://github.com/aws/aws-sdk-python).
