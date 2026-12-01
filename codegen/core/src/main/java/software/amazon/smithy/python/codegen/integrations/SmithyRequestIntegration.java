/*
 * Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
 * SPDX-License-Identifier: Apache-2.0
 */
package software.amazon.smithy.python.codegen.integrations;

import java.util.List;
import software.amazon.smithy.codegen.core.Symbol;
import software.amazon.smithy.codegen.core.SymbolReference;
import software.amazon.smithy.python.codegen.GenerationContext;
import software.amazon.smithy.python.codegen.SmithyPythonDependency;
import software.amazon.smithy.utils.SmithyInternalApi;

/**
 * Adds the runtime plugin that every Smithy HTTP client applies to its requests.
 *
 * <p>Features that apply to all Smithy HTTP clients belong in {@code smithy_request_plugin}
 * rather than in a plugin of their own.
 */
@SmithyInternalApi
public class SmithyRequestIntegration implements PythonIntegration {
    @Override
    public List<RuntimeClientPlugin> getClientPlugins(GenerationContext context) {
        if (context.applicationProtocol().isHttpProtocol()) {
            var requestPlugin = SymbolReference
                    .builder()
                    .symbol(
                            Symbol.builder()
                                    .namespace(
                                            SmithyPythonDependency.SMITHY_HTTP.packageName() + ".plugins",
                                            ".")
                                    .name("smithy_request_plugin")
                                    .addDependency(SmithyPythonDependency.SMITHY_HTTP)
                                    .build())
                    .build();
            return List.of(RuntimeClientPlugin.builder().pythonPlugin(requestPlugin).build());
        } else {
            return List.of();
        }
    }
}
