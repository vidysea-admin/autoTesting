"""Project configuration and the secret contract. One directory per project."""

from __future__ import annotations

import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from autotester.schema.base import Artifact
from autotester.schema.crawl import PermittedControl
from autotester.schema.crawl_guidance import GuidanceOptIn
from autotester.schema.enums import ProviderRole, SourceKind, WritePolicy
from autotester.schema.image_privacy import CEILING_MASK_LIMIT, DEFAULT_MASK_LIMIT
from autotester.schema.intake import SourceOrigin
from autotester.schema.mailbox_ref import SECRET_KEY_PATTERN
from autotester.schema.platform import IMPLICIT_PLATFORM_ID, Platform
from autotester.schema.platform_link import PlatformLink
from autotester.schema.role_account import RoleAccount
from autotester.schema.schedule import ScheduleConfig
from autotester.schema.team_enums import SourceOriginKind
from autotester.schema.user_persona import PERSONA_ID_PATTERN, UXPolicy

DEFAULT_VISION_PROVIDER = "vision-chain"
"""AT-550: the vision provider `vision_ensemble()` substitutes when the
configured `vision` string is empty. Named explicitly so the substitution
is a documented constant, not a bare literal buried in the fallback — and so
`vision_ensemble_defaulted()` below can tell callers when this happened."""


_ATTRIBUTE_NAME = re.compile(r"^[A-Za-z_][\w:.-]*$")


class SecretRef(BaseModel):
    """A declared credential. Holds the KEY and its scope — never the value.

    The value lives only in the repo-root `.env` and is substituted at the
    moment of typing into the browser, scoped to `domains`.
    """

    model_config = ConfigDict(extra="forbid")

    key: str = Field(pattern=SECRET_KEY_PATTERN)
    description: str | None = None
    domains: list[str] = Field(default_factory=list, description="hosts this may be typed into")
    include_subdomains: bool = Field(default=True, strict=True)
    mask_in_screenshot: bool = True

    @field_validator("key")
    @classmethod
    def _reject_value_like(cls, value: str) -> str:
        if len(value) > 64:
            raise ValueError("secret key looks like a value, not a name")
        return value

    @field_validator("domains")
    @classmethod
    def _reject_blank_domains(cls, domains: list[str]) -> list[str]:
        """A blank domain would match an empty host and open the gate (AT-001)."""
        cleaned = [d.strip().lower().lstrip(".") for d in domains]
        if any(not d for d in cleaned):
            raise ValueError("secret domains must be non-empty hostnames")
        return cleaned


class SecretDeclarations(BaseModel):
    """Only `secrets[*].key` of a `project.json`, tolerant of any other shape (env.py reads it)."""

    model_config = ConfigDict(extra="ignore")
    secrets: list[object] = Field(default_factory=list)


class ProviderConfig(BaseModel):
    """Which provider serves each role. Roles are swappable per project.

    AT-542: `vision` may name SEVERAL providers, comma-separated
    (`"gemini,anthropic"`), which run as the video ensemble — the one place
    where agreement between independent readings is the signal itself
    (qa/contracts/video-learning.md). A single name is an ensemble of one and
    is exactly what the F-039 overstatement was: real agreement never ran.
    `for_role` returns the whole string; the analyze callers split it."""

    model_config = ConfigDict(extra="forbid")

    vision: str = DEFAULT_VISION_PROVIDER
    agent: str = "model-chain"
    judge: str = "model-chain"
    vision_allow_gemini_fallback: bool = Field(default=True, strict=True)

    def for_role(self, role: ProviderRole) -> str:
        return getattr(self, str(role))

    def _configured_vision_providers(self) -> list[str]:
        """The vision provider ids explicitly named in `vision`, in order,
        deduplicated — empty when the config is blank/whitespace/commas
        only. No fallback here; shared by `vision_ensemble()` (which applies
        the default) and `vision_ensemble_defaulted()` (which reports
        whether it had to), so the parsing rule lives in exactly one place."""
        seen: list[str] = []
        for name in self.vision.split(","):
            name = name.strip()
            if name and name not in seen:
                seen.append(name)
        return seen

    def vision_ensemble(self) -> list[str]:
        """The vision provider ids in order, deduplicated — the ensemble the
        analyze callers run. One entry = ensemble of one (honest, not an
        error: a single credential must still work)."""
        return self._configured_vision_providers() or [DEFAULT_VISION_PROVIDER]

    def vision_ensemble_defaulted(self) -> bool:
        """AT-550: True when `vision` was empty and `vision_ensemble()`
        substituted `DEFAULT_VISION_PROVIDER` — distinct from an operator who
        explicitly configured that same single provider. An empty config
        falling back to a default must be observable, not silent; callers
        (`ui/routes_sources.py`, `cli_video.py`) record this alongside
        `requested_providers` on the persisted `VideoAnalysis` so a defaulted
        run is never indistinguishable from an explicit one."""
        return not self._configured_vision_providers()


class Source(Artifact):
    """An immutable input the system learned from."""

    id: str = ""
    project: str
    kind: SourceKind
    path: str | None = Field(default=None, description="project-relative, for video/doc")
    text: str | None = Field(default=None, description="inline body, for kind=text")
    url: str | None = None
    sha256: str | None = None
    duration_s: float | None = None
    label: str | None = None
    notes: str | None = None
    recorded_on: str | None = Field(
        default=None, description="ISO date, e.g. the Excel 'Date' column"
    )
    uploaded_by: str | None = Field(
        default=None,
        description="TI11: the signed-in member's email, set by the server from the session -- "
                    "never from a form field. None (rows older than the field) is owned by "
                    "nobody and so matches only @all.",
    )
    uploaded_at: datetime | None = Field(default=None, description="TI11: server UTC time")
    origin: SourceOrigin | SourceOriginKind | None = Field(
        default=None,
        description="TI11/TF6: how it arrived. Either the bare `SourceOriginKind` (a source with "
                    "no detail model, e.g. a recording) or exactly one detail model (upload file "
                    "name, zip archive + member, Drive file id) whose `kind` is that same enum. "
                    "None predates provenance. Not part of the content-derived id.",
    )

    def model_post_init(self, _context: object) -> None:
        if not self.id:
            from autotester.core.ids import content_id

            key = self.sha256 or self.url or self.text or self.path or self.label
            object.__setattr__(self, "id", content_id("src", {"k": str(self.kind), "v": key}))


class TrackerConfig(BaseModel):
    """Where a project's confirmed bugs go (Group 10, T-205/TF6 placeholder).

    Deliberately empty: G6 adds the tracker fields here, in place. Until then `{}` is the only
    value it accepts, and `Project.tracker` is `None` (no tracker)."""

    model_config = ConfigDict(extra="forbid")


class Project(Artifact):
    """Everything the system needs to test one product."""

    slug: str = Field(pattern=r"^[a-z][a-z0-9-]*$")
    name: str
    base_url: str
    allowed_domains: list[str] = Field(
        default_factory=list,
        description="the browser may only be driven here; secrets scoped within",
    )
    write_policy: WritePolicy = WritePolicy.READ_ONLY
    production: bool = Field(
        default=False,
        description="D-088: base_url is a PRODUCTION environment. Machine-readable, so "
                    "`explore_consent.covering_approval` can require a signed human-granted "
                    "`production: true` approval and refuse an account-derived or "
                    "non-production row. Default False; declared, never inferred from the host.",
    )
    crawl_typing: bool | None = None  # D-134: test demo account, may type; None=off, never written
    max_parallel: int = Field(
        default=1, ge=1,
        description="ceiling on concurrently-running cases (T-173/D-041); the run's actual N "
                    "is min(this, a measured RAM/CPU budget) -- see stages/parallel_run.py",
    )
    permitted_surface: list[PermittedControl] = Field(
        default_factory=list,
        description="coverage.md V9: the controls the supplied account's role PERMITS — the "
                    "denominator a crawl's coverage figure is measured against. Empty means "
                    "the permitted surface is UNKNOWN, and coverage reports its denominator "
                    "as screens-reached instead of silently claiming permission coverage. "
                    "Declaring it never narrows a run (qa/gates/write-policy-tier.md): the "
                    "account's own permissions are the scope, and this only names them so a "
                    "control never reached can be listed rather than vanish from the figure.",
    )
    secrets: list[SecretRef] = Field(default_factory=list)
    providers: ProviderConfig = Field(default_factory=ProviderConfig)
    test_id_attributes: list[str] = Field(
        default_factory=list,
        description="T-176/SR4: ordered test-id attributes (e.g. data-testid, data-qa) a script's "
                    "locators may use, first one present on the element wins; nothing off the "
                    "list is ever used. Empty (the default) means role/label only.",
    )
    headed: bool = Field(default=True, description="real visible browser by default")
    image_mask_limit: float = Field(
        default=DEFAULT_MASK_LIMIT, gt=0, le=CEILING_MASK_LIMIT,
        description="AT-1384: the cumulative text-mask fraction past which a screenshot is "
                    "withheld instead of delivered. Every text band is masked whatever this is; "
                    "it only decides when a mostly-text image is withheld, so it can never "
                    "exceed the ceiling. Measured per product from its real dashboards.",
    )
    description: str | None = None
    login_case_id: str | None = Field(
        default=None,
        description="the case a crawl logs in with before exploring — declared once, here, "
                    "and used by every entry point (X17); None means the product is crawled "
                    "signed out",
    )
    user_persona_ref: str | None = Field(
        default=None, pattern=PERSONA_ID_PATTERN,
        description="T-190: the default advisory UserPersona (an id in user_personas.jsonl); "
                    "a Case's own ref overrides it. Never read by grading (PU4)",
    )
    ux_policy: UXPolicy = Field(default_factory=UXPolicy)
    schedule: ScheduleConfig | None = Field(
        default=None,
        description="T-205/TF6, G5: when the scheduler runs this project; None means manual "
                    "(the Test button only)",
    )
    tracker: TrackerConfig | None = Field(
        default=None,
        description="T-205/TF6, G6: where confirmed bugs go; None means no tracker",
    )
    platforms: list[Platform] | None = Field(
        default=None,
        description="G11 MP1/MP3: the linked products. None (an old project) reads as ONE implicit "
                    "platform of base_url/allowed_domains (`effective_platforms`), never written",
    )
    crawl_guidance: GuidanceOptIn | None = Field(
        default=None, description="crawl-guidance G5: the per-project egress opt-in; None = OFF")
    platform_links: list[PlatformLink] | None = Field(
        default=None, description="G11 MP1: declared hops between platform ids")
    role_accounts: list[RoleAccount] | None = Field(
        default=None, description="G11 MP2: accounts as env KEYS only, never values")

    @field_validator("test_id_attributes")
    @classmethod
    def _attribute_names_only(cls, names: list[str]) -> list[str]:
        """Names land in an attribute selector, so only plain attribute names pass."""
        bad = [n for n in names if not _ATTRIBUTE_NAME.match(n)]
        if bad or len(set(names)) != len(names):
            raise ValueError(f"test_id_attributes must be distinct attribute names, got {names}")
        return names

    @model_validator(mode="after")
    def _platform_references_resolve(self) -> Project:
        """MP1: no duplicate ids, and every link end and account platform names a declared one."""
        ids = [p.id for p in self.platforms] if self.platforms else [IMPLICIT_PLATFORM_ID]
        accounts = self.role_accounts or []
        for what, seen in (("platform", ids), ("role account", [a.id for a in accounts])):
            if len(set(seen)) != len(seen):
                raise ValueError(f"duplicate {what} id in {seen}")
        refs = [(f"link {i}", end) for i, link in enumerate(self.platform_links or [])
                for end in (link.from_platform, link.to_platform)]
        refs += [(f"role account {a.id}", a.platform_id) for a in accounts]
        dangling = [f"{who} names undeclared platform {pid!r}"
                    for who, pid in refs if pid not in ids]
        if dangling:
            raise ValueError("; ".join(dangling))
        return self

    def effective_platforms(self) -> list[Platform]:
        """The declared platforms, or the ONE implicit platform an old project is (MP3).

        Computed on read; the implicit one is never stored, so a write-back stays byte-identical."""
        if self.platforms:
            return list(self.platforms)
        return [Platform(id=IMPLICIT_PLATFORM_ID, name=self.name, base_url=self.base_url,
                         allowed_domains=list(self.allowed_domains),
                         login_case_id=self.login_case_id)]

    def secret(self, key: str) -> SecretRef | None:
        return next((s for s in self.secrets if s.key == key), None)

    def allows_domain(self, host: str) -> bool:
        """True when `host` is the base host or an allowed domain (or subdomain)."""
        candidates = list(self.allowed_domains)
        return any(host == d or host.endswith(f".{d}") for d in candidates)
