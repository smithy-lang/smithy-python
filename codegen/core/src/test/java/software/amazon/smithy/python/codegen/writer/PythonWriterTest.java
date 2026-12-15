/*
 * Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
 * SPDX-License-Identifier: Apache-2.0
 */
package software.amazon.smithy.python.codegen.writer;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

import org.junit.jupiter.api.Test;
import software.amazon.smithy.aws.traits.ServiceTrait;
import software.amazon.smithy.codegen.core.Symbol;
import software.amazon.smithy.model.Model;
import software.amazon.smithy.model.shapes.ServiceShape;
import software.amazon.smithy.model.shapes.ShapeId;
import software.amazon.smithy.python.codegen.GenerationContext;
import software.amazon.smithy.python.codegen.PythonSettings;

public class PythonWriterTest {

    private static final String CURRENT_PACKAGE = "aws_sdk_example.models";

    @Test
    public void testFrameworkSymbolCollidingWithLocalIsAliased() {
        PythonWriter writer = createWriter(CURRENT_PACKAGE);
        Symbol framework = frameworkSymbol("smithy_core.documents", "Document");
        Symbol local = generatedSymbol(CURRENT_PACKAGE, "Document");
        writer.addLocallyDefinedSymbol(local);

        writer.write("value: $T", framework);
        String out = writer.toString();

        assertTrue(normalize(out).contains("from smithy_core.documents import Document as _Document"));
        assertTrue(out.contains("value: _Document"));
    }

    @Test
    public void testTwoFrameworkSymbolsWithSameSimpleNameGetModuleAliases() {
        PythonWriter writer = createWriter("aws_sdk_example.auth");
        Symbol a = frameworkSymbol("smithy_core.auth", "AuthOption");
        Symbol b = frameworkSymbol("smithy_core.interfaces.auth", "AuthOption");

        writer.write("x: $T", a);
        writer.write("y: $T", b);
        String out = writer.toString();
        String normalized = normalize(out);

        assertTrue(normalized.contains(
                "from smithy_core.auth import AuthOption as _smithy_core_auth_AuthOption"));
        assertTrue(normalized.contains(
                "from smithy_core.interfaces.auth import "
                        + "AuthOption as _smithy_core_interfaces_auth_AuthOption"));
        assertTrue(out.contains("x: _smithy_core_auth_AuthOption"));
        assertTrue(out.contains("y: _smithy_core_interfaces_auth_AuthOption"));
    }

    @Test
    public void testCrossFileGeneratedSymbolCollidingWithFrameworkImportIsAliased() {
        PythonWriter writer = createWriter("aws_sdk_example.config");
        Symbol framework = frameworkSymbol("smithy_core.aio.interfaces", "EndpointResolver");
        Symbol crossFileGenerated = generatedSymbol("aws_sdk_example.models", "EndpointResolver");

        writer.write("x: $T", framework);
        writer.write("y: $T", crossFileGenerated);
        String out = writer.toString();
        String normalized = normalize(out);

        assertTrue(normalized.contains(
                "from smithy_core.aio.interfaces import "
                        + "EndpointResolver as _smithy_core_aio_interfaces_EndpointResolver"));
        assertTrue(normalized.contains(
                "from .models import EndpointResolver as _aws_sdk_example_models_EndpointResolver"));
    }

    @Test
    public void testSymbolDefinedInCurrentWriterFileIsNotRegistered() {
        PythonWriter writer = createWriter(CURRENT_PACKAGE);
        Symbol selfReference = generatedSymbol(CURRENT_PACKAGE, "MyStruct");
        writer.addLocallyDefinedSymbol(selfReference);

        writer.write("value: $T", selfReference);
        String out = writer.toString();

        assertFalse(out.contains("import MyStruct"));
        assertFalse(out.contains("_MyStruct"));
        assertTrue(out.contains("value: MyStruct"));
    }

    @Test
    public void testTypeExpressionUsesTheAliasOfAReferencedSymbol() {
        PythonWriter writer = createWriter("aws_sdk_example._private.models_0");
        Symbol stdlib = frameworkSymbol("collections.abc", "Mapping");
        Symbol model = generatedSymbol("aws_sdk_example.models", "Mapping");
        Symbol list = Symbol.builder().name("list[Mapping]").addReference(model).build();

        writer.write("x: $T[str, str]", stdlib);
        writer.write("y: $T", list);
        String out = writer.toString();
        String normalized = normalize(out);

        assertTrue(normalized.contains(
                "from collections.abc import Mapping as _collections_abc_Mapping"));
        assertTrue(normalized.contains("Mapping as _aws_sdk_example_models_Mapping"));
        assertTrue(out.contains("x: _collections_abc_Mapping[str, str]"));
        assertTrue(out.contains("y: list[_aws_sdk_example_models_Mapping]"), out);
    }

    @Test
    public void testNestedTypeExpressionUsesTheAliasOfAReferencedSymbol() {
        PythonWriter writer = createWriter(CURRENT_PACKAGE);
        writer.addLocallyDefinedSymbol(generatedSymbol(CURRENT_PACKAGE, "Document"));
        Symbol framework = frameworkSymbol("smithy_core.documents", "Document");
        Symbol str = Symbol.builder().name("str").build();
        Symbol map = Symbol.builder()
                .name("dict[str, Document]")
                .addReference(framework)
                .build();
        Symbol list = Symbol.builder()
                .name("list[dict[str, Document] | None]")
                .addReference(map)
                .addReference(str)
                .build();

        writer.write("value: $T", list);
        String out = writer.toString();

        assertTrue(normalize(out).contains("from smithy_core.documents import Document as _Document"));
        assertTrue(out.contains("value: list[dict[str, _Document] | None]"), out);
    }

    @Test
    public void testWriteDocsKeepsTripleQuotesInsideDocstring() {
        // S3 documents QuoteEscapeCharacter with the example """ a , b """, which
        // must not close the generated docstring early.
        PythonWriter writer = createWriter(CURRENT_PACKAGE);
        writer.writeDocs("<p>The value <code>\"\"\" a , b \"\"\"</code> is parsed.</p>", createAwsContext());
        String out = writer.toString();

        assertEquals("\"\"\"The value `\\\"\\\"\\\" a , b \\\"\\\"\\\"` is parsed.\"\"\"",
                out.substring(out.indexOf("\"\"\"")).trim());
    }

    @Test
    public void testWriteDocsKeepsBackslashesAndDollarSignsLiteral() {
        // Storage Gateway documents `DOMAIN\User1` and WorkSpaces `D:\Users\%USERNAME%\`.
        // Written as they are, `\U` opens a Unicode escape that does not compile, and
        // the backslash before the closing backtick is not a Markdown escape to drop.
        // Every backslash is doubled so that it decodes to itself; `$` is written once.
        PythonWriter writer = createWriter(CURRENT_PACKAGE);
        writer.writeDocs("<p>Use <code>DOMAIN\\User1</code> in <code>D:\\Users\\%USERNAME%\\</code>"
                + " for <code>$LATEST</code>.</p>", createAwsContext());
        String out = writer.toString();

        assertEquals("\"\"\"Use `DOMAIN\\\\User1` in `D:\\\\Users\\\\%USERNAME%\\\\` for `$LATEST`.\"\"\"",
                out.substring(out.indexOf("\"\"\"")).trim());
    }

    @Test
    public void testParameterDocsPutTheLeadParagraphOnTheFirstLine() {
        // Signature help shows only the first physical line of an Args entry, so the
        // opening paragraph is not wrapped. Nothing after it is dropped or reflowed.
        PythonWriter writer = createWriter(CURRENT_PACKAGE);
        writer.writeParameterDocs("duration_seconds",
                "<p>The duration, in seconds, of the role session. The value specified can range from"
                        + " 900 seconds (15 minutes) up to the maximum session duration set for the role.</p>"
                        + "<note><p>Role chaining limits your session to one hour, which costs $5.</p></note>"
                        + "<pre><code>duration_seconds = 900\nprint(duration_seconds)</code></pre>"
                        + "<p>The default is one hour.</p>",
                createAwsContext());
        String out = writer.toString();

        assertEquals("""
                duration_seconds: The duration, in seconds, of the role session. The value specified can \
                range from 900 seconds (15 minutes) up to the maximum session duration set for the role.

                    Note:
                        Role chaining limits your session to one hour, which costs $5.

                        duration_seconds = 900
                        print(duration_seconds)

                    The default is one hour.
                """, out.substring(out.indexOf("duration_seconds:")));
    }

    private static GenerationContext createAwsContext() {
        GenerationContext context = mock(GenerationContext.class);
        Model model = mock(Model.class);
        PythonSettings settings = mock(PythonSettings.class);
        ShapeId serviceId = ShapeId.from("test.service#TestService");
        ServiceShape serviceShape = mock(ServiceShape.class);

        when(context.model()).thenReturn(model);
        when(context.settings()).thenReturn(settings);
        when(settings.service()).thenReturn(serviceId);
        when(model.expectShape(serviceId)).thenReturn(serviceShape);
        when(serviceShape.hasTrait(ServiceTrait.class)).thenReturn(true);
        return context;
    }

    private static PythonWriter createWriter(String fullPackageName) {
        PythonSettings settings = mock(PythonSettings.class);
        when(settings.moduleName()).thenReturn(fullPackageName.split("\\.")[0]);
        return new PythonWriter(settings, fullPackageName);
    }

    private static Symbol frameworkSymbol(String namespace, String name) {
        return Symbol.builder().name(name).namespace(namespace, ".").build();
    }

    private static Symbol generatedSymbol(String namespace, String name) {
        return Symbol.builder()
                .name(name)
                .namespace(namespace, ".")
                .definitionFile("./src/" + namespace.replace('.', '/') + ".py")
                .build();
    }

    /**
     * Collapses multi-line import blocks emitted by
     * {@link ImportDeclarations#formatMultiLineImport} into a single-line form so
     * {@code contains()} assertions stay stable regardless of whether the rendered
     * import exceeded {@code MAX_PREFERRED_LINE_LENGTH}.
     */
    private static String normalize(String output) {
        return output.replaceAll("\\(\\s+", "")
                .replaceAll(",\\s*\\)", "")
                .replaceAll("\\s+", " ");
    }
}
