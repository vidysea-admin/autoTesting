"""The HTML of the video portal: player page, request-access page, shared list, requests list."""

from __future__ import annotations

from html import escape

from autotester.schema.auth import Group, User
from autotester.schema.project import Source
from autotester.schema.team_enums import AccessRequestStatus
from autotester.schema.video_share import AccessRequest, VideoComment
from autotester.ui import theme

RefusedComment = tuple[str, str, str] | tuple[str, str, str, str | None, str | None]

SEEK_SCRIPT = """<script>(() => {
  const root = document.getElementById('video-review'), find = css => root.querySelector(css);
  const video = find('video'), still = find('canvas');
  const marker = find('.review-pin'), status = find('[role="status"]');
  const expand = find('[data-expand]'), pick = find('[data-pick]'), now = find('[data-now]');
  const time = find('#at_s'), x = find('#pin_x'), y = find('#pin_y');
  function endPicking() {
    still.hidden = true;
    if (pick) {
      pick.setAttribute('aria-pressed', 'false'); pick.textContent = 'Place pin on frame';
    }
  }
  function resetMarker() {
    marker.hidden = true;
    find('[aria-current]')?.removeAttribute('aria-current');
  }
  function place(px, py, seconds) {
    marker.dataset.time = seconds;
    marker.style.left = (100 * px) + '%';
    marker.style.top = (100 * py) + '%';
    marker.hidden = false;
  }
  function draftPoint() {
    resetMarker();
    const valid = [x, y].every(({value}) => value.trim() && +value >= 0 && +value <= 1);
    if (valid && time.value.trim() && video.paused
        && video.readyState >= 1 && Math.abs(Number(time.value) - video.currentTime) < 1e-6) {
      place(x.value, y.value, time.value);
    }
  }
  function updateMedia() {
    const ready = !video.error && video.readyState >= 1 && video.videoWidth > 0;
    if (ready) root.style.setProperty('--ratio', video.videoWidth / video.videoHeight);
    status.textContent = video.error ? 'Recording unavailable. Comments are still accessible.'
      : video.readyState < 2 ? 'Loading recording…' : '';
    root.querySelectorAll('[data-seek], [data-now]').forEach(button => button.disabled = !ready);
    if (pick) pick.disabled = !ready || video.readyState < 2 || video.seeking;
    if (ready && time?.form.hasAttribute('data-refused')) {
      time.form.removeAttribute('data-refused');
      const seconds = Number(time.value);
      if (time.value.trim() && Number.isFinite(seconds) && seconds >= 0
          && seconds <= video.duration) {
        video.currentTime = seconds; draftPoint();
      }
    }
    if (!ready) { endPicking(); resetMarker(); }
  }
  function setExpanded(on) {
    root.classList.toggle('expanded', on);
    expand.setAttribute('aria-expanded', String(on));
    expand.textContent = on ? 'Return to normal view' : 'Expand player';
  }
  expand.onclick = () => setExpanded(!root.classList.contains('expanded'));
  document.addEventListener('keydown', event => {
    if (event.key !== 'Escape') return;
    if (!still.hidden) { endPicking(); pick.focus(); }
    if (root.classList.contains('expanded')) { setExpanded(false); expand.focus(); }
  });
  root.addEventListener('click', event => {
    const seek = event.target.closest('[data-seek]');
    if (!seek || seek.disabled) return;
    endPicking(); resetMarker(); video.pause();
    video.currentTime = Number(seek.dataset.seek);
    seek.setAttribute('aria-current', 'true');
    if (seek.dataset.x !== undefined) place(seek.dataset.x, seek.dataset.y, seek.dataset.seek);
    else video.play().catch(() => updateMedia());
  });
  if (pick) {
    now.onclick = () => { video.pause(); time.value = video.currentTime; draftPoint(); };
    pick.onclick = () => {
      if (!still.hidden) { endPicking(); return; }
      video.pause(); resetMarker();
      still.width = video.videoWidth; still.height = video.videoHeight;
      still.getContext('2d').drawImage(video, 0, 0);
      still.hidden = false;
      pick.setAttribute('aria-pressed', 'true'); pick.textContent = 'Cancel pin placement';
    };
    still.onclick = event => {
      const box = still.getBoundingClientRect();
      x.value = (event.clientX - box.left) / box.width;
      y.value = (event.clientY - box.top) / box.height;
      time.value = video.currentTime;
      endPicking(); draftPoint(); find('#pin-fields').open = true; find('#text').focus();
    };
    find('[data-clear]').onclick = () => { x.value = y.value = ''; endPicking(); resetMarker(); };
    for (const input of [time, x, y]) input.addEventListener('input', draftPoint);
  }
  video.addEventListener('play', () => { endPicking(); marker.hidden = true; });
  const checkTime = () => {
    if (!marker.hidden && Math.abs(Number(marker.dataset.time) - video.currentTime) > 1e-6) {
      resetMarker();
    }
  };
  video.addEventListener('timeupdate', checkTime);
  video.addEventListener('seeking', () => { endPicking(); checkTime(); updateMedia(); });
  const events = ['loadedmetadata', 'loadeddata', 'seeked', 'resize', 'error', 'emptied'];
  for (const name of events) video.addEventListener(name, updateMedia);
  updateMedia();
})();</script>"""


def esc(value: object) -> str:
    return escape(str(value), quote=True)


def time_label(seconds: float) -> str:
    whole = int(seconds)
    carry, millis = divmod(round((seconds - whole) * 1000), 1000)
    whole += carry
    h, rest = divmod(whole, 3600)
    m, s = divmod(rest, 60)
    clock = f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"
    return clock + (f".{millis:03d}".rstrip("0") if millis else "")


def _form(action: str, inner: str, label: str, css: str = "btn btn-sm") -> str:
    return (f"<form method='post' action='{esc(action)}' style='display:inline'>{inner}"
            f"<button class='{css}' type='submit'>{esc(label)}</button></form>")


def request_access_page(post_path: str, existing: AccessRequest | None = None) -> str:
    """What a signed-in person without access sees: no title, no player, only how to ask. The
    same page answers an unknown video, so it cannot be used to find out what exists (TP1/TP3)."""
    status = ""
    if existing is not None and existing.status is AccessRequestStatus.PENDING:
        status = "<p><strong>Your request is waiting for a decision.</strong></p>"
    elif existing is not None and existing.status is AccessRequestStatus.DECLINED:
        status = "<p>Your last request was declined. You can ask again.</p>"
    body = (
        "<h1>You do not have access to this video</h1>" + status
        + "<p>Ask for access. Your request goes to the person who uploaded the video, a "
        "sub-admin of its project, or an admin. You will see the answer here and under "
        "<a href='/shared'>Videos</a>.</p>"
        + _form(post_path, "", "Request access", "btn btn-primary"))
    return theme.page("Request access", theme.card(body))


def request_sent_page() -> str:
    body = ("<h1>Request sent</h1><p>If the video exists, the people who can approve it have "
            "been asked. Check <a href='/shared'>Videos</a> for the answer.</p>")
    return theme.page("Request sent", theme.card(body))


def _comment_li(c: VideoComment, base: str, *, can_edit: bool, can_delete: bool,
                can_promote: bool) -> str:
    edited = " <em>(edited)</em>" if c.edited_at else ""
    promoted = " <em>(pointer)</em>" if c.pointer_line else ""
    acts = ""
    if can_edit:
        acts += (f"<details style='display:inline'><summary>Edit</summary>"
                 f"<form method='post' action='{base}/comments/{c.id}/edit'>"
                 f"<label for='edit-{c.id}'>Comment text</label>"
                 f"<textarea id='edit-{c.id}' name='text' required maxlength='2000'>"
                 f"{esc(c.text)}</textarea><button class='btn btn-sm' type='submit'>Save"
                 "</button></form></details> ")
    if can_delete:
        acts += _form(f"{base}/comments/{c.id}/delete", "", "Delete")
    if can_promote and not c.pointer_line:
        acts += _form(f"{base}/comments/{c.id}/promote", "", "Make a pointer")
    pin = "" if c.pin_x is None else f" data-x='{c.pin_x}' data-y='{c.pin_y}'"
    label = time_label(c.at_s) + (" · Pin" if pin else "")
    return (f"<li id='comment-{c.id}'><button type='button' class='btn btn-sm' disabled "
            f"data-seek='{str(c.at_s).removesuffix('.0')}'{pin}>{label}</button> "
            f"<strong>{esc(c.author)}</strong>: "
            f"<span class='comment-text'>{esc(c.text)}</span>{edited}{promoted} {acts}</li>")


def _comment_form(base: str, refused: RefusedComment | None = None) -> str:
    """Restore the raw draft, including malformed coordinates, after a refused POST."""
    message, at_s, text, *coords = refused or ("", "0", "")
    pin_x, pin_y = coords or ("", "")
    note = f"<p class='error' role='alert'>{esc(message)}</p>" if message else ""
    restore = " data-refused" if refused else ""
    return f"""{note}<form method='post' action='{base}/comments'{restore}>
      <div class='field'><label for='at_s'>Time in seconds</label>
      <input id='at_s' name='at_s' type='text' inputmode='decimal' value='{esc(at_s)}' required>
      <button class='btn btn-sm' type='button' data-now disabled>Use current time</button></div>
      <details id='pin-fields' {'open' if pin_x or pin_y else ''}>
      <summary>Pin coordinates (optional)</summary>
      <label>Horizontal (0 left to 1 right)
        <input id='pin_x' name='pin_x' inputmode='decimal' value='{esc(pin_x or "")}'></label>
      <label>Vertical (0 top to 1 bottom)
        <input id='pin_y' name='pin_y' inputmode='decimal' value='{esc(pin_y or "")}'></label>
      <button class='btn btn-sm' type='button' data-clear>Remove pin</button></details>
      <div class='field'><label for='text'>Comment</label>
      <textarea id='text' name='text' required maxlength='2000'>{esc(text)}</textarea></div>
      <button class='btn btn-primary' type='submit'>Add comment</button></form>"""


def _share_panel(base: str, link_since: str | None, people: list[str]) -> str:
    live = (f"<p>A share link is live (made {esc(link_since)}). Opening it needs sign-in and "
            "gives nothing by itself.</p>" if link_since else "<p>No share link yet.</p>")
    who = "".join(f"<li>{esc(e)}</li>" for e in people) or "<li>nobody yet</li>"
    add = (f"<form method='post' action='{base}/shares'>"
           "<div class='field'><label for='share-email'>Account email</label>"
           "<input id='share-email' name='email' type='email' required></div>"
           "<div class='field'><label for='share-change'>Change</label>"
           "<select id='share-change' name='change'><option value='add'>share with</option>"
           "<option value='remove'>stop sharing with</option></select></div>"
           "<button class='btn btn-sm' type='submit'>Save</button></form>")
    return (live + _form(f"{base}/share-link", "", "Create a new share link")
            + (_form(f"{base}/share-link/revoke", "", "Revoke the link") if link_since else "")
            + f"<h3>Shared with</h3><ul>{who}</ul>" + add)


def player_page(slug: str, source: Source, comments: list[VideoComment], *, viewer: str,
                moderator: bool, can_comment: bool, can_promote: bool,
                share: tuple[str | None, list[str]] | None,
                refused: RefusedComment | None = None, review_html: str = "") -> str:
    base = f"/projects/{esc(slug)}/videos/{esc(source.id)}"
    items = "".join(_comment_li(
        c, base, can_edit=can_comment and c.author == viewer,
        can_delete=can_comment and (c.author == viewer or moderator),
        can_promote=can_promote) for c in comments) or "<li>No comments yet.</li>"
    pick = ("<button type='button' class='btn btn-sm' data-pick aria-pressed='false' disabled>"
            "Place pin on frame</button>" if can_comment else "")
    player = f"""<div class='review-stage'><div class='review-frame'>
      <video id='player' controls playsinline preload='metadata' src='{base}/media'></video>
      <canvas hidden aria-label='Tap a point on the paused frame'></canvas>
      <i class='review-pin' aria-hidden='true' hidden></i></div></div>
      <button class='btn btn-sm' type='button' data-expand aria-expanded='false'>
        Expand player</button>
      {pick}<span role='status'>Loading recording…</span>"""
    body = (theme.breadcrumb(("Videos", "/shared"), (esc(source.label or source.id), None))
            + f"<section id='video-review'><h1>{esc(source.label or 'Video')}</h1>"
            + theme.card(player)
            + theme.card(f"<ul class='comments'>{items}</ul>"
                         + (_comment_form(base, refused) if can_comment else ""), title="Comments"))
    body += "</section>" + review_html
    if share is not None:
        body += theme.card(_share_panel(base, share[0], share[1]), title="Share")
    html = theme.page(esc(source.label or "Video"), body + SEEK_SCRIPT)
    viewport = "<meta name='viewport' content='width=device-width, initial-scale=1'>"
    return html.replace("<title>", viewport + "<title>", 1)


def share_link_page(link: str, back: str) -> str:
    body = ("<h1>Share link created</h1><p>Copy it now; it is not shown again. Anyone who "
            "opens it must sign in, and only people with access see the video.</p>"
            f"<p><input aria-label='Share link' readonly size='70' value='{esc(link)}'></p>"
            f"<a class='btn' href='{esc(back)}'>Back to the video</a>")
    return theme.page("Share link", theme.card(body))


def shared_page(videos: list[tuple[str, Source]], mine: list[AccessRequest],
                labels: dict[tuple[str, str], str]) -> str:
    rows = "".join(
        f"<li><a href='/projects/{esc(slug)}/videos/{esc(s.id)}'>{esc(s.label or s.id)}</a> "
        f"<small>({esc(slug)})</small></li>" for slug, s in videos) or "<li>Nothing yet.</li>"
    asked = "".join(
        f"<li>{esc(labels.get((r.slug, r.video_id), 'A video'))}: {esc(r.status.value)}</li>"
        for r in mine) or "<li>No requests.</li>"
    body = ("<h1>Videos</h1>" + theme.card(f"<ul>{rows}</ul>", title="Shared with me")
            + theme.card(f"<ul>{asked}</ul>", title="My access requests"))
    return theme.page("Videos", body)


def _waiting_row(user: User, groups: list[Group]) -> str:
    """One new account: a group picker with Approve, and Decline (both POST, no JS)."""
    options = "".join(f"<option value='{g.id}'>{esc(g.name)}</option>" for g in groups)
    base = f"/access-requests/accounts/{user.id}"
    pick = (f"<label>Group <select name='group_id' required><option value=''>Choose a group"
            f"</option>{options}</select></label> ")
    return (f"<li>{esc(user.email)} signed up {esc(user.created_at.date().isoformat())} "
            + _form(f"{base}/approve", pick, "Approve", "btn btn-sm btn-primary")
            + _form(f"{base}/decline", "", "Decline") + "</li>")


def _waiting_card(waiting: list[User], groups: list[Group]) -> str:
    rows = "".join(_waiting_row(u, groups) for u in waiting) or "<li>No new accounts waiting.</li>"
    return theme.card(f"<ul>{rows}</ul>", title="New accounts waiting")


def approver_requests_page(pending: list[AccessRequest], labels: dict[tuple[str, str], str],
                           waiting: list[User] | None = None, groups: list[Group] | None = None,
                           message: str = "") -> str:
    """`waiting` is None for a viewer who may not manage users: the section is not rendered."""
    rows = "".join(
        f"<li>{esc(r.requester)} asked for {esc(labels.get((r.slug, r.video_id), 'a video'))} "
        + _form(f"/access-requests/{r.id}/approve", "", "Approve", "btn btn-sm btn-primary")
        + _form(f"/access-requests/{r.id}/decline", "", "Decline") + "</li>"
        for r in pending) or "<li>No requests waiting.</li>"
    note = f"<p class='subtitle' role='alert'>{esc(message)}</p>" if message else ""
    people = _waiting_card(waiting, groups or []) if waiting is not None else ""
    return theme.page("Access requests", "<h1>Access requests</h1>" + note + people
                      + theme.card(f"<ul>{rows}</ul>", title="Waiting for you"))
