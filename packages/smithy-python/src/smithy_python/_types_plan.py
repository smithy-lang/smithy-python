# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Planning standalone types without allocating writers or requiring a service."""

from __future__ import annotations

from dataclasses import dataclass

from . import models
from .exceptions import InvalidInvocationError
from .files import FileManifest, GeneratedFiles
from .generation import GenerationContext, GenerationPlan, TypesSettings
from .model import Model
from .selection import Selection, select_type_shapes
from .symbols import SymbolProvider
from .types import TypesGenerator


@dataclass(frozen=True, slots=True)
class TypesPlan:
    """A reusable selection and its derived names, declarations and schemas."""

    model: Model
    settings: TypesSettings
    selection: Selection
    symbols: SymbolProvider
    plan: GenerationPlan

    @classmethod
    def from_model(
        cls, model: Model, settings: TypesSettings, *, service_id: str | None = None
    ) -> TypesPlan:
        """Scope declarations to a service only when requested."""
        selection = select_type_shapes(
            model,
            service_id=service_id,
            selector=settings.selector,
            generate_inputs_and_outputs=settings.generate_inputs_and_outputs,
        )
        try:
            symbols = SymbolProvider(
                model,
                selection,
                package=settings.import_name,
                reserved_member_names=models._model_reserved_member_names(  # pyright: ignore[reportPrivateUsage]
                    model
                ),
            )
        except ValueError as error:
            raise InvalidInvocationError(str(error)) from error
        plan = GenerationPlan.from_selection(model, selection, symbols)
        return cls(model, settings, selection, symbols, plan)

    def context(self) -> GenerationContext[TypesSettings]:
        """Allocate independent writers and dependencies for one render."""
        files = FileManifest(package=self.settings.import_name)
        return GenerationContext(
            model=self.model,
            selection=self.selection,
            settings=self.settings,
            symbols=self.symbols,
            plan=self.plan,
            dependencies=files.dependencies,
            files=files,
        )

    def render(self) -> GeneratedFiles:
        """Generate an independent snapshot of the types package in memory."""
        context = self.context()
        TypesGenerator().generate(context)
        return context.files.render()
