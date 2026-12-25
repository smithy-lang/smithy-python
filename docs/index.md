---
description: Generate typed Python clients from Smithy models.
template: home.html
hide:
  - navigation
  - toc
---

<section class="home-model" markdown>

## Write the model. <br>The client follows.

Pick a part of the model to see what it becomes in Python.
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

## The hard parts are handled.

You also get auth, endpoints, and streaming.
{ .home-lead }

<div class="home-cards" markdown>
<div class="home-card" markdown>

### [Catch mistakes as you type](clients/index.md#pass-input)

Your editor knows your API, down to each field.

<div class="home-picture" markdown>
<div class="home-editor" markdown>

```python
client.order_cheese(
    cheese=42,
)
```

<p>"Literal[42]" is not assignable to "str"</p>
</div>
</div>

```python
client.order_cheese(cheese="Brie")
```

</div>
<div class="home-card" markdown>

### [Skip the paging and polling](clients/index.md#paginate)

Loop over all your results, or wait until something is ready.

<div class="home-picture">
<ul class="home-pages">
<li><b>Page 1</b> Brie <br>Camembert</li>
<li><b>Page 2</b> Gouda <br>Red Leicester</li>
<li><b>Page 3</b> Wensleydale</li>
</ul>
<p class="home-wait">order-1 <b>WRAPPING</b> → <b>READY</b></p>
</div>

```python
for cheese in client.paginate_list_cheeses().items():
```

</div>
<div class="home-card" markdown>

### [Retry what’s safe to retry](clients/configuration.md#retries)

Clients retry timeouts and throttling for you. You set the limits.

<div class="home-picture">
<ol class="home-attempts">
<li>Timed out</li>
<li>Throttled</li>
<li>Placed</li>
</ol>
</div>

```python
RetryStrategyOptions(max_attempts=5)
```

</div>
<div class="home-card" markdown>

### [Hook into any call](clients/interceptors.md#plugins)

Read or change requests and responses, for one call or all of them.

<div class="home-picture">
<ol class="home-hook">
<li><b>order_cheese()</b> Your call</li>
<li><b>trace</b> Your hook</li>
<li><b>Request</b> + X-Trace-Id</li>
</ol>
</div>

```python
client.order_cheese(cheese="Brie", plugins=[trace])
```

</div>
</div>

</section>
