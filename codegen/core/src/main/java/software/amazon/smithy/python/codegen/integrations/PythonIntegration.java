/*
 * Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
 * SPDX-License-Identifier: Apache-2.0
 */
package software.amazon.smithy.python.codegen.integrations;

import java.util.Collections;
import java.util.List;
import java.util.Optional;
import software.amazon.smithy.codegen.core.SmithyIntegration;
import software.amazon.smithy.codegen.core.Symbol;
import software.amazon.smithy.model.Model;
import software.amazon.smithy.python.codegen.GenerationContext;
import software.amazon.smithy.python.codegen.PythonSettings;
import software.amazon.smithy.python.codegen.generators.ProtocolGenerator;
import software.amazon.smithy.python.codegen.writer.PythonWriter;
import software.amazon.smithy.smoketests.traits.SmokeTestCase;
import software.amazon.smithy.utils.SmithyUnstableApi;

/**
 * Java SPI for customizing Python code generation, registering
 * new protocol code generators, renaming shapes, modifying the model,
 * adding custom code, etc.
 */
@SmithyUnstableApi
public interface PythonIntegration extends SmithyIntegration<PythonSettings, PythonWriter, GenerationContext> {

    /**
     * Gets a list of protocol generators to register.
     *
     * @return Returns the list of protocol generators to register.
     */
    default List<ProtocolGenerator> getProtocolGenerators() {
        return Collections.emptyList();
    }

    /**
     * Gets a list of plugins to apply to the generated client.
     *
     * @return Returns the list of RuntimePlugins to apply to the client.
     */
    default List<RuntimeClientPlugin> getClientPlugins(GenerationContext context) {
        return Collections.emptyList();
    }

    /**
     * Gets the base class of the generated async client, in place of {@code AsyncClient}.
     *
     * <p>The sync client extends the base's sync twin. The first integration that
     * returns a base wins.
     *
     * @return Returns the base class, or empty to keep the default.
     */
    default Optional<Symbol> getClientBaseClass(GenerationContext context) {
        return Optional.empty();
    }

    default Model preprocessModel(Model model, PythonSettings settings) {
        return model;
    }

    /**
     * Gets the client config a smoke test case's vendor params set.
     *
     * <p>The first integration that returns a config wins.
     *
     * @param context The generation context.
     * @param testCase The smoke test case.
     * @return Returns the config, or empty if this integration doesn't read the case's
     *     vendor params shape.
     */
    default Optional<SmokeTestConfig> getSmokeTestConfig(GenerationContext context, SmokeTestCase testCase) {
        return Optional.empty();
    }

    /**
     * Writes out all extra files required by runtime plugins.
     */
    static void generatePluginFiles(GenerationContext context) {
        for (PythonIntegration integration : context.integrations()) {
            for (RuntimeClientPlugin runtimeClientPlugin : integration.getClientPlugins(context)) {
                if (runtimeClientPlugin.matchesService(context.model(), context.settings().service(context.model()))) {
                    runtimeClientPlugin.writeAdditionalFiles(context);
                }
            }
        }
    }
}
