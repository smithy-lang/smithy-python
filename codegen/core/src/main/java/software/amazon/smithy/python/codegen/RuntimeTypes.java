/*
 * Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
 * SPDX-License-Identifier: Apache-2.0
 */
package software.amazon.smithy.python.codegen;

import software.amazon.smithy.codegen.core.Symbol;
import software.amazon.smithy.utils.SmithyUnstableApi;

/**
 * Pre-defined Symbol constants for all framework types used across generators.
 *
 * <p>Using these symbols with the {@code $T} formatter ensures that all framework type
 * references participate in the writer's collision detection system. When a service model
 * defines a shape with the same name as a framework type, the writer will automatically
 * alias the import to avoid shadowing.
 */
@SmithyUnstableApi
public final class RuntimeTypes {

    // smithy_core.schemas
    public static final Symbol SCHEMA = createSymbol("schemas", "Schema", SmithyPythonDependency.SMITHY_CORE);
    public static final Symbol API_OPERATION =
            createSymbol("schemas", "APIOperation", SmithyPythonDependency.SMITHY_CORE);

    // smithy_core._schema_compact
    public static final Symbol HYDRATE =
            createSymbol("_schema_compact", "hydrate", SmithyPythonDependency.SMITHY_CORE);
    public static final Symbol STATIC_SCHEMA =
            createSymbol("_schema_compact", "StaticSchema", SmithyPythonDependency.SMITHY_CORE);
    public static final Symbol STATIC_OPERATION_SCHEMA =
            createSymbol("_schema_compact", "StaticOperationSchema", SmithyPythonDependency.SMITHY_CORE);

    // smithy_core.interfaces
    public static final Symbol TYPED_PROPERTIES =
            createSymbol("interfaces", "TypedProperties", SmithyPythonDependency.SMITHY_CORE);

    // smithy_core.shapes
    public static final Symbol SHAPE_ID = createSymbol("shapes", "ShapeID", SmithyPythonDependency.SMITHY_CORE);
    public static final Symbol SHAPE_TYPE = createSymbol("shapes", "ShapeType", SmithyPythonDependency.SMITHY_CORE);

    // smithy_core.serializers
    public static final Symbol SHAPE_SERIALIZER =
            createSymbol("serializers", "ShapeSerializer", SmithyPythonDependency.SMITHY_CORE);
    public static final Symbol SERIALIZEABLE_SHAPE =
            createSymbol("serializers", "SerializeableShape", SmithyPythonDependency.SMITHY_CORE);

    // smithy_core.deserializers
    public static final Symbol SHAPE_DESERIALIZER =
            createSymbol("deserializers", "ShapeDeserializer", SmithyPythonDependency.SMITHY_CORE);
    public static final Symbol DESERIALIZEABLE_SHAPE =
            createSymbol("deserializers", "DeserializeableShape", SmithyPythonDependency.SMITHY_CORE);

    // smithy_core.documents
    public static final Symbol DOCUMENT = createSymbol("documents", "Document", SmithyPythonDependency.SMITHY_CORE);
    public static final Symbol TYPE_REGISTRY =
            createSymbol("documents", "TypeRegistry", SmithyPythonDependency.SMITHY_CORE);

    // smithy_core.response
    public static final Symbol RESPONSE_METADATA =
            createSymbol("response", "ResponseMetadata", SmithyPythonDependency.SMITHY_CORE);
    public static final Symbol EMPTY_RESPONSE_METADATA =
            createSymbol("response", "EMPTY_RESPONSE_METADATA", SmithyPythonDependency.SMITHY_CORE);
    public static final Symbol ERROR_RESPONSE_METADATA =
            createSymbol("response", "ErrorResponseMetadata", SmithyPythonDependency.SMITHY_CORE);

    // smithy_core.exceptions
    public static final Symbol MODELED_ERROR =
            createSymbol("exceptions", "ModeledError", SmithyPythonDependency.SMITHY_CORE);
    public static final Symbol CALL_ERROR =
            createSymbol("exceptions", "CallError", SmithyPythonDependency.SMITHY_CORE);
    public static final Symbol SERIALIZATION_ERROR =
            createSymbol("exceptions", "SerializationError", SmithyPythonDependency.SMITHY_CORE);
    public static final Symbol EXPECTATION_NOT_MET_ERROR =
            createSymbol("exceptions", "ExpectationNotMetError", SmithyPythonDependency.SMITHY_CORE);

    // smithy_core.traits
    public static final Symbol TRAIT = createSymbol("traits", "Trait", SmithyPythonDependency.SMITHY_CORE);
    public static final Symbol API_KEY_LOCATION =
            createSymbol("traits", "APIKeyLocation", SmithyPythonDependency.SMITHY_CORE);

    // smithy_core.auth
    public static final Symbol DEFAULT_AUTH_RESOLVER =
            createSymbol("auth", "DefaultAuthResolver", SmithyPythonDependency.SMITHY_CORE);
    public static final Symbol AUTH_PARAMS = createSymbol("auth", "AuthParams", SmithyPythonDependency.SMITHY_CORE);
    public static final Symbol AUTH_OPTION = createSymbol("auth", "AuthOption", SmithyPythonDependency.SMITHY_CORE);

    // Note: AuthOption from smithy_core.interfaces.auth has the same simple name as
    // AuthOption from smithy_core.auth. The collision resolver will automatically
    // disambiguate them with module-based aliases.
    public static final Symbol AUTH_OPTION_INTERFACE =
            createSymbol("interfaces.auth", "AuthOption", SmithyPythonDependency.SMITHY_CORE);

    // smithy_core.retries
    public static final Symbol RETRY_STRATEGY_OPTIONS =
            createSymbol("retries", "RetryStrategyOptions", SmithyPythonDependency.SMITHY_CORE);
    public static final Symbol SIMPLE_RETRY_STRATEGY =
            createSymbol("retries", "SimpleRetryStrategy", SmithyPythonDependency.SMITHY_CORE);

    // smithy_core.interfaces.retries
    public static final Symbol RETRY_STRATEGY =
            createSymbol("interfaces.retries", "RetryStrategy", SmithyPythonDependency.SMITHY_CORE);

    // smithy_core.types
    public static final Symbol UNKNOWN_ENUM_MIXIN =
            createSymbol("types", "UnknownEnumMixin", SmithyPythonDependency.SMITHY_CORE);

    // smithy_core.interceptors
    public static final Symbol INTERCEPTOR =
            createSymbol("interceptors", "Interceptor", SmithyPythonDependency.SMITHY_CORE);

    // smithy_core.client
    public static final Symbol CLIENT_CALL =
            createSymbol("client", "ClientCall", SmithyPythonDependency.SMITHY_CORE);

    // smithy_core.aio.client
    public static final Symbol REQUEST_PIPELINE =
            createSymbol("aio.client", "AsyncRequestPipeline", SmithyPythonDependency.SMITHY_CORE);
    public static final Symbol ASYNC_CLIENT =
            createSymbol("aio.client", "AsyncClient", SmithyPythonDependency.SMITHY_CORE);

    // smithy_core.aio.eventstream
    public static final Symbol DUPLEX_EVENT_STREAM =
            createSymbol("aio.eventstream", "AsyncDuplexEventStream", SmithyPythonDependency.SMITHY_CORE);
    public static final Symbol INPUT_EVENT_STREAM =
            createSymbol("aio.eventstream", "AsyncInputEventStream", SmithyPythonDependency.SMITHY_CORE);
    public static final Symbol OUTPUT_EVENT_STREAM =
            createSymbol("aio.eventstream", "AsyncOutputEventStream", SmithyPythonDependency.SMITHY_CORE);

    // smithy_core.aio.pagination; the sync variant maps these to smithy_core.pagination.
    public static final Symbol ASYNC_PAGINATOR =
            createSymbol("aio.pagination", "AsyncPaginator", SmithyPythonDependency.SMITHY_CORE);
    public static final Symbol ASYNC_ITEM_PAGINATOR =
            createSymbol("aio.pagination", "AsyncItemPaginator", SmithyPythonDependency.SMITHY_CORE);

    // Not mapped by SyncVariant, since their names don't follow the Async convention.
    public static final Symbol ASYNC_WAIT =
            createSymbol("aio.waiters", "wait_async", SmithyPythonDependency.SMITHY_CORE);
    public static final Symbol WAIT = createSymbol("waiters", "wait", SmithyPythonDependency.SMITHY_CORE);

    // smithy_core.aio.interfaces
    public static final Symbol ASYNC_BYTE_STREAM =
            createSymbol("aio.interfaces", "AsyncByteStream", SmithyPythonDependency.SMITHY_CORE);

    // smithy_core.endpoints
    public static final Symbol BDD_ENDPOINT_RESOLVER =
            createSymbol("endpoints", "BddEndpointResolver", SmithyPythonDependency.SMITHY_CORE);

    // smithy_core.interfaces
    public static final Symbol ENDPOINT_RESOLVER =
            createSymbol("interfaces", "EndpointResolver", SmithyPythonDependency.SMITHY_CORE);

    // smithy_core.aio.interfaces
    public static final Symbol ASYNC_ENDPOINT_RESOLVER =
            createSymbol("aio.interfaces", "AsyncEndpointResolver", SmithyPythonDependency.SMITHY_CORE);

    /**
     * The endpoint resolver a config accepts: async configs take either kind, and the
     * sync variant maps this to {@link #ENDPOINT_RESOLVER}.
     */
    public static final Symbol CONFIG_ENDPOINT_RESOLVER = Symbol.builder()
            .name("EndpointResolver | AsyncEndpointResolver")
            .addReference(ENDPOINT_RESOLVER)
            .addReference(ASYNC_ENDPOINT_RESOLVER)
            .build();

    // smithy_core.aio.types
    public static final Symbol ASYNC_BYTES_READER =
            createSymbol("aio.types", "AsyncBytesReader", SmithyPythonDependency.SMITHY_CORE);

    // smithy_core.aio.utils
    public static final Symbol CLOSE_ASYNC =
            createSymbol("aio.utils", "close_async", SmithyPythonDependency.SMITHY_CORE);

    // smithy_http
    public static final Symbol TUPLES_TO_FIELDS =
            createSymbol("", "tuples_to_fields", SmithyPythonDependency.SMITHY_HTTP);

    // CAUTION: shares its simple name with HTTP_RESPONSE; the collision resolver
    // aliases them by module.
    public static final Symbol HTTP_RESPONSE_IMPL =
            createSymbol("", "HTTPResponse", SmithyPythonDependency.SMITHY_HTTP);

    // smithy_http.interfaces
    public static final Symbol HTTP_REQUEST_CONFIGURATION =
            createSymbol("interfaces", "HTTPRequestConfiguration", SmithyPythonDependency.SMITHY_HTTP);
    public static final Symbol HTTP_CLIENT_CONFIGURATION =
            createSymbol("interfaces", "HTTPClientConfiguration", SmithyPythonDependency.SMITHY_HTTP);

    public static final Symbol HTTP_REQUEST =
            createSymbol("interfaces", "HTTPRequest", SmithyPythonDependency.SMITHY_HTTP);
    public static final Symbol HTTP_RESPONSE =
            createSymbol("interfaces", "HTTPResponse", SmithyPythonDependency.SMITHY_HTTP);

    // smithy_http.aio.crt
    public static final Symbol AWS_CRT_HTTP_CLIENT =
            createSymbol("aio.crt", "AWSCRTHTTPClient", SmithyPythonDependency.SMITHY_HTTP);

    // smithy_http.aio.aiohttp
    public static final Symbol AIOHTTP_CLIENT =
            createSymbol("aio.aiohttp", "AIOHTTPClient", SmithyPythonDependency.SMITHY_HTTP);

    // smithy_http.aio.identity.apikey
    public static final Symbol API_KEY_IDENTITY_RESOLVER =
            createSymbol("aio.identity.apikey", "AsyncAPIKeyIdentityResolver", SmithyPythonDependency.SMITHY_HTTP);

    // smithy_http.aio.identity.token
    public static final Symbol STATIC_TOKEN_RESOLVER =
            createSymbol("aio.identity.token", "AsyncStaticTokenResolver", SmithyPythonDependency.SMITHY_HTTP);

    // smithy_aws_core.aio.protocols 
    public static final Symbol REST_JSON_CLIENT_PROTOCOL = createSymbol(
            "aio.protocols",
            "AsyncRestJsonClientProtocol",
            SmithyPythonDependency.SMITHY_AWS_CORE);

    // smithy_core.interfaces
    public static final Symbol PROTOCOL_SETTINGS = createSymbol(
            "interfaces",
            "ProtocolSettings",
            SmithyPythonDependency.SMITHY_CORE);

    // smithy_http.aio.protocols
    public static final Symbol RPC_V2_CBOR_CLIENT_PROTOCOL = createSymbol(
            "aio.protocols",
            "AsyncRpcV2CborClientProtocol",
            SmithyPythonDependency.SMITHY_HTTP);
    public static final Symbol RPC_V2_JSON_CLIENT_PROTOCOL = createSymbol(
            "aio.protocols",
            "AsyncRpcV2JsonClientProtocol",
            SmithyPythonDependency.SMITHY_HTTP);

    // smithy_aws_core.aio.identity.static
    public static final Symbol STATIC_CREDENTIALS_RESOLVER = createSymbol(
            "aio.identity.static",
            "AsyncStaticCredentialsResolver",
            SmithyPythonDependency.SMITHY_AWS_CORE);

    private RuntimeTypes() {}

    private static Symbol createSymbol(String module, String name, PythonDependency dependency) {
        var namespace = module.isEmpty() ? dependency.packageName() : dependency.packageName() + "." + module;
        return Symbol.builder()
                .name(name)
                .namespace(namespace, ".")
                .addDependency(dependency)
                .build();
    }
}
