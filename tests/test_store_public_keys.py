"""mongo-store M56 (D-143): the store's secret gate leaves out a value declared public in source,
and nothing else. Every case is planted in a document write AND a blob write. Fake Mongo only,
a temporary `.env`, made-up values; the real repo `.env` is never read.
"""

from __future__ import annotations

import ast
import json
import re
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from credential_store_support import CredRig, make_rig
from session_store_support import NOW, PROJECT, cookie

from autotester.browser import profiles
from autotester.browser.profiles import save_session
from autotester.browser.secrets import SecretStore
from autotester.core import env as core_env
from autotester.store import mongo_routes as routes
from autotester.store.blobs import BlobRefused, FileBlobStore
from autotester.store.mongo_backend import (
    MongoBackend,
    default_backend,
    default_store,
    reset_default_backend,
)
from autotester.store.mongo_routes import StoreSecretRefused, repo_redactor
from autotester.ui.env_editor import put_credentials

SRC = Path(__file__).resolve().parents[1] / "src" / "autotester"
PUB = "PATHLYNKS_USER_LOGIN_URL"
V = "https://login.example.test/app"
OTHER = "Qv7-other-secret-1"


@pytest.fixture
def rig(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[CredRig]:
    with make_rig(tmp_path, monkeypatch).live() as live:
        yield live


def write_env(rig: CredRig, lines: dict[str, str]) -> None:
    (rig.root / ".env").write_text("".join(f"{k}={v}\n" for k, v in lines.items()), "utf-8")


def _took(call: Callable[[], Any], refusal: type[Exception]) -> bool:
    try:
        call()
    except refusal:
        return False
    return True


def accepted(rig: CredRig, text: str, extra: dict[str, str] | None = None) -> dict[str, bool]:
    """Does each gate take `text`? Three document writes and two blob writes, built fresh."""
    reset_default_backend()
    docs = default_backend() if extra is None else MongoBackend(default_store(),
                                                                repo_redactor(extra))
    blobs = FileBlobStore(rig.root.parent / "blobs",
                          redactor=None if extra is None else (lambda: repo_redactor(extra)))
    row, doc = json.dumps({"id": "7", "n": text}), StoreSecretRefused
    return {
        "put": _took(lambda: docs.put("projects/p/x.json", f"see {text} here"), doc),
        "append": _took(lambda: docs.append_row("projects/p/issues.jsonl", row), doc),
        "upsert": _took(lambda: docs.upsert_row("projects/p/issues.jsonl", "id", "7", row), doc),
        "body": _took(lambda: blobs.put("shots/a.txt", f"see {text}".encode(), kind="page",
                                        masked=True, content_type="text/plain"), BlobRefused),
        "ctype": _took(lambda: blobs.put("shots/b.bin", b"x", kind="page", masked=True,
                                         content_type=f"text/plain; n={text}"), BlobRefused),
    }


def passes(result: dict[str, bool]) -> None:
    assert set(result.values()) == {True}, result


def refused(result: dict[str, bool]) -> None:
    assert set(result.values()) == {False}, result


def hold_value(source: str, monkeypatch: pytest.MonkeyPatch) -> str:
    if source == "credential":
        put_credentials("pl", {"PL_PASS": V})
        return "PL_PASS@store"
    if source == "uri":
        monkeypatch.setattr(routes, "mongo_uri", lambda root=None: V)
        return routes.MONGO_URI_ENV
    assert save_session(PROJECT, "t1", {"cookies": [cookie("sid", V)], "origins": []}, now=NOW)
    return next(k for k, v in profiles.stored_session_values().items() if v == V)


def test_a_declared_public_value_passes_both_gates_and_nothing_else_does(rig: CredRig) -> None:
    write_env(rig, {PUB: V, "OTHER_SECRET": OTHER})
    passes(accepted(rig, V))
    refused(accepted(rig, OTHER))


def test_a_public_value_passes_in_a_blob_key_too(rig: CredRig) -> None:
    write_env(rig, {PUB: "login-example-test", "OTHER_SECRET": OTHER})
    store = FileBlobStore(rig.root.parent / "blobs")  # the default list: repo_redactor
    store.put("shots/login-example-test.png", b"x", kind="page", masked=True)
    with pytest.raises(BlobRefused):
        store.put(f"shots/{OTHER}.png", b"x", kind="page", masked=True)


@pytest.mark.parametrize("pair", [("OTHER_URL", "https://other.example.test/x"),
                                  ("PATHLYNKS_ADMIN_URL", "https://admin.example.test/y"),
                                  ("PLAIN_NOTE", "Qv7-plain-note-3")])
def test_c1_every_other_env_value_stays_refused_even_url_shaped(
        rig: CredRig, pair: tuple[str, str]) -> None:
    write_env(rig, {PUB: V, pair[0]: pair[1]})
    refused(accepted(rig, pair[1]))
    passes(accepted(rig, V))


def test_c2_the_value_also_under_a_non_public_env_key_stays_refused(rig: CredRig) -> None:
    write_env(rig, {PUB: V, "SECOND_LOGIN": V})
    refused(accepted(rig, V))


@pytest.mark.parametrize("where", [("pl", "PL_PASS"), ("other", "OTHER_URL"), ("pl", PUB)])
def test_c3_a_stored_credential_equal_to_the_value_keeps_it_refused(
        rig: CredRig, where: tuple[str, str]) -> None:
    write_env(rig, {PUB: V})
    put_credentials(where[0], {where[1]: V})
    refused(accepted(rig, V))


def test_c3_a_stored_credential_under_the_public_name_is_refused_but_gives_no_cover(
        rig: CredRig) -> None:
    write_env(rig, {PUB: V})
    put_credentials("pl", {PUB: "Qv7-stored-other-4"})
    refused(accepted(rig, "Qv7-stored-other-4"))
    passes(accepted(rig, V))


@pytest.mark.parametrize("source", ["session", "uri"])
def test_c4_c5_a_stored_session_or_the_mongo_uri_equal_to_the_value_keeps_it_refused(
        rig: CredRig, monkeypatch: pytest.MonkeyPatch, source: str) -> None:
    write_env(rig, {PUB: V})
    hold_value(source, monkeypatch)  # the URI is shown to the list only
    assert not repo_redactor().is_clean(V)
    refused(accepted(rig, V))


@pytest.mark.parametrize("label", [PUB, "RUN_LABEL"])
def test_c6_an_extra_value_stays_refused_whatever_its_label(rig: CredRig, label: str) -> None:
    write_env(rig, {PUB: V})
    refused(accepted(rig, V, extra={label: V}))
    refused(accepted(rig, "Qv7-extra-5", extra={label: "Qv7-extra-5"}))
    passes(accepted(rig, V, extra={"RUN_LABEL": "Qv7-extra-5"}))


@pytest.mark.parametrize("blank", ['"   "', '""'])
def test_c7_a_blank_value_under_a_public_key_stays_as_today(
        rig: CredRig, monkeypatch: pytest.MonkeyPatch, blank: str) -> None:
    monkeypatch.setattr(core_env, "PUBLIC_ENV_KEYS", frozenset({PUB, "PUBLIC_B_URL"}))
    write_env(rig, {PUB: V, "PUBLIC_B_URL": blank})
    passes(accepted(rig, V))
    result = accepted(rig, "a   b")
    assert set(result.values()) == ({False} if blank == '"   "' else {True}), result


def test_c7_a_whitespace_only_public_value_is_never_declared_public(rig: CredRig) -> None:
    write_env(rig, {PUB: '"   "'})
    refused(accepted(rig, "a   b"))


@pytest.mark.parametrize("source", ["credential", "uri", "session"])
def test_c8_a_colliding_extra_label_cannot_hide_the_source_holding_the_value(
        rig: CredRig, monkeypatch: pytest.MonkeyPatch, source: str) -> None:
    write_env(rig, {PUB: V})
    label = hold_value(source, monkeypatch)
    refused(accepted(rig, V, extra={label: "Qv7-zzzzzz-1"}))


@pytest.mark.parametrize("source", ["credential", "session"])
def test_c9_a_gate_built_while_the_value_was_exempt_refuses_it_after_rearm(
        rig: CredRig, monkeypatch: pytest.MonkeyPatch, source: str) -> None:
    write_env(rig, {PUB: V})
    passes(accepted(rig, V))  # the default document gate is built here, V exempt
    docs = default_backend()
    hold_value(source, monkeypatch)
    docs.rearm()
    with pytest.raises(StoreSecretRefused):
        docs.put("projects/p/y.json", f"see {V}")


def test_d1_a_listed_value_inside_the_public_one_keeps_it_refused(rig: CredRig) -> None:
    write_env(rig, {PUB: V, "SECOND": "login.example.test"})
    refused(accepted(rig, V))
    refused(accepted(rig, "login.example.test"))


def test_d2_the_public_value_inside_a_longer_listed_value(rig: CredRig) -> None:
    write_env(rig, {PUB: V, "LONG": f"{V}?token=Qv7-t"})
    passes(accepted(rig, V))
    refused(accepted(rig, f"{V}?token=Qv7-t"))


def test_d3_case_and_trailing_slash_variants_are_different_values(rig: CredRig) -> None:
    upper = V.upper()
    write_env(rig, {PUB: V, "UP": upper, "SLASH": V + "/"})
    assert repo_redactor().is_clean(V)  # V itself is off the list; the variants are on it
    refused(accepted(rig, upper))
    refused(accepted(rig, V + "/"))


def test_e_the_process_environment_adds_no_exemption_and_no_refusal(
        rig: CredRig, monkeypatch: pytest.MonkeyPatch) -> None:
    write_env(rig, {PUB: V})
    monkeypatch.setenv(PUB, "https://other.example.test/proc")
    passes(accepted(rig, V))
    passes(accepted(rig, "https://other.example.test/proc"))  # as before: not listed


def test_e_no_env_file_leaves_the_list_as_before(rig: CredRig) -> None:
    put_credentials("pl", {"PL_PASS": OTHER})
    assert not (rig.root / ".env").exists()
    refused(accepted(rig, OTHER))
    passes(accepted(rig, V))


def test_f_masking_and_the_prompt_gate_still_hold_the_value(rig: CredRig) -> None:
    from autotester.ui.error_pages import _repo_redactor

    write_env(rig, {PUB: V})
    secrets = SecretStore.load(PROJECT, rig.root / ".env", strict=False)
    assert V not in secrets.redactor().scrub(f"x {V}")
    with pytest.raises(ValueError):
        secrets.guard_prompt(f"prompt {V}")
    assert V not in _repo_redactor().scrub(f"x {V}")
    assert secrets.public_values() == frozenset({V})


def test_f_public_values_is_empty_when_another_key_holds_the_value(rig: CredRig) -> None:
    write_env(rig, {PUB: V, "SECOND": V})
    assert SecretStore.load(PROJECT, rig.root / ".env", strict=False).public_values() == frozenset()


def _names_repo_redactor(path: Path) -> bool:
    """The module defines `repo_redactor` or imports it (a docstring that names it does not)."""
    for node in ast.walk(ast.parse(path.read_text("utf-8"))):
        if isinstance(node, ast.FunctionDef) and node.name == "repo_redactor":
            return True
        if isinstance(node, ast.ImportFrom) and any(a.name == "repo_redactor" for a in node.names):
            return True
    return False


def test_f_only_the_two_gates_take_their_list_from_repo_redactor() -> None:
    users = {p.relative_to(SRC).as_posix() for p in SRC.rglob("*.py") if _names_repo_redactor(p)}
    assert users == {"store/mongo_routes.py", "store/mongo_backend.py", "store/blobs.py"}


def _keys_docstring() -> str:
    tree = ast.parse((SRC / "core" / "env.py").read_text("utf-8"))
    for node, after in zip(tree.body, tree.body[1:], strict=False):
        if (isinstance(node, ast.AnnAssign) and getattr(node.target, "id", "") == "PUBLIC_ENV_KEYS"
                and isinstance(after, ast.Expr) and isinstance(after.value, ast.Constant)):
            return str(after.value.value)
    raise AssertionError("PUBLIC_ENV_KEYS has no docstring")


def test_g_the_rule_is_defined_once_and_both_callers_call_it() -> None:
    defs = [p.relative_to(SRC).as_posix() for p in SRC.rglob("*.py")
            if re.search(r"def public_env_values\b", p.read_text("utf-8"))]
    assert defs == ["core/env.py"]
    for caller in ("browser/secrets.py", "store/mongo_routes.py"):
        assert "public_env_values(" in (SRC / caller).read_text("utf-8")


def test_h_the_docstring_names_every_reader() -> None:
    doc = _keys_docstring()
    for named in ("SecretStore.public_values", "ui/credential_guard.py",
                  "providers/litellm_provider.py", "_env_secret_values",
                  "store/mongo_routes.py", "repo_redactor"):
        assert named in doc, named
    assert "only `SecretStore.public_values()` consults" not in doc


def test_h_every_module_naming_the_set_or_the_rule_is_in_the_docstring() -> None:
    doc = _keys_docstring()
    readers = {p.relative_to(SRC).as_posix() for p in SRC.rglob("*.py")
               if p != SRC / "core" / "env.py"
               and re.search(r"PUBLIC_ENV_KEYS|public_env_values|public_values",
                             p.read_text("utf-8"))}
    assert readers >= {"browser/secrets.py", "providers/litellm_provider.py",
                       "ui/credential_guard.py", "store/mongo_routes.py"}
    assert {r for r in readers if r not in doc} == set()


def test_i_the_public_key_literal_is_unchanged() -> None:
    assert frozenset({"PATHLYNKS_USER_LOGIN_URL"}) == core_env.PUBLIC_ENV_KEYS
