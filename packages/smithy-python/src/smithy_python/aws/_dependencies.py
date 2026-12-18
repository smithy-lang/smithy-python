# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Runtime dependencies of generated AWS clients."""

from __future__ import annotations

from typing import Final

from .. import dependencies as _dependencies

SMITHY_AWS_CORE: Final = _dependencies.SMITHY_AWS_CORE
"""Compatible smithy-aws-core runtime for generated AWS clients."""
