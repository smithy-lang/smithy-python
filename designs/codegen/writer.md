# Python writer

`PythonWriter` turns lines of Python text and `TypeReference` values into the
source of one module. Pass references from `SymbolProvider.type_reference()`
or construct them directly. The writer chooses annotation spellings and
imports, and can record package dependencies from references. The caller
decides which declarations, fields, and defaults to write.

```python
from smithy_python.symbols import TypeReference
from smithy_python.writer import PythonWriter

leaf = TypeReference("Leaf", "example.models", nullable=True)
writer = PythonWriter("example.models")
writer.line("class Leaf:")
with writer.indent():
    writer.line("pass")
writer.line()
writer.line("class Node:")
with writer.indent():
    writer.line("children: ", TypeReference("list", "builtins", (leaf,)))
    writer.line("amount: ", TypeReference("Decimal", "decimal"))
source = writer.render()
```

The result is:

```python
from decimal import Decimal


class Leaf:
    pass


class Node:
    children: list[Leaf | None]
    amount: Decimal
```

## Writing a module

Create a `PythonWriter` with the destination module name and an optional
`DependencySet`. `FileManifest.python_module()` supplies the output path as
`source` and sets `stub` for `.pyi` paths, which puts one blank line after the
imports instead of two.

`render()` finds the names bound by the written lines and follows Python's
scoping rules.
Module-level names, such as classes, functions, assignments, imports and
`global` assignments, apply to every reference. A local name, such as a field,
parameter or local variable, applies only to references that can see it. A
class member is visible in its class body, including method signatures, but not
in method bodies, nested classes or comprehensions. A function's locals are
visible in its body and nested functions, not in its signature.

The destination must be an absolute Python module name. Reference modules may
also be relative, such as `.models` or `..types`. Reference names and module
components must be valid identifiers and cannot be hard keywords. Invalid
values raise `CodegenError`.

Names may be rebound, as in `if`/`else` branches or `@overload` stubs. The
symbol provider ensures that declaration and field names are unique.

* `line(*parts)` joins strings and type references without separators at the
  current indentation. `line()` writes a blank line without spaces.
* `indent()` adds four spaces inside a context manager and restores indentation
  even when the block raises an exception.
* `render()` returns source ending in a newline, with sorted imports and the body
  in written order. It does not modify the writer. Adding another reference can
  change aliases in the next render.

Raw text is trusted Python, not a template. To find names, `render()` parses
the written lines with the Python 3.12 grammar, with a unique placeholder
standing in for each type reference. Lines that are not valid Python 3.12 raise
`CodegenError`, including syntax added in later versions. So do lines that raise
`SyntaxWarning`, such as an invalid escape sequence in `"""Match \d+."""`;
later Python versions will reject them. Callers supply blank lines between
declarations.

The analysis reads the syntax tree rather than `symtable`, whose results change
between Python versions. A reference joined to raw text, such as `obj.` followed
by a reference, has no scope of its own. It is treated as visible to every local
name.

Pass every builtin or imported name as a type reference, not just annotations.
A reference can appear anywhere in a line, so defaults such as
`field(default_factory=list)` and base classes such as `StrEnum` get the same
aliases. If those names are written as raw text, a field with the same name
replaces them in the class body. `render()` raises `CodegenError` when raw text
in a class body names a builtin or module-level name that resolves to a member
of the same class instead:

* In an annotation, including a method signature, any member other than a
  nested class shadows the name. Annotations are evaluated later, against the
  finished class, so order does not matter. An annotation naming a nested class
  means that class.
* In other code, such as defaults, decorators and base classes, only a field
  (an annotated name) bound by an earlier statement shadows the name. This code
  runs in order, so `list: list[str] = field(default_factory=list)` still sees
  the builtin in its own default. A field holds a default value, so referring to
  it by name is almost always a mistake. Other members are often referenced on
  purpose, as with `@type.setter` for a `type` property or an enum alias such as
  `LIST = list`.

Method bodies, nested classes and comprehensions are not checked, because they
cannot see class members.

## Annotations and imports

Nested arguments retain their order. `nullable=True` adds `| None` only at that
level: `list[str | None]` differs from `list[str] | None`. The `None` literal
stays `None`, including when marked nullable. Only that literal can omit its
module. Other module-less references raise `CodegenError`.

Generated source targets Python 3.12+. References in runtime annotations must
name classes that have already been defined. Stub annotations can refer to
classes defined later.

* Builtins normally use `str`, `int`, `list[T]` and `dict[K, V]`.
* Types in the current module use their bare names without imports.
* Other types normally use `from module import Name`.

Imports are deduplicated by module and name, then grouped into standard-library,
third-party and relative sections separated by blank lines. A module is
third-party if its root is outside the supported Python standard library or
a reference to that root carries dependencies.
Within a section, imports are sorted by module, name and alias. Referenced
packages don't have to be installed in the generator's environment.
For example, rendering a reference to `smithy_core.documents.Document` does not
import `smithy_core`.

## Dependencies

A package writer records the distribution for each external symbol when
`line()`, `final_line()` or `inline_import()` consumes it. Declare the import path
and distribution together, since they can have different names.

```python
from smithy_python.dependencies import Dependency
from smithy_python.files import FileManifest

yaml = Dependency("PyYAML", ">=6").module("yaml")
load = yaml.symbol("safe_load")
files = FileManifest(package="books")
writer = files.python_module("src/books/reader.py", "books.reader")
writer.line("read = ", load)
```

The writer imports `safe_load` from `yaml` and records `PyYAML>=6` for
`src/books/reader.py`. Creating a symbol or setting an alias has no effect
until the writer uses it. Several modules can share one `Dependency`.

To defer an import until a function runs, use `inline_import()` inside the
function body. For example, using `files` and `load` from above gives another
module its own `PyYAML` requirement.

```python
reader = files.python_module("src/books/lazy.py", "books.lazy")
reader.line("def read(text):")
with reader.indent():
    name = reader.inline_import(load)
    reader.line("return ", name, "(text)")
```

This writes `from yaml import safe_load` at the current indentation and returns
the string `"safe_load"`. Use that name within the block. Passing the symbol
to `line()` again would also request a module-level import. Inline imports use
the original name without aliasing. Choose a name that is free in that scope.

Reuse an existing requirement the same way. For example,
`SMITHY_HTTP.module("smithy_http.interfaces").symbol("HTTPRequest")`
uses the generator's HTTP version constraint. The default group is
`"runtime"`. Pass `group="test"` for a test tool, even when writing a test file.

Pass each reference as a separate argument, as in `writer.line("read = ", load)`.
Passing the module itself to `line()`, `final_line()` or `inline_import()` raises
`TypeError` before the writer records any code or dependencies.
Direct formatting, such as `f"read = {load}"` or `"{}".format(load)`, raises
`TypeError`. Conversions such as `str(load)`, `%s`, `!s` and `!r` still work for
logging and debugging. Never use their output as generated code. The writer
sees only text and cannot recover the import or requirement.

`dependency.module(path)` returns the same `ExternalModule` as
`ExternalModule(path, dependency)`. The returned object's `.module` attribute
is the import path string. Existing integrations can also supply
`TypeReference(..., dependencies=(requirement,))`.
Each external reference, including a nested argument, must supply a requirement
even if a previous line or another file already requested it. A missing
requirement raises `CodegenError` before the writer records any part of the line.

A reference declares which distribution provides an import. The writer checks
the declaration and tracks the requirement for the file. It does not load the
distribution or verify that the module or symbol exists. Test the generated
package in a clean environment with its declared dependencies.

Imports within the generated package need no requirement. Clients and types
packages set the full dotted package name. For a standalone manifest, set
`package="acme.books"` or the writer uses its top-level module. From
`acme.books.reader`, `.models` is local, while `..shared` and `acme.shared`
both require a dependency. The writer keeps an absolute import of a sibling
package absolute. Only generated files under `tests/` treat test helpers as local
outside the generated package. For example, use `FileManifest(package="acme")`
when `tests.test_books` imports `acme.models.Book`. Calling
`writer.first_party("acme")` only affects import grouping.

Builtins and common standard library modules need no requirement.
`writer.import_module()` accepts standard library modules only. To keep output
consistent across hosts, the writer sorts imports using the combined list of
standard library roots from Python 3.12 through 3.15. It rejects bare references
to version-specific roots such as `annotationlib` and known platform-specific
roots such as `winreg`. Use a symbol bound to a backport or write a guarded
import for a narrower target. The check covers module roots and cannot verify
that a particular submodule or symbol is available.

Use `writer.add_dependency()` for a requirement without a matching reference,
such as a test runner. Handwritten imports in strings bypass symbol checks.
Supply their requirements explicitly, for example with `dependencies=` on
`FileManifest.text_file()`.

`DependencySet` compares distribution names within each group using Python
packaging rules. For example, `Smithy_Core` and `smithy-core` must have the
same version specifier. The merged requirement keeps the original spelling
when all requests agree and uses the normalized name when they differ.

Subclasses of `DependencySet` should override `add_all()` to observe or validate
all requests. `add()` delegates to it, and writers call it directly so a
conflict rejects the entire line or file. Pass the source path through to
`super().add_all()`. Record successful requests only after that call returns.

A `TYPE_CHECKING` guard changes where an import is emitted. It leaves the
dependency group and extras unchanged.

Writers created by `FileManifest.python_module()` share the generation
context's dependency set. A standalone `PythonWriter` with a `source` path
validates external symbols even without a dependency set. Omit `source` for
a snippet that can use bare references. Only writers with a dependency set
record requirements.

## Names that collide

An import uses a module-derived alias when its name matches a module-level name,
a local name visible where it is referenced, a builtin, or another imported
type.
For example, `decimal.Decimal` becomes `_decimal_Decimal`. Dots in a module
path become underscores. All imports sharing a short name receive aliases,
regardless of the order they were written.

A field named `list` makes builtin list references in that class use
`_builtins.list[T]`, with `import builtins as _builtins`. An alias that still
collides raises `CodegenError`. The writer never adds numbered suffixes or
renames declarations.
The builtin-name list combines Python 3.12 through 3.15, including
platform-specific names, so imports do not depend on the generator host.
Update the list when adding support for another Python version.

Comparisons follow Python's treatment of identifier spellings. For example,
`K` and `K` bind the same name and cannot be separate declarations. Original
spellings, including `_2HTTPServer`, are retained in emitted source. Module names
follow the same comparison rules, so equivalent spellings do not cause self-imports.
Equivalent references share one import, using the lexicographically smallest
supplied module/name pair so the choice does not depend on reference order.

A same-module reference whose name is a local name visible where it is
referenced raises `CodegenError`. The writer does not add self-imports or aliases
for local declarations.

The writer returns source in memory. `FileManifest.commit()` writes files, and
`ModelGenerator`, `SchemaGenerator` and `TypesGenerator` generate declarations.
Documentation conversion remains a separate follow-up.
