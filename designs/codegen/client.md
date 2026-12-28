# Python Client Generation

## Abstract

This document describes how the Python generator produces client packages. It
defines client settings, operation discovery, I/O normalization, client
symbols, the client plan, operation and schema emission, protocol selection,
endpoint rules, endpoint tests, auth, integrations, AWS clients, and the
generated client and config modules.

## Goals

* The `smithy-python generate client` command produces an importable client
  package for one service.
* Client generation reuses the model loader, selection, symbol provider,
  writers, and the schema and model emitters used by standalone types.
* Generated clients run requests through the existing sync and async runtime
  pipelines.
* Protocol support is selected by modeled protocol ID and is provider-neutral.
* Generation and its tests run in Python and read checked-in JSON AST inputs.

The Java generator and its generated Python packages are behavioral references.

## Pipeline

```text
JSON AST
  -> loaded model and resolved service
  -> integration model preprocessing
  -> operation discovery and dedicated I/O normalization
  -> client data selection and symbol allocation
  -> ClientPlan: shared model/schema plans + operation/protocol plans
  -> ClientGenerator and shared emitters
  -> FileManifest validation and publication
```

## Planning API

```python
from smithy_python.clients import ClientPlan
from smithy_python.generation import ClientSettings
from smithy_python.model import load_model

model = load_model(model_json)
plan = ClientPlan.from_model(
    model,
    ClientSettings("example_client", "1.0.0", None),
    service_id="example#Service",
)
```

Planning returns an in-memory plan and leaves the original model unchanged.
Protocol selection and file publication happen in later stages.

## Settings

`ClientSettings` shares package settings and schema/stub partition targets with
types settings. It adds an optional protocol selection. Service resolution
belongs to selection. Types-only options such as selectors and
`--include-operation-io` do not apply to clients.

The shared schema and model emitters accept a
`GenerationContext[ModelArtifactSettings]`. `ModelArtifactSettings` holds the
package and partition fields both artifacts use, and `TypesSettings` and
`ClientSettings` extend it. Client generation passes its `ClientSettings` and the
schema and model plans from its `ClientPlan`. It never constructs
`TypesSettings` or replaces a plan after construction.

## Operation Discovery

`contained_operations(model, service)` follows service operations and all
resource lifecycle, instance, collection, and child-resource relationships. It
uses an iterative worklist, terminates on cycles, and returns each operation
once in original model order. Operations are discovered only through service
and resource relationships. Data members and trait values are ignored.

## I/O Normalization

`normalize_client_model(model, service, package=...)` builds a new immutable
model before symbols or plans are constructed:

* Every operation gets dedicated input and output structures, including
  operations whose original I/O is Unit.
* Source members are copied in order, with member IDs rebased onto the new
  container.
* Source traits that apply to the new structure are preserved. The structure
  records `smithy.synthetic#originalShapeId` and carries the `input` or
  `output` trait.
* Canonical I/O IDs are reused when no other relationship references the
  source. Otherwise fresh operation-scoped IDs are allocated, with numeric
  suffixes that avoid modeled IDs, service-renamed declarations, and generated
  union variants.
* Already normalized, exclusive I/O keeps its IDs and original shape metadata
  on another pass.
* Source structures remain in the normalized model. Service selection omits
  those no longer reachable.

Unit stays distinguishable from an explicitly modeled empty structure. The
runtime RPCv2 protocol checks `originalShapeId` to decide whether to omit the
request body and Content-Type.

Normalization belongs to client generation only. Standalone types keep their
original shapes and omit operation metadata.

## Symbols

`ClientSymbolProvider` keeps the standalone data naming contract. It adds
sync/async service names, public operation names, preferred I/O names, and
service/operation schema constants. Runtime method conflicts are escaped past
modeled sibling names. Ambiguous modeled method names produce an error listing
both operation IDs. Control schemas share the data schema namespace. Smithy
operation IDs and member wire names stay unchanged.

## Client Plan

`ClientPlan` contains the normalized model, its data selection, settings,
`ClientSymbolProvider`, shared `SchemaPlan` and `ModelPlan`, and ordered
`OperationPlan` records. Each operation record holds:

* Original operation ID, public method name, and operation constant.
* The normalized `OperationShape`.
* Dedicated input/output IDs and generated declaration names.
* Effective error IDs, with inherited service errors merged without duplicates.
* Effective auth scheme IDs and protocol requirements.
* References to the planned compact schemas.

Stream and protocol traits are preserved in the plan. Protocol contributions
check implementation-specific features.

## Schema Emission

The client schema plan includes the service, its contained operations, and the
selected data shapes. Resource relationships guide discovery. Clients expose
no public resource API.

Operations use the runtime's compact encoding:

```text
(23, namespace, name, traits, input_ref, output_ref, error_refs)
```

An operation and its dedicated I/O share a schema partition. Other references
go through the lazy facade. The service keeps its selected protocol trait even
when the trait's definition shape is absent from the input AST.

## Operation Emission

Model emission adds a lazy `_OPERATIONS` table that maps each operation
constant to its effective error IDs and auth scheme IDs. The module
`__getattr__` builds an operation on first access with
`ModelRegistry.build_operation`, which wraps the compact schema in an
`APIOperation`. The public stub declares
`APIOperation[OperationInput, OperationOutput]`. Importing models or clients
does not construct model classes.

Python model plans can rename declarations. `APIOperation.input`, `.output`,
and `.error_registry` resolve classes through `APIOperation.type_names`, a
shape-ID-to-declaration mapping. `build_operation` fills it from the registry's
target names, the same mapping model plans use for member targets. Resolution by
`schema.id.name` alone returns the wrong class when a service rename separates
two shapes with the same name.

Effective auth scheme IDs follow Smithy's `NO_AUTH_AWARE` mode. Service schemes
are ordered by shape ID unless an `auth` trait on the operation, or else the
service, orders them. `smithy.api#noAuth` is appended when no scheme applies or
the operation has `optionalAuth`. A service trait is an auth scheme when its
definition has `authDefinition`. The prelude HTTP auth traits, `aws.auth#sigv4`,
and `aws.auth#sigv4a` count without a definition, since JSON ASTs usually leave
those definitions out.

## Protocols

A protocol registry maps modeled protocol IDs to protocol contributions. A
contribution provides sync/async protocol and transport references and their
dependencies. RPCv2 CBOR and RPCv2 JSON are built in. The CLI uses
`smithy_python.aws.AWS_PROTOCOLS`, which adds AWS restJson1, awsJson1_0,
awsJson1_1, restXml, awsQuery and ec2Query. Tests can inject a
registry. The plan keeps the registry's protocol traits in the service schema,
even when the model omits their definitions.

An explicit protocol selection must be modeled on the service and present in
the registry. Without one, the generator selects the first supported modeled
protocol by shape ID, as the Java generator does. Unsupported selections fail
before publication.
Selection is independent of hash and discovery order.

The contributions use these runtime protocols:

| Protocol | Sync | Async | Runtime extra |
| --- | --- | --- | --- |
| `smithy.protocols#rpcv2Cbor` | `RpcV2CborClientProtocol` | `AsyncRpcV2CborClientProtocol` | `smithy-http[cbor]` |
| `smithy.protocols#rpcv2Json` | `RpcV2JsonClientProtocol` | `AsyncRpcV2JsonClientProtocol` | `smithy-http[json]` |
| `aws.protocols#restJson1` | `RestJsonClientProtocol` | `AsyncRestJsonClientProtocol` | `smithy-aws-core[json]` |
| `aws.protocols#awsJson1_0` | `AwsJson10ClientProtocol` | `AsyncAwsJson10ClientProtocol` | `smithy-aws-core[json]` |
| `aws.protocols#awsJson1_1` | `AwsJson11ClientProtocol` | `AsyncAwsJson11ClientProtocol` | `smithy-aws-core[json]` |
| `aws.protocols#restXml` | `RestXmlClientProtocol` | `AsyncRestXmlClientProtocol` | `smithy-aws-core[xml]` |
| `aws.protocols#awsQuery` | `AwsQueryClientProtocol` | `AwsQueryClientProtocol` | `smithy-aws-core[xml]` |
| `aws.protocols#ec2Query` | `Ec2QueryClientProtocol` | `Ec2QueryClientProtocol` | `smithy-aws-core[xml]` |

The AWS protocols come from `smithy-aws-core`, as in the Java generator. Schemas
keep `aws.protocols#awsQueryCompatible` and `awsQueryError`, which the runtime
reads for query compatibility, and `aws.customizations#s3UnwrappedXmlOutput`,
which restXml reads. `ProtocolSettings` carries the service's `xmlNamespace`
URI, which restXml applies to payloads that don't declare their own. The query
protocols have no event streams, so async clients use the sync protocols, and
they read the service version from `ProtocolSettings`.
All also use:

* `ProtocolSettings` with the service namespace, target, version, and schema.
* `Urllib3HTTPClient` and `AIOHTTPClient` as default sync/async transports,
  which add the `urllib3` and `aiohttp` extras.
* `BddEndpointResolver` over the generated endpoint BDD.

## Endpoints

Endpoint resolution has one runtime representation, the endpoint BDD. The
generator lowers the service's `smithy.rules#endpointBdd` trait into a
`smithy_core.endpoints.EndpointBdd` of Python literals in
`<package>/_private/endpoints.py`. The module source matches the Java
generator's for the same trait.

Lowering re-encodes the trait and makes no engine decisions:

* Parameters become `(name, type, required, default, builtin,
  client_context_attribute)` tuples in trait order. Optional parameters no
  condition or result reads are dropped.
* Expressions and results become tuples led by small integer tags. Function
  names stay names, and `getAttr` becomes an attribute expression.
* Templates are parsed as Smithy parses them and written back from their parts,
  so escapes and `getAttr` paths take one canonical form.
* Nodes are decoded from the trait's big-endian `int32` triples and copied
  verbatim. Node 0 must be the `(-1, 1, -1)` terminal, and no edge may
  complement a result reference.

Only trait version 1.1 is accepted. A service with no endpoint rules gets the
BDD compiled from the default ruleset of smithy-typescript, which reads
`SDK::Endpoint` and fails when it is unset. A service with
`smithy.rules#endpointRuleSet` alone fails generation, because compiling a
ruleset into a BDD is Smithy's `CompileBdd` transform.

The generated client calls rules functions from the `smithy_core.endpoints`
standard library and from the rules extensions integrations add. The default
resolver is `BddEndpointResolver(BDD, extensions=[...])` when there are
extensions. Rules that call any other function fail generation with a diagnostic
naming the functions.

Each `smithy.rules#clientContextParams` entry becomes a config field typed `bool
| None` or `str | None` and defaulting to None. Its name is the snake-case form
of the parameter name, and its docstring is the entry's documentation. The BDD
records the field name as the parameter's config attribute. A field name that
matches a standard config field or another entry's field fails generation.

When an operation has the `smithy.api#endpoint` trait, the config gets
`disable_host_prefix_injection: bool | None`, as in the Java generator's
`HostPrefixIntegration`. The runtime prepends each operation's expanded host
prefix to its endpoint host unless the field is true.

When an operation has the `smithy.api#requestCompression` trait, a non-AWS
config gets `disable_request_compression: bool`, default `False`, and
`request_min_compression_size_bytes: int`, default `10240`, as in the Java
generator's `RequestCompressionIntegration`. AWS configs inherit both from
`AwsConfig`, which also resolves them from the environment and profile. The
runtime compresses requests; the generator only declares the fields.

Schemas retain `smithy.rules#contextParam`, `smithy.rules#staticContextParams`,
and `smithy.rules#operationContextParams`, which the runtime parameter plan
reads to bind input members and operation values.

## Endpoint Tests

A service with an endpointBdd trait and `smithy.rules#endpointTests` cases gets
`tests/test_endpoints.py`. Its layout follows the Java generator's:

* Every case becomes a rules test. `smithy_test.check_rules_case` resolves the
  case's `params` with the default endpoint resolver of the async config. All
  rules tests share one resolver, so its caches see changing parameters.
* Every operation input of a case becomes a client test.
  `smithy_test.aio.check_client_case_async` calls the operation through the
  async client and checks the endpoint it resolves and the request it sends.
* A client test's config sets the client context fields from `clientParams`.
  `SDK::Endpoint` sets `endpoint_uri`, and a built-in that is also a client
  context parameter sets its field.
* `operationParams` become the call's keyword arguments, keyed by member field
  name. Nested structures and unions are written in their dictionary forms.
* Cases keep the trait's `params` and `expect` objects. Test IDs come from the
  case documentation, numbered when one repeats.

A client test the client can't express is generated as skipped, with the
reasons. These are a built-in with no config field set to a value other than its
default, a client parameter that is not a client context parameter, and a blob,
timestamp, big decimal, or document value. An input that names an operation the
service lacks, or a member its input lacks, fails generation.

Every test sets `_TEST_CONFIG`, the config fields integrations supply through
`endpoint_test_config`, and a case's own fields replace them. The AWS config
integration sets a region and static credentials, so tests never reach the
credentials chain.

The module marks its tests with `pytest.mark.asyncio`. The package's `test`
dependency group adds `pytest`, `pytest-asyncio`, and `smithy-test`.

## Auth

An auth registry maps auth trait IDs to auth contributions. A contribution
provides the sync and async runtime auth schemes, builds each from the service's
auth trait value, and declares the config fields its identity resolver reads.
`smithy.api#httpApiKeyAuth` and `smithy.api#httpBearerAuth` are built in:

| Part | Sync | Async |
| --- | --- | --- |
| API key scheme | `APIKeyAuthScheme` | `AsyncAPIKeyAuthScheme` |
| `api_key_identity_resolver` default | `APIKeyIdentityResolver` | `AsyncAPIKeyIdentityResolver` |
| Bearer scheme | `BearerAuthScheme` | `AsyncBearerAuthScheme` |
| `token_identity_resolver` default | `StaticTokenResolver` | `AsyncStaticTokenResolver` |

The API key scheme takes the trait's `name`, `in`, and `scheme`, and both
configs also get an `api_key` field. The bearer scheme takes no arguments, and
both configs also get a `token` field. The fields, the `auth_schemes` default,
and a `set_auth_scheme` method match the Java generator's.

Both configs keep `DefaultAuthResolver`. It returns each operation's effective
auth scheme IDs in order, and the runtime signs with the first one in
`auth_schemes`. An operation whose schemes are only `noAuth`, such as one with
`@auth([])`, is sent unsigned. An operation with `@optionalAuth` is signed with
its first supported scheme.

Generation fails for an operation whose effective schemes include neither
`noAuth` nor a supported scheme.

## Integrations

[Integrations](index.md#integrations) describes what an integration is. For
clients, a `CodegenIntegration` changes the clients of the services it matches.
Matching integrations apply in order. `ClientPlan.from_model`
applies `preprocess_model` before it plans, and the generator applies the other
hooks. Each hook defaults to no change:

| Hook | Changes |
| --- | --- |
| `preprocess_model` | The model the client is planned from |
| `client_names` | The client and config class names |
| `auth_schemes` | Auth schemes added to the core ones |
| `config_fields` | Config fields a client context field must not take |
| `write_config` | The config class, written in place of the core one |
| `new_config` | The callable that creates a default config |
| `write_client_methods` | Extra client methods, such as `_post_setup` |
| `rules_extensions` | Rules extensions the default endpoint resolver uses |
| `endpoint_test_config` | Config fields every generated endpoint test sets |
| `endpoint_test_builtin` | The config field that sets a built-in in an endpoint test |
| `client_base` | The base class of each client; the first answer wins |
| `client_plugins` | Plugins every client applies, before the core ones |
| `operation_plugins` | Plugins one operation's calls apply, after the client's |
| `write_files` | Extra modules and files |
| `readme` | The body of the package README |

A hook gets a `ClientMode` for the sync or async variant and, for configs, a
`ConfigPlan` with the endpoint plan, the `BDD` constant, and the supported auth
schemes. The core generator imports no integration. The CLI passes
`smithy_python.aws.AWS_INTEGRATIONS`, followed by the integrations that installed
packages register, to both the plan and the generator.

The generated HTTP clients extend `HttpClient` and `AsyncHttpClient` from
`smithy-http`. Those base classes install `smithy_request_plugin`, which adds
the features every Smithy HTTP client applies. Generated clients only declare
plugins specific to their service or operations.

## AWS Clients

`smithy_python.aws` holds the AWS integrations. `AwsConfigIntegration` matches a
service with the `aws.api#service` trait and follows the Java generator's AWS
config:

* The clients are `<SdkId>Client` and `Async<SdkId>Client`, and the configs are
  `<SdkId>Config` and `Async<SdkId>Config`, with spaces removed from the SDK
  ID.
* The configs subclass `AwsConfig` and `AsyncAwsConfig` from `smithy-aws-core`.
  They resolve from overrides, environment variables, shared config files, and
  defaults through `resolve()`, and direct construction fails. A client without
  a config creates one with `resolve()`.
* Each config adds the fields the base lacks, with a `FieldSpec` for each:
  `endpoint_resolver`, `protocol`, `auth_schemes`, `auth_scheme_resolver`, auth
  scheme fields, and client context fields. `endpoint_uri` also reads
  `AWS_ENDPOINT_URL_<SDK_ID>` and the profile's service section.
* Identity resolvers an auth scheme adds join the config's `_SHARED_FIELDS`, so
  a deep copy of the config shares them like the base credentials resolver.
* A typed `Unpack` overrides dictionary covers the added fields.
* Clients extend `AwsClient` and `AsyncAwsClient` from `smithy-aws-core`, which
  extend the Smithy HTTP base clients. They set `_sdk_id` and `_sdk_version`.
  The AWS base runs the AWS request plugin before the client's other plugins.
  The Smithy HTTP base runs its request plugin after those and before caller
  plugins. `AwsRequestInterceptor` holds the
  features every AWS client applies to its requests. Today that is the AWS
  User-Agent, with the SDK ID, the package version, `sdk_ua_app_id`, and
  `user_agent_extra`.

The generated package depends on `smithy-aws-core`. A client context field may
not take an `AwsConfig` field name.

`AwsIdentityIntegration` matches a service that has `aws.api#service` and at
least one of `aws.auth#sigv4`, `aws.auth#sigv4a`, and
`smithy.api#httpBearerAuth`, and follows the Java generator:

* Both configs default `auth_schemes` to one scheme per auth trait the service
  has: `SigV4AuthScheme` (`AsyncSigV4AuthScheme`) for the trait's signing name,
  `SigV4aAuthScheme` (`AsyncSigV4aAuthScheme`) for `aws.auth#sigv4a`, and
  `BearerAuthScheme` (`AsyncBearerAuthScheme`). SigV4a needs `cryptography`, so
  a client with SigV4a depends on the `sigv4a` extra of `smithy-aws-core`.
  `AwsConfig` already declares the credential fields and
  `aws_credentials_identity_resolver`. The bearer
  fields are the generic generator's `token` and `token_identity_resolver`,
  except that the resolver has no default.
* A client's `_post_setup` fills each resolver the config leaves unset. The
  credentials resolver becomes the default AWS credentials chain. The token
  resolver becomes the static resolver when the config has a `token`, and
  otherwise the default AWS token provider chain. Both chains read the config's
  region and transport, and take the parsed config file and profile override
  from a `_profile_overrides` helper.
* A service with `aws.auth#sigv4` or `aws.auth#sigv4a` but not `aws.api#service`
  fails generation, because both need the AWS config. A service with
  `smithy.api#httpBearerAuth` but not `aws.api#service` gets the generic
  generator's bearer auth, whose resolver defaults to the static resolver.

`AwsConfig` also reads `auth_scheme_preference` from
`AWS_AUTH_SCHEME_PREFERENCE` and the `auth_scheme_preference` profile key. The
[auth design](../auth.md#auth-scheme-resolution) describes how the client uses
it.

SigV4a uses the same AWS credentials as SigV4. Its signature is valid in a set
of regions, which it sends in the `X-Amz-Region-Set` header. The client uses the
first of these that is set:

1. The `sigv4a_signing_region_set` config field. Clients with SigV4a have it.
   It is also read from `AWS_SIGV4A_SIGNING_REGION_SET` and the
   `sigv4a_signing_region_set` profile key, as a comma-separated list. Empty
   entries in that list are dropped. A list with no regions leaves the field
   unset.
2. The endpoint's `signingRegionSet`.
3. The config's `region`.

The S3, SESv2, EventBridge, and CloudFront KeyValueStore models don't have the
`aws.auth#sigv4a` trait. The generator adds it to them after SigV4, so SigV4
stays the default.

SigV4a doesn't sign `aws-chunked` payloads yet. When SigV4a signs an upload
with a trailing checksum, the client sends it as
`STREAMING-UNSIGNED-PAYLOAD-TRAILER`. It does this over HTTP too, where SigV4
would sign each chunk.

An operation with the `aws.auth#unsignedPayload` trait doesn't sign its payload
over HTTPS. SigV4 and SigV4a then use `UNSIGNED-PAYLOAD` as the payload hash.
It goes in the canonical request and in the `X-Amz-Content-SHA256` header. Over
HTTP the payload is still signed.

S3 signing properties come later with S3 support.

`AwsEndpointsIntegration` matches an AWS service, and any service whose rules
call `aws.*` functions or read `AWS::*` built-ins. It follows the Java
generator's `AwsEndpointRulesIntegration`:

* The default endpoint resolver uses `AWS_RULES_EXTENSION`, which adds
  `aws.partition`, `aws.parseArn`, and `aws.isVirtualHostableS3Bucket`, binds
  the AWS built-ins to config fields, and builds endpoint auth schemes.
* An AWS config adds a field for each built-in its rules declare:
  `use_fips_endpoint` for `AWS::UseFIPS`, `use_dualstack_endpoint` for
  `AWS::UseDualStack`, and `account_id_endpoint_mode` for
  `AWS::Auth::AccountIdEndpointMode`. Each resolves from the environment and
  profile. `AWS::Region` reads the base `region` field.
* Generated endpoint tests set those fields, `region`, and an account ID in
  the test credentials from a case's built-ins. Every test also sets a region,
  no `endpoint_uri`, static test credentials, and the built-in fields'
  defaults, so nothing is read from the environment.

S3's bucket and S3 Control's account ID host prefix customizations come with
S3 support.

`AwsChecksumsIntegration` follows the Java generator's
`AwsFlexibleChecksumsIntegration` for AWS services whose operations have the
`aws.protocols#httpChecksum` trait. Schemas keep the trait, and clients apply
`flexible_checksums_plugin` from their `checksums` modules, which adds
`FlexibleChecksumsInterceptor`, or `AsyncFlexibleChecksumsInterceptor` in async
clients. These need the `checksums` extra of `smithy-aws-core`. Each setting is
added only where it has an effect, and resolves from the environment and
profile with a default of `when_supported`:

* `request_checksum_calculation`, when an operation requires a request checksum
  or names a `requestAlgorithmMember`.
* `response_checksum_validation`, when an operation has `responseAlgorithms`
  and a `requestValidationModeMember`.

## Clients and Configuration

Service classes are thin subclasses of their protocol's runtime base. HTTP
services use `HttpClient[Config]` and `AsyncHttpClient[AsyncConfig]`. AWS
services use `AwsClient[Config]` and `AsyncAwsClient[AsyncConfig]`. Their methods
invoke the runtime pipeline, which owns retries, interceptors, HTTP framing, and
serde.

Generated packages use this layout:

```text
<package>/client.py
<package>/config.py
<package>/aio/client.py
<package>/aio/config.py
<package>/models.py and models.pyi
<package>/_private/schemas.py and partitions
<package>/_private/endpoints.py
tests/test_endpoints.py, for services with endpoint tests
```

Package initialization lazily exports both clients and configs. Each config
exposes protocol/transport overrides, endpoint URI/resolver, auth
resolver/schemes, retries, interceptors, and client context fields. Both
configs default to `DefaultAuthResolver`, `BddEndpointResolver(BDD)`, the
contribution's protocol,
and its transport: `Urllib3HTTPClient` for sync and `AIOHTTPClient` for async.
Client and types artifacts share package metadata emission, dependency
tracking, README generation, and manifest ownership.

Runtime dependencies are recorded in the catalog, including the CBOR and
transport extras on `smithy-http`. Generated packages depend on runtime
packages only. The generator imports no runtime packages.

Client modules use postponed annotations and refer to models through the lazy
`models` module, as in `models.GreetOutput`. Importing a client builds no model
class. The writer keeps scope-aware alias allocation, so imported names survive
collisions with operation method names.

## Operation Signatures

Each operation method has two overloads. One takes the whole request as the
input model or its dictionary form. The other takes the request's members as
keyword arguments, typed with `Unpack` over the dictionary form. The
implementation passes both to the runtime's `_select_input` and `_invoke`, so
input conversion stays in the runtime.

Every structure and union reachable from an operation input has a `TypedDict`
form in the model stub, named with a `Dict` suffix. A union's form is a union of
single-key dictionaries, one per variant. Lists and maps accept `Sequence` and
`Mapping` of models or dictionaries. A `@required` member without a default is
`Required`, except an input's idempotency token, which the client fills in. At
runtime each form's name resolves to `dict`.

One member-name plan drives signatures, model fields, dictionary keys, and
runtime metadata. It covers `self`, `plugins`, defaults, and idempotency tokens.

Operation, paginator, and waiter method docstrings use Google style `Args:`,
`Returns:`, and `Raises:` sections, as in the Java generator.

Smithy documentation is CommonMark, which docstrings use as it is. AWS services,
those with `aws.api#service`, write it as HTML, which `smithy_python._docs`
converts to Markdown without Pandoc. Its output follows the Java generator's:
`-` list items, `Note:` and `Warning:` sections for `note` and `important`, no
`fullname`, and placeholders such as `<Region>` kept as inline code. On 6,000
sampled AWS documentation strings, 99% match the Java generator's text apart
from line breaks, and the rest differ only in layout.

## Supported Features

Operations with a streaming blob input or output are supported. A streaming
blob member is a `StreamingBlob`, which an async client may give as an async
stream and returns as one. An input with a streaming blob has two dictionary
forms: `<Input>Dict` takes a stream a sync client can send, and
`Async<Input>Dict`, which the async client takes, may also take an async stream.
As in the Java generator, the runtime resolves the `Async` name.

Operations with an event stream are generated only on async clients, as in the
Java generator. The method returns `AsyncInputEventStream`,
`AsyncOutputEventStream`, or `AsyncDuplexEventStream`, by which sides stream,
and calls the matching method of the request pipeline. A receiving stream reads
events with the event union's `_<Union>Deserializer`, which the runtime
registry builds. A partitioned stub's facade names its dictionary forms and
union deserializers in `__all__`, so it re-exports them.

The generator supports operations in every protocol above that are unsigned or use API key auth, bearer token auth, or SigV4, and whose
endpoint rules use the standard library. Models that require other auth
schemes fail generation with a diagnostic naming the
operation and feature.

Authentication and endpoint extension points are provider-neutral. AWS config
resolution, the AWS user agent, SigV4, and AWS endpoint functions are AWS
integrations.

## Validation

Tests generate a checked-in JSON service fixture. They exercise nested
input/output models, a modeled error, Unit I/O, and explicit empty I/O through
fake sync/async transports. They assert the request method, URI, headers,
decoded CBOR payload, response models, and error types. An endpoint test
resolves a host from a client context field, an input context parameter, and
a static context parameter.

Lowering tests port the Java generator's tests.

The `features` client covers every client feature in one AWS service.
`codegen/protocol-test/model/features.smithy` is its source. The protocol-test
build compiles its ruleset with `CompileBdd`:

| Feature | Fixture |
| --- | --- |
| Endpoint rules | Client context fields, `SDK::Endpoint`, `AWS::Region`, `AWS::UseFIPS`, `aws.partition`, an endpoint auth scheme, an input context parameter, and static context parameters |
| Endpoint tests | Rules and client cases, run by the snapshot tests |
| SigV4 | The service's default auth |
| Bearer token auth | An operation with `@auth([httpBearerAuth])` |
| API key auth | Operations with `@auth([httpApiKeyAuth])`, one also `@optionalAuth` |
| No auth | Operations with `@auth([])` |
| AWS config | `aws.api#service`, with the SDK ID `Field Notes` |
| Waiters | `DescribeNote` with `@waitable` acceptors on an output path and a modeled error, one with a failure message |

Its tests check which requests carry the API key and that a missing key fails
the call. They resolve the endpoint from `AWS_ENDPOINT_URL_<SDK_ID>` and from a
profile, check the AWS user agent, check that unknown fields and direct
construction fail, and check SigV4 signing with configured credentials and with
credentials from the default chain. They check that a configured token is sent
as a bearer token and that, without one, the token provider chain is consulted.
The core config is covered by the `rpcv2-cbor` and `rpcv2-json` clients and by
unit tests.

Client snapshots cover the provider-neutral RPCv2 CBOR and RPCv2 JSON
projections. Checks cover deterministic
regeneration, Ruff, strict Pyright consumer usage, lazy imports,
plugins/interceptors, retries, response metadata, and transport lifecycle.

Protocol-vector coverage reads the HTTP request and response test traits of
each client projection's model and runs each vector against the client.
