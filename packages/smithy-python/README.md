# smithy-python

`smithy-python` provides Python-native code generation for Smithy models.
Standalone types generation and RPCv2 CBOR client generation are available.

```console
smithy-python generate client [OPTIONS]
smithy-python generate types [OPTIONS]
```

`generate types` produces an installable package containing compact schemas, lazy
runtime models, and a complete static typing surface. Run
`smithy-python generate types --help` for artifact settings.

`generate client` produces an importable client package for one service. Run
`smithy-python generate client --help` for artifact settings.

## Inspect generated files in Python

Use the same protocols and integrations for planning and generation. Each
render produces a read-only snapshot of the package. Inspect the text before
writing it to disk.

```python
from pathlib import Path

from smithy_python.clients import ClientGenerator
from smithy_python.generation import ClientSettings
from smithy_python.model import load_model

settings = ClientSettings("example", "1.0.0", None)
model = load_model(Path("model.json").read_bytes())
generator = ClientGenerator.from_model(model, settings)
files = generator.render()
print(files["pyproject.toml"])
files.write_to("build/client")
```

By default, Python callers use the core protocols and no integrations. Pass
`protocols` and `integrations` explicitly to customize the generator. The CLI
continues to load AWS support and installed integrations.

The generator copies the protocol registry and integration sequence at
construction. Create a new generator when registrations or planning inputs
change.

Call `generator.resolve()` to validate the service before rendering, or let
the first render do it. Later renders reuse the selected integrations, auth
schemes and endpoint rules. Each render gets fresh writers and dependencies
and runs output hooks such as `readme` and `write_files` again.

If you supply a context to `generator.generate(context)`, use
`context.files.render()` to inspect its output or `context.files.commit(output)`
to render and write in one step.
