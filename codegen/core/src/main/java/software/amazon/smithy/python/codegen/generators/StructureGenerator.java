/*
 * Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
 * SPDX-License-Identifier: Apache-2.0
 */
package software.amazon.smithy.python.codegen.generators;

import static software.amazon.smithy.python.codegen.CodegenUtils.isErrorMessage;

import java.time.ZonedDateTime;
import java.util.ArrayList;
import java.util.Collection;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.function.Consumer;
import java.util.logging.Logger;
import java.util.stream.Collectors;
import software.amazon.smithy.codegen.core.SymbolProvider;
import software.amazon.smithy.model.Model;
import software.amazon.smithy.model.knowledge.NullableIndex;
import software.amazon.smithy.model.knowledge.OperationIndex;
import software.amazon.smithy.model.node.Node;
import software.amazon.smithy.model.shapes.MemberShape;
import software.amazon.smithy.model.shapes.Shape;
import software.amazon.smithy.model.shapes.StructureShape;
import software.amazon.smithy.model.traits.ClientOptionalTrait;
import software.amazon.smithy.model.traits.DefaultTrait;
import software.amazon.smithy.model.traits.DocumentationTrait;
import software.amazon.smithy.model.traits.ErrorTrait;
import software.amazon.smithy.model.traits.InputTrait;
import software.amazon.smithy.model.traits.RetryableTrait;
import software.amazon.smithy.model.traits.SensitiveTrait;
import software.amazon.smithy.model.traits.StreamingTrait;
import software.amazon.smithy.python.codegen.CodegenUtils;
import software.amazon.smithy.python.codegen.GenerationContext;
import software.amazon.smithy.python.codegen.PythonSettings;
import software.amazon.smithy.python.codegen.RequiredMemberTargetIndex;
import software.amazon.smithy.python.codegen.RuntimeTypes;
import software.amazon.smithy.python.codegen.SymbolProperties;
import software.amazon.smithy.python.codegen.writer.PythonWriter;
import software.amazon.smithy.utils.SmithyInternalApi;

/**
 * Renders structures.
 */
@SmithyInternalApi
public final class StructureGenerator implements Runnable {

    private static final Logger LOGGER = Logger.getLogger(StructureGenerator.class.getName());

    private final Model model;
    private final SymbolProvider symbolProvider;
    private final PythonWriter writer;
    private final StructureShape shape;
    private final List<MemberShape> requiredMembers;
    private final List<MemberShape> optionalMembers;
    private final Set<Shape> recursiveShapes;
    private final PythonSettings settings;
    private final GenerationContext context;

    public StructureGenerator(
            GenerationContext context,
            PythonWriter writer,
            StructureShape shape,
            Set<Shape> recursiveShapes
    ) {
        this.context = context;
        this.model = context.model();
        this.settings = context.settings();
        this.symbolProvider = context.symbolProvider();
        this.writer = writer;
        this.shape = shape;
        var required = new ArrayList<MemberShape>();
        var optional = new ArrayList<MemberShape>();
        var index = NullableIndex.of(context.model());
        for (MemberShape member : shape.members()) {
            if (CodegenUtils.isRequiredMember(index, member)) {
                required.add(member);
            } else {
                optional.add(member);
            }
        }
        this.requiredMembers = filterPropertyMembers(required);
        this.optionalMembers = filterPropertyMembers(optional);
        this.recursiveShapes = recursiveShapes;
    }

    @Override
    public void run() {
        if (!shape.hasTrait(ErrorTrait.class)) {
            renderStructure();
        } else {
            renderError();
        }
    }

    /**
     * Renders a normal, non-error structure.
     */
    private void renderStructure() {
        writer.addStdlibImport("dataclasses", "dataclass");
        var symbol = symbolProvider.toSymbol(shape);
        writer.addLocallyDefinedSymbol(symbol);
        writer.write("""
                @dataclass(kw_only=True)
                class $L:
                    ${C|}

                    ${C|}
                    ${C|}

                    ${C|}

                    ${C|}

                    ${C|}

                """,
                symbol.getName(),
                writer.consumer(w -> writeClassDocs()),
                writer.consumer(w -> writeProperties()),
                writer.consumer(w -> writeResponseMetadataProperty()),
                writer.consumer(w -> generateSerializeMethod()),
                writer.consumer(w -> generateDeserializeMethod()),
                writer.consumer(w -> generateSmithyDefaultMethod()));
    }

    private void renderError() {
        ErrorTrait errorTrait = shape.getTrait(ErrorTrait.class).orElseThrow(IllegalStateException::new);
        writer.addStdlibImports("typing", Set.of("Literal", "ClassVar"));
        writer.addStdlibImport("dataclasses", "dataclass");

        var fault = errorTrait.getValue();
        var symbol = symbolProvider.toSymbol(shape);
        writer.addLocallyDefinedSymbol(symbol);
        var baseError = CodegenUtils.getServiceError(settings);
        writer.putContext("retryable", false);
        writer.putContext("throttling", false);

        var retryableTrait = shape.getTrait(RetryableTrait.class);
        if (retryableTrait.isPresent()) {
            writer.putContext("retryable", true);
            writer.putContext("throttling", retryableTrait.get().getThrottling());
        }
        writer.write("""
                @dataclass(kw_only=True)
                class $1L($2T):
                    ${4C|}

                    fault: Literal["client", "server"] | None = $3S
                    ${?retryable}
                    is_retry_safe: bool | None = True
                    ${?throttling}
                    is_throttling_error: bool = True
                    ${/throttling}
                    ${/retryable}

                    ${5C|}

                    ${6C|}

                    ${7C|}

                    ${8C|}

                """,
                symbol.getName(),
                baseError,
                fault,
                writer.consumer(w -> writeClassDocs()),
                writer.consumer(w -> writeProperties()),
                writer.consumer(w -> generateSerializeMethod()),
                writer.consumer(w -> generateDeserializeMethod()),
                writer.consumer(w -> generateSmithyDefaultMethod()));
    }

    private void writeClassDocs() {
        var docs = shape.getTrait(DocumentationTrait.class)
                .map(DocumentationTrait::getValue)
                .orElse("Dataclass for " + shape.getId().getName() + " structure.");
        writer.writeDocs(docs, context);
    }

    /**
     * Writes the response metadata attribute onto operation outputs.
     *
     * <p>The attribute is not part of the service's modeled data, so it is excluded
     * from equality and from the generated repr. Excluding it from equality also
     * keeps generated protocol tests comparing shapes by their modeled members
     * alone.
     *
     * <p>Errors receive the same attribute by inheriting it from the service error
     * base class rather than having it written here.
     */
    private void writeResponseMetadataProperty() {
        if (!OperationIndex.of(model).isOutputStructure(shape)) {
            return;
        }

        writer.addStdlibImport("dataclasses", "field");
        writer.write("""
                $L: $T = field(default=$T, repr=False, compare=False)
                $C
                """,
                CodegenUtils.RESPONSE_METADATA_MEMBER,
                RuntimeTypes.RESPONSE_METADATA,
                RuntimeTypes.EMPTY_RESPONSE_METADATA,
                writer.consumer(w -> w.writeDocs("""
                        Metadata about the response that produced this output.

                        Use this to recover the request identifiers a service's support team \
                        needs in order to investigate a call. Members of the metadata are \
                        individually optional.""", context)));
    }

    private void writeProperties() {
        for (MemberShape member : requiredMembers) {
            writer.pushState();
            var target = model.expectShape(member.getTarget());

            if (target.hasTrait(SensitiveTrait.class)) {
                writer.addStdlibImport("dataclasses", "field");
                writer.putContext("sensitive", true);
            } else {
                writer.putContext("sensitive", false);
            }

            var memberName = symbolProvider.toMemberName(member);
            writer.putContext("quote", recursiveShapes.contains(target) ? "'" : "");
            writer.putContext("dataStream", isDataStream(member));
            writer.write("""
                    $L: ${quote:L}$T${quote:L}\
                    ${?dataStream}${^sensitive} = b""${/sensitive}${/dataStream}\
                    ${?sensitive} = field(repr=False${?dataStream}, default=b""${/dataStream})${/sensitive}
                    $C
                    """,
                    memberName,
                    symbolProvider.toSymbol(member),
                    writer.consumer(w -> writeMemberDocs(member)));
            writer.popState();
        }

        for (MemberShape member : optionalMembers) {
            writer.pushState();
            var target = model.expectShape(member.getTarget());

            var requiresField = false;
            if (target.hasTrait(SensitiveTrait.class)) {
                writer.putContext("sensitive", true);
                writer.addStdlibImport("dataclasses", "field");
                requiresField = true;
            } else {
                writer.putContext("sensitive", false);
            }

            // A @default is applied by serialization and deserialization, because an
            // unset member and one set to its default are sent differently.
            // An empty body and an absent one send the same request.
            var dataStream = isDataStream(member);
            writer.putContext("nullable", !dataStream);
            writer.putContext("defaultKey", "default");
            writer.putContext("defaultValue", dataStream ? "b\"\"" : "None");
            writer.putContext("useField", requiresField);

            writer.putContext("quote", recursiveShapes.contains(target) ? "'" : "");

            var memberName = symbolProvider.toMemberName(member);
            writer.write("""
                    $L: ${quote:L}$T${?nullable} | None${/nullable}${quote:L} \
                    = ${^useField}${defaultValue:L}${/useField}\
                    ${?useField}\
                    field(${?sensitive}repr=False, ${/sensitive}${defaultKey:L}=${defaultValue:L})\
                    ${/useField}
                    $C
                    """,
                    memberName,
                    symbolProvider.toSymbol(member),
                    writer.consumer(w -> writeMemberDocs(member)));
            writer.popState();
        }
    }

    private void writeMemberDocs(MemberShape member) {
        CodegenUtils.getMemberDocs(model, member).ifPresent(docs -> writer.writeDocs(docs, context));
    }

    private List<MemberShape> filterPropertyMembers(List<MemberShape> members) {
        if (!shape.hasTrait(ErrorTrait.class)) {
            return members.stream()
                    .filter(member -> !CodegenUtils.isEventStreamMember(model, member))
                    .toList();
        }
        // We replace modeled message members with a static `message` member. Serialization
        // and deserialization will handle assigning them properly.
        return members.stream()
                .filter(member -> !isErrorMessage(model, member))
                .filter(member -> !CodegenUtils.isEventStreamMember(model, member))
                .collect(Collectors.toList());
    }

    private String getDefaultValue(PythonWriter writer, MemberShape member) {
        // The default value is defined in the model is a exposed as generic
        // json, so we need to convert it to the proper type based on the target.
        // see: https://smithy.io/2.0/spec/type-refinement-traits.html#smithy-api-default-trait
        var defaultNode = member.expectTrait(DefaultTrait.class).toNode();
        var target = model.expectShape(member.getTarget());
        if (target.isTimestampShape()) {
            ZonedDateTime value = CodegenUtils.parseTimestampNode(model, member, defaultNode);
            return CodegenUtils.getDatetimeConstructor(writer, value);
        } else if (target.isBlobShape()) {
            writer.addStdlibImport("base64", "b64decode");
            return String.format("b64decode(\"%s\")", defaultNode.expectStringNode().getValue());
        } else if (target.isEnumShape()) {
            // Wrap rather than emit a bare string so the value matches the field type.
            var enumSymbol = symbolProvider.toSymbol(target)
                    .expectProperty(SymbolProperties.ENUM_SYMBOL);
            return String.format("%s(\"%s\")",
                    writer.format("$T", enumSymbol),
                    defaultNode.expectStringNode().getValue());
        } else if (target.isIntEnumShape()) {
            var enumSymbol = symbolProvider.toSymbol(target)
                    .expectProperty(SymbolProperties.ENUM_SYMBOL);
            return String.format("%s(%s)",
                    writer.format("$T", enumSymbol),
                    defaultNode.expectNumberNode().getValue());
        }

        if (target.isDocumentShape()) {
            var docSymbol = RuntimeTypes.DOCUMENT;
            var docName = writer.format("$T", docSymbol);
            return String.format("%s(%s)", docName, switch (defaultNode.getType()) {
                case BOOLEAN -> defaultNode.expectBooleanNode().getValue() ? "True" : "False";
                case ARRAY -> "[]";
                case OBJECT -> "{}";
                default -> Node.printJson(defaultNode);
            });
        }

        return switch (defaultNode.getType()) {
            case BOOLEAN -> defaultNode.expectBooleanNode().getValue() ? "True" : "False";
            // List and map defaults are always empty.
            case ARRAY -> "[]";
            case OBJECT -> "{}";
            default -> Node.printJson(defaultNode);
        };
    }

    private void generateSerializeMethod() {
        writer.pushState();
        writer.putContext("shapeSerializer", RuntimeTypes.SHAPE_SERIALIZER);

        writer.putContext("schema", symbolProvider.toSymbol(shape).expectProperty(SymbolProperties.SCHEMA));
        writer.putContext("hydrate", RuntimeTypes.HYDRATE);
        writer.write("""
                def serialize(self, serializer: ${shapeSerializer:T}):
                    serializer.write_struct(${hydrate:T}(${schema:T}), self)

                """);

        var serializeableMembers = filterMembers();
        writer.write("def serialize_members(self, serializer: ${shapeSerializer:T}):").indent();
        if (serializeableMembers.isEmpty()) {
            writer.write("pass");
        } else {
            writer.write("members = ${hydrate:T}(${schema:T}).members_by_index");
            for (MemberShape member : serializeableMembers) {
                writer.pushState();
                var target = model.expectShape(member.getTarget());
                writer.putContext("propertyName", symbolProvider.toMemberName(member));
                var defaultValue = appliedDefault(member);
                if (isDataStream(member)) {
                    var gen = new MemberSerializerGenerator(context, writer, member, "serializer");
                    writer.write("""
                            if self.${propertyName:L} != b"":
                                ${C|}
                            """,
                            writer.consumer(w -> target.accept(gen)));
                } else if (defaultValue != null && !isTopLevelInput()) {
                    var gen = new MemberSerializerGenerator(context, writer, member, "serializer");
                    var defaultGen = new MemberSerializerGenerator(
                            context,
                            writer,
                            member,
                            "serializer",
                            defaultValue);
                    writer.write("""
                            if self.${propertyName:L} is not None:
                                ${C|}
                            else:
                                ${C|}
                            """,
                            writer.consumer(w -> target.accept(gen)),
                            writer.consumer(w -> target.accept(defaultGen)));
                } else if (member.hasTrait(DefaultTrait.class) || isNullable(member)) {
                    var gen = new MemberSerializerGenerator(context, writer, member, "serializer");
                    writer.write("""
                            if self.${propertyName:L} is not None:
                                ${C|}
                            """,
                            writer.consumer(w -> target.accept(gen)));
                } else {
                    target.accept(new MemberSerializerGenerator(context, writer, member, "serializer"));
                }
                writer.popState();
            }
        }
        writer.dedent().popState();
    }

    private List<MemberShape> filterMembers() {
        return shape.members()
                .stream()
                .filter(member -> !CodegenUtils.isEventStreamMember(model, member))
                .toList();
    }

    private boolean isDataStream(MemberShape member) {
        var target = model.expectShape(member.getTarget());
        return target.isBlobShape() && target.hasTrait(StreamingTrait.class);
    }

    private boolean isNullable(MemberShape member) {
        return NullableIndex.of(model).isMemberNullable(member);
    }

    // Smithy omits unset top-level input members so the service applies its own
    // defaults, which may have changed since this client was generated.
    private boolean isTopLevelInput() {
        return OperationIndex.of(model).isInputStructure(shape) || shape.hasTrait(InputTrait.class);
    }

    /**
     * The Python value of a member's default, or null if it has none to apply.
     */
    private String appliedDefault(MemberShape member) {
        var trait = member.getTrait(DefaultTrait.class);
        if (trait.isEmpty() || trait.get().toNode().isNullNode() || member.hasTrait(ClientOptionalTrait.class)) {
            return null;
        }
        return getDefaultValue(writer, member);
    }

    private void generateDeserializeMethod() {
        writer.pushState();
        writer.addLogger();
        writer.addStdlibImports("typing", Set.of("Self", "Any"));

        var schemaSymbol = symbolProvider.toSymbol(shape).expectProperty(SymbolProperties.SCHEMA);
        writer.putContext("schema", schemaSymbol);

        var corrections = errorCorrections();
        writer.putContext("errorCorrection", !corrections.isEmpty());
        var defaults = memberDefaults();
        writer.putContext("defaults", !defaults.isEmpty());
        // A struct with no (non-streaming) members emits no case arms, so the member
        // index tuple would be an unused local.
        boolean hasMembers = shape.members()
                .stream()
                .anyMatch(member -> !CodegenUtils.isEventStreamMember(model, member));
        writer.putContext("hasMembers", hasMembers);

        // TODO: either formalize deserialize_kwargs or remove it when http serde is converted
        writer.write("""
                @classmethod
                def deserialize(cls, deserializer: $1T) -> Self:
                    return cls(**cls.deserialize_kwargs(deserializer))

                @classmethod
                def deserialize_kwargs(cls, deserializer: $1T) -> dict[str, Any]:
                    kwargs: dict[str, Any] = {}
                    schema = $6T($4T)
                    ${?hasMembers}
                    members = schema.members_by_index
                    ${/hasMembers}

                    def _consumer(member_schema: $2T, de: $1T) -> None:
                        match member_schema.expect_member_index():
                            ${3C|}
                            case _:
                                logger.debug("Unexpected member schema: %s", member_schema)

                    deserializer.read_struct(schema, consumer=_consumer)
                    ${?defaults}
                    ${7C|}
                    ${/defaults}
                    ${?errorCorrection}
                    ${5C|}
                    ${/errorCorrection}
                    return kwargs

                """,
                RuntimeTypes.SHAPE_DESERIALIZER,
                RuntimeTypes.SCHEMA,
                writer.consumer(w -> deserializeMembers(shape.members())),
                schemaSymbol,
                writer.consumer(w -> writeErrorCorrection(corrections)),
                RuntimeTypes.HYDRATE,
                writer.consumer(w -> writeMemberDefaults(defaults)));
        writer.popState();
    }

    /**
     * Collects client error correction defaults for required members the server failed
     * to serialize, keyed by member name. Members whose targets have no synthesizable
     * default (e.g. a streaming blob) are omitted; the dataclass will raise for those.
     *
     * @see <a href="https://smithy.io/2.0/spec/aggregate-types.html#client-error-correction">Smithy
     *     spec: Client error correction</a>
     */
    private Map<String, Consumer<PythonWriter>> errorCorrections() {
        var visitor = new MemberErrorCorrectionGenerator(context);
        var corrections = new LinkedHashMap<String, Consumer<PythonWriter>>();
        for (MemberShape member : requiredMembers) {
            var defaultExpression = model.expectShape(member.getTarget()).accept(visitor);
            if (defaultExpression == null) {
                continue;
            }
            corrections.put(symbolProvider.toMemberName(member), defaultExpression);
        }
        return corrections;
    }

    private Map<String, String> memberDefaults() {
        var defaults = new LinkedHashMap<String, String>();
        for (MemberShape member : optionalMembers) {
            if (isDataStream(member)) {
                continue;
            }
            var value = appliedDefault(member);
            if (value != null) {
                defaults.put(symbolProvider.toMemberName(member), value);
            }
        }
        return defaults;
    }

    private void writeMemberDefaults(Map<String, String> defaults) {
        defaults.forEach((memberName, value) -> writer.write("""
                if $S not in kwargs:
                    kwargs[$S] = $L""", memberName, memberName, value));
    }

    private void writeErrorCorrection(Map<String, Consumer<PythonWriter>> corrections) {
        corrections.forEach((memberName, defaultExpression) -> {
            writer.pushState();
            writer.putContext("memberName", memberName);
            writer.write("""
                    if ${memberName:S} not in kwargs:
                        kwargs[${memberName:S}] = ${C|}""",
                    writer.consumer(defaultExpression));
            writer.popState();
        });
    }

    /**
     * Emits a {@code _smithy_default()} classmethod that constructs an instance with all
     * required members filled in via client error correction. Used to fill nested structure
     * members per the Smithy spec. Only emitted when this structure is actually referenced
     * as the target of a required structure member elsewhere in the model. If the structure
     * has any required member whose target has no synthesizable default (a streaming blob,
     * or another structure whose own required members transitively have no default),
     * {@code _smithy_default()} is also omitted.
     */
    private void generateSmithyDefaultMethod() {
        if (!RequiredMemberTargetIndex.of(model).isRequiredMemberTarget(shape.getId())) {
            return;
        }
        var visitor = new MemberErrorCorrectionGenerator(context);
        if (shape.accept(visitor) == null) {
            return;
        }
        writer.write("""
                @classmethod
                def _smithy_default(cls) -> Self:
                    return cls(${C|})
                """,
                writer.consumer(w -> writeSmithyDefaultArguments(visitor)));
    }

    private void writeSmithyDefaultArguments(MemberErrorCorrectionGenerator visitor) {
        var first = true;
        for (MemberShape member : requiredMembers) {
            if (!first) {
                writer.writeInline(", ");
            }
            first = false;
            writer.writeInline("$L=", symbolProvider.toMemberName(member));
            model.expectShape(member.getTarget()).accept(visitor).accept(writer);
        }
    }

    private void deserializeMembers(Collection<MemberShape> members) {
        int index = -1;
        for (MemberShape member : members) {
            index++;
            var target = model.expectShape(member.getTarget());
            if (CodegenUtils.isEventStreamMember(model, member)) {
                continue;
            }
            writer.write("""
                    case $L:
                        kwargs[$S] = ${C|}
                    """,
                    index,
                    symbolProvider.toMemberName(member),
                    writer.consumer(
                            w -> target.accept(new MemberDeserializerGenerator(context, writer, member, "de"))));
        }
    }
}
