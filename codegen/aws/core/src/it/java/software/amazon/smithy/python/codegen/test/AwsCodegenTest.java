/*
 * Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
 * SPDX-License-Identifier: Apache-2.0
 */
package software.amazon.smithy.python.codegen.test;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import software.amazon.smithy.build.FileManifest;
import software.amazon.smithy.build.PluginContext;
import software.amazon.smithy.model.Model;
import software.amazon.smithy.model.node.ObjectNode;
import software.amazon.smithy.python.codegen.PythonClientCodegenPlugin;

/**
 * Simple test that executes the Python client codegen plugin for an AWS-like service.
 */
public class AwsCodegenTest {

    @Test
    public void testCodegen(@TempDir Path tempDir) throws IOException {
        PythonClientCodegenPlugin plugin = new PythonClientCodegenPlugin();
        Model model = Model.assembler(AwsCodegenTest.class.getClassLoader())
                .discoverModels(AwsCodegenTest.class.getClassLoader())
                .assemble()
                .unwrap();
        PluginContext context = PluginContext.builder()
                .fileManifest(FileManifest.create(tempDir))
                .settings(
                        ObjectNode.builder()
                                .withMember("service", "example.aws#RestJsonService")
                                .withMember("module", "restjson")
                                .withMember("moduleVersion", "0.0.1")
                                .build())
                .model(model)
                .build();
        plugin.execute(context);

        var config = Files.readString(tempDir.resolve("src/restjson/aio/config.py"));
        assertTrue(config.contains("Overrides(AsyncAwsConfigOverrides, total=False):"));
        assertTrue(config.contains("api_key: str | None"));
        assertTrue(config.contains("@dataclass(kw_only=True, repr=False, init=False)"));
        assertTrue(config.contains("**overrides: Unpack["));
        assertTrue(config.contains(
                "interceptors: list[_ServiceInterceptor] = field(default_factory=lambda: [])"));
        assertTrue(config.contains(
                "def set_auth_scheme(self, scheme: AsyncAuthScheme[Any, Any, Any, Any]) -> None:"));
        assertTrue(config.contains("auth_schemes = dict(self.auth_schemes or {})"));
        assertTrue(config.contains("auth_schemes[scheme.scheme_id] = scheme"));
        assertTrue(config.contains("self.auth_schemes = auth_schemes"));
        assertTrue(config.contains("default_from=lambda config: AIOHTTPClient("), config);
        assertTrue(config.contains("client_config=http_client_config(config)"), config);
        assertFalse(config.contains("from smithy_http.aio.crt import AWSCRTHTTPClient"));

        var client = Files.readString(tempDir.resolve("src/restjson/aio/client.py"));
        assertInOrder(
                client,
                "from smithy_aws_core.aio.client import AsyncAwsClient",
                "(AsyncAwsClient[AsyncRESTJSONConfig]):",
                "**inputs: _Unpack[AsyncRESTJSONConfigOverrides],",
                "super().__init__(config, plugins, **inputs)",
                "await self._invoke(",
                "async def _new_config(self, inputs: dict[str, Any]) -> AsyncRESTJSONConfig:",
                "return await AsyncRESTJSONConfig.resolve(**inputs)",
                "_sdk_id = \"REST_JSON\"",
                "_sdk_version = __version__");
        assertFalse(client.contains("smithy_request_plugin"));
        assertFalse(Files.exists(tempDir.resolve("src/restjson/aio/aws_request.py")));
        assertFalse(client.contains("def _ensure_setup("));
        assertFalse(client.contains("def _prepare_call["));

        // Bearer auth: the config gets the token fields and the AWS setup hook defaults
        // the resolver: static when a ``token`` is configured, the default token chain
        // otherwise. No SigV4 on this service, so no credentials chain is wired.
        assertTrue(config.contains("token: str | None = None"));
        // The formatter wraps the long annotation, so match its parts.
        assertInOrder(config,
                "token_identity_resolver: (",
                "AsyncIdentityResolver[TokenIdentity, TokenIdentityProperties] | None",
                ") = None");
        assertTrue(config.contains("\"token_identity_resolver\": FieldSpec(default=None)"));
        assertTrue(config.contains("ShapeID(\"smithy.api#httpBearerAuth\"): AsyncBearerAuthScheme()"));
        // Deep copies of the config share the auth schemes' identity resolvers.
        assertInOrder(config,
                "_SHARED_FIELDS: ClassVar[tuple[str, ...]] = (",
                "*AsyncAwsConfig._SHARED_FIELDS,",
                "\"api_key_identity_resolver\",",
                "\"token_identity_resolver\",",
                ")");
        var syncConfig = Files.readString(tempDir.resolve("src/restjson/config.py"));
        assertInOrder(syncConfig,
                "_SHARED_FIELDS: ClassVar[tuple[str, ...]] = (",
                "*AwsConfig._SHARED_FIELDS,",
                "\"api_key_identity_resolver\",",
                "\"token_identity_resolver\",",
                ")");
        assertInOrder(
                client,
                "async def _post_setup(self, config: AsyncRESTJSONConfig) -> None:",
                "if config.token_identity_resolver is None:",
                "if config.token is not None:",
                "config.token_identity_resolver = AsyncStaticTokenResolver()",
                "else:",
                "config_file, profile_name = await self._profile_overrides(config)",
                "config.token_identity_resolver = await AsyncIdentityChain.create(",
                "TokenIdentity,",
                "config_file=config_file,",
                "profile_name=profile_name,",
                "region_override=config.region,",
                "http_client=cast(AsyncHTTPClient | None, config.transport),",
                "async def _profile_overrides(",
                "config_file = await config_context.parsed_profiles()",
                "if config_context.profile_source is ConfigSource.OVERRIDE:",
                "return config_file, profile_name");
        assertTrue(client.contains("from smithy_http.aio.identity.token import AsyncStaticTokenResolver"));
        assertTrue(client.contains("from smithy_aws_core.aio.identity.chain import AsyncIdentityChain"));
        assertTrue(client.contains("from smithy_http.identity import TokenIdentity"));
        assertFalse(client.contains("aws_credentials_identity_resolver"));

        var syncClient = Files.readString(tempDir.resolve("src/restjson/client.py"));
        assertInOrder(
                syncClient,
                "def _post_setup(self, config: RESTJSONConfig) -> None:",
                "if config.token_identity_resolver is None:",
                "if config.token is not None:",
                "config.token_identity_resolver = StaticTokenResolver()",
                "else:",
                "config_file, profile_name = self._profile_overrides(config)",
                "config.token_identity_resolver = IdentityChain.create(",
                "TokenIdentity,",
                "http_client=cast(HTTPClient | None, config.transport),",
                "def _profile_overrides(",
                "config_file = config_context.parsed_profiles()");
        assertTrue(syncClient.contains("from smithy_http.identity.token import StaticTokenResolver"));
        assertTrue(syncClient.contains("from smithy_aws_core.identity.chain.resolver import IdentityChain"));
        assertFalse(syncClient.contains("async def _post_setup"));
        assertFalse(syncClient.contains("async def _profile_overrides"));

        var schemas = Files.readString(tempDir.resolve("src/restjson/_private/schemas.py"));
        assertTrue(schemas.contains("aws.protocols#restJson1"));
        assertTrue(schemas.contains("smithy.api#httpApiKeyAuth"));
        assertTrue(schemas.contains("smithy.api#httpBearerAuth"));
        assertTrue(schemas.contains("\"name\": \"weather-auth\""));
        assertTrue(schemas.contains("aws.api#service"));
        assertTrue(schemas.contains("\"sdkId\": \"REST JSON\""));
        assertTrue(schemas.contains("\"endpointPrefix\": \"rest-json-1\""));
        assertTrue(schemas.contains("\"arnNamespace\": \"rest-json\""));
        assertTrue(schemas.contains("\"cloudFormationName\": \"RestJson\""));
        assertTrue(schemas.contains("\"cloudTrailEventSource\": \"rest-json.amazonaws.com\""));
        // Lowering consumes the endpoint rules; the schemas no longer carry them.
        assertFalse(schemas.contains("smithy.rules#endpointBdd"));

        var endpoints = Files.readString(tempDir.resolve("src/restjson/_private/endpoints.py"));
        assertTrue(endpoints.contains("\"https://rest-json-1.{Region}.{PartitionResult#dnsSuffix}\""));
        // Formatting may wrap the call, so match its parts.
        assertTrue(config.contains("BddEndpointResolver("));
        assertTrue(config.contains("BDD, extensions=[AWS_RULES_EXTENSION]"));
        assertTrue(config.contains("from .._private.endpoints import BDD"));
        assertTrue(config.contains("from smithy_aws_core.endpoints import AWS_RULES_EXTENSION"));
        // The default rules declare the FIPS and dual-stack built-ins, so the config gets
        // their fields; they don't declare the account ID endpoint mode.
        assertTrue(config.contains("    use_fips_endpoint: bool | None\n"));
        assertTrue(config.contains("    use_dualstack_endpoint: bool | None\n"));
        assertTrue(config.contains("use_fips_endpoint: bool | None = None"));
        assertTrue(config.contains("use_dualstack_endpoint: bool | None = None"));
        assertInOrder(config,
                "\"use_fips_endpoint\": FieldSpec(",
                "default=None,",
                "resolver=resolve_use_fips_endpoint_program");
        assertInOrder(config,
                "\"use_dualstack_endpoint\": FieldSpec(",
                "default=None,",
                "resolver=resolve_use_dualstack_endpoint_program");
        assertFalse(config.contains("account_id_endpoint_mode"));
    }

    @Test
    public void defaultsAuthForAnonymousServices(@TempDir Path tempDir) throws IOException {
        var model = Model.assembler()
                .discoverModels()
                .addUnparsedModel("anonymous.smithy", """
                        $version: "2"
                        namespace example.anonymous
                        @aws.api#service(sdkId: "Anonymous")
                        @aws.protocols#restJson1
                        service Anonymous { version: "1", operations: [GetItem] }
                        @readonly
                        @http(method: "GET", uri: "/")
                        operation GetItem {}
                        """)
                .assemble()
                .unwrap();
        new PythonClientCodegenPlugin().execute(PluginContext.builder()
                .fileManifest(FileManifest.create(tempDir))
                .settings(ObjectNode.builder()
                        .withMember("service", "example.anonymous#Anonymous")
                        .withMember("module", "anonymous")
                        .withMember("moduleVersion", "0.0.1")
                        .build())
                .model(model)
                .build());
        for (String mode : new String[] {"", "aio/"}) {
            var config = Files.readString(tempDir.resolve("src/anonymous/" + mode + "config.py"));
            assertInOrder(config,
                    "\"auth_schemes\": FieldSpec(",
                    "default_factory=dict",
                    "\"auth_scheme_resolver\": FieldSpec(",
                    "default_factory=DefaultAuthResolver");
        }
    }

    @Test
    public void compressionSettingsFollowTheOperationTrait(@TempDir Path tempDir) throws IOException {
        for (boolean compressible : new boolean[] {false, true}) {
            var model = Model.assembler(AwsCodegenTest.class.getClassLoader())
                    .discoverModels(AwsCodegenTest.class.getClassLoader())
                    .addUnparsedModel("compression.smithy",
                            """
                                    $version: "2"
                                    namespace example.compression
                                    use aws.api#service
                                    use aws.protocols#restJson1
                                    @service(sdkId: "Compression")
                                    @restJson1
                                    service Compression { version: "1", operations: [Send] }
                                    COMPRESSION_TRAIT
                                    @http(method: "POST", uri: "/")
                                    operation Send { input := { @httpPayload body: Blob } }
                                    """.replace("COMPRESSION_TRAIT",
                                    compressible ? "@requestCompression(encodings: [\"gzip\"])" : ""))
                    .assemble()
                    .unwrap();
            var output = tempDir.resolve(Boolean.toString(compressible));
            new PythonClientCodegenPlugin().execute(PluginContext.builder()
                    .fileManifest(FileManifest.create(output))
                    .settings(ObjectNode.builder()
                            .withMember("service", "example.compression#Compression")
                            .withMember("module", "gzip_service")
                            .withMember("moduleVersion", "0.0.1")
                            .build())
                    .model(model)
                    .build());
            for (String mode : new String[] {"", "aio/"}) {
                var config = Files.readString(output.resolve("src/gzip_service/" + mode + "config.py"));
                if (compressible) {
                    assertInOrder(config,
                            "\"disable_request_compression\": FieldSpec(",
                            "default=False,",
                            "resolver=resolve_disable_request_compression_program,",
                            "validator=validate_disable_request_compression,");
                    assertInOrder(config,
                            "\"request_min_compression_size_bytes\": FieldSpec(",
                            "default=10240,",
                            "resolver=resolve_request_min_compression_size_bytes_program,",
                            "validator=validate_request_min_compression_size_bytes,");
                    assertFalse(config.contains("default=\"False\""));
                    assertFalse(config.contains("default=\"10240\""));
                } else {
                    assertFalse(config.contains("disable_request_compression"));
                    assertFalse(config.contains("request_min_compression_size_bytes"));
                }
            }
        }
    }

    private static void assertInOrder(String value, String... fragments) {
        var index = 0;
        for (String fragment : fragments) {
            index = value.indexOf(fragment, index);
            assertTrue(index >= 0, "Missing or out-of-order fragment: " + fragment);
            index += fragment.length();
        }
    }
}
