# Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved.
# SPDX-License-Identifier: Apache-2.0
"""Structured annotation writing for a single Python module."""

from __future__ import annotations

import ast
import itertools
import keyword
import re
import warnings
from collections import Counter
from collections.abc import Callable, Generator, Iterable
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from importlib.util import resolve_name
from typing import Literal
from unicodedata import normalize

from . import dependencies as _dependencies
from ._references import Module as _Module
from .exceptions import CodegenError
from .symbols import TypeReference

__all__ = ["PythonWriter"]

# Union of Python 3.12-3.15 builtins, including platform-specific names.
# Keep this fixed so import planning does not depend on the generator host.
_BUILTINS = frozenset(
    "ArithmeticError AssertionError AttributeError BaseException BaseExceptionGroup "
    "BlockingIOError BrokenPipeError BufferError BytesWarning ChildProcessError "
    "ConnectionAbortedError ConnectionError ConnectionRefusedError ConnectionResetError "
    "DeprecationWarning EOFError Ellipsis EncodingWarning EnvironmentError Exception "
    "ExceptionGroup False FileExistsError FileNotFoundError FloatingPointError "
    "FutureWarning GeneratorExit IOError ImportCycleError ImportError ImportWarning IndentationError "
    "IndexError InterruptedError IsADirectoryError KeyError KeyboardInterrupt "
    "LookupError MemoryError ModuleNotFoundError NameError None NotADirectoryError "
    "NotImplemented NotImplementedError OSError OverflowError PendingDeprecationWarning "
    "PermissionError ProcessLookupError PythonFinalizationError RecursionError ReferenceError ResourceWarning "
    "RuntimeError RuntimeWarning StopAsyncIteration StopIteration SyntaxError "
    "SyntaxWarning SystemError SystemExit TabError TimeoutError True TypeError "
    "UnboundLocalError UnicodeDecodeError UnicodeEncodeError UnicodeError "
    "UnicodeTranslateError UnicodeWarning UserWarning ValueError Warning WindowsError "
    "ZeroDivisionError _IncompleteInputError __build_class__ __debug__ __doc__ __import__ __lazy_import__ __loader__ "
    "__name__ __package__ __spec__ abs aiter all anext any ascii bin bool breakpoint "
    "bytearray bytes callable chr classmethod compile complex copyright credits "
    "delattr dict dir divmod enumerate eval exec exit filter float format frozendict frozenset "
    "getattr globals hasattr hash help hex id input int isinstance issubclass iter "
    "len license list locals map max memoryview min next object oct open ord pow "
    "print property quit range repr reversed round sentinel set setattr slice sorted "
    "staticmethod str sum super tuple type vars zip".split()
)


# Union of sys.stdlib_module_names from CPython 3.12 through 3.15.
# Dependency checks and import ordering must agree across generator hosts.
_STDLIB = frozenset(
    "__future__ _abc _aix_support _android_support _apple_support _ast _ast_unparse "
    "_asyncio _bisect _blake2 _bz2 _codecs _codecs_cn _codecs_hk _codecs_iso2022 "
    "_codecs_jp _codecs_kr _codecs_tw _collections _collections_abc _colorize "
    "_compat_pickle _compression _contextvars _crypt _csv _ctypes _curses "
    "_curses_panel _datetime _dbm _decimal _elementtree _frozen_importlib "
    "_frozen_importlib_external _functools _gdbm _hashlib _heapq _hmac _imp "
    "_interpchannels _interpqueues _interpreters _io _ios_support _json _locale "
    "_lsprof _lzma _markupbase _math_integer _md5 _msi _multibytecodec "
    "_multiprocessing _opcode _opcode_metadata _operator _osx_support _overlapped "
    "_pickle _posixshmem _posixsubprocess _py_abc _py_warnings _pydatetime "
    "_pydecimal _pyio _pylong _pyrepl _queue _random _remote_debugging _scproxy "
    "_sha1 _sha2 _sha3 _signal _sitebuiltins _socket _sqlite3 _sre _ssl _stat "
    "_statistics _string _strptime _struct _suggestions _symtable _sysconfig _thread "
    "_threading_local _tkinter _tokenize _tracemalloc _types _typing _uuid _warnings "
    "_weakref _weakrefset _winapi _wmi _zoneinfo _zstd abc aifc annotationlib "
    "antigravity argparse array ast asyncio atexit audioop base64 bdb binascii "
    "bisect builtins bz2 cProfile calendar cgi cgitb chunk cmath cmd code codecs "
    "codeop collections colorsys compileall compression concurrent configparser "
    "contextlib contextvars copy copyreg crypt csv ctypes curses dataclasses "
    "datetime dbm decimal difflib dis doctest email encodings ensurepip enum errno "
    "faulthandler fcntl filecmp fileinput fnmatch fractions ftplib functools gc "
    "genericpath getopt getpass gettext glob graphlib grp gzip hashlib heapq hmac "
    "html http idlelib imaplib imghdr importlib inspect io ipaddress itertools json "
    "keyword lib2to3 linecache locale logging lzma mailbox mailcap marshal math "
    "mimetypes mmap modulefinder msilib msvcrt multiprocessing netrc nis nntplib nt "
    "ntpath nturl2path numbers opcode operator optparse os ossaudiodev pathlib pdb "
    "pickle pickletools pipes pkgutil platform plistlib poplib posix posixpath "
    "pprint profile profiling pstats pty pwd py_compile pyclbr pydoc pydoc_data "
    "pyexpat queue quopri random re readline reprlib resource rlcompleter runpy "
    "sched secrets select selectors shelve shlex shutil signal site smtplib sndhdr "
    "socket socketserver spwd sqlite3 sre_compile sre_constants sre_parse ssl stat "
    "statistics string stringprep struct subprocess sunau symtable sys sysconfig "
    "syslog tabnanny tarfile telnetlib tempfile termios textwrap this threading time "
    "timeit tkinter token tokenize tomllib trace traceback tracemalloc tty turtle "
    "turtledemo types typing unicodedata unittest urllib uu uuid venv warnings wave "
    "weakref webbrowser winreg winsound wsgiref xdrlib xml xmlrpc zipapp zipfile "
    "zipimport zlib zoneinfo".split()
)


# Sorting recognizes every supported CPython release. A bare import needs
# a root shared by all targets. The first group is the union above minus
# the intersection of sys.stdlib_module_names on 3.12, 3.13, 3.14 and 3.15.
_LIMITED_STDLIB = frozenset(
    "_android_support _apple_support _ast_unparse _colorize _compression _crypt "
    "_hmac _interpchannels _interpqueues _interpreters _ios_support _math_integer "
    "_msi _opcode_metadata _py_warnings _pyrepl _remote_debugging _suggestions "
    "_sysconfig _types _zstd aifc annotationlib audioop cgi cgitb chunk compression "
    "crypt imghdr lib2to3 mailcap msilib nis nntplib ossaudiodev pipes profiling "
    "sndhdr spwd sre_compile sre_constants sre_parse sunau telnetlib uu xdrlib "
    # CPython includes platform-specific and optional modules in all four lists.
    "_aix_support _curses _curses_panel _dbm _gdbm _osx_support _overlapped "
    "_posixshmem _posixsubprocess _scproxy _tkinter _winapi _wmi curses ensurepip "
    "fcntl grp idlelib msvcrt nt posix pty pwd readline resource syslog termios "
    "tkinter tty turtle turtledemo winreg winsound".split()
)


type _Line = tuple[int, tuple[str | TypeReference, ...] | _InlineImport]
type _Kind = Literal["module", "class", "function", "comprehension", "annotation"]
_COMPREHENSIONS = (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)


class PythonWriter:
    """Write trusted Python lines, retaining type references until rendering.

    When collecting dependencies, the manifest supplies the output path as
    ``source`` and the dotted import name as ``package``. Package writers require
    a dependency on every external symbol, even without a collector. Omit
    the source for a snippet that can render bare references.
    """

    def __init__(
        self,
        module: str,
        *,
        dependencies: _dependencies.DependencySet | None = None,
        source: str | None = None,
        package: str | None = None,
        stub: bool = False,
        future_annotations: bool = False,
        header: str | None = None,
    ) -> None:
        _validate_module(module, relative=False)
        if package is not None:
            _validate_module(package, relative=False)
        self._header = header
        self._module = _binding(module)
        self._package = (
            _binding(package) if package is not None else _module_root(module)
        )
        self._dependencies = dependencies
        self._detached = False
        self._source = source
        # Relative imports start in the directory that contains the file.
        self._import_package = (
            self._module
            if source and source.rpartition("/")[2] in ("__init__.py", "__init__.pyi")
            else self._module.rpartition(".")[0]
        )
        self._stub = stub
        # Postponed annotations let a module annotate with lazy model attributes,
        # such as ``models.Output``, without building the model at import.
        self._future_annotations = future_annotations
        self._aliases: dict[tuple[str, str], str] = {}
        self._first_party: str | None = None
        self._docstring: str | None = None
        self._lines_after_imports = 1 if stub else 2
        self._depth = 0
        self._lines: list[_Line] = []
        self._final_lines: list[tuple[str | TypeReference, ...]] = []
        self._module_imports: set[str] = set()
        # Generated references that cannot be recovered from import statements.
        self._module_links = _Module(self._module, type_only=stub)

    def line(self, *parts: str | TypeReference) -> None:
        """Append one line, concatenating its parts without separators."""
        self._ensure_writable()
        self._record_dependencies(parts)
        self._lines.append((self._depth, parts))

    def add_dependency(self, dependency: _dependencies.Dependency) -> None:
        """If collecting dependencies, record a requirement without an import."""
        self._ensure_writable()
        if self._dependencies is not None:
            self._dependencies.add_all((dependency,), source=self._source)

    def import_module(self, module: str) -> str:
        """Import a standard library module by its name and return that name."""
        self._ensure_writable()
        _validate_module(module, relative=False)
        if self._source is not None and not self._check_stdlib(module):
            raise CodegenError(
                f"{self._source}: import_module() only accepts standard library "
                f"modules. Use TypeReference for local symbols or "
                f"dependency.module({module!r}).symbol(...) for external symbols."
            )
        self._module_imports.add(module)
        return module

    def inline_import(self, reference: TypeReference) -> str:
        """Import an external symbol here and return its unaliased name.

        Pass a plain symbol from ``dependency.module(path).symbol(name)``.
        The writer records its requirements and emits the import at the
        current indentation. Use the returned name within that scope.
        """
        self._ensure_writable()
        module = reference.module
        if (
            not module
            or not reference.dependencies
            or reference.arguments
            or reference.nullable
            or reference.type_checking
        ):
            raise CodegenError(
                "inline_import() expects a plain external symbol from "
                "dependency.module(path).symbol(name)"
            )
        _validate_module(module, relative=False)
        _validate_identifier(reference.name, "reference name")
        self._record_dependencies((reference,))
        self._lines.append((self._depth, _InlineImport(reference)))
        return reference.name

    def final_line(self, *parts: str | TypeReference) -> None:
        """Append one module-level line that renders after the lines of ``line``."""
        self._ensure_writable()
        self._record_dependencies(parts)
        self._final_lines.append(parts)

    def module_docstring(self, text: str) -> None:
        """Set the module docstring, written after the header and before the imports."""
        self._ensure_writable()
        self._docstring = text

    def lines_after_imports(self, count: int) -> None:
        """Set the number of blank lines between the imports and the body."""
        self._ensure_writable()
        self._lines_after_imports = count

    def first_party(self, package: str) -> None:
        """Import a package outside this module's own as the module's own imports."""
        self._ensure_writable()
        _validate_module(package, relative=False)
        self._first_party = _module_root(package)

    def alias(self, module: str, name: str, alias: str) -> None:
        """Import ``name`` from ``module`` under ``alias`` when it is referenced."""
        self._ensure_writable()
        _validate_identifier(alias, "import alias")
        self._aliases[(module, name)] = alias

    @contextmanager
    def indent(self) -> Generator[None]:
        """Indent by four spaces for the duration of the block."""
        self._ensure_writable()
        self._depth += 1
        try:
            yield
        finally:
            self._depth -= 1

    def render(self) -> str:
        """Return complete source without changing the recorded lines."""
        names, imports = self._plan_imports(*self._names())
        header = _render_imports(imports, self._first_party) + "\n" if imports else ""
        if self._future_annotations:
            header = "from __future__ import annotations\n\n" + header
        body = self._body(lambda reference: self._annotation(reference, names))
        separator = "\n" * self._lines_after_imports
        banner = f"{self._header}\n" if self._header else ""
        if self._header and (header or body or self._docstring is not None):
            banner += "\n"
        if self._docstring is not None:
            banner += f'"""{self._docstring}"""\n\n'
        return (
            banner
            + header
            + ((separator if header else "") + "\n".join(body) + "\n" if body else "")
        )

    @property
    def _links(self) -> _Module:
        self._ensure_writable()
        return self._module_links

    def _detach(self) -> None:
        """Reject further writes once the manifest removes or replaces this file."""
        self._detached = True
        self._dependencies = None

    def _ensure_writable(self) -> None:
        if self._detached:
            raise CodegenError(
                f"Cannot write to {self._source!r} after removal or replacement"
            )

    def _record_dependencies(self, parts: tuple[str | TypeReference, ...]) -> None:
        if self._dependencies is None and self._source is None:
            return
        pending = [part for part in parts if isinstance(part, TypeReference)]
        dependencies: list[_dependencies.Dependency] = []
        while pending:
            reference = pending.pop()
            self._check_reference(reference)
            dependencies.extend(reference.dependencies)
            pending.extend(reference.arguments)
        if dependencies and self._dependencies is not None:
            self._dependencies.add_all(dependencies, source=self._source)

    def _in_package(self, module: str) -> bool:
        return module == self._package or module.startswith(self._package + ".")

    def _check_stdlib(self, module: str) -> bool:
        """Classify an absolute import and flag target-specific modules."""
        root = _module_root(module)
        if root in _LIMITED_STDLIB:
            raise CodegenError(
                f"{self._source}: {module!r} is not in the standard library on "
                "all supported Python targets. Use a dependency-bearing reference "
                "for a backport or write a guarded import explicitly."
            )
        return root in _STDLIB

    def _check_reference(self, reference: TypeReference) -> None:
        module = reference.module
        source = self._source
        if module is None or source is None:
            return
        # Relative imports can reach a sibling distribution in a shared namespace.
        relative = module.startswith(".")
        if relative:
            try:
                module = resolve_name(module, self._import_package)
            except (ImportError, ValueError) as error:
                raise CodegenError(
                    f"{source}: invalid relative import {module!r}"
                ) from error
        if reference.dependencies:
            return
        module = _binding(module)
        if module == self._module or self._in_package(module):
            return
        # "from acme import books" is local to a generated acme.books package.
        if f"{module}.{_binding(reference.name)}" == self._package:
            return
        if source.startswith("tests/") and _module_root(module) == "tests":
            return
        if not relative and self._check_stdlib(module):
            return
        raise CodegenError(
            f"{source}: {module}.{reference.name} needs a distribution requirement. "
            f"Use dependency.module({module!r}).symbol({reference.name!r}) "
            "or set TypeReference.dependencies."
        )

    def _body(self, reference: Callable[[TypeReference], str]) -> list[str]:
        body: list[str] = []
        for depth, parts in self._all_lines():
            if isinstance(parts, _InlineImport):
                ref = parts.reference
                text = f"from {ref.module} import {ref.name}"
            else:
                text = "".join(
                    part if isinstance(part, str) else reference(part) for part in parts
                )
            body.append("    " * depth + text if text else "")
        return body

    def _all_lines(self) -> list[_Line]:
        if not self._final_lines:
            return self._lines
        final: list[_Line] = [(0, parts) for parts in self._final_lines]
        return [*self._lines, (0, ()), (0, ()), *final] if self._lines else final

    def _inline_imports(self) -> list[TypeReference]:
        return [
            line.reference for _, line in self._lines if isinstance(line, _InlineImport)
        ]

    def _references(self) -> list[TypeReference]:
        return [
            part
            for _, parts in self._all_lines()
            if not isinstance(parts, _InlineImport)
            for part in parts
            if isinstance(part, TypeReference)
        ]

    def _names(self) -> tuple[frozenset[str], list[frozenset[str]]]:
        """Return module-level names and the local names each reference sees."""
        prefix = _placeholder_prefix("".join(self._body(lambda _: "")))
        numbers = itertools.count()
        source = "\n".join(self._body(lambda _: f"{prefix}{next(numbers)}_"))
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", SyntaxWarning)
            try:
                tree = ast.parse(source, feature_version=(3, 12))
            except SyntaxError as error:
                raise CodegenError(
                    f"Written lines are not valid Python 3.12 (line {error.lineno}): "
                    f"{error.msg}"
                ) from error
        for warning in caught:
            # Invalid escape sequences become errors in future Python versions.
            if issubclass(warning.category, SyntaxWarning):
                raise CodegenError(
                    f"Written lines raise SyntaxWarning (line {warning.lineno}): "
                    f"{warning.message}"
                )
        return _analyze(tree, prefix, len(self._references()))

    def _plan_imports(
        self, module_names: frozenset[str], shadows: list[frozenset[str]]
    ) -> tuple[dict[tuple[str | None, str], str], list[_Import]]:
        identities: set[tuple[str | None, str]] = set()
        third_party_roots: set[str] = set()
        # The local names visible where each identity is referenced. References
        # in one scope share a set, so keep the distinct sets, not their union.
        local_names: dict[tuple[str | None, str], set[frozenset[str]]] = {}
        for reference, shadow in zip(self._references(), shadows, strict=True):
            pending = [reference]
            while pending:
                ref = pending.pop()
                if ref.module is None and (ref.name != "None" or ref.arguments):
                    raise CodegenError(
                        f"Only the None literal may omit its module: {ref.name!r}"
                    )
                if ref.module is not None:
                    _validate_identifier(ref.name, "reference name")
                    _validate_module(ref.module, relative=True)
                    if ref.dependencies and not ref.module.startswith("."):
                        third_party_roots.add(_module_root(ref.module))
                identities.add((ref.module, ref.name))
                key = _identity(ref.module, ref.name)
                local_names.setdefault(key, set()).add(shadow)
                pending.extend(ref.arguments)
        # Equivalent Python identifiers share one import. Pick a supplied spelling
        # deterministically, without rewriting the caller's source names.
        representatives: dict[tuple[str | None, str], tuple[str | None, str]] = {}
        for module, name in sorted(
            identities, key=lambda item: (item[0] or "", item[1])
        ):
            representatives.setdefault(_identity(module, name), (module, name))
        current_names = {
            name for module, name in representatives if module == self._module
        }
        for name in sorted(current_names):
            if _is_local(name, local_names[(self._module, name)]):
                raise CodegenError(
                    f"Same-module reference {self._module}.{name} conflicts with local name {name!r}"
                )
        reserved = module_names | current_names
        external = sorted(
            (module, name)
            for (module_binding, _), (module, name) in representatives.items()
            if module is not None and module_binding not in ("builtins", self._module)
        )
        counts = Counter(
            _binding(name)
            for module, name in external
            if (module, name) not in self._aliases
        )
        names: dict[tuple[str | None, str], str] = {}
        # Each import with the local names of the places that use it.
        imports: list[tuple[_Import, set[frozenset[str]]]] = []
        for module, name in external:
            binding = _binding(name)
            scoped = local_names[_identity(module, name)]
            alias = self._aliases.get((module, name)) or (
                f"_{module.replace('.', '_')}_{name}"
                if binding in reserved
                or _is_local(binding, scoped)
                or binding in _BUILTINS
                or counts[binding] > 1
                else name
            )
            names[(module, name)] = alias
            imports.append(
                (
                    _Import(
                        module,
                        name,
                        alias,
                        third_party=_module_root(module) in third_party_roots
                        or _module_root(module) not in _STDLIB,
                    ),
                    scoped,
                )
            )
        qualified: set[frozenset[str]] = set()
        for key, (module, name) in representatives.items():
            module_binding, name_binding = key
            if module is None:
                names[(module, name)] = "None"
            elif module_binding == "builtins":
                scoped = local_names[key]
                if name_binding in reserved or _is_local(name_binding, scoped):
                    names[(module, name)] = f"_builtins.{name}"
                    qualified |= scoped
                else:
                    names[(module, name)] = name
            elif module_binding == self._module:
                names[(module, name)] = name
        if qualified:
            imports.append(
                (_Import("builtins", None, "_builtins", third_party=False), qualified)
            )
        imports.extend(
            (_Import(module, None, module, third_party=False), set())
            for module in sorted(self._module_imports)
        )

        # Check the complete plan, including unaliased imports. No binding gets
        # priority merely because its reference was encountered first.
        bindings = dict.fromkeys(reserved, "a module-level name")
        imports.sort(
            key=lambda item: (item[0].module, item[0].name or "", item[0].alias)
        )
        for item, scoped in imports:
            owner = f"{item.module}.{item.name}" if item.name else item.module
            binding = _binding(item.alias)
            if binding in bindings:
                conflict = bindings[binding]
            elif binding in _BUILTINS:
                conflict = "a builtin"
            elif _is_local(binding, scoped):
                conflict = "a local name"
            else:
                bindings[binding] = owner
                continue
            raise CodegenError(
                f"Import binding {item.alias!r} for {owner} conflicts with {conflict}"
            )
        for module, name in identities:
            names[(module, name)] = names[representatives[_identity(module, name)]]
        runtime = self._runtime_identities()
        planned = [
            replace(
                item,
                module=self._relative(item.module),
                type_checking=_identity(item.module, item.name or "") not in runtime,
            )
            if item.name is not None
            else item
            for item, _ in imports
        ]
        planned.sort(key=lambda item: (item.module, item.name or "", item.alias))
        return names, planned

    def _runtime_identities(self) -> set[tuple[str | None, str]]:
        """Identities with a reference that isn't only for type checking."""
        runtime: set[tuple[str | None, str]] = set()
        pending = [(reference, False) for reference in self._references()]
        while pending:
            reference, checking = pending.pop()
            checking = checking or reference.type_checking
            if not checking:
                runtime.add(_identity(reference.module, reference.name))
            pending.extend((argument, checking) for argument in reference.arguments)
        return runtime

    def _relative(self, module: str) -> str:
        """Relativize a module in this module's own package, as the Java generator does."""
        local = self._module
        binding = _binding(module)
        if (
            module.startswith(".")
            or local.startswith("tests")
            or _module_root(module) != _module_root(local)
            or not self._in_package(binding)
        ):
            return module
        if binding == local:
            return "." + local.rsplit(".", 1)[-1]
        if binding.startswith(local + "."):
            return "." + module.split(".", local.count(".") + 1)[-1]
        local_parts = self._import_package.split(".")
        parts = binding.split(".")
        common = 0
        while (
            common < min(len(local_parts), len(parts))
            and parts[common] == local_parts[common]
        ):
            common += 1
        prefix = "." * (1 + len(local_parts) - common)
        segments = module.split(".", common)
        if common >= len(segments):
            return prefix or "."
        return prefix + segments[common]

    @staticmethod
    def _annotation(
        reference: TypeReference, names: dict[tuple[str | None, str], str]
    ) -> str:
        # Emit tokens rather than recursing through potentially deep collections.
        pending: list[str | TypeReference] = [reference]
        result: list[str] = []
        while pending:
            part = pending.pop()
            if isinstance(part, str):
                result.append(part)
                continue
            if part.module is None:
                result.append("None")
                continue
            result.append(names[(part.module, part.name)])
            if part.nullable:
                pending.append(" | None")
            if part.arguments:
                pending.append("]")
                for index in range(len(part.arguments) - 1, -1, -1):
                    pending.append(part.arguments[index])
                    if index:
                        pending.append(", ")
                pending.append("[")
        return "".join(result)


@dataclass(frozen=True, slots=True)
class _InlineImport:
    """An import that must stay at its original position in the body."""

    reference: TypeReference


@dataclass(frozen=True, slots=True)
class _Import:
    """One planned import. ``name=None`` imports the module itself."""

    module: str
    name: str | None
    alias: str
    third_party: bool
    type_checking: bool = False


@dataclass(eq=False, slots=True)
class _Scope:
    """A Python scope found in the written lines.

    Class names are visible only to code directly in the class body and to its
    annotation scopes (type parameters). Functions, lambdas and comprehensions
    nested in a class cannot see them.
    """

    kind: _Kind
    parent: _Scope | None = None
    name: str = ""
    names: set[str] = field(default_factory=set[str])
    global_names: set[str] = field(default_factory=set[str])
    nonlocal_names: set[str] = field(default_factory=set[str])
    # Names bound other than as nested classes.
    members: set[str] = field(default_factory=set[str])
    # Class fields and the earliest position after which each is bound.
    fields: dict[str, tuple[int, int]] = field(
        default_factory=dict[str, tuple[int, int]]
    )

    def visible_names(self) -> set[str]:
        """Return names bound in the non-module scopes that this scope can see."""
        names: set[str] = set()
        scope, child = self, None
        while scope.parent is not None:
            if scope.kind != "class" or child is None or child.kind == "annotation":
                names |= scope.names
            scope, child = scope.parent, scope
        return names


def _binding(name: str) -> str:
    """Compare names as Python binds them, without changing emitted spelling."""
    return normalize("NFKC", name)


def _render_imports(imports: list[_Import], first_party: str | None) -> str:
    sections: dict[int, dict[str, list[_Import]]] = {}
    for item in imports:
        section = (
            3
            if item.type_checking
            else 2
            if item.module.startswith(".") or _module_root(item.module) == first_party
            else 1
            if item.third_party
            else 0
        )
        sections.setdefault(section, {}).setdefault(item.module, []).append(item)

    rendered: list[str] = []
    for section in sorted(sections):
        lines: list[str] = []
        for module, items in sections[section].items():
            lines.extend(
                f"import {module}"
                if item.alias == module
                else f"import {module} as {item.alias}"
                for item in items
                if item.name is None
            )
            named = [item for item in items if item.name is not None]
            if named:
                lines.extend(_render_from_import(module, named))
        if section == 3:
            # As the Java generator writes them: imported only for annotations.
            lines = [
                "from typing import TYPE_CHECKING",
                "",
                "if TYPE_CHECKING:",
                *(f"    {line}" for line in lines),
            ]
        rendered.append("\n".join(lines))
    return "\n\n".join(rendered)


def _render_from_import(module: str, imports: list[_Import]) -> list[str]:
    names: list[str] = []
    for item in imports:
        if item.name is None:
            continue
        names.append(
            item.name if item.alias == item.name else f"{item.name} as {item.alias}"
        )
    prefix = f"from {module} import "
    joined = ", ".join(names)
    # The Java generator's limit counts the newline.
    if len(prefix) + len(joined) < 88:
        return [prefix + joined]
    return [prefix + "(", *(f"    {name}," for name in names), ")"]


def _identity(module: str | None, name: str) -> tuple[str | None, str]:
    """Return a reference's module and name as Python binds them."""
    return (None if module is None else _binding(module), _binding(name))


def _module_root(module: str) -> str:
    return _binding(module.lstrip(".").split(".", 1)[0])


def _validate_identifier(value: str, kind: str) -> None:
    """Require a Python identifier that is not a hard keyword."""
    if not value.isidentifier() or keyword.iskeyword(_binding(value)):
        raise CodegenError(f"Invalid Python {kind}: {value!r}")


def _validate_module(module: str, *, relative: bool) -> None:
    """Require an absolute module or, when allowed, a relative import path."""
    path = module.lstrip(".") if relative else module
    if not path:
        if relative and module and not module.strip("."):
            return
        raise CodegenError(f"Invalid Python module: {module!r}")
    if any(
        not part.isidentifier() or keyword.iskeyword(_binding(part))
        for part in path.split(".")
    ):
        raise CodegenError(f"Invalid Python module: {module!r}")


def _is_local(name: str, shadows: Iterable[frozenset[str]]) -> bool:
    """Return whether any of the visible local-name sets binds ``name``."""
    return any(name in names for names in shadows)


def _placeholder_prefix(text: str) -> str:
    """Return a prefix that no identifier in ``text`` can start with."""
    prefix = "_smithy_reference_"
    text = _binding(text)
    while prefix in text:
        prefix = "_" + prefix
    return prefix


def _bound_name(node: ast.AST) -> str | None:
    """Return the name that a pattern, handler, import or type parameter binds."""
    if isinstance(node, ast.alias):
        return None if node.name == "*" else node.asname or node.name.split(".")[0]
    if isinstance(node, (ast.ExceptHandler, ast.MatchAs, ast.MatchStar)):
        return node.name
    if isinstance(node, ast.MatchMapping):
        return node.rest
    if isinstance(node, (ast.TypeVar, ast.ParamSpec, ast.TypeVarTuple)):
        return node.name
    return None


def _analyze(
    tree: ast.Module, prefix: str, references: int
) -> tuple[frozenset[str], list[frozenset[str]]]:
    """Find module-level names and the local names each reference can see.

    Also reject raw class-body names that resolve to a class member while
    naming a builtin or module-level name.
    """
    placeholder = re.compile(re.escape(prefix) + r"(\d+)_")
    module = _Scope("module")
    found: dict[int, _Scope] = {}
    # (scope, name, binds a nested class)
    bindings: list[tuple[_Scope, str, bool]] = []
    # Class-body loads: (scope, name, evaluated against the finished class, position)
    loads: list[tuple[_Scope, str, bool, tuple[int, int]]] = []
    # Walk without recursion; written lines can nest deeply.
    pending: list[tuple[ast.AST | None, _Scope, bool]] = [
        (node, module, False) for node in tree.body
    ]

    def type_scope(
        node: ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef | ast.TypeAlias,
        scope: _Scope,
    ) -> _Scope:
        if not node.type_params:
            return scope
        inner = _Scope("annotation", scope)
        pending.extend((param, inner, True) for param in node.type_params)
        return inner

    while pending:
        node, scope, lazy = pending.pop()
        if node is None:
            continue
        if isinstance(node, ast.Name):
            if match := placeholder.fullmatch(node.id):
                found[int(match[1])] = scope
            elif prefix in node.id:
                pass  # A reference joined to raw text; its scope is unknown.
            elif isinstance(node.ctx, ast.Load):
                if scope.kind in ("class", "annotation"):
                    position = (node.lineno, node.col_offset)
                    loads.append((scope, node.id, lazy, position))
            else:
                bindings.append((scope, node.id, False))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            arguments = node.args
            pending.extend(
                (default, scope, False)
                for default in (*arguments.defaults, *arguments.kw_defaults)
            )
            parameters = [
                parameter
                for parameter in (
                    *arguments.posonlyargs,
                    *arguments.args,
                    arguments.vararg,
                    *arguments.kwonlyargs,
                    arguments.kwarg,
                )
                if parameter is not None
            ]
            if isinstance(node, ast.Lambda):
                inner = _Scope("function", scope)
                pending.append((node.body, inner, False))
            else:
                bindings.append((scope, node.name, False))
                pending.extend((item, scope, False) for item in node.decorator_list)
                outer = type_scope(node, scope)
                pending.extend(
                    (annotation, outer, True)
                    for annotation in (
                        *(parameter.annotation for parameter in parameters),
                        node.returns,
                    )
                )
                inner = _Scope("function", outer)
                pending.extend((item, inner, False) for item in node.body)
            bindings.extend((inner, parameter.arg, False) for parameter in parameters)
        elif isinstance(node, ast.ClassDef):
            bindings.append((scope, node.name, True))
            pending.extend((item, scope, False) for item in node.decorator_list)
            outer = type_scope(node, scope)
            pending.extend(
                (item, outer, False) for item in (*node.bases, *node.keywords)
            )
            inner = _Scope("class", outer, node.name)
            pending.extend((item, inner, False) for item in node.body)
        elif isinstance(node, ast.TypeAlias):
            bindings.append((scope, node.name.id, False))
            pending.append((node.value, type_scope(node, scope), True))
        elif isinstance(node, _COMPREHENSIONS):
            # Only the first iterable is evaluated in the enclosing scope.
            first, *rest = node.generators
            pending.append((first.iter, scope, lazy))
            inner = _Scope("comprehension", scope)
            pending.extend(
                (item, inner, False)
                for item in (
                    first.target,
                    *first.ifs,
                    *(
                        part
                        for generator in rest
                        for part in (generator.target, generator.iter, *generator.ifs)
                    ),
                    *(
                        (node.key, node.value)
                        if isinstance(node, ast.DictComp)
                        else (node.elt,)
                    ),
                )
            )
        elif isinstance(node, ast.NamedExpr):
            # Assignment expressions bind outside any enclosing comprehension.
            target = scope
            while target.kind == "comprehension" and target.parent is not None:
                target = target.parent
            bindings.append((target, node.target.id, False))
            pending.append((node.value, scope, lazy))
        elif isinstance(node, ast.Global):
            scope.global_names.update(node.names)
        elif isinstance(node, ast.Nonlocal):
            scope.nonlocal_names.update(node.names)
        elif isinstance(node, ast.AnnAssign):
            if scope.kind == "class" and isinstance(node.target, ast.Name):
                name = node.target.id
                end = (node.end_lineno or 0, node.end_col_offset or 0)
                scope.fields[name] = min(end, scope.fields.get(name, end))
            pending.append((node.annotation, scope, True))
            pending.extend((item, scope, lazy) for item in (node.target, node.value))
        else:
            if (name := _bound_name(node)) is not None:
                bindings.append((scope, name, False))
            pending.extend((child, scope, lazy) for child in ast.iter_child_nodes(node))

    local_names: set[str] = set()
    for scope, name, nested_class in bindings:
        if name in scope.nonlocal_names:
            continue  # Already bound in an enclosing function.
        if name in scope.global_names:
            scope = module
        scope.names.add(name)
        if not nested_class:
            scope.members.add(name)
        if scope is not module:
            local_names.add(name)

    outside = module.names | _BUILTINS
    shadowed: list[tuple[tuple[int, int], str, str]] = []
    for scope, name, lazy, position in loads:
        if scope.kind == "annotation":
            # Type parameter scopes see the names of a directly enclosing class.
            if scope.parent is None or scope.parent.kind != "class":
                continue
            if name in scope.names:
                continue
            scope = scope.parent
        if name not in outside:
            continue
        # Annotations are evaluated later, against the finished class. Other
        # code runs in order and sees only the fields bound before it.
        bound = scope.fields.get(name)
        if name in scope.members if lazy else bound is not None and bound <= position:
            shadowed.append((position, name, scope.name))
    if shadowed:
        _, name, owner = min(shadowed)
        raise CodegenError(
            f"Raw name {name!r} in class {owner} is shadowed by a class member; "
            "write it as a type reference"
        )

    unknown = frozenset(local_names)
    visible: dict[_Scope, frozenset[str]] = {}
    shadows: list[frozenset[str]] = []
    for index in range(references):
        scope = found.get(index)
        if scope is None:
            shadows.append(unknown)
            continue
        if scope not in visible:
            visible[scope] = frozenset(scope.visible_names())
        shadows.append(visible[scope])
    return frozenset(module.names), shadows
