/*
 * Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
 * SPDX-License-Identifier: Apache-2.0
 */
package software.amazon.smithy.python.codegen.integrations;

import java.util.Optional;
import software.amazon.smithy.codegen.core.Symbol;
import software.amazon.smithy.python.codegen.GenerationContext;
import software.amazon.smithy.python.codegen.SmithyPythonDependency;
import software.amazon.smithy.utils.SmithyInternalApi;

/**
 * Makes HTTP clients extend {@code AsyncHttpClient} and {@code HttpClient}.
 *
 * <p>The base client installs {@code smithy_request_plugin}, which holds every feature
 * that all Smithy HTTP clients apply to their requests. A provider integration may
 * run first and select a more specific base that inherits from this one.
 */
@SmithyInternalApi
public class SmithyRequestIntegration implements PythonIntegration {
    private static final Symbol ASYNC_HTTP_CLIENT = Symbol.builder()
            .namespace(SmithyPythonDependency.SMITHY_HTTP.packageName() + ".aio.client", ".")
            .name("AsyncHttpClient")
            .addDependency(SmithyPythonDependency.SMITHY_HTTP)
            .build();

    @Override
    public Optional<Symbol> getClientBaseClass(GenerationContext context) {
        return context.applicationProtocol().isHttpProtocol()
                ? Optional.of(ASYNC_HTTP_CLIENT)
                : Optional.empty();
    }
}
