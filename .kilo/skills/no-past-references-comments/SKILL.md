# No comments that reference past behavior

Avoid writing comments that describe how code "used to" work, what it "no longer" does, or contrast current behavior with a previous state.

## Rule

Comments must describe only what the code does **now**. Never include:

- "No longer X" / "does not X anymore"
- "Used to Y" / "previously Y"
- "Previously the code did Z, now it does W"
- Any historical framing about a past bug, old behavior, or removed transformation

## Why

Comments that reference the past mislead readers into thinking the old behavior might still be relevant, or that the code is in a transitional state. They couple documentation to history that no longer exists. If a behavior changed, the code should simply reflect the current behavior; the comment should describe that current behavior plainly.

## Example

Bad:

```python
def normalize_handle(handle: str) -> str:
    """Normalize a user handle by stripping whitespace and lowercasing.

    Handles are stored and compared exactly as they come from MongoDB. No
    leading ``@`` is stripped or added here.
    """
    return handle.strip().lower()
```

Good:

```python
def normalize_handle(handle: str) -> str:
    """Normalize a user handle by stripping whitespace and lowercasing."""
    return handle.strip().lower()
```

## WHEN

Use this skill when reviewing or writing comments that mention prior behavior, removed transformations, old bugs, or any "used to"/"no longer" framing about the code.
