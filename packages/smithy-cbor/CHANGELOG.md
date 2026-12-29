# Changelog

## v0.9.0

### Dependencies
* Bump `smithy-core` from `~=0.16.0` to `~=0.17.0`.

## v0.8.0

### Dependencies
* Bump `smithy-core` from `~=0.15.0` to `~=0.16.0`.

## v0.7.0

### Enhancements
* CBORCodec matches struct keys by their encoded bytes instead of decoding them, caches member keys as schema extensions, and writes each struct member in one call. Serializing is about 20% faster and deserializing about 28% faster.

### Dependencies
* Bump `smithy-core` from `~=0.14.0` to `~=0.15.0`.

## v0.6.0

### Dependencies
* Bump `smithy-core` from `~=0.13.0` to `~=0.14.0`.

## v0.5.0

### Dependencies
* Bump `smithy-core` from `~=0.12.0` to `~=0.13.0`.

## v0.4.0

### Dependencies
* Bump `smithy-core` from `~=0.11.0` to `~=0.12.0`.

## v0.3.0

### Bug fixes
* Removed unused CBOR schema extension scaffolding that was never connected to serialization or deserialization.

### Dependencies
* Bump `smithy-core` from `~=0.10.0` to `~=0.11.0`.

## v0.2.0

### Breaking Changes
* Declared explicit `__all__` exports on all public modules. Names that were previously importable only incidentally (via `from module import *` or as un-annotated module attributes) are no longer part of the public API; import public symbols by name from their documented module.

### Enhancements
* Added support for Python 3.15.

## v0.1.0

### Features
* Added the `smithy-cbor` package: an RFC 8949 CBOR codec supporting the `smithy.protocols#rpcv2Cbor` protocol.

### Enhancements
* Cache CBOR member encodings and structure member lookup metadata using schema extensions.

### Bug fixes
* Allow CBOR integer tokens within the signed 64-bit range to deserialize into Smithy float and double shapes.
