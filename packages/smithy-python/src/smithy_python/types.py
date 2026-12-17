# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Generation of complete standalone types packages."""

from __future__ import annotations

from . import _docs, _package
from . import generation as _generation
from . import models as _models
from . import schemas as _schemas

__all__ = ["TypesGenerator"]


class TypesGenerator:
    """Generate a standalone package containing schemas and lazy models."""

    def generate(
        self, context: _generation.GenerationContext[_generation.TypesSettings]
    ) -> None:
        """Register every file and dependency in the generation context."""
        _schemas.SchemaGenerator().generate(context)
        _models.ModelGenerator().generate(context)
        package = context.settings.package
        service = context.selection.service
        title = _package.readme_title(service, package)
        description = context.settings.package_description or (
            f"Python types for {service.title}"
            if service is not None
            else f"Python types for {package}"
        )
        documentation = (
            _models._documentation(  # pyright: ignore[reportPrivateUsage]
                service, _docs.documentation_is_html(service)
            )
            if service is not None
            else None
        )
        _package.write_package(
            context,
            title=title,
            description=description,
            readme=_package.default_readme(title, description, documentation),
        )
