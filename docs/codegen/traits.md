---
description: The Smithy protocols, auth schemes, and traits the generator supports.
---

# Supported traits

A trait is an annotation in a Smithy model, such as `@paginated`. This page lists
the traits that change the generated client.

## Protocols

A service needs at least one of these. If it has several, the generator uses the
first by shape ID, or the one you pass as `--protocol`. Add the trait's Maven package
to `maven.dependencies` in `smithy-build.json`. All of them are in the
`software.amazon.smithy` group, so `smithy-aws-traits` is
`software.amazon.smithy:smithy-aws-traits:1.70.0`.

| Trait | Format | Maven package |
| --- | --- | --- |
| [`smithy.protocols#rpcv2Cbor`](https://smithy.io/2.0/additional-specs/protocols/smithy-rpc-v2.html) | CBOR | `smithy-protocol-traits` |
| [`smithy.protocols#rpcv2Json`](https://smithy.io/2.0/additional-specs/protocols/smithy-rpc-v2-json.html) | JSON | `smithy-protocol-traits` |
| [`aws.protocols#restJson1`](https://smithy.io/2.0/aws/protocols/aws-restjson1-protocol.html) | JSON over REST | `smithy-aws-traits` |
| [`aws.protocols#restXml`](https://smithy.io/2.0/aws/protocols/aws-restxml-protocol.html) | XML over REST | `smithy-aws-traits` |
| [`aws.protocols#awsJson1_0`](https://smithy.io/2.0/aws/protocols/aws-json-1_0-protocol.html), [`awsJson1_1`](https://smithy.io/2.0/aws/protocols/aws-json-1_1-protocol.html) | JSON | `smithy-aws-traits` |
| [`aws.protocols#awsQuery`](https://smithy.io/2.0/aws/protocols/aws-query-protocol.html), [`ec2Query`](https://smithy.io/2.0/aws/protocols/aws-ec2-query-protocol.html) | Form requests, XML responses | `smithy-aws-traits` |

Starting a new service? Choose an RPCv2 protocol if you don't need particular
URLs, or `restJson1` if you do.

## Auth

| Trait | Config it adds |
| --- | --- |
| [`@httpBearerAuth`](https://smithy.io/2.0/spec/authentication-traits.html#httpbearerauth-trait) | `token`, `token_identity_resolver` |
| [`@httpApiKeyAuth`](https://smithy.io/2.0/spec/authentication-traits.html#httpapikeyauth-trait) | `api_key`, `api_key_identity_resolver` |
| [`aws.auth#sigv4`](https://smithy.io/2.0/aws/aws-auth.html#aws-auth-sigv4-trait) | AWS credentials. Only for services with `aws.api#service`. |
| [`aws.auth#sigv4a`](https://smithy.io/2.0/aws/aws-auth.html#aws-auth-sigv4a-trait) | `sigv4a_signing_region_set`. Only for services with `aws.api#service`. The client depends on the `sigv4a` extra of `smithy-aws-core`. |

An operation that allows only other schemes fails to generate. See
[Authentication](../clients/configuration.md#authentication) for how callers pass
credentials.

## Behavior

| Trait | What the client does |
| --- | --- |
| `@paginated` | Adds a [`paginate_*`](../clients/index.md#paginate) method. |
| `smithy.waiters#waitable` | Adds a [`wait_until_*`](../clients/index.md#wait-for-something) method for each waiter. Needs the `smithy-waiters` package. |
| `@idempotencyToken` | Fills in the member when you leave it out. |
| `@retryable` | Treats the error as safe to retry. |
| `@requestCompression` | Compresses large requests, and adds config to control it. |
| `@endpoint` | Adds the host prefix to the operation's endpoint. |
| `aws.auth#unsignedPayload` | Sends `UNSIGNED-PAYLOAD` in place of the payload hash over HTTPS. |
| `@streaming` on a blob | Streams the body rather than loading it into memory. |
| `@streaming` on a union | Sends or receives an [event stream](../clients/index.md#streaming). |
| `smithy.rules#endpointBdd` | Resolves the endpoint from the service's rules. |
| `smithy.rules#clientContextParams` | Adds a config field for each parameter. |

If your service has `smithy.rules#endpointRuleSet`, compile the rules first. Add
this to the projection in `smithy-build.json`:

```json
"transforms": [{ "name": "compileBdd" }]
```
