#  Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
#  SPDX-License-Identifier: Apache-2.0

from .sigv4 import SigV4AuthScheme
from .sigv4a import SigV4aAuthScheme

__all__ = ("SigV4AuthScheme", "SigV4aAuthScheme")
