/*
 * Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
 * SPDX-License-Identifier: Apache-2.0
 */
package software.amazon.smithy.python.aws.codegen;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;
import org.junit.jupiter.api.Test;
import software.amazon.smithy.model.Model;
import software.amazon.smithy.model.shapes.ShapeId;
import software.amazon.smithy.python.codegen.GenerationContext;
import software.amazon.smithy.python.codegen.PythonSettings;

public class AwsRequestCompressionIntegrationTest {
    private static GenerationContext context(String service) {
        var model = Model.assembler().discoverModels().addUnparsedModel("test.smithy", """
                $version: "2"
                namespace test.compression
                use aws.api#service
                @service(sdkId: "Compressed")
                service Compressed { version: "1", operations: [Compress] }
                @service(sdkId: "Plain")
                service Plain { version: "1", operations: [Uncompressed] }
                service NonAws { version: "1", operations: [Compress] }
                @requestCompression(encodings: ["gzip"])
                operation Compress { input := { body: Blob } }
                operation Uncompressed {}
                """).assemble().unwrap();
        return GenerationContext.builder()
                .model(model)
                .settings(PythonSettings.builder()
                        .service(ShapeId.from("test.compression#" + service))
                        .moduleName("compression_test")
                        .moduleVersion("1.0.0")
                        .build())
                .build();
    }

    @Test
    public void addsBothSettingsOnlyToCompressibleAwsService() {
        var integration = new AwsRequestCompressionIntegration();
        var plugins = integration.getClientPlugins(context("Compressed"));
        assertEquals(1, plugins.size());
        var properties = plugins.get(0).getConfigProperties();
        assertEquals(List.of("disable_request_compression", "request_min_compression_size_bytes"),
                properties.stream().map(property -> property.name()).toList());
        assertEquals(List.of("False", "10240"),
                properties.stream().map(property -> property.defaultValue().orElseThrow()).toList());
        for (var property : properties) {
            assertTrue(property.resolver().isPresent());
            assertTrue(property.validator().isPresent());
        }
        assertTrue(integration.getClientPlugins(context("Plain")).isEmpty());
        assertTrue(integration.getClientPlugins(context("NonAws")).isEmpty());
    }
}
