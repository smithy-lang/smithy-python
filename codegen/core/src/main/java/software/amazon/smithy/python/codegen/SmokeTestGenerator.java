/*
 * Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
 * SPDX-License-Identifier: Apache-2.0
 */
package software.amazon.smithy.python.codegen;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import software.amazon.smithy.codegen.core.Symbol;
import software.amazon.smithy.model.knowledge.TopDownIndex;
import software.amazon.smithy.model.node.Node;
import software.amazon.smithy.model.node.ObjectNode;
import software.amazon.smithy.model.shapes.OperationShape;
import software.amazon.smithy.model.shapes.ServiceShape;
import software.amazon.smithy.model.shapes.StructureShape;
import software.amazon.smithy.python.codegen.integrations.PythonIntegration;
import software.amazon.smithy.python.codegen.integrations.SmokeTestConfig;
import software.amazon.smithy.python.codegen.writer.PythonWriter;
import software.amazon.smithy.smoketests.traits.SmokeTestCase;
import software.amazon.smithy.smoketests.traits.SmokeTestsTrait;
import software.amazon.smithy.utils.CaseUtils;
import software.amazon.smithy.utils.SmithyInternalApi;

/**
 * Generates {@code tests/smoke/test_smoke.py} from the {@code smithy.test#smokeTests} cases
 * of a service's operations.
 *
 * <p>Each case becomes a test that takes a {@code smoke_client} fixture, which the test
 * harness provides. The fixture is called with the case's config fields and returns an
 * async client, so the harness decides how clients are built and closed.
 */
@SmithyInternalApi
public final class SmokeTestGenerator implements Runnable {

    private final GenerationContext context;
    private final ServiceShape service;

    /**
     * @param context The generation context.
     */
    public SmokeTestGenerator(GenerationContext context) {
        this.context = context;
        this.service = context.settings().service(context.model());
    }

    @Override
    public void run() {
        var operations = TopDownIndex.of(context.model())
                .getContainedOperations(service)
                .stream()
                .filter(operation -> operation.hasTrait(SmokeTestsTrait.class))
                .toList();
        if (operations.isEmpty()) {
            return;
        }
        context.writerDelegator().useFileWriter("./tests/smoke/test_smoke.py", "tests.smoke.test_smoke", writer -> {
            writer.addDependency(SmithyPythonDependency.PYTEST);
            writer.addDependency(SmithyPythonDependency.PYTEST_ASYNCIO);
            writer.addStdlibImport("collections.abc", "Awaitable");
            writer.addStdlibImport("collections.abc", "Callable");
            writer.addStdlibImport("typing", "TypeAlias");
            writer.write("""
                    # Smoke tests from the smokeTests traits of $L.

                    SmokeClient: TypeAlias = Callable[..., Awaitable[$T]]
                    """,
                    service.getId(),
                    context.symbolProvider().toSymbol(service));
            for (OperationShape operation : operations) {
                for (SmokeTestCase testCase : operation.expectTrait(SmokeTestsTrait.class).getTestCases()) {
                    writeTest(writer, operation, testCase);
                }
            }
        });
        context.writerDelegator().useFileWriter("./tests/smoke/__init__.py", "tests.smoke", writer -> {});
    }

    private void writeTest(PythonWriter writer, OperationShape operation, SmokeTestCase testCase) {
        var config = config(testCase);
        var inputShape = context.model().expectShape(operation.getInputShape(), StructureShape.class);
        var params = testCase.getParams().orElse(ObjectNode.objectNode());
        writer.pushState();
        writer.putContext("skip", config.skips().isEmpty() ? null : String.join("; ", config.skips()));
        writer.putContext("hasParams", !params.isEmpty());
        var modeledError = modeledError(testCase);
        writer.putContext("modeledFailure", modeledError.isPresent());
        writer.putContext("callFailure", testCase.getExpectation().isFailure() && modeledError.isEmpty());
        writer.putContext("success", !testCase.getExpectation().isFailure());
        if (!config.skips().isEmpty()) {
            writer.addImport(SmithyPythonDependency.PYTEST.packageName(), "mark");
        }
        if (testCase.getExpectation().isFailure()) {
            writer.addImport(SmithyPythonDependency.PYTEST.packageName(), "raises");
        }
        writer.write("""


                ${?skip}
                @mark.skip(reason=${skip:S})
                ${/skip}
                async def test_$L(smoke_client: SmokeClient) -> None:
                    client = await smoke_client(${C|})
                    ${?modeledFailure}
                    with raises($T):
                        ${C|}
                    ${/modeledFailure}
                    ${?callFailure}
                    # A client-side error, such as missing credentials, doesn't count.
                    with raises($T) as error:
                        ${C|}
                    assert error.value.response_metadata.http_status_code is not None
                    ${/callFailure}
                    ${?success}
                    ${C|}
                    ${/success}
                """,
                CaseUtils.toSnakeCase(testCase.getId()),
                writer.consumer(w -> writeConfig(w, config.fields())),
                modeledError.orElse(RuntimeTypes.CALL_ERROR),
                writer.consumer(w -> writeCall(w, operation, inputShape, params)),
                RuntimeTypes.CALL_ERROR,
                writer.consumer(w -> writeCall(w, operation, inputShape, params)),
                writer.consumer(w -> writeCall(w, operation, inputShape, params)));
        writer.popState();
    }

    private void writeCall(
            PythonWriter writer,
            OperationShape operation,
            StructureShape inputShape,
            ObjectNode params
    ) {
        var method = context.symbolProvider()
                .toSymbol(operation)
                .expectProperty(SymbolProperties.OPERATION_METHOD)
                .getName();
        if (params.isEmpty()) {
            writer.write("await client.$L()", method);
            return;
        }
        writer.write("""
                await client.$L(
                    ${C|}
                )""",
                method,
                writer.consumer(w -> new ValueNodeVisitor(context, w, inputShape).writeKeywordArguments(params)));
    }

    private Optional<Symbol> modeledError(SmokeTestCase testCase) {
        return testCase.getExpectation()
                .getFailure()
                .flatMap(failure -> failure.getErrorId())
                .map(id -> context.symbolProvider().toSymbol(context.model().expectShape(id)));
    }

    private SmokeTestConfig config(SmokeTestCase testCase) {
        for (PythonIntegration integration : context.integrations()) {
            Optional<SmokeTestConfig> config = integration.getSmokeTestConfig(context, testCase);
            if (config.isPresent()) {
                return config.get();
            }
        }
        var skips = new ArrayList<String>();
        if (testCase.getVendorParams().map(params -> !params.isEmpty()).orElse(false)) {
            skips.add("No integration reads the vendor params "
                    + testCase.getVendorParamsShape().map(Object::toString).orElse(""));
        }
        return new SmokeTestConfig(Map.of(), List.copyOf(skips));
    }

    private static void writeConfig(PythonWriter writer, Map<String, Node> fields) {
        var first = true;
        for (var entry : fields.entrySet()) {
            if (!first) {
                writer.writeInline(", ");
            }
            first = false;
            writer.writeInline("$L=$L", entry.getKey(), literal(writer, entry.getValue()));
        }
    }

    private static String literal(PythonWriter writer, Node value) {
        if (value.isBooleanNode()) {
            return value.expectBooleanNode().getValue() ? "True" : "False";
        }
        if (value.isNumberNode()) {
            return value.expectNumberNode().getValue().toString();
        }
        return writer.format("$S", value.expectStringNode().getValue());
    }
}
