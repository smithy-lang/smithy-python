# Identity and Authentication

Smithy services may define any number of authentication schemes via traits and
configure which schemes are available and prioritized on a per-operation basis.
This document describes how an auth scheme is configured and picked at runtime.

## Auth Schemes

Everything to do with an auth scheme is contained within an implementation of
the `AuthScheme` Protocol. These implementations construct the
[identity resolvers](#identity-resolvers) and [signers](#signers) as well as the
extra properties needed for identity resolution and signing.

Each `AuthScheme` has a `scheme_id`, which is the Smithy shape ID of the auth
scheme.

```python
# smithy_core.interfaces.auth
class AuthScheme[R, I: Identity, IP: Mapping[str, Any], SP: Mapping[str, Any]](
    Protocol
):
    scheme_id: ShapeID

    def identity_properties(self, *, context: TypedProperties) -> IP: ...

    def identity_resolver(
        self, *, context: TypedProperties
    ) -> IdentityResolver[I, IP]: ...

    def signer_properties(self, *, context: TypedProperties) -> SP: ...

    def signer(self) -> Signer[R, I, SP]: ...

    def event_signer(self, *, request: R) -> EventSigner[I, SP] | None:
        return None


# smithy_core.aio.interfaces.auth
class AsyncAuthScheme[
    R: Request,
    I: Identity,
    IP: Mapping[str, Any],
    SP: Mapping[str, Any],
](Protocol):
    scheme_id: ShapeID

    def identity_properties(self, *, context: TypedProperties) -> IP: ...

    def identity_resolver(
        self, *, context: TypedProperties
    ) -> AsyncIdentityResolver[I, IP]: ...

    def signer_properties(self, *, context: TypedProperties) -> SP: ...

    def signer(self) -> AsyncSigner[R, I, SP] | Signer[R, I, SP]: ...

    def event_signer(self, *, request: R) -> EventSigner[I, SP] | None:
        return None
```

`AuthScheme` implementations SHOULD cache identity resolvers and signers if
possible.

### Auth Scheme Resolution

Services and operation may support any number of auth schemes, each of which may
or may not be availble for a number of reasons, such as not being configured. An
`AuthSchemeResolver` is used to figure out which auth scheme to use for each
request.

```python
class AuthSchemeResolver(Protocol):
    def resolve_auth_scheme(
        self, *, params: AuthSchemeResolverParams[Any, Any]
    ) -> Sequence[AuthSchemeOption]: ...


class AuthSchemeOption(Protocol):
    scheme_id: ShapeID
    identity_properties: TypedProperties
    signer_properties: TypedProperties


@dataclass(kw_only=True, frozen=True)
class AuthSchemeResolverParams[I: SerializeableShape, O: DeserializeableShape]:
    protocol_id: ShapeID
    operation: APIOperation[I, O]
    context: TypedProperties
    auth_scheme_preference: Sequence[str] = ()
```

The resolver is given the ID of the protocol being used by the client, the
schema of the operation being invoked, the operation invocation context, and the
configured auth scheme preference. It returns a priority-ordered list of auth
schemes to pick from, along with optional overrides for identity and signer
properties.

The resolver applies the auth scheme preference: a list of scheme names, such as
`sigv4`, to move to the front of the list, in order. Names that match no option
are ignored. `smithy_core.auth.reprioritize_auth_scheme_options` implements
this, so custom resolvers can apply it the same way.

The client will pick the first auth scheme in the list that has an entry in the
`auth_schemes` [configuration](#configuration) dict.

The resolver itself is stored in the service's [configuration](#configuration)
object, and may be replaced with a custom implemenatation. Generated and
dynamic clients share one default, `smithy_core.auth.DefaultAuthSchemeResolver`.
It returns the operation's effective auth schemes, which the generator computes
from the modeled auth traits, reordered by the auth scheme preference.
Service-specific auth behavior belongs in a plugin that replaces or wraps the
resolver, not in generated resolver code.

## Identity

Each auth scheme is associated with an identity type, such as an API key or
username and password. In the AWS context, this is the access key id, secret
access key, and optionally the session token.

Identities MAY be shared between multiple auth schemes. For example, the AWS
sigv4 and sigv4a auth schemes use the same AWS identity.

In Python, each identity type MUST implement the following `Protocol`:

```python
@runtime_checkable
class Identity(Protocol):
    expiration: datetime | None = None

    @property
    def is_expired(self) -> bool:
        if self.expiration is None:
            return False
        return datetime.now(tz=UTC) >= self.expiration
```

An `Identity` may be derived from any number of sources, such as configuration
properties or environement variables. These different sources are loaded by an
[`IdentityResolver`](#identity-resolvers).

### Identity Resolvers

Identity resolvers are responsible for contructiong an `Identity` for a request.

```python
# smithy_core.interfaces.identity
class IdentityResolver[I: Identity, IP: Mapping[str, Any]](Protocol):
    def get_identity(self, *, properties: IP) -> I: ...

    def invalidate(self) -> None:
        return None


# smithy_core.aio.interfaces.identity
class AsyncIdentityResolver[I: Identity, IP: Mapping[str, Any]](Protocol):
    async def get_identity(self, *, properties: IP) -> I: ...

    async def invalidate(self) -> None:
        return None
```

Each identity source SHOULD have its own identity resolver implementation. If an
`Identity` is supported by multiple `IdentityResolver`s, those resolver SHOULD
be prioritized to provide a stable resolution strategy. A
`ChainedIdentityResolver` implementation is provided that implements this
behavior generically.

The `get_identity` function takes only one (keyword-only) argument - a mapping
of properties that is refined by the `IP` generic parameter. The identity
properties are contructed by the `AuthScheme`'s `identity_properties` method.

Identity resolvers are constructed by the `AuthScheme`'s `identity_resolver`
method.

## Signers

Signers are responsible for signing transport requests so that they can be
authenticated by the server. They are given the transport request to sign, the
resolved identity, and a property mapping that is used for any additional
configuration needed. The signing properties are constructed by the
`AuthScheme`'s `signer_properties` method.

```python
# smithy_core.interfaces.auth
class Signer[R, I, SP: Mapping[str, Any]](Protocol):
    def sign(self, *, request: R, identity: I, properties: SP) -> R: ...


# smithy_core.aio.interfaces.auth
class AsyncSigner[R: Request, I, SP: Mapping[str, Any]](Protocol):
    async def sign(self, *, request: R, identity: I, properties: SP) -> R: ...
```

Signers are constructed by the `AuthScheme`'s `signer` method.

Signers MAY modify the given request and return it, or construct a new signed
request.

### Event Signers

Auh schemes MAY also have an associated event signer, which signs events that
are sent to a server. They behave in the same way as normal signers, except that
they sign an event instead of a transport request. The properties passed to this
signing method are identical to those pased to the request signer.

```python
class EventSigner[I, SP: Mapping[str, Any]](Protocol):
    def sign(self, *, event: Any, identity: I, properties: SP) -> Any: ...

    def sign_empty(self, *, event: Any, identity: I, properties: SP) -> Any: ...
```

## Configuration

All services will have the following properites on their configuration object.
Every service defaults to `smithy_core.auth.DefaultAuthSchemeResolver`.
Services without an auth trait default to an empty `auth_schemes` dict.

```python
auth_scheme_resolver: AuthSchemeResolver
auth_schemes: dict[ShapeID, AsyncAuthScheme[Any, Any, Any, Any]]
```
