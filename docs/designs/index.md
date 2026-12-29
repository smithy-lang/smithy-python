---
description: How Smithy Python works, and why.
---

# Designs

These documents record how Smithy Python works and why it was built that way.
They're written for contributors and for anyone building on the runtime packages.
To use a generated client, start with [Using clients](../clients/index.md).

Some were written as proposals, before the code. Where they differ, trust the
[API reference](../reference/index.md).

## Runtime

The interfaces in `smithy-core` that every generated client builds on.

| Design | Covers |
| --- | --- |
| [Async and sync duality](async-and-sync-duality.md) | How both kinds of client share code |
| [Shapes](shapes.md) | How Smithy shapes become Python types |
| [Documents](documents.md) | Untyped data |
| [Exceptions](exceptions.md) | The exception hierarchy |
| [Identity and auth](auth.md) | Resolving credentials and signing requests |
| [Endpoints](endpoints.md) | Choosing where a request goes |
| [Retries](retries.md) | Retry strategies and backoff |
| [Pagination](pagination.md) | `paginate_*` methods |
| [Waiters](waiters.md) | `wait_until_*` methods |
| [Event streams](event-streams.md) | Sending and receiving events |

## Protocols

How requests and responses are formatted, sent, and read.

| Design | Covers |
| --- | --- |
| [HTTP interfaces](http-interfaces.md) | Requests, responses, and HTTP clients |
| [Serialization](serialization.md) | Codecs, serializers, and deserializers |
| [HTTP bindings](http-binding-serde.md) | Mapping members to headers, URLs, and bodies |
| [Recursion detection](recursion-detection.md) | Stopping runaway request loops |

## Code generator

How `smithy-python` turns a model into a package. Start with the
[overview](codegen/index.md).

| Design | Covers |
| --- | --- |
| [CLI](codegen/cli.md) | The command and its Smithy plugin interface |
| [Semantic model](codegen/model.md) | Loading a Smithy model |
| [Shape selection](codegen/selection.md) | Choosing what to generate |
| [Symbols](codegen/symbols.md) | Naming things in Python |
| [Writer](codegen/writer.md) | Writing source files |
| [Types](codegen/types.md) | Generating models and schemas |
| [Partitioning](codegen/partitioning.md) | Splitting large packages into modules |
| [Clients](codegen/client.md) | Generating clients, config, and integrations |
| [Snapshots](codegen/snapshots.md) | Testing the generator's output |
