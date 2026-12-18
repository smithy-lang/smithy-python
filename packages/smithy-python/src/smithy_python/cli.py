# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Command-line interface for the Smithy Python code generator."""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO, Final

from . import __version__
from . import aws as _aws
from . import clients as _clients
from . import dependencies as _dependencies
from . import exceptions as _exceptions
from . import files as _files
from . import generation as _generation
from . import integrations as _integrations
from . import model as _model
from . import models as _models
from . import selection as _selection
from . import symbols as _symbols
from . import types as _types
from .environment import PluginEnvironment
from .exceptions import CodegenError, InvalidInvocationError
from .model import load_model
from .selection import select_shapes

__all__ = ["main"]

_PACKAGE_VERSION: Final = re.compile(
    r"v?[0-9]+(?:\.[0-9]+)*"
    r"(?:(?:a|b|rc)[0-9]+)?"
    r"(?:\.post[0-9]+)?"
    r"(?:\.dev[0-9]+)?"
    r"(?:\+[a-z0-9]+(?:[._-][a-z0-9]+)*)?",
    re.IGNORECASE,
)


def main(
    argv: Sequence[str] | None = None,
    *,
    environ: Mapping[str, str] | None = None,
    stdin: BinaryIO | None = None,
) -> int:
    """Run the CLI with the provided process inputs and return its exit code."""
    parser = _create_parser()

    try:
        args = parser.parse_args(argv)
    except SystemExit as error:
        return error.code if isinstance(error.code, int) else 1

    try:
        invocation = _resolve_invocation(args, environ=environ, stdin=stdin)
        model = load_model(invocation.model_source)
        if args.artifact == "types":
            selection = _generate_types(args, invocation.output_dir, model)
        else:
            selection = _generate_client(args, invocation.output_dir, model)
    except InvalidInvocationError as error:
        sys.stderr.write(f"smithy-python: error: {error}\n")
        return 2
    except (CodegenError, OSError) as error:
        sys.stderr.write(f"smithy-python: error: {error}\n")
        return 1

    if selection.excluded_count and selection.service is not None:
        sys.stderr.write(
            f"smithy-python: excluded {selection.excluded_count} eligible data shape(s) "
            f"outside the closure of service {selection.service.id}\n"
        )
    return 0


@dataclass(frozen=True, slots=True)
class _Invocation:
    model_source: bytes
    output_dir: Path


def _create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="smithy-python",
        description="Generate Python source from Smithy models.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    commands = parser.add_subparsers(required=True)
    generate = commands.add_parser("generate", help="Generate Python source")
    artifacts = generate.add_subparsers(dest="artifact", required=True)
    common = _common_artifact_options()
    client = artifacts.add_parser(
        "client", help="Generate a client package", parents=[common]
    )
    _add_package_options(client, "client")
    client.add_argument(
        "--protocol",
        metavar="SHAPE_ID",
        type=_protocol_id,
        help="Protocol trait to use when the service has more than one.",
    )
    types = artifacts.add_parser(
        "types", help="Generate a standalone types package", parents=[common]
    )
    _add_package_options(types, "types")
    types.add_argument(
        "--selector",
        type=_parse_selector,
        default=_selection.Selector.identity(),
        help="Smithy selector used to narrow generated declaration roots.",
    )
    types.add_argument(
        "--include-operation-io",
        dest="generate_inputs_and_outputs",
        action="store_true",
        help="Include operation input and output structures as generation roots.",
    )

    return parser


def _add_package_options(parser: argparse.ArgumentParser, artifact: str) -> None:
    parser.add_argument(
        "--package",
        required=True,
        help=(
            "Package name for the generated artifact. The distribution name "
            "uses it as given. The import name replaces dashes with underscores."
        ),
    )
    parser.add_argument(
        "--package-version",
        required=True,
        type=_package_version,
        help="Version for the generated package.",
    )
    parser.add_argument(
        "--package-description",
        help=f'Package description; defaults to "<package> {artifact} package".',
    )


def _common_artifact_options() -> argparse.ArgumentParser:
    """Build a parent parser with the options shared by every artifact."""
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument(
        "--service",
        metavar="SHAPE_ID",
        help="Absolute service shape ID; defaults to the sole non-mixin service.",
    )
    parser.add_argument(
        "--model",
        type=Path,
        help=(
            "The Smithy JSON AST model file to use for code generation. "
            "If not set, the model is read from standard input."
        ),
    )
    parser.add_argument(
        "--output",
        type=Path,
        help=(
            "Output directory for generated files. Defaults to the Smithy run "
            "plugin's output directory (SMITHY_PLUGIN_DIR) when invoked by Smithy."
        ),
    )
    return parser


def _resolve_invocation(
    args: argparse.Namespace,
    *,
    environ: Mapping[str, str] | None,
    stdin: BinaryIO | None,
) -> _Invocation:
    # PluginEnvironment falls back to os.environ, so the defaulting lives there.
    environment = PluginEnvironment.from_environ(environ)
    model_path: Path | None = args.model
    output_path: Path | None = args.output

    if (plugin_dir := environment.plugin_dir) is not None:
        if model_path is not None:
            raise InvalidInvocationError(
                "--model cannot be used with the Smithy run plugin"
            )
        if output_path is not None:
            raise InvalidInvocationError(
                "--output cannot be used with the Smithy run plugin"
            )
        output_dir = plugin_dir
    else:
        if output_path is None:
            raise InvalidInvocationError("Direct invocation requires --output")
        output_dir = output_path

    if model_path is not None:
        # A model that cannot be read is an I/O failure like any other, whether
        # the path is missing, a directory, or unreadable.
        try:
            model_source = model_path.read_bytes()
        except OSError as error:
            raise OSError(
                f"Cannot read model {model_path}: {error.strerror or error}"
            ) from error
    else:
        model_stream = sys.stdin.buffer if stdin is None else stdin
        if environment.plugin_dir is None and model_stream.isatty():
            raise InvalidInvocationError(
                "Direct invocation requires --model or a model piped to standard input"
            )
        model_source = model_stream.read()
    if not model_source:
        raise InvalidInvocationError("Expected a Smithy JSON AST model")

    return _Invocation(
        model_source=model_source,
        output_dir=output_dir,
    )


def _generate_types(
    args: argparse.Namespace,
    output_dir: Path,
    model: _model.Model,
) -> _selection.Selection:
    settings = _generation.TypesSettings(
        package=args.package,
        package_version=args.package_version,
        package_description=args.package_description,
        selector=args.selector,
        generate_inputs_and_outputs=args.generate_inputs_and_outputs,
    )
    selection = _selection.select_type_shapes(
        model,
        service_id=args.service,
        selector=settings.selector,
        generate_inputs_and_outputs=settings.generate_inputs_and_outputs,
    )
    try:
        symbols = _symbols.SymbolProvider(
            model,
            selection,
            package=settings.import_name,
            reserved_member_names=_models._model_reserved_member_names(  # pyright: ignore[reportPrivateUsage]
                model
            ),
        )
    except ValueError as error:
        raise InvalidInvocationError(str(error)) from error

    dependencies = _dependencies.DependencySet()
    context = _generation.GenerationContext(
        model=model,
        selection=selection,
        settings=settings,
        symbols=symbols,
        plan=_generation.GenerationPlan.from_selection(model, selection, symbols),
        dependencies=dependencies,
        files=_files.FileManifest(dependencies),
    )
    _types.TypesGenerator().generate(context)
    context.files.commit(output_dir)
    return selection


def _generate_client(
    args: argparse.Namespace,
    output_dir: Path,
    model: _model.Model,
) -> _selection.Selection:
    settings = _generation.ClientSettings(
        package=args.package,
        package_version=args.package_version,
        package_description=args.package_description,
        protocol=args.protocol,
    )
    integrations = (*_aws.AWS_INTEGRATIONS, *_integrations.load_integrations())
    try:
        plan = _clients.ClientPlan.from_model(
            model,
            settings,
            service_id=args.service,
            protocols=_aws.AWS_PROTOCOLS,
            integrations=integrations,
        )
    except ValueError as error:
        raise InvalidInvocationError(str(error)) from error
    generator = _clients.ClientGenerator(
        plan, protocols=_aws.AWS_PROTOCOLS, integrations=integrations
    )
    context = generator.context()
    generator.generate(context)
    context.files.commit(output_dir)
    # The excluded count describes the source model, not the normalized one.
    return select_shapes(model, service_id=args.service, require_service=True)


def _protocol_id(value: str) -> _model.ShapeId:
    try:
        shape_id = _model.ShapeId.from_string(value)
    except _exceptions.InvalidShapeIdError as error:
        raise argparse.ArgumentTypeError(str(error)) from error
    if shape_id.is_member:
        raise argparse.ArgumentTypeError(f"Expected a shape ID, not member {value!r}")
    return shape_id


def _parse_selector(value: str) -> _selection.Selector:
    try:
        return _selection.Selector.parse(value)
    except _exceptions.SelectorSyntaxError as error:
        raise argparse.ArgumentTypeError(str(error)) from error


def _package_version(value: str) -> str:
    if _PACKAGE_VERSION.fullmatch(value) is None:
        raise argparse.ArgumentTypeError(f"Invalid version: {value!r}")
    return value[1:] if value[:1].lower() == "v" else value
