"""What one page-visit observed: its interactive elements and identity inputs.

`ElementRef`/`PageObservation` are B1's minimal slice — `stages/explore.py`
(Track B3) and `stages/screen_identity.py` (B2) extend this file with
`ScreenNode`/`ScreenEdge`/`CrawlFrontier` once the crawl stage itself exists.
`browser/observe.py` is the only producer.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from autotester.core.ids import content_id
from autotester.schema.base import Artifact
from autotester.schema.crawl_guidance import GuidanceAnnotation
from autotester.schema.enums import Action, EdgeOutcome, NodeStatus


class ElementRef(BaseModel):
    """One interactive element found by `browser/enumerate.js`."""

    model_config = ConfigDict(extra="forbid")

    role: str
    name: str = ""
    selector: str
    enabled: bool = True
    visible: bool = True
    obscured: bool = Field(
        default=False,
        description="CSS-visible but covered by something else (a modal veil, a "
        "sticky bar) -- unreachable to a human, so never a crawl candidate, and "
        "reported in an OVERLAY issue so a blocked screen is never silent (AT-227). "
        "Deliberately NOT used by screen identity: `stages/screen_identity.py::"
        "structural_signature` keys on `visible` alone, and its docstring says why "
        "(AT-338 -- this description asserted the opposite for one cycle)",
    )
    href: str | None = None
    is_form_submit: bool = False
    in_row: bool = Field(
        default=False,
        description="inside a table row / list item with siblings — excluded from a "
        "screen's structural signature so two list pages with different rows are one screen",
    )
    target_blank: bool = False
    tag: str = ""
    type: str = Field(
        default="",
        description="the `<input>`'s real type ('password', 'file', 'text', ...), lowercased; "
        "'' for any non-input and for a graph stored before AT-650. The typing gate "
        "(`stages/explore_safety.py::typing_target_allowed`) reads it, never the name alone",
    )
    field_label: str | None = Field(
        default=None, exclude=True,
        description="crawl-guidance G3: set by enumerate.js for a data-bearing form control only "
        "(aria-label / <label> / placeholder text, never the value or option text); '' = none. "
        "In memory only (exclude=True): never persisted, so crawl artifacts are unchanged",
    )
    placeholder: str = Field(
        default="", exclude=True,
        description="X19(c): the field's placeholder text, set by enumerate.js for a field only. "
        "In memory only (exclude=True): never persisted",
    )
    maxlength: int | None = Field(
        default=None, ge=0, exclude=True,
        description="X20(c): the field's declared `maxlength`; None = none declared. "
        "In memory only (exclude=True): never persisted",
    )
    options: list[str] = Field(
        default_factory=list, exclude=True,
        description="X19(c): a `<select>`'s option texts (at most 50). "
        "In memory only (exclude=True): never persisted",
    )
    name_is_value: bool = Field(
        default=False, exclude=True,
        description="True when `name` is the field's own prefilled value or content (enumerate.js "
        "`nameOf` falls back to the `value` attribute / a textarea's text), so a model prompt "
        "must not carry it (X19(c)). In memory only (exclude=True): never persisted",
    )
    overlay: bool = Field(
        default=False, exclude=True,
        description="X28(c): inside an element with role dialog/alertdialog or aria-modal=true. "
        "In memory only (exclude=True): never persisted, so nodes.jsonl is unchanged",
    )
    chrome: bool = Field(
        default=False, exclude=True,
        description="X28(a): inside a header, nav or aside element or a banner / navigation / "
        "complementary landmark. In memory only (exclude=True): never persisted",
    )
    form_ix: int = Field(
        default=-1, exclude=True,
        description="X28(b): index of the enclosing <form> in document.forms, -1 = in no form. "
        "In memory only (exclude=True): never persisted",
    )


class ApiCall(BaseModel):
    """One successful first-party API request a screen made: method + path pattern + status.

    The path is `url_template`'d (ids collapse), query-less and host-less, so it is a stable
    key that can be compared against a reference endpoint map; `count` is how many times the
    crawl saw that exact (method, path, status) while on the screen."""

    model_config = ConfigDict(extra="forbid")

    method: str
    path: str
    status: int
    count: int = 1


class PageObservation(BaseModel):
    """One page-visit's raw material: its url/title and interactive elements."""

    model_config = ConfigDict(extra="forbid")

    url: str
    title: str = ""
    elements: list[ElementRef] = Field(default_factory=list)


class ScreenNode(Artifact):
    """One distinct screen the crawl found. Identity is structural
    (`stages/screen_identity.py::node_from`), never URL-only and never an
    LLM description — the two failure modes the prior attempt hit."""

    id: str = ""
    crawl_id: str
    project: str
    url_template: str
    url_example: str = Field(description="one real URL that produced this identity")
    signature: str = Field(description="content hash of the sorted (role, name) set")
    title: str = ""
    name: str = ""
    depth: int = 0
    status: NodeStatus = NodeStatus.QUEUED
    elements: list[ElementRef] = Field(default_factory=list)
    screenshot_ref: str | None = None
    console_errors: list[str] = Field(default_factory=list)
    failed_requests: list[str] = Field(default_factory=list)
    discovered_by: str | None = Field(default=None, description="the ScreenEdge.id that found it")
    guidance: list[GuidanceAnnotation] | None = Field(
        default=None, description="crawl-guidance (D-119): this screen's rankings, grafted onto "
        "PortalPersona.graph by the persona build")
    api_calls: list[ApiCall] = Field(
        default_factory=list,
        description="successful (status < 400) first-party XHR/fetch requests seen while on "
        "this screen, one row per (method, path pattern, status); [] on a node recorded before "
        "this field existed or one that made none",
    )

    def model_post_init(self, _context: object) -> None:
        if not self.id:
            payload = {"t": self.url_template, "s": self.signature}
            object.__setattr__(self, "id", content_id("node", payload))


class ScreenEdge(Artifact):
    """One candidate action the crawl tried from one screen."""

    id: str = ""
    crawl_id: str
    from_node: str
    to_node: str | None = None
    action: Action
    target: str = Field(description="the element's selector")
    name: str = ""
    outcome: EdgeOutcome
    reason: str | None = None
    error_class: str | None = Field(
        default=None,
        description="for an `errored` edge: the exception class name (e.g. 'TimeoutError') or "
        "'ReturnLost'; `reason` then holds its redacted, single-line, bounded message",
    )
    is_submit: bool | None = Field(
        default=None, description="X28(b)(4): True on an edge that pressed a form's submit; None "
        "(omitted from disk) on every other edge and on a graph written before it",
    )

    def model_post_init(self, _context: object) -> None:
        if not self.id:
            payload = {
                "crawl_id": self.crawl_id, "from": self.from_node,
                "target": self.target, "action": str(self.action),
            }
            object.__setattr__(self, "id", content_id("edge", payload))


class CrawlFrontier(BaseModel):
    """The BFS queue state — persisted so a crash mid-crawl leaves a resumable
    (if not yet auto-resumed, per plan.md's no-fire list) partial graph."""

    model_config = ConfigDict(extra="forbid")

    queue: list[str] = Field(default_factory=list)
    visited: list[str] = Field(default_factory=list)
    actions_used: int = 0
    screens_found: int = 0
    actions_since_new: int = 0
    """X22(b): consecutive actions that counted toward `max_actions` and found no new screen."""

    def spend_action(self) -> None:
        """One action counted toward `max_actions` (typed or clicked), nothing new found yet."""
        self.actions_used += 1
        self.actions_since_new += 1

    def found_screen(self) -> None:
        """A new screen was discovered (the seed included): the no-new run starts over."""
        self.screens_found += 1
        self.actions_since_new = 0


class FormField(BaseModel):
    """One typeable field of a form, as the typed-value generator sees it (X19/X20, D-135).

    `existing` is the field's current value (the account's own data): it feeds the phone
    guard and is NEVER sent to the model. `maxlength` is the field's declared limit."""

    model_config = ConfigDict(extra="forbid")

    name: str = ""
    label: str = ""
    placeholder: str = ""
    type: str = ""
    role: str = ""
    options: list[str] = Field(default_factory=list)
    maxlength: int | None = Field(default=None, ge=0)
    existing: str = ""
    selector: str = Field(
        default="", description="feeds only the rule-table fallback's seed; never sent to a model"
    )


class SyntheticFieldValue(BaseModel):
    """The model's value for one field, addressed by its index in the request."""

    model_config = ConfigDict(extra="forbid")

    index: int = Field(ge=0)
    value: str = Field(max_length=500)


class SyntheticFormValues(BaseModel):
    """The provider's reply for one form (X19(b)): values only, never a control or a URL."""

    model_config = ConfigDict(extra="forbid")

    values: list[SyntheticFieldValue]


class FormValueCache(BaseModel):
    """X20(d): the per-crawl cache of typed-value replies, written to the crawl directory.

    `entries` maps `synthetic_values.form_key` to the RAW (pre-guard) per-field values the model
    returned, aligned with the form's fields; the guards run again on every use."""

    model_config = ConfigDict(extra="forbid")

    entries: dict[str, list[str]] = Field(default_factory=dict)


class TypedValueRecord(BaseModel):
    """X20(e): the post-guard value one typed edge put into one field, as kept in the crawl
    directory (`typed_values.jsonl`) so the typed crawl can be read back. Never the model's raw
    reply; a phone field's own value is never written, a fixed marker stands in for it."""

    model_config = ConfigDict(extra="forbid")

    crawl_id: str
    node_id: str
    selector: str
    action: Action
    value: str


class SharedSkip(BaseModel):
    """X28(a)(7): a shared page-chrome control not pressed again, and where it WAS pressed."""

    model_config = ConfigDict(extra="forbid")

    node_id: str
    selector: str
    name: str = ""
    pressed_on: str


class FormRecord(BaseModel):
    """X28(b)(6): one `forms.jsonl` row per form typed into. Not submitted -> exactly one `reason`:
    no_submit_control | submit_unavailable | refused:<rule> | deferred_destructive | bound:<name>
    | lost_screen | off_domain."""

    model_config = ConfigDict(extra="forbid")

    crawl_id: str
    node_id: str
    fields_typed: int
    submitted: bool
    submit_edge: str | None = None
    reason: str | None = None
