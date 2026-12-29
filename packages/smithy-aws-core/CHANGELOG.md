# Changelog

## v0.20.0

### Dependencies
* Bump `smithy-core` from `~=0.16.0` to `~=0.17.0`.
* Bump `smithy-http` from `~=0.13.0` to `~=0.14.0`.
* Bump `smithy-aws-event-stream` from `~=0.10.0` to `~=0.11.0`.
* Bump `smithy-json` from `~=0.10.0` to `~=0.11.0`.
* Bump `smithy-xml` from `~=0.9.0` to `~=0.10.0`.

## v0.19.0

### Breaking Changes
* Renamed the identity chain providers `EnvironmentCredentialsProvider`, `ProfileSessionCredentialsProvider` and `ProfileStaticCredentialsProvider` to `EnvironmentProvider`, `ProfileSessionKeysProvider` and `ProfileStaticKeysProvider`, so every provider follows the canonical name + `Provider` pattern.
* Removed the deprecated IMDS and container credentials resolvers and their supporting modules (`smithy_aws_core.identity.imds`, `smithy_aws_core.identity.container`, `smithy_aws_core.aio.identity.imds` and `smithy_aws_core.aio.identity.container`). Use the resolvers in the `aws-credentials-imds` and `aws-credentials-http` packages instead.

### Features
* Report the PAGINATOR (`C`) and WAITER (`B`) business metrics in the User-Agent for calls made by paginators and waiters.
* Report the GZIP_REQUEST_COMPRESSION (`L`), PROTOCOL_RPC_V2_CBOR (`M`), and ACCOUNT_ID_MODE_PREFERRED/DISABLED/REQUIRED (`P`/`Q`/`R`) business metrics in the User-Agent.

### Enhancements
* Added the `CREDENTIALS_STS_ASSUME_ROLE`, `CREDENTIALS_PROFILE_SOURCE_PROFILE` and `CREDENTIALS_PROFILE_NAMED_PROVIDER` feature IDs for tracking assume role credentials in the User-Agent header.

### Bug fixes
* Fixed operation-level auth configuration, such as `@auth([])` and `@optionalAuth`, not being applied in generated clients. Event stream events are signed with SigV4 only when SigV4 signed the request that opens the stream.

### Dependencies
* Bump `smithy-core` from `~=0.15.0` to `~=0.16.0`.
* Bump `smithy-http` from `~=0.12.0` to `~=0.13.0`.
* Bump `smithy-aws-event-stream` from `~=0.9.0` to `~=0.10.0`.
* Bump `smithy-json` from `~=0.9.0` to `~=0.10.0`.
* Bump `smithy-xml` from `~=0.8.0` to `~=0.9.0`.

## v0.18.0

### Features
* Added the `defaults_mode` config field, set in code, by `AWS_DEFAULTS_MODE` or by `defaults_mode` in a shared config profile, and the `connect_timeout` config field. The unset mode is `standard`, which sets a 3.1 second connect timeout on the default transport, in place of the transport's own default. `legacy` keeps the transport's own default. `auto` picks a mode from the environment the client runs in. It reads the instance region from IMDS at the endpoint set by `AWS_EC2_METADATA_SERVICE_ENDPOINT` or `AWS_EC2_METADATA_SERVICE_ENDPOINT_MODE`, or the matching profile keys, and uses `standard` if the lookup fails.
* Added the `auth_scheme_preference` and `ignore_configured_endpoint_urls` config fields, set in code, by `AWS_AUTH_SCHEME_PREFERENCE` and `AWS_IGNORE_CONFIGURED_ENDPOINT_URLS`, or by the matching keys in a shared config profile.

### Enhancements
* Added the `CREDENTIALS_HTTP` and `CREDENTIALS_IMDS` feature IDs for tracking container endpoint and EC2 instance metadata credentials in the User-Agent header.
* The awsQuery and ec2Query serializers read member keys, flattening and timestamp formats once per schema instead of once per value, and skip percent-encoding text that needs none. Serializing is about 2.4x faster for awsQuery and 2.5x faster for ec2Query.
* `profile`, `fs`, `config_file_path` and `credentials_file_path` are fields of `AwsConfigOverrides` and `AsyncAwsConfigOverrides`, so clients created with keyword config fields accept them too.

### Bug fixes
* Treat the retry mode from the environment and shared config as case-insensitive
* Spaces and tabs are removed from auth scheme names set in code, as they are from names set in the environment and config files.

### Dependencies
* Bump `smithy-core` from `~=0.14.0` to `~=0.15.0`.
* Bump `smithy-http` from `~=0.11.0` to `~=0.12.0`.
* Bump `smithy-aws-event-stream` from `~=0.8.0` to `~=0.9.0`.
* Bump `smithy-json` from `~=0.8.0` to `~=0.9.0`.
* Bump `smithy-xml` from `~=0.7.0` to `~=0.8.0`.

## v0.17.0

### Breaking Changes
* Removed `smithy_aws_core.interceptors.user_agent.UserAgentInterceptor`. Its AWS User-Agent behavior now lives in `AwsRequestInterceptor`, which every generated AWS client already installs.

### Features
* Added `AwsClient` and `AsyncAwsClient`, the base classes of generated AWS clients. They extend the Smithy HTTP base clients and add `AwsRequestInterceptor` before service-specific plugins. The Smithy request interceptor follows those plugins.
* Resolve compression settings for eligible generated clients from client overrides, environment variables, and shared AWS configuration, and apply compression across AWS HTTP protocols.
* Share model-scoped request compression setting resolution between synchronous and asynchronous generated AWS clients.
* AWS protocols now retry errors with a known throttling or transient error code, such as EC2's `RequestLimitExceeded`, and errors with a 500, 502, 503 or 504 status code.
* AWS clients running in Lambda now propagate the invocation's `X-Amzn-Trace-Id` through the shared `AwsRequestInterceptor`, letting services detect and halt runaway workloads.
* AWS protocols now report the error code in the `response_metadata.error_code` of the errors they raise. Query-compatible services report the awsQuery code from the `x-amzn-query-error` header.
* Added `resolve_disable_host_prefix_injection` to resolve the `disable_host_prefix_injection` config option from the `AWS_DISABLE_HOST_PREFIX_INJECTION` environment variable or the shared config file.

### Enhancements
* AWS configs now treat the generated `token` and `api_key` fields as secrets: hidden from `repr` and frozen after resolution. Deep copies share every identity resolver that a generated config lists in `_SHARED_FIELDS`, not only the credentials resolver. The identity chain's "no providers" error now reads "No identity providers" instead of "No credential providers".
* The identity chain's shared config step now loads the config files and selects the active profile for every identity type, so `TokenIdentity` chains see the same profile as credentials chains.
* Added the `CREDENTIALS_PROFILE_SSO` and `CREDENTIALS_SSO` feature IDs for tracking IAM Identity Center (SSO) credentials in the User-Agent header.

### Dependencies
* Bump `smithy-core` from `~=0.13.0` to `~=0.14.0`.
* Bump `smithy-http` from `~=0.10.0` to `~=0.11.0`.
* Bump `smithy-aws-event-stream` from `~=0.7.0` to `~=0.8.0`.
* Bump `smithy-json` from `~=0.7.0` to `~=0.8.0`.
* Bump `smithy-xml` from `~=0.6.0` to `~=0.7.0`.

## v0.16.0

### Features
* Added support for the aws.customizations#s3UnwrappedXmlOutput trait, which restXml uses to read an output's member from the response's root element, such as S3 GetBucketLocation.

### Dependencies
* Bump `smithy-core` from `~=0.12.0` to `~=0.13.0`.
* Bump `smithy-http` from `~=0.9.0` to `~=0.10.0`.
* Bump `smithy-aws-event-stream` from `~=0.6.0` to `~=0.7.0`.
* Bump `smithy-json` from `~=0.6.0` to `~=0.7.0`.
* Bump `smithy-xml` from `~=0.5.0` to `~=0.6.0`.

## v0.15.0

### Dependencies
* Bump `smithy-core` from `~=0.11.0` to `~=0.12.0`.
* Bump `smithy-http` from `~=0.8.0` to `~=0.9.0`.
* Bump `smithy-aws-event-stream` from `~=0.5.0` to `~=0.6.0`.
* Bump `smithy-json` from `~=0.5.0` to `~=0.6.0`.
* Bump `smithy-xml` from `~=0.4.0` to `~=0.5.0`.

## v0.14.0

### Features
* Added support for the `aws.protocols#awsQueryCompatible` trait to `AwsJson10ClientProtocol`.
* Request checksums of streaming payloads sent over HTTPS with a known length, such as S3 `PutObject` and `UploadPart` bodies, are now calculated while the payload is uploaded and sent in an `aws-chunked` trailer, so the payload is read only once. These requests use `Transfer-Encoding: chunked`, so custom HTTP clients must support chunked uploads. Async clients now also send checksums for asynchronous payloads, using the new `AsyncFlexibleChecksumsInterceptor` in `smithy_aws_core.aio.interceptors.checksums`. Exactly the declared content length is sent. A longer payload is cut off at that length, and a shorter one fails the request.
* Streaming payloads with a known length sent over HTTP with SigV4, such as S3 `PutObject` bodies sent to an `http://` endpoint, are now signed chunk by chunk as they are uploaded, with the checksum in a signed `aws-chunked` trailer. The payload is read only once and is no longer buffered in memory to sign it, and a payload that can't be rewound now gets the default checksum instead of none. Anonymous requests over HTTP send the checksum in an unsigned trailer.

### Enhancements
* Made the EventSigner import alias in smithy_aws_core.aio.auth.sigv4 private.
* Completed type annotations and __all__ declarations for the public API.
* Added the `CREDENTIALS_ENV_VARS_STS_WEB_ID_TOKEN`, `CREDENTIALS_STS_ASSUME_ROLE_WEB_ID`, and `CREDENTIALS_PROFILE_STS_WEB_ID_TOKEN` feature IDs for tracking web identity credentials in the User-Agent header.
* `AsyncSigV4AuthScheme.event_signer` now returns an `aws_sdk_signers.SigV4EventSigner`, the new name of `EventSigner`.
* Imported symbols from their defining modules.

### Bug fixes
* Raised IdentityChainConfigurationError instead of RuntimeError for invalid identity chain setup. IdentityChainConfigurationError now also subclasses RuntimeError.
* Iterating a `ChecksumStream`, such as a validated S3 `GetObject` body read with a `for` loop, now yields 64 KiB chunks instead of 1 KiB ones, which made these downloads about 4 times faster.
* Sync clients now return a readable stream for streaming outputs whether or not the response checksum was validated, and `ChecksumStream` can be used in a `with` block.
* Read the awscrt version for the User-Agent from package metadata instead of importing awscrt.

### Dependencies
* Bump `smithy-core` from `~=0.10.0` to `~=0.11.0`.
* Bump `smithy-http` from `~=0.7.0` to `~=0.8.0`.
* Bump `aws-sdk-signers` from `~=0.5.0` to `~=0.6.0`.
* Bump `smithy-aws-event-stream` from `~=0.4.0` to `~=0.5.0`.
* Bump `smithy-json` from `~=0.4.0` to `~=0.5.0`.
* Bump `smithy-xml` from `~=0.3.0` to `~=0.4.0`.

## v0.13.0

### Breaking Changes
* `smithy_aws_core.identity.EnvironmentCredentialsResolver` is now the synchronous resolver. Async code uses `smithy_aws_core.aio.identity.AsyncEnvironmentCredentialsResolver`.
* Declared explicit `__all__` exports on all public modules. Names that were previously importable only incidentally (via `from module import *` or as un-annotated module attributes) are no longer part of the public API; import public symbols by name from their documented module.
* Removed `AsyncStandardRegionalEndpointsResolver` and its `smithy_aws_core.aio.endpoints` module, along with `smithy_aws_core.endpoints.RegionalEndpointConfig` and `REGIONAL_ENDPOINT_CONFIG`. Generated AWS clients now resolve endpoints from the service's endpoint rules with `smithy_core.endpoints.BddEndpointResolver` and `smithy_aws_core.endpoints.AWS_RULES_EXTENSION`.
* Removed `smithy_aws_core.aio.config.resolvers`. The resolvers in `smithy_aws_core.config.resolvers` have `*_program` forms, such as `resolve_use_fips_endpoint_program` and `EndpointUriResolver(...).program`, that serve as sync and async config field resolvers.
* Added the `Async` prefix to async helpers: `smithy_aws_core.aio.auth.sigv4.SigV4Config` is now `AsyncSigV4Config`, and `ContainerMetadataClient`, `TokenCache` and `EC2Metadata` are now `AsyncContainerMetadataClient`, `AsyncTokenCache` and `AsyncEC2Metadata`. The IMDS `Config` moved to `smithy_aws_core.identity.imds`.
* Moved async implementations to `smithy_aws_core.aio` and added the `Async` prefix to their names, for example `AsyncAwsJson10ClientProtocol`, `AsyncSigV4AuthScheme`, `AsyncIdentityChain`, `AsyncAwsConfig` and the credential resolvers (`AsyncContainerCredentialsResolver`, `AsyncIMDSCredentialsResolver`, `AsyncProcessCredentialsResolver`). The unprefixed names are reserved for sync implementations, and some, like `StaticCredentialsResolver`, are already sync. Update imports to the `aio` paths.
* Async AWS protocols now compose an event stream mixin with the sync protocol. Removed `AsyncAwsQueryClientProtocol` and `AsyncEc2QueryClientProtocol`, which have no event streams; async clients use `AwsQueryClientProtocol` and `Ec2QueryClientProtocol`.
* Renamed `smithy_aws_core.aio.config.AwsConfigOverrides` to `AsyncAwsConfigOverrides`, and the async chain types `ChainSetup`, `NamedResolver` and `ChainIdentityProvider` to `AsyncChainSetup`, `AsyncNamedResolver` and `AsyncChainIdentityProvider`. Removed the `Async*Provider` chain providers; the built-in providers in `smithy_aws_core.identity.chain.providers` serve both chains.

### Features
* Track the credential source (code, environment variables, profile, credential process) and resolved account ID in the User Agent business metrics (`m/`) of sync and async clients.
* Added synchronous AWS support: `AwsConfig`, the protocols in `smithy_aws_core.protocols`, `SigV4AuthScheme`, `IdentityChain`, `StandardRegionalEndpointsResolver` and the sync credentials resolvers.
* Added request checksum calculation for operations with the `httpChecksum` trait, configured with the new `request_checksum_calculation` setting (`AWS_REQUEST_CHECKSUM_CALCULATION`). Checksums default to CRC64NVME, are sent in a header, and are reused on retries. A checksum set on the request is sent as is. Choosing an algorithm the SDK can't calculate raises `UnsupportedChecksumAlgorithmError`.
* Add User Agent business metrics to the `User-Agent` header (`m/`), tracking the retry mode and endpoint override.
* Added client-side event stream support for the awsJson1.0 and awsJson1.1 protocols.
* Added `HTTPChecksumTrait` for the `aws.protocols#httpChecksum` trait.
* Added response checksum validation for operations with the `httpChecksum` trait, for sync and async clients, configured with the new `response_checksum_validation` setting (`AWS_RESPONSE_CHECKSUM_VALIDATION`). Validation happens when the response payload is read to the end, through `smithy_aws_core.checksums.ChecksumStream` or `smithy_aws_core.aio.checksums.AsyncChecksumStream`, and a mismatch raises `ChecksumMismatchError`.
* Added `smithy_aws_core.endpoints.AWS_RULES_EXTENSION`, which adds AWS support to endpoint rules resolution. It provides the `aws.partition`, `aws.parseArn` and `aws.isVirtualHostableS3Bucket` functions, binds the AWS built-ins to client config, turns the endpoint's `sigv4` auth scheme into signer property overrides, and maps `sigv4a` and `sigv4-s3express` to their scheme IDs.

### Enhancements
* The `AWS_RETRY_MODE` environment variable and `retry_mode` config setting now accept `adaptive` instead of falling back to `standard` with a warning.
* Add the `exec-env/` field to the User-Agent header from the `AWS_EXECUTION_ENV` environment variable, and log a warning when `sdk_ua_app_id` is longer than 50 characters.
* Reused parsed XML response trees across AWS Query and Rest XML metadata, error identification, and shape deserialization.
* Added support for Python 3.15.

### Bug fixes
* `AWSCredentialsIdentity` no longer includes `secret_access_key` or `session_token` in its repr, which keeps them out of debug logs.

### Dependencies
* Added a `checksums` extra that installs `smithy-aws-checksums`.
* Bump `smithy-core` from `~=0.9.0` to `~=0.10.0`.
* Bump `smithy-http` from `~=0.6.0` to `~=0.7.0`.
* Bump `aws-sdk-signers` from `~=0.4.0` to `~=0.5.0`.
* Bump `smithy-aws-checksums` from `~=0.0.0` to `~=0.1.0`.
* Bump `smithy-aws-event-stream` from `~=0.3.0` to `~=0.4.0`.
* Bump `smithy-json` from `~=0.3.0` to `~=0.4.0`.
* Bump `smithy-xml` from `~=0.2.0` to `~=0.3.0`.

## v0.12.0

### Breaking Changes
* Make runtime protocol configuration user-friendly by not requiring protocol metadata

### Features
* Added `RestXmlClientProtocol`, an implementation of the `aws.protocols#restXml` protocol.
* Added client support for the aws.protocols#ec2Query protocol, including request serialization and modeled response and error deserialization.
* AWS protocols now report request identifiers on operation outputs and errors, read from the `x-amzn-requestid`, `x-amz-request-id`, and `x-amz-id-2` headers. awsQuery reads them from the response body.

### Enhancements
* Update identity chain validation to use case-insensitive comparisons for provider names.
* restXml errors fall back to the `<Message>` element when the modeled message member is empty, since some models name it `message` while services send `Message`.

### Dependencies
* Bump `smithy-core` from `~=0.8.0` to `~=0.9.0`.
* Bump `smithy-http` from `~=0.5.0` to `~=0.6.0`.
* Bump `aws-sdk-signers` from `~=0.3.0` to `~=0.4.0`.
* Bump `smithy-xml` from `~=0.1.0` to `~=0.2.0`.

## v0.11.0

### Enhancements
* Aligned with service client minor version

### Dependencies
* Bump `smithy-http` from `~=0.4.0` to `~=0.5.0`.

## v0.10.0

### Breaking Changes
* Updated the credential chain precedence so assume role credentials are resolved before session and static profile keys.

### Features
* Added client support for the `awsJson1_0` and `awsJson1_1` protocols, including request serialization and modeled response and error deserialization.
* Implement async config resolution mechanism that supports multiple config sources. Replaces the traditional Config class with Async<ServiceId>Config for AWS services.

### Enhancements
* Updated `SharedConfigContext` to track the source of the active profile as a `ConfigSource`.
* Deprecated the built-in IMDS and container credentials resolvers in favor of the resolvers provided by the `aws-credentials-imds` and `aws-credentials-http` packages.
* Updated profile session and static key providers to defer when the selected profile declares an assume-role configuration.
* Updated environment credentials provider to defer when `profile_name` is passed to `IdentityChain.create()`.

### Dependencies
* Bump `smithy-json` from `~=0.2.0` to `~=0.3.0`.

## v0.9.0

### Features
* Added process credentials support to the default AWS identity chain through the active profile's `credential_process` setting.

### Enhancements
* Added support for the `x-amz-retry-after` response header.

### Dependencies
* Bump `smithy-core` from `~=0.7.0` to `~=0.8.0`.

## v0.8.0

### Features
* Add utilities for parsing and merging shared AWS configuration and credentials files. These utilities are not yet integrated into generated clients.
* Added a modular credential chain for AWS identity resolution. `IdentityChain.create()` discovers installed chain providers via entry points, orders them by precedence, and assembles a resolver chain. Initially ships with the Environment, SharedConfig, ProfileSessionKeys, and ProfileStaticKeys providers.

### Bug fixes
* Fixed REST JSON modeled error resolution by matching error identifiers by shape name when wire and modeled namespaces differ. ([#742](https://github.com/smithy-lang/smithy-python/pull/742))

### Dependencies
* Bump `smithy-core` from `~=0.6.0` to `~=0.7.0`.

## v0.7.0

### Bug fixes
* Fixed awsQuery response deserialization for operations with no output members.

### Dependencies
* Bump `smithy-core` from `~=0.5.0` to `~=0.6.0`.

## v0.6.0

### Dependencies
* Bump `smithy-core` from `~=0.4.0` to `~=0.5.0`.
* Bump `aws-sdk-signers` from `~=0.2.0` to `~=0.3.0`.
* Bump `smithy-aws-event-stream` from `~=0.2.0` to `~=0.3.0`.

## v0.5.0

### Features
* Add `awsQuery` protocol support for Smithy clients.

### Dependencies
* Bump `smithy-core` from `~=0.3.0` to `~=0.4.0`.
* Bump `smithy-http` from `~=0.3.0` to `~=0.4.0`.
* Bump `aws-sdk-signers` from `~=0.1.0` to `~=0.2.0`.
* Bump `smithy-xml` from `~=0.0.0` to `~=0.1.0`.

## v0.4.0

### Enhancements
* Aligned with service client minor version

## v0.3.0

### Dependencies
* Bump `smithy-core` from `~=0.2.0` to `~=0.3.0`.

## v0.2.0

### Dependencies
* Bump `smithy-json` from `~=0.1.0` to `~=0.2.0`.
* Bump `smithy-core` from `~=0.1.0` to `~=0.2.0`.
* Bump `smithy-aws-event-stream` from `~=0.1.0` to `~=0.2.0`.
* Bump `smithy-http` from `~=0.2.0` to `~=0.3.0`.

## v0.1.1

### Dependencies
* Bump `smithy-http` from `~=0.1.0` to `~=0.2.0`.

## v0.1.0

### Breaking Changes
* Updated sigv4 auth resolution and identity providers to the new transport-agnostic interfaces.

### Features
* Added a hand-written implementation for the `restJson1` protocol.

## v0.0.3

### Bug fixes
* Rename `ContainerCredentialResolver` to `ContainerCredentialsResolver` to match new naming standard.

## v0.0.2

### Features
* Added support for Container credential resolution, commonly used with ECS/EKS.

## v0.0.1

### Features
* Added support for Instance Metadata Service (IMDS) credential resolution.
* Added basic endpoint support.
* Added basic User Agent support.
* Added basic AWS specific protocol support for RestJson1 and HTTP bindings.
