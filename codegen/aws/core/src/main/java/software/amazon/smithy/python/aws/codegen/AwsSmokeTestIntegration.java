/*
 * Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
 * SPDX-License-Identifier: Apache-2.0
 */
package software.amazon.smithy.python.aws.codegen;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import software.amazon.smithy.model.node.Node;
import software.amazon.smithy.model.node.ObjectNode;
import software.amazon.smithy.model.shapes.ShapeId;
import software.amazon.smithy.python.codegen.GenerationContext;
import software.amazon.smithy.python.codegen.integrations.PythonIntegration;
import software.amazon.smithy.python.codegen.integrations.SmokeTestConfig;
import software.amazon.smithy.smoketests.traits.SmokeTestCase;
import software.amazon.smithy.utils.SmithyInternalApi;

/**
 * Maps the AWS smoke test vendor params to client config.
 */
@SmithyInternalApi
public final class AwsSmokeTestIntegration implements PythonIntegration {

    private static final Set<ShapeId> VENDOR_PARAMS_SHAPES = Set.of(
            ShapeId.from("aws.test#AwsVendorParams"),
            ShapeId.from("aws.test#S3VendorParams"));

    // The vendor params shapes' defaults. A case that sets another value can't run until
    // the client has a config field for it.
    private static final Map<String, Node> DEFAULTS = Map.of(
            "useFips",
            Node.from(false),
            "useDualstack",
            Node.from(false),
            "useAccountIdRouting",
            Node.from(true),
            "useAccelerate",
            Node.from(false),
            "useGlobalEndpoint",
            Node.from(false),
            "forcePathStyle",
            Node.from(false),
            "useArnRegion",
            Node.from(true),
            "useMultiRegionAccessPoints",
            Node.from(true));

    @Override
    public Optional<SmokeTestConfig> getSmokeTestConfig(GenerationContext context, SmokeTestCase testCase) {
        if (testCase.getVendorParamsShape().filter(VENDOR_PARAMS_SHAPES::contains).isEmpty()) {
            return Optional.empty();
        }
        var params = testCase.getVendorParams().orElse(ObjectNode.objectNode());
        var fields = new LinkedHashMap<String, Node>();
        fields.put("region", params.getMember("region").orElse(Node.from("us-west-2")));
        var skips = new ArrayList<String>();
        params.getMembers().forEach((key, value) -> {
            switch (key.getValue()) {
                case "region" -> {
                }
                case "uri" -> fields.put("endpoint_uri", value);
                default -> {
                    if (!value.equals(DEFAULTS.get(key.getValue()))) {
                        skips.add("No config field sets the vendor param " + key.getValue());
                    }
                }
            }
        });
        return Optional.of(new SmokeTestConfig(fields, List.copyOf(skips)));
    }
}
