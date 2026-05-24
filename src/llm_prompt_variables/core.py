"""Named variable store with template injection for LLM prompts.

:class:`VariableStore` holds named string-convertible values that can be
injected into prompt templates.  :func:`render` resolves ``{var_name}``
placeholders in a template string against a store (or a plain dict).

Placeholders follow Python's :meth:`str.format_map` syntax: ``{name}``.
Literal braces can be escaped as ``{{`` and ``}}``.

Example::

    store = VariableStore()
    store.set("user_name", "Alice")
    store.set("task", "summarise emails")

    prompt = render(
        "Hello {user_name}, please {task}.",
        store,
    )
    # "Hello Alice, please summarise emails."
"""

from __future__ import annotations

import re
from typing import Any


class MissingVariableError(KeyError):
    """Raised when a template references an undefined variable.

    Attributes:
        variable_name: The name of the missing variable.
        template: The template string that referenced it.
    """

    def __init__(self, variable_name: str, template: str) -> None:
        self.variable_name = variable_name
        self.template = template
        super().__init__(f"Template variable {variable_name!r} is not defined.")


# Regex that matches {identifier} placeholders (not {{ or }}).
_PLACEHOLDER_RE = re.compile(r"(?<!\{)\{([A-Za-z_]\w*)\}(?!\})")


def _extract_placeholders(template: str) -> list[str]:
    """Return the distinct placeholder names in *template*, in order."""
    seen: set[str] = set()
    result: list[str] = []
    for match in _PLACEHOLDER_RE.finditer(template):
        name = match.group(1)
        if name not in seen:
            seen.add(name)
            result.append(name)
    return result


class VariableStore:
    """A keyed store of named prompt variables.

    Values are stored as their original Python objects but coerced to
    strings by :func:`render` at substitution time.

    Example::

        store = VariableStore()
        store.set("lang", "Python")
        store.set("level", "beginner")
        print(store.names())   # ['lang', 'level']
    """

    def __init__(self) -> None:
        self._vars: dict[str, Any] = {}

    # ------------------------------------------------------------------
    # Mutation
    # ------------------------------------------------------------------

    def set(self, name: str, value: Any) -> None:
        """Set *name* to *value* (overwrites if already set)."""
        self._vars[name] = value

    def set_many(self, mapping: dict[str, Any]) -> None:
        """Set multiple variables from *mapping* at once."""
        self._vars.update(mapping)

    def delete(self, name: str) -> None:
        """Remove *name*.

        Raises:
            KeyError: If *name* is not set.
        """
        if name not in self._vars:
            raise KeyError(f"Variable {name!r} is not set.")
        del self._vars[name]

    def clear(self) -> None:
        """Remove all variables."""
        self._vars.clear()

    # ------------------------------------------------------------------
    # Retrieval
    # ------------------------------------------------------------------

    def get(self, name: str, default: Any = None) -> Any:
        """Return the value for *name*, or *default* if not set."""
        return self._vars.get(name, default)

    def require(self, name: str) -> Any:
        """Return the value for *name*.

        Raises:
            KeyError: If *name* is not set.
        """
        if name not in self._vars:
            raise KeyError(f"Variable {name!r} is not set.")
        return self._vars[name]

    def has(self, name: str) -> bool:
        """Return ``True`` if *name* is set."""
        return name in self._vars

    def names(self) -> list[str]:
        """Sorted list of all variable names."""
        return sorted(self._vars)

    def to_dict(self) -> dict[str, Any]:
        """Return a shallow copy of all variables as a plain dict."""
        return dict(self._vars)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> VariableStore:
        """Construct a :class:`VariableStore` from a plain dict."""
        store = cls()
        store._vars.update(data)
        return store

    # ------------------------------------------------------------------
    # Dunder
    # ------------------------------------------------------------------

    def __contains__(self, name: str) -> bool:
        return name in self._vars

    def __len__(self) -> int:
        return len(self._vars)

    def __repr__(self) -> str:
        return f"VariableStore(names={self.names()!r})"


def render(
    template: str,
    variables: VariableStore | dict[str, Any],
    *,
    strict: bool = True,
) -> str:
    """Inject variables into *template*.

    Replaces ``{name}`` placeholders with the corresponding value from
    *variables*.  Literal braces are written as ``{{`` and ``}}``.

    Args:
        template: Prompt template with ``{name}`` placeholders.
        variables: A :class:`VariableStore` or plain ``dict``.
        strict: If ``True`` (default), raise :class:`MissingVariableError`
            when a placeholder references an undefined variable.
            If ``False``, leave unresolved placeholders unchanged.

    Returns:
        The rendered string.

    Raises:
        MissingVariableError: When *strict* is ``True`` and a variable
            is missing.
    """
    mapping: dict[str, Any]
    if isinstance(variables, VariableStore):
        mapping = variables.to_dict()
    else:
        mapping = dict(variables)

    if strict:
        for name in _extract_placeholders(template):
            if name not in mapping:
                raise MissingVariableError(name, template)

    # Use a custom format_map that leaves unknown keys intact when not strict.
    if strict:
        return template.format_map({k: str(v) for k, v in mapping.items()})

    # Non-strict: replace known placeholders, leave unknown ones as-is.
    class _KeepMissing(dict):  # type: ignore[type-arg]
        def __missing__(self, key: str) -> str:
            return f"{{{key}}}"

    str_map = _KeepMissing({k: str(v) for k, v in mapping.items()})
    return template.format_map(str_map)


def unused_variables(
    template: str,
    variables: VariableStore | dict[str, Any],
) -> list[str]:
    """Return variable names that are set but not referenced in *template*.

    Useful for detecting stale variables before a render.

    Args:
        template: The template to check.
        variables: A :class:`VariableStore` or plain ``dict``.

    Returns:
        Sorted list of unused variable names.
    """
    if isinstance(variables, VariableStore):
        all_names = set(variables.names())
    else:
        all_names = set(variables)
    used = set(_extract_placeholders(template))
    return sorted(all_names - used)
