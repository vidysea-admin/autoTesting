// Enumerate interactive elements on the current page. Loaded by
// browser/observe.py via page.evaluate(). Returns an array of
// {role, name, selector, enabled, visible, obscured, href, is_form_submit, in_row,
// target_blank, tag, type, field_label, placeholder, maxlength, options, name_is_value, overlay,
// chrome, form_ix} objects, one per interactive element found.
//
// Selector priority: data-testid > a stable (non-generated-looking) #id >
// [aria-label] > a role+name locator with an nth index > an xpath fallback.
// "in_row" excludes an element from screen-identity's structural signature
// (Track B2) when it sits inside a table row / list item with siblings --
// two list pages differing only in row data should be one screen.
(() => {
  function isVisible(el) {
    const rect = el.getBoundingClientRect();
    if (rect.width === 0 && rect.height === 0) return false;
    const style = window.getComputedStyle(el);
    return style.visibility !== "hidden" && style.display !== "none";
  }

  // AT-227: CSS visibility is not reachability. A control under a modal veil
  // has a non-zero rect and no `display:none`/`visibility:hidden` -- every
  // measure isVisible() knows says "visible" -- and a human cannot click it.
  // Ask the browser who is actually on top at the control's centre instead.
  function isObscured(el) {
    const rect = el.getBoundingClientRect();
    if (rect.width === 0 && rect.height === 0) return false;
    const x = rect.left + rect.width / 2;
    const y = rect.top + rect.height / 2;
    // elementFromPoint returns null for ANY point outside the viewport, so a
    // below-the-fold control would come back "obscured" and the crawl would
    // shrink instead of widening. Unknown is not obscured -- this probe only
    // ever removes a candidate, so it must fail open.
    if (x < 0 || y < 0 || x > window.innerWidth || y > window.innerHeight) return false;
    const top = document.elementFromPoint(x, y);
    if (!top) return false;
    // `top` inside `el` (an icon in a button) or `el` inside `top` (a wrapper
    // reported because the control is pointer-events:none) are both the
    // element itself, not something covering it.
    return !(el === top || el.contains(top) || top.contains(el));
  }

  function roleOf(el) {
    const explicit = el.getAttribute("role");
    if (explicit) return explicit;
    const tag = el.tagName.toLowerCase();
    if (tag === "a" && el.hasAttribute("href")) return "link";
    if (tag === "button") return "button";
    if (tag === "input") {
      const type = (el.getAttribute("type") || "text").toLowerCase();
      if (type === "submit" || type === "button") return "button";
      if (type === "checkbox") return "checkbox";
      if (type === "radio") return "radio";
      return "textbox";
    }
    if (tag === "select") return "combobox";
    if (tag === "textarea") return "textbox";
    if (el.hasAttribute("onclick") || el.tabIndex >= 0) return "button";
    return tag;
  }

  function nameOf(el) {
    const ariaLabel = el.getAttribute("aria-label");
    if (ariaLabel) return ariaLabel.trim();
    const labelledBy = el.getAttribute("aria-labelledby");
    if (labelledBy) {
      const ref = document.getElementById(labelledBy);
      if (ref && ref.innerText) return ref.innerText.trim().slice(0, 60);
    }
    const title = el.getAttribute("title");
    if (title) return title.trim();
    const text = (el.innerText || "").trim();
    if (text) return text.slice(0, 60);
    const alt = el.querySelector && el.querySelector("img[alt]");
    if (alt) return alt.getAttribute("alt").trim();
    const value = el.getAttribute("value");
    if (value) return value.trim();
    return "";
  }

  // crawl-guidance G3: a data-bearing control's NAME can be its value, shown text or option text
  // (nameOf), which must never leave the machine. This reports its label sources only:
  // aria-label, aria-labelledby (never the control itself or what contains it), an associated
  // <label>, a placeholder; the text taken from a label or a labelledby target leaves out every
  // field inside it (textOutsideFields). null = not a data field. Fields: native
  // input/textarea/select, anything inside a select or datalist (options, the customizable-select
  // button), contenteditable, the ARIA value widgets (combobox, textbox, searchbox, spinbutton,
  // listbox, option, slider) under ANY token of a role fallback list, and a button that opens a
  // listbox/tree/grid/dialog (MUI, Ant, react-select). Additive: nameOf, selectors and every
  // other key are unchanged.
  const FIELD_ROLES = ["combobox", "textbox", "searchbox", "spinbutton", "listbox", "option",
    "slider"];
  const FIELD_POPUPS = ["listbox", "tree", "grid", "true", "dialog"];
  function isFieldEl(el) {
    const tag = el.tagName.toLowerCase();
    const caption = ["submit", "button", "reset", "image"].includes(
      (el.getAttribute("type") || "").toLowerCase());
    const roles = (el.getAttribute("role") || "").toLowerCase().split(/\s+/);
    const popup = (el.getAttribute("aria-haspopup") || "").trim().toLowerCase();
    return (["input", "textarea", "select"].includes(tag) && !caption) ||
      el.isContentEditable || roles.some((r) => FIELD_ROLES.includes(r)) ||
      FIELD_POPUPS.includes(popup) || !!el.closest("select, datalist");
  }
  // Rendered text only: a text node under `root` is skipped when an element between it and `root`
  // (root excluded) is display:none / [hidden] / <noscript> / <template> / <script> / <style> /
  // the closed body of a <details>, or when its own parent is visibility:hidden while `root` is
  // visible. `root` itself is read even when hidden (ARIA lets a label target be hidden).
  function hiddenBelow(root, text) {
    const rootHidden = window.getComputedStyle(root).visibility !== "visible";
    for (let n = text, p = text.parentElement; p && p !== root; n = p, p = p.parentElement) {
      const hidden = window.getComputedStyle(p);
      const closed = p.tagName === "DETAILS" && !p.open && n.tagName !== "SUMMARY";
      if (hidden.display === "none" || closed ||
        ["SCRIPT", "STYLE", "NOSCRIPT", "TEMPLATE"].includes(p.tagName)) return true;
      if (n === text && !rootHidden && hidden.visibility !== "visible") return true;
    }
    return false;
  }
  // The text of `root` with every field inside it (and a root that is itself a field) and every
  // hidden descendant left out: a field's text is a value or the option texts, not a caption.
  function textOutsideFields(root) {
    if (isFieldEl(root)) return "";
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    const parts = [];
    for (let t = walker.nextNode(); t; t = walker.nextNode()) {
      let keep = !hiddenBelow(root, t);
      for (let p = t.parentElement; p && keep; p = p === root ? null : p.parentElement) {
        keep = !isFieldEl(p);
      }
      if (keep) parts.push(t.nodeValue);
    }
    return parts.join(" ").replace(/\s+/g, " ").trim();
  }
  function fieldLabelOf(el) {
    if (!isFieldEl(el)) return null;
    const aria = el.getAttribute("aria-label");
    if (aria && aria.trim()) return aria.trim().slice(0, 60);
    const named = (el.getAttribute("aria-labelledby") || "").split(/\s+/)
      .map((id) => document.getElementById(id))
      .filter((n) => n && n !== el && !n.contains(el) && !el.contains(n))
      .map(textOutsideFields).filter(Boolean).join(" ");
    if (named) return named.slice(0, 60);
    const label = el.labels && el.labels[0];
    const text = label ? textOutsideFields(label) : "";
    if (text) return text.slice(0, 60);
    const hint = el.getAttribute("placeholder");
    return hint && hint.trim() ? hint.trim().slice(0, 60) : "";
  }

  function isGeneratedId(id) {
    return /^[0-9]+$/.test(id) || /[0-9a-f]{8}/.test(id) || id.length > 40;
  }

  const seen = new Map(); // role|name -> count, for nth disambiguation
  function selectorFor(el, role, name) {
    const testId = el.getAttribute("data-testid");
    if (testId) return `[data-testid="${testId}"]`;
    if (el.id && !isGeneratedId(el.id)) return `#${el.id}`;
    const ariaLabel = el.getAttribute("aria-label");
    if (ariaLabel) return `[aria-label="${ariaLabel}"]`;
    const key = `${role}|${name}`;
    const nth = seen.get(key) || 0;
    seen.set(key, nth + 1);
    // A <select>'s name is its option texts (nameOf), not its accessible name (a label), so a
    // role+name locator never finds it: it falls through to the xpath fallback below.
    if (name && el.tagName.toLowerCase() !== "select") {
      return `role=${role}[name="${name}"] >> nth=${nth}`;
    }
    // last resort: an xpath by tag + index among same-tag siblings
    let path = "";
    let node = el;
    while (node && node.nodeType === 1 && node !== document.body) {
      let index = 1;
      let sibling = node.previousElementSibling;
      while (sibling) {
        if (sibling.tagName === node.tagName) index += 1;
        sibling = sibling.previousElementSibling;
      }
      path = `/${node.tagName.toLowerCase()}[${index}]${path}`;
      node = node.parentElement;
    }
    return `xpath=/html/body${path}`;
  }

  function inRow(el) {
    let node = el.parentElement;
    let depth = 0;
    while (node && depth < 6) {
      const tag = node.tagName.toLowerCase();
      const role = node.getAttribute("role");
      if (tag === "tr" || tag === "li" || role === "row" || role === "listitem") {
        const siblingCount = node.parentElement ? node.parentElement.children.length : 0;
        return siblingCount > 3;
      }
      node = node.parentElement;
      depth += 1;
    }
    return false;
  }

  // D-135 / X19: what a model needs to write a plausible value for a field, and nothing it must not
  // see. No field's CURRENT value is read here: `name_is_value` only flags that `name` came from the
  // field's own content (value attribute, text, option texts) rather than a label, so the prompt
  // builder can drop it. Option texts are capped (50 x 80 chars).
  function optionsOf(el) {
    if (el.tagName.toLowerCase() !== "select") return [];
    return Array.from(el.options || []).slice(0, 50)
      .map((o) => (o.textContent || "").trim().slice(0, 80)).filter(Boolean);
  }
  function nameIsValue(el) {
    if (!isFieldEl(el)) return false;
    if ((el.getAttribute("aria-label") || "").trim()) return false;
    if ((el.getAttribute("title") || "").trim()) return false;
    const ref = document.getElementById(el.getAttribute("aria-labelledby") || "");
    if (ref && (ref.contains(el) || el.contains(ref))) return true; // a wrapper's text holds the value
    return !(ref && ref.innerText);
  }

  // X28: page chrome (header / nav / aside, or the matching ARIA landmark) and the identity of the
  // enclosing <form> (-1 = none). Both are in-memory only on the Python side. A form's id is given
  // the first time it is seen and kept for the life of the page, in a registry the page cannot
  // enumerate: its place in document.forms would shift when a form is inserted earlier (a cookie
  // form that appears after typing), and the crawl would press the wrong form's submit.
  const CHROME = 'header, nav, aside, [role="banner"], [role="navigation"], ' +
    '[role="complementary"]';
  function formIndex(el) {
    const form = el.form || el.closest("form");
    if (!form) return -1;
    if (!window.__autotesterForms) {
      Object.defineProperty(window, "__autotesterForms", { value: { ids: new WeakMap(), next: 0 } });
    }
    const reg = window.__autotesterForms;
    if (!reg.ids.has(form)) reg.ids.set(form, reg.next++);
    return reg.ids.get(form);
  }

  // X28(c)(1): an overlay that carries no dialog markup, a full-page veil that covers the screen's
  // own controls. Narrowest reading: an element (or an ancestor of the control) that is fixed or
  // absolute, spans the whole viewport, and has a control of the page that is not inside it under
  // it at that control's centre. A full-page app shell holds every control, so it covers none.
  const veils = new Map();
  function isVeil(node, all) {
    if (!veils.has(node)) {
      const pos = window.getComputedStyle(node).position;
      const r = node.getBoundingClientRect();
      const full = (pos === "fixed" || pos === "absolute") && r.left <= 0 && r.top <= 0 &&
        r.right >= window.innerWidth && r.bottom >= window.innerHeight;
      veils.set(node, full && all.some((el) => !node.contains(el) && isObscured(el) &&
        node.contains(document.elementFromPoint(
          el.getBoundingClientRect().left + el.getBoundingClientRect().width / 2,
          el.getBoundingClientRect().top + el.getBoundingClientRect().height / 2))));
    }
    return veils.get(node);
  }
  function inVeil(el, all) {
    for (let n = el; n && n !== document.body && n !== document.documentElement;
      n = n.parentElement) {
      if (isVeil(n, all)) return true;
    }
    return false;
  }

  const SELECTOR = "a, button, input, select, textarea, [onclick], [tabindex]";
  const elements = Array.from(document.querySelectorAll(SELECTOR));
  const out = [];
  for (const el of elements) {
    const role = roleOf(el);
    const name = nameOf(el);
    const tag = el.tagName.toLowerCase();
    const type = (el.getAttribute("type") || "").toLowerCase();
    out.push({
      role: role,
      name: name,
      selector: selectorFor(el, role, name),
      enabled: !el.disabled,
      visible: isVisible(el),
      obscured: isObscured(el),
      href: el.getAttribute("href") || null,
      is_form_submit: tag === "button" && (type === "" || type === "submit") &&
        !!el.closest("form") || (tag === "input" && type === "submit"),
      in_row: inRow(el),
      target_blank: el.getAttribute("target") === "_blank",
      tag: tag,
      type: tag === "input" ? (el.type || "").toLowerCase() : "",
      field_label: fieldLabelOf(el),
      placeholder: el.getAttribute("placeholder") || "",
      maxlength: Number.isInteger(el.maxLength) && el.maxLength >= 0 ? el.maxLength : null,
      options: optionsOf(el),
      name_is_value: nameIsValue(el),
      chrome: !!el.closest(CHROME),
      form_ix: formIndex(el),
      overlay: !!el.closest('[role="dialog"], [role="alertdialog"], [aria-modal="true"]') ||
        inVeil(el, elements),
    });
  }
  return out;
})();
