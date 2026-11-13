"""Shared stubs for the typed-value tests (X19/X20): a recording provider and form builders.

No live model, no browser: `StubProvider.act` returns a canned reply or raises.
"""

from __future__ import annotations

from typing import Any

from autotester.providers.base import Provider
from autotester.schema.screen_graph import FormField


class StubProvider(Provider):
    id = "stub"

    def __init__(self, reply: Any = None, exc: Exception | None = None) -> None:
        super().__init__()
        self.reply, self.exc = reply, exc
        self.prompts: list[str] = []
        self.schemas: list[Any] = []
        self.prompt_files: list[str | None] = []

    def available(self) -> bool:
        return True

    def act(self, prompt, schema=None, *, prompt_file=None, fed_id=None):
        self.prompts.append(prompt)
        self.schemas.append(schema)
        self.prompt_files.append(prompt_file)
        if self.exc is not None:
            raise self.exc
        return self.reply

    @property
    def calls(self) -> int:
        return len(self.prompts)


class RaisingRedactor:
    """A redactor whose gate always trips (X19(d))."""

    def assert_clean(self, text: str) -> None:
        raise ValueError("raw secret in prompt")


def reply(*values: str, skip: tuple[int, ...] = ()) -> dict:
    """A well-formed reply: one entry per field index, in order, skipping `skip`."""
    rows = [{"index": i, "value": v} for i, v in enumerate(values) if i not in skip]
    return {"values": rows}


def text(name: str = "x", **kw: Any) -> FormField:
    return FormField(name=name, type=kw.pop("type", "text"), role=kw.pop("role", "textbox"), **kw)


def basic_form() -> list[FormField]:
    return [
        text("college", label="College name", placeholder="e.g. MIT"),
        text("city", label="City"),
    ]
