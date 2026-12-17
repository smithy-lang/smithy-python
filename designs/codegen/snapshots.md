# Python Codegen Snapshots

The Java and Python generators run in the same Smithy build on the same
projections. `codegen-output` holds the Java output. `codegen-output-py` holds,
at `<path>.diff`, the unified diff hunks from the `codegen-output` file at the
same path to the Python output file, without the `---`/`+++` header. A file
without a difference has no diff. The full Python output is copied to
`codegen-output-python`, which git ignores.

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

Each projection runs a Java plugin and a `run` plugin with the same settings:

* `python-client-codegen` and `run::python-client`, which runs
  `smithy-python generate client`;
* for `features-types` only, `python-type-codegen` and `run::python-types`, which
  runs `smithy-python generate types`. It shows a package without a client.

Smithy sends the projection's JSON AST to the `run` plugin's standard input. The
JSON AST is a build output and isn't checked in. The `smithy-python` command
comes from the workspace's `.venv`.

## Generation and checks

`make generate-protocol-tests` runs the build, copies the Java output to
`codegen-output` and the Python output to `codegen-output-python`, and formats
both with the same Ruff commands. `scripts/codegen-output-py/diffs.py` then
rewrites the diffs in `codegen-output-py`. The target fails if `codegen-output`
or `codegen-output-py` differs from the committed files.

After `make generate-protocol-tests`:

* `make check-codegen-output-py` fails if a recorded diff is missing, stale, or
  obsolete, and checks strict Pyright over the Python output.
* `make test-codegen-output-py` runs the tests in
  `scripts/codegen-output-py/tests` against the Python output and the
  projections' JSON ASTs:
  * the `features-types` package's files, lazy model exports, stubs, schema IDs,
    traits, member order, and partition facades;
  * the client protocol vectors of each model, sent through the sync and async
    clients. Vectors that the Java clients also fail are expected failures;
  * client features of the `features` client through fake transports, compared
    with the Java client where both generate the same feature;
  * the generated endpoint and smoke tests of the `features` client.

Generated files must not be edited directly. Update a model, a projection, or a
generator, then regenerate.
