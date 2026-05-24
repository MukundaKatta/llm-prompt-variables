# llm-prompt-variables

Named variable store with template injection for LLM prompts.

Store prompt variables at runtime and inject them into templates using `{var_name}` placeholders. No external dependencies.

## Install

```bash
pip install llm-prompt-variables
```

## Quick start

```python
from llm_prompt_variables import VariableStore, render

store = VariableStore()
store.set("user_name", "Alice")
store.set("task", "summarise emails")

prompt = render("Hello {user_name}, please {task}.", store)
# "Hello Alice, please summarise emails."
```

## API

### `VariableStore`

| Method | Description |
|--------|-------------|
| `set(name, value)` | Set a variable (overwrites) |
| `set_many(mapping)` | Set multiple at once |
| `get(name, default=None)` | Return value or default |
| `require(name)` | Return value; raise `KeyError` if missing |
| `has(name)` | Check existence |
| `delete(name)` | Remove |
| `clear()` | Remove all |
| `names()` | Sorted list of variable names |
| `to_dict()` | Shallow copy as plain dict |
| `VariableStore.from_dict(d)` | Construct from dict |

### `render(template, variables, *, strict=True)`

Injects `{name}` placeholders from a `VariableStore` or plain dict.

- `strict=True` (default): raises `MissingVariableError` if a placeholder has no value
- `strict=False`: leaves unresolved placeholders unchanged as `{name}`
- Escape literal braces with `{{` and `}}`

### `unused_variables(template, variables)`

Returns variable names that are set but not referenced in the template. Useful for detecting stale variables.

```python
from llm_prompt_variables.core import unused_variables
unused = unused_variables("{name}", {"name": "Alice", "extra": "unused"})
# ["extra"]
```

### `MissingVariableError`

```python
err.variable_name  # name of the missing variable
err.template       # the template that referenced it
```

## License

MIT
