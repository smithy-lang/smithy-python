# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""A Griffe extension that adapts our source code for the API reference.

`QuietAttributes` drops details of attributes that don't help a reader.
"""

from typing import Any

from griffe import Attribute, Class, Extension, Object


class QuietAttributes(Extension):
    """Hide where attributes are set, and values that only repeat a parameter."""

    _LABELS = ("class-attribute", "instance-attribute", "module-attribute")

    def on_object(self, *, obj: Object, **kwargs: Any) -> None:
        """Adapt the object if it's an attribute."""
        if not isinstance(obj, Attribute):
            return
        if isinstance(obj.parent, Class) and _set_in_method(obj, obj.parent):
            obj.value = None
        obj.labels.difference_update(self._LABELS)


def _set_in_method(attribute: Attribute, cls: Class) -> bool:
    line = attribute.lineno
    return line is not None and any(
        method.lineno is not None
        and method.endlineno is not None
        and method.lineno <= line <= method.endlineno
        for method in cls.functions.values()
        if not method.is_alias
    )
