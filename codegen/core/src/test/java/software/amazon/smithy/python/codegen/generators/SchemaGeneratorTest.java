/*
 * Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
 * SPDX-License-Identifier: Apache-2.0
 */
package software.amazon.smithy.python.codegen.generators;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.util.HashSet;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import org.junit.jupiter.api.Test;
import software.amazon.smithy.model.node.Node;
import software.amazon.smithy.model.shapes.ShapeId;

public class SchemaGeneratorTest {

    @Test
    public void movesSharedShapesTowardRelatedOperations() {
        var create = ShapeId.from("example.affinity#Create");
        var describe = ShapeId.from("example.affinity#Describe");
        var unrelated = ShapeId.from("example.affinity#Unrelated");

        var optimized = SchemaGenerator.improveOperationAffinityLayout(
                List.of(1, 1, 1, 1),
                new long[] {5, 5, 10, 5},
                List.of(
                        Set.of(create),
                        Set.of(create, describe),
                        Set.of(unrelated),
                        Set.of(describe)),
                List.of(
                        List.of(0),
                        List.of(1, 2),
                        List.of(3)),
                2);

        assertEquals(
                List.of(
                        List.of(0, 1),
                        List.of(2),
                        List.of(3)),
                optimized);
    }

    @Test
    public void operationIterationOrderDoesNotChangeLayout() {
        var create = ShapeId.from("example.affinity#Create");
        var describe = ShapeId.from("example.affinity#Describe");
        var update = ShapeId.from("example.affinity#Update");
        var shapeCounts = List.of(1, 1, 1, 1, 1);
        var weights = new long[] {5, 5, 5, 5, 5};
        var initialLayout = List.of(
                List.of(0, 1),
                List.of(2, 3),
                List.of(4));

        var forward = SchemaGenerator.improveOperationAffinityLayout(
                shapeCounts,
                weights,
                List.of(
                        orderedSet(create, describe),
                        orderedSet(update),
                        orderedSet(describe, create),
                        orderedSet(describe, update),
                        orderedSet(update, create)),
                initialLayout,
                2);
        var reversed = SchemaGenerator.improveOperationAffinityLayout(
                shapeCounts,
                weights,
                List.of(
                        orderedSet(describe, create),
                        orderedSet(update),
                        orderedSet(create, describe),
                        orderedSet(update, describe),
                        orderedSet(create, update)),
                initialLayout,
                2);

        assertEquals(forward, reversed);
    }

    private static Set<ShapeId> orderedSet(ShapeId... values) {
        return new LinkedHashSet<>(List.of(values));
    }

    @Test
    public void objectAndArrayTraitValuesHaveAFixedWeight() {
        // Object.toString() of these nodes ends with the hex of hashCode(), which is computed
        // from the node's content and the identity hash of a NodeType constant, so its length
        // differs between nodes and can differ between JVM runs.
        var objectWeights = new HashSet<Long>();
        var arrayWeights = new HashSet<Long>();
        for (int i = 0; i < 4096; i++) {
            // The index comes first so that the hash codes differ in their high bits.
            var text = i + "-trait-value";
            objectWeights.add(SchemaGenerator.nonStringTraitValueWeight(Node.objectNode().withMember(text, true)));
            arrayWeights.add(SchemaGenerator.nonStringTraitValueWeight(Node.arrayNode().withValue(Node.from(text))));
        }

        // The old weight in the common case: the class name, "@" and 8 hex digits.
        assertEquals(Set.of(53L), objectWeights);
        assertEquals(Set.of(52L), arrayWeights);
    }

    @Test
    public void scalarTraitValuesWeighTheirText() {
        assertEquals(3, SchemaGenerator.nonStringTraitValueWeight(Node.from(404)));
        assertEquals(4, SchemaGenerator.nonStringTraitValueWeight(Node.from(true)));
    }

    @Test
    public void traitsWeightUsesTheFixedWeightOfAnObjectValue() {
        var weights = new HashSet<Long>();
        for (int i = 0; i < 4096; i++) {
            Map<ShapeId, Optional<Node>> traits = Map.of(
                    ShapeId.from("smithy.api#http"),
                    Optional.<Node>of(Node.objectNode().withMember(i + "-trait-value", true)));
            weights.add(SchemaGenerator.traitsWeight(traits, Map.of("smithy.api#http", "_a")));
        }

        // 2, plus 4 and the length of the key's stored name ("_a"), plus the object's fixed weight.
        assertEquals(Set.of(2L + 2 + 4 + 53), weights);
    }
}
