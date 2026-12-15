/*
 * Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
 * SPDX-License-Identifier: Apache-2.0
 */
package software.amazon.smithy.python.codegen.integrations;

import java.util.List;
import java.util.Map;
import software.amazon.smithy.model.node.Node;
import software.amazon.smithy.utils.SmithyUnstableApi;

/**
 * The client config a smoke test case's vendor params set.
 *
 * @param fields The config field values, keyed by config field name.
 * @param skips The reasons the case can't run, empty if it can.
 */
@SmithyUnstableApi
public record SmokeTestConfig(Map<String, Node> fields, List<String> skips) {}
