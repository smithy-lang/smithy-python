---
description: Set the endpoint, retries, timeouts, HTTP client, and auth.
---

# Configuration

Pass config fields to the client as keyword arguments:

```python
from cheeseshop import CheeseShop

client = CheeseShop(endpoint_uri="http://localhost:8000")
```

To reuse the same settings, create a `Config`, or an `AsyncConfig` for async
clients:

```python
from cheeseshop import CheeseShop, Config

config = Config(endpoint_uri="http://localhost:8000")
client = CheeseShop(config)
```

## Fields

Every client has these. A model can add more, such as `token` for bearer auth.

| Field | Sets |
| --- | --- |
| `endpoint_uri` | The URL to send requests to |
| `retry_strategy` | [How failed requests are retried](#retries) |
| `http_request_config` | [Settings for each HTTP request](#timeouts) |
| `transport` | [The HTTP client](#http-clients) |
| `interceptors` | [Hooks into each call](interceptors.md) |
| `auth_schemes`, `auth_scheme_resolver` | [How requests are authenticated](#authentication) |
| `endpoint_resolver` | How the endpoint is chosen, in place of the model's rules |
| `protocol` | The protocol, in place of the model's |

## Retries

Clients retry timeouts, throttling, and other errors that are safe to retry. By
default they make up to three attempts, and wait longer after each one.

```python
from cheeseshop import CheeseShop
from smithy_core.retries import RetryStrategyOptions

client = CheeseShop(
    endpoint_uri="http://localhost:8000",
    retry_strategy=RetryStrategyOptions(max_attempts=5),
)
```

Set `max_attempts=1` to turn retries off. Set `retry_mode="adaptive"` to also slow
down when the service is throttling you.

## Timeouts

Set how long to wait for a response, in seconds:

```python
from cheeseshop import CheeseShop
from smithy_http.interfaces import HTTPRequestConfiguration

client = CheeseShop(
    endpoint_uri="http://localhost:8000",
    http_request_config=HTTPRequestConfiguration(read_timeout=5),
)
```

This applies to each attempt, so a call with retries can take longer. The time
allowed to connect is a setting of the [HTTP client](#http-clients).

!!! warning "Needs smithy-http newer than 0.13.0"

    Version 0.13.0 accepts `read_timeout` but ignores it. `AWSCRTHTTPClient`
    doesn't support it yet.

## HTTP clients

| HTTP client | Works with | Package to add |
| --- | --- | --- |
| [`Urllib3HTTPClient`][smithy_http.urllib3.Urllib3HTTPClient] | Sync clients (default) | Included |
| [`AIOHTTPClient`][smithy_http.aio.aiohttp.AIOHTTPClient] | Async clients (default) | Included |
| [`AWSCRTHTTPClient`][smithy_http.aio.crt.AWSCRTHTTPClient] | Async clients | `smithy-http[awscrt]` |

To change an HTTP client's settings, create it yourself:

```python
from cheeseshop import CheeseShop
from smithy_http.urllib3 import Urllib3HTTPClient, Urllib3HTTPClientConfig

client = CheeseShop(
    endpoint_uri="http://localhost:8000",
    transport=Urllib3HTTPClient(
        client_config=Urllib3HTTPClientConfig(
            connect_timeout=2,
            max_pool_connections=50,
        )
    ),
)
```

Use `AWSCRTHTTPClient` for HTTP/2, which event streams in both directions need. To
use another library, implement
[`HTTPClient`][smithy_http.interfaces.HTTPClient] or
[`AsyncHTTPClient`][smithy_http.aio.interfaces.AsyncHTTPClient].

## Authentication

What you pass depends on the model's auth trait:

| Trait | Pass |
| --- | --- |
| `@httpBearerAuth` | `token="..."` |
| `@httpApiKeyAuth` | `api_key="..."` |

For example, if the cheese shop used `@httpBearerAuth`:

```python
client = CheeseShop(endpoint_uri="https://cheese.example.com", token="...")
```

Bearer tokens are only sent over `https`, even to localhost. To test without TLS,
use the [mock HTTP client](testing.md).

### Credentials that expire

Pass a resolver instead, as `token_identity_resolver` or
`api_key_identity_resolver`. The client asks it for the current value on each call.
This one reads a token that another program keeps fresh:

```python
from pathlib import Path

from smithy_core.interfaces.identity import IdentityResolver
from smithy_http.identity import TokenIdentity, TokenIdentityProperties


class TokenFile(IdentityResolver[TokenIdentity, TokenIdentityProperties]):
    def get_identity(self, *, properties: TokenIdentityProperties) -> TokenIdentity:
        return TokenIdentity(token=Path("token.txt").read_text().strip())


client = CheeseShop(
    endpoint_uri="https://cheese.example.com",
    token_identity_resolver=TokenFile(),
)
```

For an async client, implement
[`AsyncIdentityResolver`][smithy_core.aio.interfaces.identity.AsyncIdentityResolver].
The [auth design](../designs/auth.md) covers caching and combining resolvers.
