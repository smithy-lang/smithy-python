# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[3]

sys.path.insert(0, str(_ROOT / "scripts" / "codegen-output-py"))
# Tests that import a generated client statically need its package on the path.
sys.path.insert(0, str(_ROOT / "codegen-output-python" / "rest-json-1" / "src"))
