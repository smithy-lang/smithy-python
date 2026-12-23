---
description: Generate typed Python models without a client.
---

# Generate types

`smithy-python generate types` writes a package of typed models with no client.
Use it to share data shapes between projects, or for data that isn't tied to a
service.

Add it to a projection in `smithy-build.json`, on its own or next to a client:

```json
"plugins": {
    "run::python-types": {
        "command": [
            "smithy-python", "generate", "types",
            "--package", "cheeseshop-types",
            "--package-version", "0.1.0"
        ]
    }
}
```

After `smithy build`, install `build/smithy/client/python-types` and import the
models. This example uses the
[full cheese shop model](https://github.com/smithy-lang/smithy-python/tree/develop/examples/cheeseshop):

```python
from cheeseshop_types.models import Wrapping

wrapping = Wrapping(paper="brown", ribbon="string")
```

## Choose which shapes to generate

By default you get every structure, union, enum, and error in the model, except
operation inputs and outputs. That includes shapes from your Maven dependencies, which
`--service` or `--selector` can leave out:

| Option | Effect |
| --- | --- |
| `--service SHAPE_ID` | Only shapes the service uses. |
| `--selector SELECTOR` | Only shapes that match a [Smithy selector](https://smithy.io/2.0/spec/selectors.html), and the shapes they refer to. |
| `--include-operation-io` | Also operation inputs and outputs. |

For example, this generates only the shapes in one namespace:

```json
"command": [
    "smithy-python", "generate", "types",
    "--package", "cheeseshop-types",
    "--package-version", "0.1.0",
    "--selector", "[id|namespace = 'example.cheeseshop']"
]
```

`--package-description`, `--model`, and `--output` work as they do for
[clients](clients.md#options).
