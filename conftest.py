# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
import sys
from pathlib import Path

# WHY: installing the clients would make uv enforce their smithy-* pins on the whole workspace.
sys.path[:0] = [
    str(p) for p in sorted(Path(__file__).parent.glob("codegen-output/*/src"))
]
