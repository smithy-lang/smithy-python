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

The SigV4 signer excludes the header from signing
(`packages/aws-sdk-signers/src/aws_sdk_signers/_sigv4.py`), so adding it does not
change the signature. Sending it also lets X-Ray traces continue from a Lambda into
the AWS services it calls.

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
- Runtimes other than Lambda. No other runtime publishes a trace ID.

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
  -> AwsRequestInterceptor reads os.environ
  -> X-Amzn-Trace-Id request header
```

The runtime rewrites the variable for every invocation
([`bootstrap.py`](https://github.com/aws/aws-lambda-python-runtime-interface-client/blob/main/awslambdaric/bootstrap.py)),
while a client created at module scope outlives any single invocation. A client that
read the variable once would therefore keep sending the first invocation's trace ID.

## Specification

The shared `AwsRequestInterceptor` runs on every request attempt in every
environment. It modifies the request only when all of the following hold, in this
order:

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
| A custom header the customer set MUST take priority | Check 3 sees it; a caller's interceptor runs after this one and replaces the value |
| A service customization adding the header MUST take priority | Check 3 sees it when the customization runs first |
| MUST NOT insert the value without validating or percent-encoding | Always percent-encoded |
| `0x00`-`0x1F` MUST be percent-encoded | `quote` encodes all of them |
| Alphanumerics and `- = ; : + & [ ] { } " ' ,` MUST NOT be percent-encoded | Declared safe |

## Implementation

### Runtime

`packages/smithy-aws-core/src/smithy_aws_core/interceptors/aws_request.py`

```python
class AwsRequestInterceptor(Interceptor[Any, Any, Any, Any]):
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

The interceptor lives in `smithy-aws-core` because both Lambda and this header are
AWS-specific, leaving `smithy-http` protocol-generic. It also holds the AWS fields of
the User-Agent header. AWS-wide request features share this interceptor rather than
adding one interceptor and plugin per feature.

`modify_before_signing` runs after serialization, so a modeled trace header is
already on the request when check 3 reads it. It runs once per attempt, so a retried
request is treated like any other.

### Client integration

`AwsClient` and `AsyncAwsClient` install `AwsRequestPlugin` when a generated AWS
client class is defined. That plugin adds one `AwsRequestInterceptor`, so recursion
detection needs no feature-specific codegen integration or generated plugin module.
Both the Java and Python generators select these bases for AWS HTTP clients.

## Tradeoffs

**The header goes to every AWS service, not only the ones that act on it.** Lambda
detects loops involving Lambda functions, SQS, S3, SNS, and EventBridge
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
