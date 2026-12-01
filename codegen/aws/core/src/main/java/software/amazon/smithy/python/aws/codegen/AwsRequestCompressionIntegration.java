/*
 * Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
 * SPDX-License-Identifier: Apache-2.0
 */
package software.amazon.smithy.python.aws.codegen;

import java.util.List;
import software.amazon.smithy.codegen.core.Symbol;
import software.amazon.smithy.model.knowledge.TopDownIndex;
import software.amazon.smithy.model.traits.RequestCompressionTrait;
import software.amazon.smithy.python.codegen.CodegenUtils;
import software.amazon.smithy.python.codegen.ConfigProperty;
import software.amazon.smithy.python.codegen.GenerationContext;
import software.amazon.smithy.python.codegen.integrations.PythonIntegration;
import software.amazon.smithy.python.codegen.integrations.RuntimeClientPlugin;
import software.amazon.smithy.utils.SmithyInternalApi;

/** Adds compression settings only to AWS clients with compressible operations. */
@SmithyInternalApi
public final class AwsRequestCompressionIntegration implements PythonIntegration {
    private static ConfigProperty setting(String name, String type, String defaultValue, String documentation) {
        return ConfigProperty.builder()
                .name(name)
                .type(Symbol.builder().name(type).build())
                .nullable(false)
                .documentation(documentation)
                .defaultValue(defaultValue)
                .resolver(writer -> writer.writeInline("$T",
                        Symbol.builder()
                                .namespace("smithy_aws_core.config.resolvers", ".")
                                .name("resolve_" + name + "_program")
                                .addDependency(AwsPythonDependency.SMITHY_AWS_CORE)
                                .build()))
                .validator(Symbol.builder()
                        .namespace("smithy_aws_core.config.validators", ".")
                        .name("validate_" + name)
                        .addDependency(AwsPythonDependency.SMITHY_AWS_CORE)
                        .build())
                .build();
    }

    @Override
    public List<RuntimeClientPlugin> getClientPlugins(GenerationContext context) {
        if (!CodegenUtils.isAwsService(context)
                || !context.applicationProtocol().isHttpProtocol()
                || TopDownIndex.of(context.model())
                        .getContainedOperations(context.settings().service(context.model()))
                        .stream()
                        .noneMatch(operation -> operation.hasTrait(RequestCompressionTrait.class))) {
            return List.of();
        }
        return List.of(RuntimeClientPlugin.builder()
                .addConfigProperty(setting("disable_request_compression",
                        "bool",
                        "False",
                        "Disable compression on operations that advertise support."))
                .addConfigProperty(setting("request_min_compression_size_bytes",
                        "int",
                        "10240",
                        "Minimum buffered request size for automatic compression; zero compresses all."))
                .build());
    }
}
