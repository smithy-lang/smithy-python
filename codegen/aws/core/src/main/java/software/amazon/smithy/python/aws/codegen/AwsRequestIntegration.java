/*
 * Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
 * SPDX-License-Identifier: Apache-2.0
 */
package software.amazon.smithy.python.aws.codegen;

import java.util.List;
import java.util.Optional;
import software.amazon.smithy.aws.traits.ServiceTrait;
import software.amazon.smithy.codegen.core.Symbol;
import software.amazon.smithy.python.codegen.CodegenUtils;
import software.amazon.smithy.python.codegen.GenerationContext;
import software.amazon.smithy.python.codegen.integrations.PythonIntegration;
import software.amazon.smithy.python.codegen.integrations.SmithyRequestIntegration;
import software.amazon.smithy.python.codegen.sections.ClientSetupSection;
import software.amazon.smithy.python.codegen.writer.PythonWriter;
import software.amazon.smithy.utils.CodeInterceptor;
import software.amazon.smithy.utils.CodeSection;
import software.amazon.smithy.utils.SmithyInternalApi;

/**
 * Makes AWS clients extend {@code AsyncAwsClient} and {@code AwsClient}.
 *
 * <p>The base client installs the AWS request plugin, which adds the interceptor
 * for every feature that all AWS clients apply to their requests. Each client
 * only supplies the SDK ID and package version that interceptor reports.
 */
@SmithyInternalApi
public final class AwsRequestIntegration implements PythonIntegration {

    // The sync writer maps this to AwsClient.
    private static final Symbol ASYNC_AWS_CLIENT = Symbol.builder()
            .namespace("smithy_aws_core.aio.client", ".")
            .name("AsyncAwsClient")
            .addDependency(AwsPythonDependency.SMITHY_AWS_CORE)
            .build();

    @Override
    public List<String> runBefore() {
        return List.of(SmithyRequestIntegration.class.getCanonicalName());
    }

    @Override
    public Optional<Symbol> getClientBaseClass(GenerationContext context) {
        return appliesTo(context) ? Optional.of(ASYNC_AWS_CLIENT) : Optional.empty();
    }

    @Override
    public List<? extends CodeInterceptor<? extends CodeSection, PythonWriter>> interceptors(
            GenerationContext context
    ) {
        if (!appliesTo(context)) {
            return List.of();
        }
        var version = Symbol.builder()
                .namespace(context.settings().moduleName(), ".")
                .name("__version__")
                .build();
        return List.of(new ClientIdentityInterceptor(sdkId(context), version));
    }

    private static boolean appliesTo(GenerationContext context) {
        return CodegenUtils.isAwsService(context) && context.applicationProtocol().isHttpProtocol();
    }

    private static String sdkId(GenerationContext context) {
        return context.settings()
                .service(context.model())
                .getTrait(ServiceTrait.class)
                .map(ServiceTrait::getSdkId)
                .orElse(context.settings().service().getName())
                .replace(' ', '_');
    }

    /**
     * Writes the SDK ID and package version the base client's plugin reports.
     */
    private record ClientIdentityInterceptor(String sdkId, Symbol version)
            implements CodeInterceptor<ClientSetupSection, PythonWriter> {

        @Override
        public Class<ClientSetupSection> sectionType() {
            return ClientSetupSection.class;
        }

        @Override
        public void write(PythonWriter writer, String previousText, ClientSetupSection section) {
            if (!previousText.isBlank()) {
                writer.write(previousText);
            }
            writer.write("""
                    _sdk_id = $S
                    _sdk_version = $T
                    """, sdkId, version);
        }
    }
}
