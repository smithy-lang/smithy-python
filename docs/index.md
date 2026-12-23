---
title: Home
description: Generate typed Python clients from Smithy models.
hide:
  - navigation
  - toc
  - path
---

<div class="hero" markdown>

![](assets/smithy-anvil.svg){ .hero-mark }

# Smithy Python

Describe your API in [Smithy](https://smithy.io/), a language for defining APIs.
Generate a typed Python client, sync and async.
{ .hero-tagline }

[Get started](quickstart.md){ .md-button .md-button--primary }
[Code generation guide](codegen/index.md){ .md-button }

:lucide-triangle-alert: **Under active development.** Interfaces may change, and
we don't recommend it for production yet.
{ .hero-notice }

</div>

<div class="showcase" markdown>

<div markdown>

You write a model:

```smithy
@rpcv2Json
service CheeseShop {
    version: "1972-11-30"
    operations: [OrderCheese]
}

operation OrderCheese {
    input := {
        @required
        cheese: String
    }
    output := {
        @required
        orderId: String
    }
    errors: [OutOfStock]
}
```

</div>

<div markdown>

You call a client:

```python
from cheeseshop import CheeseShop
from cheeseshop.models import OutOfStock

with CheeseShop(
    endpoint_uri="http://localhost:8000",
) as client:
    try:
        order = client.order_cheese(
            cheese="Wensleydale",
        )
        print(order.order_id)
    except OutOfStock as error:
        print(error.message)
```

</div>

</div>

## What you get

<div class="grid cards pairs" markdown>

-   :lucide-arrow-left-right:{ .lg .middle } __Sync and async__

    Every package has a sync client and an `asyncio` client with the same
    methods and models.

-   :lucide-braces:{ .lg .middle } __Types throughout__

    Inputs, outputs, errors, and config are typed, so your editor and type
    checker know your API.

-   :lucide-shield-check:{ .lg .middle } __Built-in features__

    Retries, auth, endpoints, paginators, waiters, and streaming come from the
    model.

-   :lucide-sliders-horizontal:{ .lg .middle } __Customizable__

    Swap the HTTP client, hook into requests, or change the generated code.

</div>

## Documentation

<div class="grid cards pairs" markdown>

-   __[Get started](quickstart.md)__

    Go from an empty directory to a working client in a few minutes.

-   __[Code generation](codegen/index.md)__

    Generate clients and types, choose a protocol, and extend the generator.

-   __[Using clients](clients/index.md)__

    Call operations, handle errors, configure retries, and test your code.

-   __[API reference](reference/index.md)__

    Look up every public class and function in each package.

</div>

Want to know how it works inside? Read the [designs](designs/index.md).
