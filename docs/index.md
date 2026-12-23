---
description: Generate typed Python clients from Smithy models.
template: home.html
hide:
  - navigation
  - toc
---

<section class="home-model" markdown>

## Write the model. <br>The client follows.

Each part of a Smithy model has a match in the Python client.
{ .home-lead }

<div class="home-parts">
<button type="button" data-model="service CheeseShop" data-client="CheeseShop("><b>Service</b> <span>becomes a client</span></button>
<button type="button" data-model="operation OrderCheese" data-client="order = "><b>Operation</b> <span>becomes a method</span></button>
<button type="button" data-model="input :=" data-client="cheese=&quot;Red Leicester"><b>Input</b> <span>becomes arguments</span></button>
<button type="button" data-model="output :=" data-client="order.order_id"><b>Output</b> <span>becomes attributes</span></button>
<button type="button" data-model="structure OutOfStock" data-client="except OutOfStock"><b>Error</b> <span>becomes an exception</span></button>
</div>

<div class="home-trace" markdown>
<div class="home-panel" markdown>

```smithy title="cheeseshop.smithy"
/// Purveyors of fine cheese.
@rpcv2Json
service CheeseShop {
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

@error("client")
structure OutOfStock {
    @required
    message: String
}
```

</div>
<div class="home-join" aria-hidden="true"><svg><path/></svg><p></p></div>
<div class="home-panel" markdown>

=== "Sync"

    ```python
    from cheeseshop import CheeseShop
    from cheeseshop.models import OutOfStock

    with CheeseShop(
        endpoint_uri="http://localhost:8000",
    ) as client:
        try:
            order = client.order_cheese(
                cheese="Red Leicester",
            )
            print("Placed", order.order_id)
        except OutOfStock as error:
            print(error.message)
    ```

=== "Async"

    ```python
    import asyncio

    from cheeseshop import AsyncCheeseShop
    from cheeseshop.models import OutOfStock

    async def main() -> None:
        async with AsyncCheeseShop(
            endpoint_uri="http://localhost:8000",
        ) as client:
            try:
                order = await client.order_cheese(
                    cheese="Red Leicester",
                )
                print("Placed", order.order_id)
            except OutOfStock as error:
                print(error.message)

    asyncio.run(main())
    ```

```console title="Terminal"
$ uv run order.py
I'm afraid we're fresh out of Red Leicester.
```

</div>
</div>

</section>

<section class="home-features" markdown>

## Ready for real services.

Auth, endpoints, and streaming are built in, too.
{ .home-lead }

<div class="home-cards" markdown>
<div class="home-card home-card--typed" markdown>

### [Typed throughout](clients/index.md#pass-input)

Your editor and type checker know your API, down to each field.

```python
order = client.order_cheese(
    cheese=42,
)
```

<p class="home-diagnostic">"Literal[42]" is not assignable to "str"</p>

</div>
<div class="home-card" markdown>

### [Paginate and wait](clients/index.md#paginate)

Loop over every page of results, or wait until something is ready.

```python
cheeses = client.paginate_list_cheeses()
for cheese in cheeses.items():
    print(cheese)

client.wait_until_order_ready(
    order_id="order-1", max_wait_time=30
)
```

</div>
<div class="home-card" markdown>

### [Retry what's safe to retry](clients/configuration.md#retries)

Clients retry timeouts and throttling for you. You set the limits.

```python
client = CheeseShop(
    endpoint_uri="http://localhost:8000",
    retry_strategy=RetryStrategyOptions(
        max_attempts=5,
    ),
)
```

</div>
<div class="home-card" markdown>

### [Hook into any call](clients/interceptors.md#plugins)

Read or change requests and responses, for one call or all of them.

```python
def trace(config: Config) -> None:
    config.interceptors.append(AddTraceId())

client.order_cheese(
    cheese="Brie",
    plugins=[trace],
)
```

</div>
</div>

</section>
