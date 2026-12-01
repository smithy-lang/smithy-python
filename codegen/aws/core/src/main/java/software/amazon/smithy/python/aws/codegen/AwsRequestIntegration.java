/*
 * Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
 * SPDX-License-Identifier: Apache-2.0
 */
package software.amazon.smithy.python.aws.codegen;

import java.util.List;
import software.amazon.smithy.aws.traits.ServiceTrait;
import software.amazon.smithy.codegen.core.Symbol;
import software.amazon.smithy.codegen.core.SymbolReference;
import software.amazon.smithy.python.codegen.CodegenUtils;
import software.amazon.smithy.python.codegen.ConfigProperty;
import software.amazon.smithy.python.codegen.GenerationContext;
import software.amazon.smithy.python.codegen.SyncVariant;
import software.amazon.smithy.python.codegen.integrations.PythonIntegration;
import software.amazon.smithy.python.codegen.integrations.RuntimeClientPlugin;
import software.amazon.smithy.utils.SmithyInternalApi;

/**
 * Adds the runtime plugin that every AWS client applies to its requests.
 *
 * <p>Features that apply to all AWS clients belong in {@code aws_request_plugin} rather
 * than in a plugin of their own. Features gated by a service or a trait keep their own
 * integration.
 */
@SmithyInternalApi
public class AwsRequestIntegration implements PythonIntegration {

    private static final String PLUGIN_FILE = "aws_request";

    public static final String AWS_REQUEST_PLUGIN = """
            def aws_request_plugin(config: $1T):
                config.interceptors.append(
                    $2T(
                        ua_suffix=config.user_agent_extra,
                        ua_app_id=config.sdk_ua_app_id,
                        sdk_version=$3T,
                        service_id=$4S,
                    )
                )
            """;

    @Override
    public List<RuntimeClientPlugin> getClientPlugins(GenerationContext context) {
        if (context.applicationProtocol().isHttpProtocol()) {
            final ConfigProperty userAgentExtra = ConfigProperty.builder()
                    .name("user_agent_extra")
                    .documentation("Additional suffix to be added to the User-Agent header.")
                    .type(Symbol.builder().name("str").build())
                    .nullable(true)
                    .build();

            final ConfigProperty uaAppId = ConfigProperty.builder()
                    .name("sdk_ua_app_id")
                    .documentation(
                            "A unique and opaque application ID that is appended to the User-Agent header.")
                    .type(Symbol.builder().name("str").build())
                    .nullable(true)
                    .build();

            final String moduleName = context.settings().moduleName();
            final SymbolReference requestPlugin = SymbolReference.builder()
                    .symbol(CodegenUtils.aioSymbol(
                            context.settings(),
                            PLUGIN_FILE,
                            "aws_request_plugin"))
                    .build();
            final SymbolReference userAgentInterceptor = SymbolReference.builder()
                    .symbol(Symbol.builder()
                            .namespace("smithy_aws_core.interceptors.user_agent", ".")
                            .name("UserAgentInterceptor")
                            .build())
                    .build();
            final SymbolReference versionSymbol = SymbolReference.builder()
                    .symbol(Symbol.builder()
                            .namespace(moduleName, ".")
                            .name("__version__")
                            .build())
                    .build();

            final String serviceId = context.settings()
                    .service(context.model())
                    .getTrait(ServiceTrait.class)
                    .map(ServiceTrait::getSdkId)
                    .orElse(context.settings().service().getName())
                    .replace(' ', '_');

            return List.of(
                    RuntimeClientPlugin.builder()
                            .addConfigProperty(userAgentExtra)
                            .addConfigProperty(uaAppId)
                            .pythonPlugin(requestPlugin)
                            .writeAdditionalFiles((c) -> {
                                String filename = requestPlugin.getSymbol().getDefinitionFile();
                                var asyncConfig = CodegenUtils.getAsyncConfigSymbol(c.settings(), c.model());
                                c.writerDelegator()
                                        .useFileWriter(
                                                filename,
                                                requestPlugin.getSymbol().getNamespace(),
                                                writer -> writer.write(AWS_REQUEST_PLUGIN,
                                                        asyncConfig,
                                                        userAgentInterceptor,
                                                        versionSymbol,
                                                        serviceId));
                                var syncFile = SyncVariant.writeSyncTwin(c,
                                        requestPlugin.getSymbol(),
                                        AWS_REQUEST_PLUGIN,
                                        asyncConfig,
                                        userAgentInterceptor,
                                        versionSymbol,
                                        serviceId);
                                return List.of(filename, syncFile);
                            })
                            .build());
        } else {
            return List.of();
        }
    }
}
