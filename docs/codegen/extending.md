---
description: Change generated clients with a CodegenIntegration.
---

# Extend the generator

An integration changes the code `smithy-python` generates. Use one when every
client you generate needs something the model can't express, such as a company
header or a different README.

To change the behavior of one client in your own app, you don't need this. Use
[config](../clients/configuration.md) or
[an interceptor](../clients/interceptors.md).

## Write an integration

Subclass [`CodegenIntegration`][smithy_python.integrations.CodegenIntegration] and
override the hooks you need. This one adds a support section to the README of
every client:

```python title="src/cheese_codegen/__init__.py"
from smithy_python.clients import ClientPlan
from smithy_python.integrations import CodegenIntegration
from smithy_python.model import ServiceShape


class SupportReadme(CodegenIntegration):
    def matches(self, service: ServiceShape) -> bool:
        return service.id.namespace.startswith("example.")

    def readme(self, plan: ClientPlan, readme: str) -> str:
        return f"{readme}\n### Support\n\nAsk in #cheese-shop.\n"
```

`matches` decides which services the integration applies to. It returns `False`
by default, so an integration without it does nothing.

## Change how clients behave

To change what a client does, rather than its files, return a
[plugin](../clients/interceptors.md#plugins) from `client_plugins`. This one makes
every client apply `company_header` from a package called `acme_runtime`:

```python
from smithy_python.clients import ClientPlan
from smithy_python.dependencies import Dependency
from smithy_python.integrations import ClientMode, CodegenIntegration
from smithy_python.model import ServiceShape
from smithy_python.symbols import TypeReference

COMPANY_HEADER = TypeReference(
    name="company_header",
    module="acme_runtime",
    dependencies=(Dependency("acme-runtime", "~=1.0", "runtime"),),
)


class CompanyHeader(CodegenIntegration):
    def matches(self, service: ServiceShape) -> bool:
        return service.id.namespace.startswith("example.")

    def client_plugins(
        self, plan: ClientPlan, mode: ClientMode, package: str
    ) -> tuple[TypeReference, ...]:
        return (COMPANY_HEADER,)
```

Generated clients import the plugin when they run, so publish it in its own
package. `dependencies` adds that package to each client's `pyproject.toml`.

## Register it

Add an entry point in the `smithy_python.integrations` group:

```toml title="pyproject.toml"
[project]
name = "cheese-codegen"
version = "0.1.0"
dependencies = ["smithy-python"]

[project.entry-points."smithy_python.integrations"]
support-readme = "cheese_codegen:SupportReadme"
```

Install the package in the same environment as `smithy-python`:

=== "uv"

    ```bash
    uv tool install smithy-python --with ./cheese-codegen
    ```

=== "pip"

    ```bash
    pip install ./cheese-codegen
    ```

The generator finds it on the next build, with no change to `smithy-build.json`.

## Hooks

These are the ones you're most likely to need:

| Hook | Changes |
| --- | --- |
| `preprocess_model` | The model, before anything is planned |
| `client_names` | The names of the clients and configs |
| `client_plugins` | [Plugins](../clients/interceptors.md#plugins) that every client applies |
| `operation_plugins` | Plugins that one operation applies |
| `client_base` | The class that clients extend |
| `write_client_methods` | Extra methods on the client |
| `write_files` | Extra modules and files |
| `readme` | The package's README |

See the [API reference][smithy_python.integrations.CodegenIntegration] for all of
them, and the [client generation design](../designs/codegen/client.md#integrations)
for how they fit together.
