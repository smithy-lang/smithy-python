---
description: Read and change requests and responses, and package changes as plugins.
---

# Interceptors and plugins

An **interceptor** runs your code during a call. A **plugin** changes a client's
config, often to add an interceptor.

## Write an interceptor

Subclass [`Interceptor`][smithy_core.interceptors.Interceptor] and override the
hooks you need. This one logs each response:

```python
from typing import Any

from cheeseshop import CheeseShop
from smithy_core.interceptors import Interceptor, ResponseContext


class LogResponses(Interceptor[Any, Any, Any, Any]):
    def read_after_transmit(self, context: ResponseContext[Any, Any, Any]) -> None:
        print(type(context.request).__name__, context.transport_response.status)


client = CheeseShop(
    endpoint_uri="http://localhost:8000",
    interceptors=[LogResponses()],
)
client.order_cheese(cheese="Brie")
```

Each hook gets a `context`, which holds more as the call progresses:

| Attribute | Value |
| --- | --- |
| `request` | The operation's input, such as `OrderCheeseInput` |
| `transport_request` | The HTTP request |
| `transport_response` | The HTTP response |
| `response` | The operation's output, or the error |

The four type arguments are the types of the input, output, HTTP request, and
HTTP response. Use `Any` for an interceptor that works with every operation.

## Change a request

Hooks that start with `read_` can only look. Hooks that start with `modify_` return
the value to use instead:

```python
from typing import Any

from cheeseshop import CheeseShop
from smithy_core.interceptors import Interceptor, RequestContext
from smithy_http import Field


class AddTraceId(Interceptor[Any, Any, Any, Any]):
    def modify_before_signing(self, context: RequestContext[Any, Any]) -> Any:
        request = context.transport_request
        request.fields.set_field(Field(name="X-Trace-Id", values=["trace-1"]))
        return request


client = CheeseShop(
    endpoint_uri="http://localhost:8000",
    interceptors=[AddTraceId()],
)
```

## Choose a hook

Hooks run in this order. The ones in the middle run again for each retry:

| When | Hooks |
| --- | --- |
| Before the request is built | `read_before_execution`, `modify_before_serialization`, `read_before_serialization` |
| Once it's built | `read_after_serialization`, `modify_before_retry_loop` |
| **Each attempt:** signing | `read_before_attempt`, `modify_before_signing`, `read_before_signing`, `read_after_signing` |
| **Each attempt:** sending | `modify_before_transmit`, `read_before_transmit`, `read_after_transmit` |
| **Each attempt:** reading the response | `modify_before_deserialization`, `read_before_deserialization`, `read_after_deserialization` |
| **Each attempt:** finishing | `modify_before_attempt_completion`, `read_after_attempt` |
| When the call ends | `modify_before_completion`, `read_after_execution` |

Change headers in `modify_before_signing`, so the signature covers them.

## Plugins

A plugin is any callable that takes a config and changes it:

```python
from cheeseshop import CheeseShop, Config


def trace(config: Config) -> None:
    config.interceptors.append(AddTraceId())


client = CheeseShop(endpoint_uri="http://localhost:8000", plugins=[trace])
```

Every operation also takes `plugins`, which apply to that call only:

```python
client.order_cheese(cheese="Brie", plugins=[trace])
```

To build a plugin into every client you generate, write a
[codegen integration](../codegen/extending.md).
