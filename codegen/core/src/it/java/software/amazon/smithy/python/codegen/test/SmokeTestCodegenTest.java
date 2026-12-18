/*
 * Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
 * SPDX-License-Identifier: Apache-2.0
 */
package software.amazon.smithy.python.codegen.test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.concurrent.TimeUnit;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import software.amazon.smithy.build.FileManifest;
import software.amazon.smithy.build.PluginContext;
import software.amazon.smithy.model.Model;
import software.amazon.smithy.model.node.ObjectNode;
import software.amazon.smithy.python.codegen.PythonClientCodegenPlugin;

/**
 * Generates the smoke tests of a small client, type checks them, and runs them against a
 * mocked transport, offline.
 */
public class SmokeTestCodegenTest {

    private static final String MODEL = """
            $version: "2.0"
            namespace example.smoke
            use aws.protocols#restJson1
            use smithy.test#smokeTests
            @restJson1
            service Smoke { version: "1", operations: [ListThings, GetThing] }
            @readonly
            @http(method: "GET", uri: "/things")
            @smokeTests([
                { id: "ListThingsSuccess", expect: { success: {} } }
                {
                    id: "ListThingsWithVendorParams"
                    vendorParams: { color: "blue" }
                    vendorParamsShape: VendorParams
                    expect: { success: {} }
                }
            ])
            operation ListThings {
                output := { names: Names }
            }
            @readonly
            @http(method: "GET", uri: "/things/{id}")
            @smokeTests([
                {
                    id: "GetThingNotFound"
                    params: { id: "missing" }
                    expect: { failure: { errorId: NotFound } }
                }
                { id: "GetThingFailure", params: { id: "bad" }, expect: { failure: {} } }
            ])
            operation GetThing {
                input := {
                    @required
                    @httpLabel
                    id: String
                }
                errors: [NotFound]
            }
            list Names { member: String }
            structure VendorParams { color: String }
            @error("client")
            @httpError(404)
            structure NotFound {}
            """;

    private static final String CONFTEST = """
            from collections.abc import AsyncIterator, Awaitable, Callable
            from contextlib import AsyncExitStack
            from typing import Any

            import pytest
            from smithy_core.retries import SimpleRetryStrategy
            from smithy_test.aio import mock_async

            from smoke.aio.client import AsyncSmoke
            from smoke.aio.config import AsyncConfig

            RESPONSES: dict[str, tuple[int, dict[str, str]]] = {
                "test_get_thing_not_found": (404, {"X-Amzn-Errortype": "NotFound"}),
                "test_get_thing_failure": (500, {}),
            }


            @pytest.fixture
            async def smoke_client(
                request: pytest.FixtureRequest,
            ) -> AsyncIterator[Callable[..., Awaitable[AsyncSmoke]]]:
                status, headers = RESPONSES.get(request.node.name, (200, {}))
                async with AsyncExitStack() as stack:

                    async def make(**fields: Any) -> AsyncSmoke:
                        config = AsyncConfig(
                            endpoint_uri="https://example.com",
                            retry_strategy=SimpleRetryStrategy(max_attempts=1),
                            **fields,
                        )
                        client = await stack.enter_async_context(AsyncSmoke(config=config))
                        controller = await mock_async(client)
                        controller.expect_request().respond_with(status, headers, "{}")
                        return client

                    yield make
            """;

    @Test
    public void generatesSmokeTests(@TempDir Path tempDir) throws Exception {
        generate(loadModel(), tempDir);
        var tests = Files.readString(tempDir.resolve("tests/smoke/test_smoke.py"));
        assertTrue(tests.contains("SmokeClient: TypeAlias = Callable[..., Awaitable[AsyncSmoke]]")
                && tests.contains("async def test_list_things_success(smoke_client: SmokeClient) -> None:")
                && tests.contains("    await client.list_things()\n")
                && tests.contains("@mark.skip(reason=")
                && tests.contains("No integration reads the vendor params example.smoke#VendorParams")
                && tests.contains("    with raises(NotFound):\n")
                && tests.contains("    with raises(CallError) as error:\n")
                && tests.contains("    assert error.value.response_metadata.http_status_code is not None\n")
                && tests.contains("id=\"missing\""), tests);

        Files.writeString(tempDir.resolve("tests/smoke/conftest.py"), CONFTEST);
        assertSucceeds(tempDir, "python3", "-m", "pyright", "tests/smoke/test_smoke.py");
        assertSucceeds(tempDir,
                "python3",
                "-m",
                "pytest",
                "tests/smoke",
                "-p",
                "no:cacheprovider",
                "-o",
                "asyncio_mode=auto",
                "-o",
                "pythonpath=src");
    }

    private static Model loadModel() {
        var loader = SmokeTestCodegenTest.class.getClassLoader();
        return Model.assembler(loader)
                .discoverModels(loader)
                .addUnparsedModel("smoke.smithy", MODEL)
                .assemble()
                .unwrap();
    }

    private static void generate(Model model, Path directory) {
        var context = PluginContext.builder()
                .fileManifest(FileManifest.create(directory))
                .settings(ObjectNode.builder()
                        .withMember("service", "example.smoke#Smoke")
                        .withMember("module", "smoke")
                        .withMember("moduleVersion", "0.0.1")
                        .build())
                .model(model)
                .build();
        new PythonClientCodegenPlugin().execute(context);
    }

    private static void assertSucceeds(Path directory, String... command) throws Exception {
        var process = new ProcessBuilder(command)
                .directory(directory.toFile())
                .redirectErrorStream(true)
                .start();
        var output = new String(process.getInputStream().readAllBytes(), StandardCharsets.UTF_8);
        assertTrue(process.waitFor(300, TimeUnit.SECONDS), String.join(" ", command) + " timed out");
        System.out.println(output);
        assertEquals(0, process.exitValue(), output);
    }
}
