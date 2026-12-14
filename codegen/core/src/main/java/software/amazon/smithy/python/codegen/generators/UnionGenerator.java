/*
 * Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
 * SPDX-License-Identifier: Apache-2.0
 */
package software.amazon.smithy.python.codegen.generators;

import java.util.ArrayList;
import java.util.Set;
import software.amazon.smithy.codegen.core.Symbol;
import software.amazon.smithy.codegen.core.SymbolProvider;
import software.amazon.smithy.model.Model;
import software.amazon.smithy.model.shapes.MemberShape;
import software.amazon.smithy.model.shapes.Shape;
import software.amazon.smithy.model.shapes.UnionShape;
import software.amazon.smithy.model.traits.DocumentationTrait;
import software.amazon.smithy.model.traits.StringTrait;
import software.amazon.smithy.python.codegen.GenerationContext;
import software.amazon.smithy.python.codegen.RuntimeTypes;
import software.amazon.smithy.python.codegen.SymbolProperties;
import software.amazon.smithy.python.codegen.writer.PythonWriter;
import software.amazon.smithy.utils.SmithyInternalApi;

/**
 * Renders unions.
 */
@SmithyInternalApi
public final class UnionGenerator implements Runnable {

    private static final Symbol UNION = Symbol.builder()
            .name("Union")
            .namespace("typing", ".")
            .putProperty(SymbolProperties.STDLIB, true)
            .build();

    private final GenerationContext context;
    private final Model model;
    private final SymbolProvider symbolProvider;
    private final PythonWriter writer;
    private final UnionShape shape;
    private final Set<Shape> recursiveShapes;

    public UnionGenerator(
            GenerationContext context,
            PythonWriter writer,
            UnionShape shape,
            Set<Shape> recursiveShapes
    ) {
        this.context = context;
        this.model = context.model();
        this.symbolProvider = context.symbolProvider();
        this.writer = writer;
        this.shape = shape;
        this.recursiveShapes = recursiveShapes;
    }

    @Override
    public void run() {
        writer.pushState();
        var parentSymbol = symbolProvider.toSymbol(shape);
        var parentName = parentSymbol.getName();
        writer.addLocallyDefinedSymbol(parentSymbol);
        writer.addStdlibImport("dataclasses", "dataclass");
        writer.putContext("shapeSerializer", RuntimeTypes.SHAPE_SERIALIZER);
        writer.putContext("shapeDeserializer", RuntimeTypes.SHAPE_DESERIALIZER);
        writer.putContext("serializationError", RuntimeTypes.SERIALIZATION_ERROR);
        var schemaSymbol = symbolProvider.toSymbol(shape).expectProperty(SymbolProperties.SCHEMA);
        writer.putContext("schema", schemaSymbol);
        writer.putContext("hydrate", RuntimeTypes.HYDRATE);

        var memberNames = new ArrayList<String>();
        for (MemberShape member : shape.members()) {
            var memberSymbol = symbolProvider.toSymbol(member);
            memberNames.add(memberSymbol.getName());
            writer.addLocallyDefinedSymbol(memberSymbol);

            var target = model.expectShape(member.getTarget());
            var targetSymbol = symbolProvider.toSymbol(target);
            writer.pushState();
            writer.putContext("quote", recursiveShapes.contains(target) ? "'" : "");
            // struct/union variant targets deserialize via their own classmethod and
            // never touch the member schema, so hoisting it would be an unused local.
            writer.putContext("deserUsesSchema", !target.isStructureShape() && !target.isUnionShape());
            writer.write("""
                    @dataclass
                    class $1L:
                        ${2C|}

                        value: ${quote:L}$3T${quote:L}

                        def serialize(self, serializer: ${shapeSerializer:T}):
                            serializer.write_struct(${hydrate:T}(${schema:T}), self)

                        def serialize_members(self, serializer: ${shapeSerializer:T}):
                            members = ${hydrate:T}(${schema:T}).members_by_index
                            ${4C|}

                        @classmethod
                        def deserialize(cls, deserializer: ${shapeDeserializer:T}) -> Self:
                            ${?deserUsesSchema}
                            members = ${hydrate:T}(${schema:T}).members_by_index
                            ${/deserUsesSchema}
                            return cls(value=${5C|})

                    """,
                    memberSymbol.getName(),
                    writer.consumer(w -> member.getMemberTrait(model, DocumentationTrait.class)
                            .map(StringTrait::getValue)
                            .ifPresent(docs -> w.writeDocs(docs, context))),
                    targetSymbol,
                    writer.consumer(w -> target.accept(
                            new MemberSerializerGenerator(context, w, member, "serializer"))),
                    writer.consumer(w -> target.accept(
                            new MemberDeserializerGenerator(context, w, member, "deserializer")))

            );
            writer.popState();
        }

        // Note that the unknown variant doesn't implement __eq__. This is because
        // the default implementation does exactly what we want: an instance check.
        // Since the underlying value is unknown and un-comparable, that is the only
        // realistic implementation.
        var unknownSymbol = symbolProvider.toSymbol(shape).expectProperty(SymbolProperties.UNION_UNKNOWN);
        writer.addLocallyDefinedSymbol(unknownSymbol);
        writer.write("""
                @dataclass
                class $1L:
                    \"""
                    Represents an unknown variant.

                    If you receive this value, you will need to update your library to receive the
                    parsed value.

                    This value may not be deliberately sent.
                    \"""

                    tag: str

                    def serialize(self, serializer: ${shapeSerializer:T}):
                        raise ${serializationError:T}("Unknown union variants may not be serialized.")

                    def serialize_members(self, serializer: ${shapeSerializer:T}):
                        raise ${serializationError:T}("Unknown union variants may not be serialized.")

                    @classmethod
                    def deserialize(cls, deserializer: ${shapeDeserializer:T}) -> Self:
                        raise NotImplementedError()

                """, unknownSymbol.getName());
        memberNames.add(unknownSymbol.getName());

        // We need to use the old union syntax until we either migrate away from
        // Sphinx or Sphinx fixes the issue upstream: https://github.com/sphinx-doc/sphinx/issues/10785
        writer.write("$L = $T[$L]", parentName, UNION, String.join(" | ", memberNames));
        shape.getTrait(DocumentationTrait.class).ifPresent(trait -> {
            writer.writeDocs(trait.getValue(), context);
        });

        generateDeserializer();
        writer.popState();
    }

    private void generateDeserializer() {
        writer.addLogger();
        writer.addStdlibImports("typing", Set.of("Self", "Any"));

        var symbol = symbolProvider.toSymbol(shape);
        var deserializerSymbol = symbol.expectProperty(SymbolProperties.DESERIALIZER);
        writer.addLocallyDefinedSymbol(deserializerSymbol);
        var schemaSymbol = symbol.expectProperty(SymbolProperties.SCHEMA);
        var unknownSymbol = symbol.expectProperty(SymbolProperties.UNION_UNKNOWN);
        writer.putContext("schema", schemaSymbol);
        writer.putContext("hydrate", RuntimeTypes.HYDRATE);
        writer.write(
                """
                        class $1L:
                            _result: $2T | None = None

                            def deserialize(self, deserializer: ${shapeDeserializer:T}) -> $2T:
                                self._result = None
                                deserializer.read_struct(${hydrate:T}($3T), self._consumer)

                                if self._result is None:
                                    raise ${serializationError:T}("Unions must have exactly one value, but found none.")

                                return self._result

                            def _consumer(self, schema: $4T, de: ${shapeDeserializer:T}) -> None:
                                match schema.expect_member_index():
                                    ${5C|}
                                    case _:
                                        self._set_result($6L(tag=schema.expect_member_name()))

                            def _set_result(self, value: $2T) -> None:
                                if self._result is not None:
                                    raise ${serializationError:T}("Unions must have exactly one value, but found more than one.")
                                self._result = value
                        """,
                deserializerSymbol.getName(),
                symbol,
                schemaSymbol,
                RuntimeTypes.SCHEMA,
                writer.consumer(w -> deserializeMembers()),
                unknownSymbol.getName());
    }

    private void deserializeMembers() {
        int index = 0;
        for (MemberShape member : shape.members()) {
            writer.write("""
                    case $L:
                        self._set_result($T.deserialize(de))
                    """, index++, symbolProvider.toSymbol(member));
        }
    }
}
