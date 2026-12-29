# Changelog

## v0.10.0

### Dependencies
* Bump `smithy-core` from `~=0.16.0` to `~=0.17.0`.

## v0.9.0

### Dependencies
* Bump `smithy-core` from `~=0.15.0` to `~=0.16.0`.

## v0.8.0

### Bug fixes
* Escape line feed, next line, and line separator characters in serialized XML text.

### Dependencies
* Bump `smithy-core` from `~=0.14.0` to `~=0.15.0`.

## v0.7.0

### Enhancements
* XMLCodec reads XML traits once per schema instead of once per value, and skips escaping numbers, booleans, timestamps and base64. Serializing is about 20% faster and deserializing about 50% faster.

### Dependencies
* Bump `smithy-core` from `~=0.13.0` to `~=0.14.0`.

## v0.6.0

### Dependencies
* Bump `smithy-core` from `~=0.12.0` to `~=0.13.0`.

## v0.5.0

### Dependencies
* Bump `smithy-core` from `~=0.11.0` to `~=0.12.0`.

## v0.4.0

### Enhancements
* Added docstrings to the public API and ordered public definitions first.

### Dependencies
* Bump `smithy-core` from `~=0.10.0` to `~=0.11.0`.

## v0.3.0

### Breaking Changes
* Declared explicit `__all__` exports on all public modules. Names that were previously importable only incidentally (via `from module import *` or as un-annotated module attributes) are no longer part of the public API; import public symbols by name from their documented module.

### Features
* XML payloads are now eagerly parsed before deserialization, improving performance for both `bytes` and `BytesReader` inputs.

### Enhancements
* Added support for Python 3.15.

## v0.2.0

### Features
* Added XML serialization support to `XMLCodec`.

### Bug fixes
* Fixed deserialization of `@xmlFlattened` structure lists and of prefixed `@xmlAttribute` names. The root element name is no longer validated, and a structure's `@xmlName` no longer renames members that target it.

## v0.1.0

### Features
* Added initial support for XML deserialization in Smithy clients.
