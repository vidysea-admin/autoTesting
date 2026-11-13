"""V4 (X19(c)): a field labelled by a wrapper that contains the field counts as `name_is_value`.

`enumerate.js` names a field from its `aria-labelledby` element's text. When that element wraps
the field itself, the text includes the field's own content, so the name IS the value and the
prompt builder must drop it. Runs the REAL `enumerate.js` in headless Chromium over an in-memory
page (skipped when no browser binary exists); no site is visited.
"""

from __future__ import annotations

from autotester.browser.observe import enumerate_elements

PAGE = """
<div id="wrap">Notes <textarea id="t1" aria-labelledby="wrap">PREFILLED-WRAP</textarea></div>
<input id="self" aria-labelledby="self" value="PREFILLED-SELF-VALUE">
<span id="lab">Comment</span><textarea id="t2" aria-labelledby="lab">other</textarea>
<textarea id="t3">PREFILLED-PLAIN-TEXT</textarea>
"""


def test_a_wrapper_or_self_label_is_name_is_value_and_a_real_label_is_not(page_factory) -> None:
    page, _visit = page_factory
    page.set_content(PAGE)

    by_id = {e.selector: e for e in enumerate_elements(page)}

    assert by_id["#t1"].name_is_value, "the label wraps the field: its text includes the value"
    assert by_id["#self"].name_is_value, "a field labelled by itself"
    assert not by_id["#t2"].name_is_value and by_id["#t2"].name == "Comment"
    assert by_id["#t3"].name_is_value, "no label at all: the name is its own text"
