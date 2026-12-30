# Python Codegen Snapshots

The Smithy build runs the Python generator on the protocol-test projections.
`codegen-output` holds its output, and the tests and checks below use it.
`codegen-output-diff` holds, at `<path>.diff`, the unified diff hunks from the
Java generator's file at the same path to the Python file in `codegen-output`,
without the `---`/`+++` header. A file without a difference has no diff. The
Java generator's output is built into `codegen-output-java`, which git ignores,
and only by `make codegen-java-python-diff`. No CI target builds it.

## Models

`codegen/protocol-test/smithy-build.json` declares the projections. Each selects
one service and removes unused shapes. The protocol test services come from the
Smithy protocol test packages. The handwritten models in
`codegen/protocol-test/model` are combined where one service can express them:

| Model | Service | Why it is separate |
| --- | --- | --- |
| `features` | `example.features#FieldNotes` (rpcv2Cbor) | Endpoint rules, auth schemes, checksums, compression, waiters, paginators, smoke tests, event streams, renames, enums, and unions. |
| `my-handwritten-json-model` | `smithy.python.tests.handwritten.json#MyHandwrittenJsonModel` (rpcv2Json) | Its protocol, and documents, which rpcv2Cbor doesn't allow. |
| `partitioned` | `example.partitioned#PartitionedTypes` (rpcv2Cbor) | 260 structures that split schemas and model stubs into partitions, with a recursive pair. |

The `features` projections compile the endpoint ruleset into a BDD, which
Python client generation requires.

## Generators

Each projection runs a `run` plugin:

* `run::python-client`, which runs `smithy-python generate client`;
* for `features-types` only, `run::python-types`, which runs
  `smithy-python generate types`. It shows a package without a client.

Smithy sends the projection's JSON AST to the `run` plugin's standard input. The
JSON AST is a build output and isn't checked in. The `smithy-python` command
comes from the workspace's `.venv`.

The default build needs the Smithy jars only, to load the models and apply the
transforms. It compiles no code from `codegen/core`, `codegen/aws` or
`codegen/plugins`.

`make codegen-java-python-diff` builds with `-PjavaCodegen`, which adds those
projects to the build and swaps each `run` plugin for the Java plugin that takes
the same settings: `python-client-codegen` for `run::python-client`, and
`python-type-codegen` with `generateInputsAndOutputs` for `run::python-types`.
The build writes to `codegen/protocol-test/build/smithyprojections-java`.

## Generation and checks

`make generate-protocol-tests` runs the build, copies the Python output to
`codegen-output`, and formats it with Ruff. `scripts/codegen-output/diffs.py
manifests` then updates the manifests to the formatted files. The target fails
if `codegen-output` differs from the committed files.

`make codegen-java-python-diff` builds the Java output, copies and formats it in
`codegen-output-java` with the same Ruff commands, and rewrites the diffs in
`codegen-output-diff` with `scripts/codegen-output/diffs.py diff`. Run
`make generate-protocol-tests` first, so the diffs are against the current
`codegen-output`. Nothing checks that the diffs are current, since CI doesn't
build the Java output.

`make test-integration` runs the generator and everything that checks or runs
its output, each once:

* `make generate-protocol-tests`, which fails if `codegen-output` is stale;
* `make check-codegen-output`, which checks strict Pyright over
  `codegen-output`, its `tests/_typecheck.py` fixtures included;
* `make test-protocols`, which installs each package in `codegen-output` and
  runs its generated tests: the client protocol vectors, sent through the sync
  and async clients, model conformance, and endpoint tests. Vectors that a
  protocol skips by ID or tag are expected failures;
* `make test-codegen-output`, which runs the tests in
  `scripts/codegen-output/tests` against `codegen-output` and the projections'
  JSON ASTs:
  * the `features-types` package's files, lazy model exports, stubs, schema IDs,
    traits, member order, and partition facades;
  * client features of the `features` client through fake transports;
  * the generated smoke tests of the `features` client, which need a test
    harness for their `smoke_client` fixture.

Generated files must not be edited directly. Update a model, a projection, or a
generator, then regenerate.
