# Changelog

## v0.10.0

### Enhancements
* Generated protocol test transports no longer declare `TIMEOUT_EXCEPTIONS`.
* Generated protocol-test HTTP clients now accept the `context` argument that transports receive.

### Dependencies
* Bump the dependencies of generated packages: `smithy-core` to `0.17.0`, `smithy-cbor` to `0.9.0`, `smithy-http` to `0.14.0`, `smithy-aws-core` to `0.20.0`, `smithy-test` to `0.9.0`.

## v0.9.0

### Features
* Inspect generated files in memory with `FileManifest.render()` and publish the same snapshot with `GeneratedFiles.write_to()`.
* Added a preprocess_model integration hook, which changes the model a client is generated from.

### Enhancements
* Generated AWS clients for services without endpoint rules resolve regional endpoints from `region`, `use_fips_endpoint` and `use_dualstack_endpoint`.
* Use `ClientGenerator.resolve()` to validate a client plan before generating files. Repeated builds can reuse planning decisions with independent writers and dependencies.
* Reuse client names, base classes, plugins, and config factories across renders that select the same `ProtocolContribution` instance. The async client and its generated endpoint and protocol tests now share the same `CodegenIntegration.new_config()` result.
* Generated client configs accept an `http_request_config`.

### Bug fixes
* Clients of services with more than one supported protocol use the first by shape ID, as the Java generator does.
* Generated packages require the current minor versions of smithy-core, smithy-http, smithy-aws-core and smithy-test.
* EC2 client schemas keep the ec2QueryName trait, so ec2Query serializes those members under their EC2 names.

### Dependencies
* Bump the dependencies of generated packages: `smithy-core` to `0.16.0`, `smithy-cbor` to `0.8.0`, `smithy-http` to `0.13.0`, `smithy-aws-core` to `0.19.0`, `smithy-test` to `0.8.0`.

## v0.8.1

### Enhancements
* Generated model stubs type streaming blob members as never `None`, and their dictionary forms no longer require them.

## v0.8.0

### Breaking Changes
* Renamed ClientIntegration to CodegenIntegration, since an integration changes the Python code generated from a model, not only clients. Integrations that subclass ClientIntegration must subclass CodegenIntegration instead.

### Features
* Generated sync clients now include operations with an output event stream. Operations that send events are still generated on async clients only.
* Client generation loads ClientIntegration entry points from the smithy_python.integrations group, so packages outside smithy-python can customize generated clients. Integrations can also rewrite the generated README with the new readme hook.
* Generated clients accept config fields as keyword arguments, and each config has a public Overrides TypedDict that types them.
* Client integrations can add plugins to the calls of one operation with the new operation_plugins hook.
* Generated clients include `tests/smoke/test_smoke.py`, built from the `smithy.test#smokeTests` traits of their operations. Each test takes a `smoke_client` fixture that the test harness provides. AWS clients read the region and endpoint from the AWS vendor params. A failure case without an `errorId` passes only when the service returns an error. Parameter values are written from the shapes they set, so blob, timestamp, big decimal, float and document values are written as the client expects at any depth.

### Enhancements
* Generated AWS configs take `profile`, `fs`, `config_file_path` and `credentials_file_path` through their overrides type, so generated clients accept them as keyword config fields.
* Type aliases now list `None` last in their unions. The types they accept are unchanged.

### Bug fixes
* Generated clients now pin their Ruff lint rules to `E4`, `E7`, `E9` and `F`. Ruff 0.16 expanded its default rule set, which made code generation fail when a newer Ruff was installed.
* Updated the Smithy runtime and test dependency ranges for generated clients and types. This fixes an import error in generated AWS clients installed in a clean environment.
* Generated AWS configs now skip the `endpoint_uri` resolver when `ignore_configured_endpoint_urls` is set.

## v0.7.0

### Breaking Changes
* Generated HTTP clients now extend `HttpClient` and `AsyncHttpClient`, which apply `smithy_request_plugin` after service-specific plugins. Generated AWS clients extend `AwsClient` and `AsyncAwsClient`, which also apply the shared AWS request interceptor, and no longer have a generated `user_agent` module.

### Features
* Generated clients have a `paginate_<operation>` method for each operation with the `@paginated` trait, which lazily iterates its pages and, when the trait names items, its items. Pagination ends at a page with no token or, unless `stop_on_same_token=False` is passed, at a page whose token equals the one its request sent. An operation input member whose Python name would be `stop_on_same_token` is generated as `stop_on_same_token_`, adding more underscores if a sibling already uses that name.
* Added `aws.protocols#restJson1` support to generated clients, using the `smithy-aws-core` REST JSON protocol.
* Added a `wait_until_<waiter>` client method for each waiter of an operation's `@waitable` trait. Operation input members named `max_wait_time`, `min_delay`, or `max_delay` now get a trailing underscore.
* Generate SigV4 auth for AWS clients. Configs default to the SigV4 auth scheme for the service's signing name, and clients fall back to the default AWS credentials chain. Treat aws.auth#sigv4 as an auth scheme even when the AST omits its definition. Generated endpoint tests take shared config fields from integrations.
* Generated clients support operations with streaming blob inputs and outputs. The async client takes an Async-prefixed dictionary form for inputs with a streaming body.
* Generate request compression settings only for AWS services with compression-capable operations, reusing standard configuration resolution and validation.
* Generated non-AWS clients whose operations have the smithy.api#requestCompression trait get the disable_request_compression and request_min_compression_size_bytes config fields.
* Generate clients for services with `httpBearerAuth`. Configs get `token` and `token_identity_resolver` fields and default to the bearer token auth scheme. AWS clients fall back to the default AWS token provider chain when the config has no token, and share the identity resolvers their auth schemes add across deep copies.
* Added `aws.protocols#restXml` support to generated clients, using the `smithy-aws-core` REST XML protocol.
* Generate AWS clients for services with the aws.api#service trait. Their configs resolve from the environment and shared config files, and their clients send the AWS user agent. Add ClientIntegration so integrations can change generated clients.
* DynamoDB and DynamoDB Streams clients use DynamoDB's retry defaults in the standard and adaptive retry modes, as the Java generator does: 4 attempts and a 25 ms backoff scale, unless set in config.
* Resolve AWS endpoints with the AWS rules extension, so rules can call aws.partition and other AWS functions. AWS configs get fields for the AWS built-ins their rules declare, and generated endpoint tests set AWS built-ins.
* Generate clients for services with `httpApiKeyAuth`. Configs get `api_key` and `api_key_identity_resolver` fields, default to the API key auth scheme, and add `set_auth_scheme`.
* Added `aws.protocols#awsQuery` and `aws.protocols#ec2Query` support to generated clients, using the `smithy-aws-core` query protocols.
* S3 and S3 Control clients name the `Accelerate` config field `use_accelerate_endpoint`, and resolve `use_arn_region`, `disable_multi_region_access_points` and `disable_s3_express_session_auth` from the environment and shared config file, as the Java generator does.
* Generated AWS clients add and validate flexible checksums for operations with the aws.protocols#httpChecksum trait, with the request_checksum_calculation and response_checksum_validation config fields.
* Added the `disable_host_prefix_injection` config field to generated clients whose operations have modeled host prefixes. AWS clients also resolve it from the `AWS_DISABLE_HOST_PREFIX_INJECTION` environment variable or the shared config file.
* Generated async clients support event stream operations, returning AsyncInputEventStream, AsyncOutputEventStream or AsyncDuplexEventStream. Sync clients leave them out, as the Java generator does.
* Added `aws.protocols#awsJson1_0` and `aws.protocols#awsJson1_1` support to generated clients, using the `smithy-aws-core` JSON RPC protocols.
* API Gateway clients send `Accept: application/json` unless the request sets an Accept header, as the Java generator does.

### Enhancements
* Generated error stubs now declare `response_metadata` as `ErrorResponseMetadata`.
* Generated client methods document their arguments and return values in Google style, like the Java generator, instead of reStructuredText.
* Generated AWS clients convert HTML documentation to Markdown docstrings, without Pandoc.
* Generated pyproject.toml files match the Java generator's: they list the same classifiers, offer an `awscrt` extra, and configure pytest. A client package's default description names the service's title.
* Allow dashes in `--package`. The distribution name in `pyproject.toml` keeps the package name as given. The import name replaces dashes with underscores.

### Bug fixes
* Fixed generated schemas not keeping the `@retryable` trait.

### Dependencies
* Allow pytest-asyncio 1.x releases up to 2.0 in generated packages' test dependencies.

## v0.6.0

### Features
* `smithy-python generate client` also generates RPCv2 JSON clients.
* Generate clients that resolve endpoints from the service's endpointBdd trait. Client context parameters become config fields, and a service with no endpoint rules requires `endpoint_uri`. A service's endpointTests cases become `tests/test_endpoints.py`.

### Bug fixes
* Generated packages require `smithy-core~=0.12.0` instead of the outdated `~=0.10.0`.
* Generated input dictionary forms no longer mark `@required` members with `@clientOptional` as `Required`.

### Dependencies
* Pin generated packages to smithy-core 0.13 and smithy-http 0.10.

## v0.5.0

### Features
* `smithy-python generate client` generates sync and async RPCv2 CBOR clients for unsigned, non-streaming operations with a static endpoint.
* Add Python client planning with operation discovery, dedicated input/output normalization, and collision-safe service and operation symbols. Client generation remains unavailable.
* Client plans include service and operation schemas and lazy `APIOperation` exports. Client generation is still unavailable.

### Bug fixes
* Generated schemas now carry `@clientOptional`, and generated stubs declare `@required` members marked `@clientOptional` as optional.

## v0.4.0

### Breaking Changes
* Generated types escape a member of an operation input whose Python name is `plugins`, `self`, or `_models` to `plugins_`, `self_`, or `_models_`, adding more underscores if a sibling already uses that name, matching the names the runtime builds.

### Bug fixes
* Zero-pad schema and model stub partition filenames so alphabetical listings follow numerical order, with matching facade imports and cleanup of obsolete partition files.

## v0.3.0

### Features
* Partition large generated schema and model stub files to reduce memory usage and static analysis time.

### Enhancements
* Added docstrings to the public API and ordered public definitions first.
* Completed type annotations and __all__ declarations for the public API.
* Make empty model registry maps and private stub partition imports pass strict type checking, including services without data shapes.
* Generated docs for `@idempotencyToken` members of operation inputs now note that the field is autopopulated if not provided.
* Imported symbols from their defining modules.

## v0.2.0

### Breaking Changes
* Declared explicit `__all__` exports on all public modules. Names that were previously importable only incidentally (via `from module import *` or as un-annotated module attributes) are no longer part of the public API; import public symbols by name from their documented module.

### Features
* Added native generation of compact, lazily hydrated schemas with Java-compatible trait filtering, string interning, and recursive references.
* Added a native Python symbol provider with deterministic declaration and member naming, generator-reserved member names, structured type references, service renames, collision diagnostics, sparse collections, and recursive type support.
* Added a native Python writer with structured annotations, deterministic collision-safe imports, indentation contexts, and forward-reference support.
* Added native generation of lazy runtime model modules and complete static model stubs for standalone types packages.

### Enhancements
* Added support for Python 3.15.

## v0.1.0

### Features
* Added the experimental smithy-python package and CLI scaffold.
* Added service and data-shape selection for the native Python generator, including `--service` for `client` and `types` commands, service closure filtering, and standalone types name conflict diagnostics.
* Added a Smithy JSON AST model loader with an embedded prelude, mixin flattening, and apply support.
