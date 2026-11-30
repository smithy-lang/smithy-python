# Recursion Detection

## Summary

This document describes how smithy-python clients propagate the Lambda trace ID so
that AWS services can detect and halt runaway workloads. When a generated AWS client
runs inside a Lambda function, it copies the `_X_AMZN_TRACE_ID` environment variable
into an `X-Amzn-Trace-Id` header on every request. Lambda rewrites that variable for
each invocation, and the services that receive the header read its lineage field to
count how many times one triggering event has invoked the function.

The SDK only carries the value. It never reads, counts, or rewrites the lineage.
Detection, the invocation limit, and the decision to stop a chain all live in the
services. See
[Lambda recursive loop detection](https://docs.aws.amazon.com/lambda/latest/dg/invocation-recursion.html)
for the behavior this change feeds.

## Motivation

A customer can configure AWS resources so that a Lambda function triggers itself
indirectly, for example by writing to the S3 bucket whose notifications invoke it.
Left alone, such a loop consumes the account's concurrency and bills the customer for
work nobody asked for. The services can break these loops, but only when the SDK
passes the lineage along; a request without the header starts a fresh chain, so the
count never reaches the limit and the loop runs until someone notices.

smithy-python does not send the header today. The only existing reference to it is in
the SigV4 signer, which excludes it from signing
(`packages/aws-sdk-signers/src/aws_sdk_signers/_sigv4.py`). Adding it also lets X-Ray
traces continue from a Lambda into the AWS services it calls, which the SDK cannot do
at present.

## Goals

- Satisfy every MUST and MUST NOT in the Recursion Detection SEP.
- Send the header to every AWS service when the client runs inside Lambda.
- Never override a trace header the model, the caller, or a service customization has
  already set.
- Use the trace ID of the current invocation, even when one client serves many.

## Non-Goals

- Reading, parsing, or modifying the lineage value.
- A client setting that turns the feature off. Customers already control termination
  on the function itself through `RecursiveLoop`.
- Runtimes other than Lambda. No other runtime publishes a trace ID today.

## Background

### The Header

```
X-Amzn-Trace-Id: Root=1-5759e988-bd862e3fe1be46a994272793;Parent=53995c3f42cd8ad8;Sampled=1;Lineage=25:a87bd80c:1
```

This uses the public
[X-Ray tracing header format](https://docs.aws.amazon.com/xray/latest/devguide/xray-concepts.html#xray-concepts-tracingheader).
`Lineage` is opaque service metadata and must not be parsed by the SDK.

| Part | Written by | Read by |
|---|---|---|
| Header name | SDK, by this change | AWS services |
| `Root`, `Parent`, `Sampled` | Lambda | X-Ray |
| `Lineage` | Lambda | Lambda, SQS, SNS, S3, EventBridge custom event buses |

### Where the Value Comes From

```
Lambda service
  -> Lambda-Runtime-Trace-Id response header, once per event
  -> Lambda Python runtime sets os.environ["_X_AMZN_TRACE_ID"]
  -> RecursionDetectionInterceptor reads os.environ
  -> X-Amzn-Trace-Id request header
```

The runtime rewrites the variable for every invocation
([`bootstrap.py`](https://github.com/aws/aws-lambda-python-runtime-interface-client/blob/main/awslambdaric/bootstrap.py)),
while a client created at module scope outlives any single invocation. A client that
read the variable once would therefore keep sending the first invocation's trace ID.

## Specification

A single interceptor, `RecursionDetectionInterceptor`, runs on every request attempt
in every environment. It modifies the request only when all of the following hold, in
this order:

1. `AWS_LAMBDA_FUNCTION_NAME` is set and non-empty.
2. `_X_AMZN_TRACE_ID` is set and non-empty.
3. The request does not already carry `X-Amzn-Trace-Id`.

When they do, the interceptor percent-encodes the trace ID and sets it as the header.
When any of them fails, it returns the request untouched, and the only cost is an
environment lookup. Both variables are read inside the hook rather than at
construction, which is what makes a reused client send the current invocation's trace
ID.

An empty variable counts as unset. An empty header value would carry no trace ID, so
treating it as present would suppress a header the service needs.

The existing-header check is case-insensitive because `Fields` normalizes names, so a
value set as `x-amzn-trace-id` is found as readily as the canonical spelling.

### Encoding

The trace ID reaches the SDK as an environment variable, so it is untrusted input: a
control character inside it would terminate the header early and let the remainder be
read as a header of its own. The implementation percent-encodes with
`urllib.parse.quote`, keeping the characters a trace ID is expected to contain:

```python
quote(trace_id, safe="-=;:+&[]{}\"',")
```

| Input | Output |
|---|---|
| `first\nsecond` | `first%0Asecond` |
| `test123-=;:+&[]{}"'` | Unchanged |
| A trace ID from Lambda | Unchanged |
| Space, `/`, DEL, `é` | `%20`, `%2F`, `%7F`, `%C3%A9` |

The last row covers characters a trace ID never contains. Encoding them is harmless
and keeps the safe set to exactly what services expect to receive unencoded.

### Conformance

| Requirement | Where it is met |
|---|---|
| MUST check whether `X-Amzn-Trace-Id` is already set | Check 3 |
| MUST then look for `AWS_LAMBDA_FUNCTION_NAME` and `_X_AMZN_TRACE_ID` | Checks 1 and 2, read per attempt |
| MUST add the header with the variable's value when both are set | The `set_field` call |
| A modeled trace header the customer filled MUST take priority | Serialization precedes the hook, so check 3 sees it |
| A custom header the customer set MUST take priority | Check 3 sees it; caller interceptors are covered in the FAQ |
| A service customization adding the header MUST take priority | Check 3 sees it when the customization runs first; none exist today |
| MUST NOT insert the value without validating or percent-encoding | Always percent-encoded |
| `0x00`-`0x1F` MUST be percent-encoded | `quote` encodes all of them |
| Alphanumerics and `- = ; : + & [ ] { } " ' ,` MUST NOT be percent-encoded | Declared safe |

## Implementation

### Runtime

`packages/smithy-aws-core/src/smithy_aws_core/interceptors/recursion_detection.py`

```python
_TRACE_ID_HEADER = "X-Amzn-Trace-Id"
_LAMBDA_FUNCTION_NAME_ENV = "AWS_LAMBDA_FUNCTION_NAME"
_TRACE_ID_ENV = "_X_AMZN_TRACE_ID"
_SAFE_CHARS = "-=;:+&[]{}\"',"


class RecursionDetectionInterceptor(Interceptor[Any, Any, HTTPRequest, None]):
    def modify_before_signing(
        self, context: RequestContext[Any, HTTPRequest]
    ) -> HTTPRequest:
        request = context.transport_request
        if not os.environ.get(_LAMBDA_FUNCTION_NAME_ENV):
            return request
        trace_id = os.environ.get(_TRACE_ID_ENV)
        if not trace_id:
            return request
        if _TRACE_ID_HEADER in request.fields:
            return request
        request.fields.set_field(
            Field(name=_TRACE_ID_HEADER, values=[quote(trace_id, safe=_SAFE_CHARS)])
        )
        return request
```

The class lives in `smithy-aws-core` because both Lambda and this header are
AWS-specific, leaving `smithy-http` protocol-generic. It takes the shape of
`smithy_http.interceptors.user_agent.UserAgentInterceptor`, which adds a header from
the same hook with the same call.

`modify_before_signing` runs after serialization, so a modeled trace header is
already on the request when check 3 reads it, and it runs once per attempt, so a
retried request is treated like any other.

### Codegen

`codegen/aws/core/src/main/java/software/amazon/smithy/python/aws/codegen/AwsRecursionDetectionIntegration.java`

The integration implements `PythonIntegration` and contributes nothing unless
`CodegenUtils.isAwsService(context)` and `context.applicationProtocol().isHttpProtocol()`
both hold. For clients that qualify it writes one plugin module, plus the sync twin
produced by `SyncVariant.writeSyncTwin`:

```python
def recursion_detection_plugin(config: $1T) -> None:
    config.interceptors.append($2T())
```

It declares no config properties, and it is registered in
`codegen/aws/core/src/main/resources/META-INF/services/software.amazon.smithy.python.codegen.integrations.PythonIntegration`.

A separate integration class, rather than an addition to an existing one, keeps one
feature per class as `AwsUserAgentIntegration` and `AwsFlexibleChecksumsIntegration`
already do.

Because interceptor hooks are synchronous, one interceptor serves both client
variants; only the generated plugin module needs a sync twin.

## Tradeoffs

**The header goes to every AWS service, not only the ones that act on it.** Lambda
currently detects loops involving Lambda functions, SQS, S3, SNS, and EventBridge
custom event buses. The header could instead be modeled per operation and sent only
where it is used. That was rejected: service teams would have to change their models
for each new recursion-detection use case, and customers on older clients would never
get the header. Sending it unconditionally also means X-Ray tracing works from Lambda
by default.

**Environment variables are read on every attempt.** Caching them in `__init__` would
save two dictionary lookups per request and would be wrong, because a client can
outlive the invocation whose trace ID it cached. The lookups are cheap enough that the
correctness argument decides it.

**Encoding is unconditional, rather than validating and rejecting.** Either satisfies
the requirement not to insert the value unchecked. Validating and raising would turn a
malformed variable into a failed request, while encoding keeps the request working and
matches what botocore does, so the two SDKs behave alike on the same input.

## FAQ

### What happens when a caller's own interceptor also sets the header?

The caller wins, with no duplicate value. `_prepare` in
`packages/smithy-core/src/smithy_core/_client.py` applies the client's own plugins
before the caller's, so a caller's interceptor runs after this one and its `set_field`
replaces the value. `test_caller_interceptor_wins` pins the behavior.

### Every control character must be encoded. Why does no test cover `0x00`?

It is not reachable. `quote` does encode it, but the operating system refuses a null
byte inside an environment variable, so it can never arrive through
`_X_AMZN_TRACE_ID`. The parametrized test covers `0x01`-`0x1F` and notes the omission.

### Why not expose a setting to disable the header?

Customers who intend to use recursive patterns already turn termination off on the
function itself. A client setting would create a second, SDK-specific way to express
the same intent, and the two could disagree.

## Follow-Up Work

- Update the Python row in the SEP implementation table once this ships.
- Revisit if the SEP extends to runtimes beyond Lambda, which would add a source for
  the trace ID rather than change how it is sent.

## Appendix: Verification

### Unit Tests

`packages/smithy-aws-core/tests/unit/interceptors/test_recursion_detection.py`, using
`monkeypatch` for the environment.

| # | Case | Expected |
|---|---|---|
| 1 | Neither variable set | No header |
| 2 | Both set | Header equals the trace ID |
| 3 | Only `_X_AMZN_TRACE_ID` set | No header |
| 4 | Both set, header already present | Original value kept |
| 5 | Trace ID containing `\n` | `first%0Asecond` |
| 6 | Trace ID of `-=;:+&[]{}"'` | Unchanged |
| 7 | Environment changes between two calls | Each call sends its own trace ID |
| 8 | Header present as `x-amzn-trace-id` | Original value kept |
| 9 | Either variable empty | No header |

Cases 1 through 6 are the SEP's own test cases. Cases 7 through 9 cover decisions this
document makes.

Functional tests drive a generated client with a recording transport, in both sync and
async modes, and cover the header on a retried attempt, the caller-interceptor
ordering above, and a changed environment across two calls on one client.

Codegen is checked through the committed snapshot: a generated AWS client lists
`recursion_detection_plugin` in `_client_plugins`, and a non-AWS client does not.

### End-to-End Runs

The tests above set the environment themselves, so they cannot show that the Lambda
runtime provides what this design assumes, nor that a service accepts the header the
implementation produces. Both were confirmed by hand, once, against real resources in
a sandbox account. Neither run is automated: they need credentials, they cost money,
and the loop behavior they exercise belongs to Lambda rather than to the SDK.

**Propagation.** A function packaged with a generated client called one operation per
invocation and logged `_X_AMZN_TRACE_ID` beside the header the SDK sent. The two
matched on every invocation, the operation itself succeeded, and `Root=` differed
between invocations on a warm container. That last result is the one that matters:
caching the variable in `__init__` would have passed every unit test and still sent
one invocation's trace ID for the life of the client.

**A real loop.** One SQS queue served as both trigger and target, and a single seeded
message produced one chain of requests.

| Signal | Result |
|---|---|
| Hops completed | 16 |
| Total invocations | 16 |
| `RecursiveInvocationsDropped` | Emitted |
| Blocked message | Reached the source queue's dead-letter queue |

The lineage count rose by one per hop while its chain identifier held constant, and
the seventeenth invocation never ran. The chain stays intact only because the header
propagates, so a gap at any hop would have reset the count and left the loop running.

Guard rails, since a failure of this feature is what makes such a loop unbounded:
reserved concurrency of one, a short function timeout, a batch size of one, a
dead-letter queue on the source queue, an alarm on the invocation count, and a
rehearsed stop by setting reserved concurrency to zero.

**What the runtime actually sends.** The lineage field arrived spelled `Lineage` and
carried a version prefix, as in `Lineage=1:0a1b2c3d:0`, matching the public X-Ray
format. The values vary by request and remain service-owned metadata. This
implementation never parses them, which keeps it compatible as the format evolves.
