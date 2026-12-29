# Changelog

## v0.9.0

### Enhancements
* Made the mock and recording HTTP clients accept the `context` argument of `send` and pass it on.

### Dependencies
* Bump `smithy-core` from `~=0.16.0` to `~=0.17.0`.
* Bump `smithy-http` from `~=0.13.0` to `~=0.14.0`.
* Bump `smithy-aws-core` from `~=0.19.0` to `~=0.20.0`.

## v0.8.0

### Dependencies
* Bump `smithy-core` from `~=0.15.0` to `~=0.16.0`.
* Bump `smithy-http` from `~=0.12.0` to `~=0.13.0`.
* Bump `smithy-aws-core` from `~=0.18.0` to `~=0.19.0`.

## v0.7.0

### Dependencies
* Bump `smithy-core` from `~=0.14.0` to `~=0.15.0`.
* Bump `smithy-http` from `~=0.11.0` to `~=0.12.0`.
* Bump `smithy-aws-core` from `~=0.17.0` to `~=0.18.0`.

## v0.6.0

### Features
* Added instrument and instrument_async to record a test against a live service and play it back offline.

### Enhancements
* The HTTP mock now replaces the bearer token of AWS clients whose service uses bearer auth: `token` becomes `HTTP_MOCK` and `token_identity_resolver` a static resolver, so a mocked client never consults the default token identity chain.

### Dependencies
* Bump `smithy-core` from `~=0.13.0` to `~=0.14.0`.
* Bump `smithy-http` from `~=0.10.0` to `~=0.11.0`.
* Bump `smithy-aws-core` from `~=0.16.0` to `~=0.17.0`.

## v0.5.0

### Bug fixes
* Model conformance checks now treat `@required` members marked `@clientOptional` as optional.

### Dependencies
* Bump `smithy-core` from `~=0.12.0` to `~=0.13.0`.
* Bump `smithy-http` from `~=0.9.0` to `~=0.10.0`.
* Bump `smithy-aws-core` from `~=0.15.0` to `~=0.16.0`.

## v0.4.0

### Breaking Changes
* `smithy_test.aio.check_client_case_async` takes a case's operation input as a mapping of keyword arguments and calls the operation with them. Endpoint tests must be regenerated with a code generator that writes the input this way.

### Enhancements
* `verify_models` checks that every dictionary form a model stub declares, a `TypedDict` or a union of them, is `dict` at runtime.
* `verify_models` expects operation input members named `plugins` or `self` under their escaped names.

### Dependencies
* Bump `smithy-core` from `~=0.11.0` to `~=0.12.0`.
* Bump `smithy-http` from `~=0.8.0` to `~=0.9.0`.
* Bump `smithy-aws-core` from `~=0.14.0` to `~=0.15.0`.

## v0.3.0

### Features
* Add HTTP mocking API

### Enhancements
* Support model conformance checks for partitioned stub re-exports.
* Resolve generated union variant names correctly when constructing serde conformance values.
* `check_client_case_async` now expects the request host to start with the operation's expanded host prefix.
* Support event stream operations, including duplex, in mock_async.
* Added docstrings to the public API and ordered public definitions first.

### Bug fixes
* `xml_equal` now compares empty bodies instead of failing to parse them.

### Dependencies
* Bump `smithy-core` from `~=0.10.0` to `~=0.11.0`.
* Bump `smithy-http` from `~=0.7.0` to `~=0.8.0`.
* Bump `smithy-aws-core` from `~=0.13.0` to `~=0.14.0`.

## v0.2.0

### Features
* Added checks for client endpoint tests: `smithy_test.check_rules_case` resolves a case's parameter values with a client's endpoint resolver and `smithy_test.aio.check_client_case_async` calls a case's operation through a client.

### Enhancements
* Added support for Python 3.15.

## v0.1.0

### Features
* Added the `smithy-test` package providing `deep_equal`, a NaN-aware structural equality check for generated protocol tests.
* Added `xml_equal` for comparing XML documents in protocol tests.
