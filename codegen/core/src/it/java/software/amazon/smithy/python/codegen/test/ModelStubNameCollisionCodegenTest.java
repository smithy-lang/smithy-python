/*
 * Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
 * SPDX-License-Identifier: Apache-2.0
 */
package software.amazon.smithy.python.codegen.test;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.stream.Collectors;
import java.util.stream.IntStream;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import software.amazon.smithy.build.FileManifest;
import software.amazon.smithy.build.PluginContext;
import software.amazon.smithy.model.Model;
import software.amazon.smithy.model.node.ObjectNode;
import software.amazon.smithy.python.codegen.PythonClientCodegenPlugin;

/**
 * Generates stubs for shapes named like imported types, as in AWS Glue.
 */
public class ModelStubNameCollisionCodegenTest {

    // Enough shapes to put ApplyMapping and Mapping in different stub partitions.
    private static final int FILLERS = 260;

    @Test
    public void shapesNamedLikeImportedTypes(@TempDir Path tempDir) throws Exception {
        var fillers = IntStream.range(0, FILLERS)
                .mapToObj(i -> String.format("structure Filler%03d { name: String }", i))
                .collect(Collectors.joining("\n"));
        var fillerMembers = IntStream.range(0, FILLERS)
                .mapToObj(i -> String.format("filler%03d: Filler%03d", i, i))
                .collect(Collectors.joining(", "));
        var loader = ModelStubNameCollisionCodegenTest.class.getClassLoader();
        var model = Model.assembler(loader)
                .discoverModels(loader)
                .addUnparsedModel("collisions.smithy", """
                        $version: "2.0"
                        namespace example.collisions
                        use aws.protocols#restJson1
                        @restJson1
                        service Collisions { version: "1", operations: [Run] }
                        @http(method: "POST", uri: "/")
                        operation Run {
                            input := {
                                apply: ApplyMapping
                                selection: Selection
                                fillers: Fillers
                            }
                            output := { selection: Selection }
                        }
                        structure ApplyMapping {
                            mappings: Mappings
                            options: Options
                        }
                        list Mappings { member: Mapping }
                        map Options { key: String, value: String }
                        structure Mapping {
                            toKey: String
                            children: Mappings
                        }
                        structure Union { name: String }
                        union Selection {
                            union: Union
                            mapping: Mapping
                        }
                        """ + "structure Fillers { " + fillerMembers + " }\n" + fillers)
                .assemble()
                .unwrap();
        generate(model, tempDir);

        var source = tempDir.resolve("src/collisions");
        var first = Files.readString(source.resolve("_private/models_0.pyi"));
        assertTrue(first.contains("mappings: list[_collisions_models_Mapping] | None"), first);
        assertFalse(first.contains("list[Mapping]"), first);
        var second = Files.readString(source.resolve("_private/models_1.pyi"));
        assertTrue(second.contains("class Mapping(_SerdeShape):"), second);
        assertTrue(second.contains("children: list[Mapping] | None"), second);
        assertTrue(second.contains("class Union(_SerdeShape):"), second);
        assertTrue(second.contains("Union as _Union"), second);
        assertTrue(second.contains("Selection = _Union["), second);
    }

    private static void generate(Model model, Path directory) {
        var context = PluginContext.builder()
                .fileManifest(FileManifest.create(directory))
                .settings(ObjectNode.builder()
                        .withMember("service", "example.collisions#Collisions")
                        .withMember("module", "collisions")
                        .withMember("moduleVersion", "0.0.1")
                        .build())
                .model(model)
                .build();
        new PythonClientCodegenPlugin().execute(context);
    }
}
