"""Tests for llm-prompt-variables."""

from __future__ import annotations

import pytest

from llm_prompt_variables import MissingVariableError, VariableStore, render
from llm_prompt_variables.core import unused_variables

# ---------------------------------------------------------------------------
# MissingVariableError
# ---------------------------------------------------------------------------


def test_missing_variable_error_attributes():
    err = MissingVariableError("user_name", "Hello {user_name}")
    assert err.variable_name == "user_name"
    assert "user_name" in str(err)


# ---------------------------------------------------------------------------
# VariableStore — set / get / has
# ---------------------------------------------------------------------------


def test_store_set_and_get():
    store = VariableStore()
    store.set("name", "Alice")
    assert store.get("name") == "Alice"


def test_store_set_overwrites():
    store = VariableStore()
    store.set("x", 1)
    store.set("x", 2)
    assert store.get("x") == 2


def test_store_get_default():
    store = VariableStore()
    assert store.get("missing", "fallback") == "fallback"


def test_store_get_default_none():
    store = VariableStore()
    assert store.get("missing") is None


def test_store_has_true():
    store = VariableStore()
    store.set("x", 1)
    assert store.has("x") is True


def test_store_has_false():
    store = VariableStore()
    assert store.has("x") is False


def test_store_contains():
    store = VariableStore()
    store.set("x", 1)
    assert "x" in store
    assert "y" not in store


# ---------------------------------------------------------------------------
# VariableStore — require
# ---------------------------------------------------------------------------


def test_require_returns_value():
    store = VariableStore()
    store.set("k", "v")
    assert store.require("k") == "v"


def test_require_missing_raises():
    store = VariableStore()
    with pytest.raises(KeyError):
        store.require("missing")


# ---------------------------------------------------------------------------
# VariableStore — set_many
# ---------------------------------------------------------------------------


def test_set_many():
    store = VariableStore()
    store.set_many({"a": 1, "b": 2})
    assert store.get("a") == 1
    assert store.get("b") == 2


def test_set_many_overwrites_existing():
    store = VariableStore()
    store.set("a", 0)
    store.set_many({"a": 99})
    assert store.get("a") == 99


# ---------------------------------------------------------------------------
# VariableStore — delete
# ---------------------------------------------------------------------------


def test_delete():
    store = VariableStore()
    store.set("x", 1)
    store.delete("x")
    assert not store.has("x")


def test_delete_missing_raises():
    store = VariableStore()
    with pytest.raises(KeyError):
        store.delete("nope")


# ---------------------------------------------------------------------------
# VariableStore — clear / names / len
# ---------------------------------------------------------------------------


def test_clear():
    store = VariableStore()
    store.set("a", 1)
    store.clear()
    assert len(store) == 0


def test_names_sorted():
    store = VariableStore()
    store.set("z", 1)
    store.set("a", 2)
    assert store.names() == ["a", "z"]


def test_len():
    store = VariableStore()
    store.set("a", 1)
    store.set("b", 2)
    assert len(store) == 2


def test_repr():
    store = VariableStore()
    assert "VariableStore" in repr(store)


# ---------------------------------------------------------------------------
# VariableStore — serialisation
# ---------------------------------------------------------------------------


def test_to_dict():
    store = VariableStore()
    store.set("x", 1)
    d = store.to_dict()
    assert d == {"x": 1}


def test_to_dict_copy():
    store = VariableStore()
    store.set("x", 1)
    d = store.to_dict()
    d["x"] = 99
    assert store.get("x") == 1


def test_from_dict():
    store = VariableStore.from_dict({"a": "hello", "b": 42})
    assert store.get("a") == "hello"
    assert store.get("b") == 42


def test_from_dict_round_trip():
    original = VariableStore()
    original.set("k", "v")
    restored = VariableStore.from_dict(original.to_dict())
    assert restored.get("k") == "v"


# ---------------------------------------------------------------------------
# render — basic
# ---------------------------------------------------------------------------


def test_render_simple():
    store = VariableStore()
    store.set("name", "Alice")
    result = render("Hello {name}!", store)
    assert result == "Hello Alice!"


def test_render_multiple_vars():
    store = VariableStore()
    store.set("task", "summarise")
    store.set("target", "emails")
    result = render("Please {task} the {target}.", store)
    assert result == "Please summarise the emails."


def test_render_repeated_placeholder():
    store = VariableStore()
    store.set("word", "echo")
    result = render("{word} {word}", store)
    assert result == "echo echo"


def test_render_with_dict():
    result = render("Hello {name}!", {"name": "Bob"})
    assert result == "Hello Bob!"


def test_render_no_placeholders():
    store = VariableStore()
    result = render("No variables here.", store)
    assert result == "No variables here."


def test_render_numeric_value():
    store = VariableStore()
    store.set("count", 42)
    result = render("Found {count} results.", store)
    assert result == "Found 42 results."


def test_render_escaped_braces():
    store = VariableStore()
    result = render("Use {{braces}} for literals.", store)
    assert result == "Use {braces} for literals."


# ---------------------------------------------------------------------------
# render — strict mode
# ---------------------------------------------------------------------------


def test_render_strict_raises_on_missing():
    store = VariableStore()
    with pytest.raises(MissingVariableError) as exc_info:
        render("Hello {name}!", store)
    assert exc_info.value.variable_name == "name"


def test_render_strict_default_is_true():
    with pytest.raises(MissingVariableError):
        render("{missing}", {})


# ---------------------------------------------------------------------------
# render — non-strict mode
# ---------------------------------------------------------------------------


def test_render_non_strict_leaves_missing():
    store = VariableStore()
    store.set("defined", "yes")
    result = render("{defined} and {undefined}", store, strict=False)
    assert result == "yes and {undefined}"


def test_render_non_strict_fills_known():
    result = render("{a} {b}", {"a": "hello"}, strict=False)
    assert "hello" in result
    assert "{b}" in result


# ---------------------------------------------------------------------------
# unused_variables
# ---------------------------------------------------------------------------


def test_unused_variables_none():
    store = VariableStore()
    store.set("name", "Alice")
    assert unused_variables("Hello {name}", store) == []


def test_unused_variables_some():
    store = VariableStore()
    store.set("name", "Alice")
    store.set("task", "code")  # not in template
    result = unused_variables("Hello {name}", store)
    assert result == ["task"]


def test_unused_variables_all():
    store = VariableStore()
    store.set("a", 1)
    store.set("b", 2)
    result = unused_variables("No placeholders.", store)
    assert result == ["a", "b"]


def test_unused_variables_with_dict():
    result = unused_variables("{used}", {"used": 1, "extra": 2})
    assert result == ["extra"]


def test_unused_variables_sorted():
    store = VariableStore()
    store.set("z_var", 1)
    store.set("a_var", 2)
    result = unused_variables("no vars", store)
    assert result == ["a_var", "z_var"]
