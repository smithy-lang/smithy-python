## Smithy Python Protocol Test

This package generates and runs [protocol tests
](https://smithy.io/2.0/additional-specs/http-protocol-compliance-tests.html)
for all supported protocols. Protocol tests are defined in the Smithy model itself
using traits, and are generated along with the client. These test the actual
functionality of the generated client and protocol implementation using expected
inputs and outputs. The Python generator writes them.

For AWS protocols, these tests are defined [here
](https://github.com/awslabs/smithy/tree/main/smithy-aws-protocol-tests).

To run these tests, run `make generate-protocol-tests test-protocols` from the repository root, ensuring that
you have a [Python virtual environment](https://docs.python.org/3/library/venv.html)
active.

### When should I change this package?

This package should only be changed when support for a new protocol is initially
introduced.

### How can I add new protocol tests to an exiting protocol?

To add new protocol tests, the source protocol test package must be updated. For
example, AWS protocol tests must be defined in the [smithy-aws-protocol-tests
](https://github.com/awslabs/smithy/tree/main/smithy-aws-protocol-tests) package.
After a new test case is added to the Smithy model, publish the change locally by
running `./gradlew build publishToMavenLocal`. Make sure that the `smithy` version in
`codegen/gradle/libs.versions.toml` matches the version of the protocol test package you are building.

### How can I add protocol tests for a new protocol?

First, add a dependency on the package that contains the tests for the protocol. For
AWS protocols, that already exists. Next, add a new [projection
](https://smithy.io/2.0/guides/building-models/build-config.html#projections)
in `smithy-build.json` for each service that has tests for the protocol. For example:

```json
{
    "version": "1.0",
    "projections": {
        "rest-json-1": {
            "transforms": [{
                "name": "includeServices",
                "args": {
                    "services": ["aws.protocoltests.restjson#RestJson"]
                }
            }],
            "plugins": {
                "run::python-client": {
                    "command": [
                        "smithy-python", "generate", "client",
                        "--service", "aws.protocoltests.restjson#RestJson",
                        "--package", "restjson",
                        "--package-version", "0.0.1"
                    ]
                }
            }
        },
        "my-new-protocol": {
            "transforms": [{
                "name": "includeServices",
                "args": {
                    "services": ["com.example#MyNewProtocolTestService"]
                }
            }],
            "plugins": {
                "run::python-client": {
                    "command": [
                        "smithy-python", "generate", "client",
                        "--service", "com.example#MyNewProtocolTestService",
                        "--package", "mynewprotocol",
                        "--package-version", "0.0.1"
                    ]
                }
            }
        }
    }
}
```

The `run::python-client` plugin runs the Python generator on the projection.
`make codegen-java-python-diff` builds the Java generator with the settings of
that plugin's command. See `designs/codegen/snapshots.md`.
