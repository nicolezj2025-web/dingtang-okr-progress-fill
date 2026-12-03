#!/usr/bin/env python3
"""Verified single-KR Dingteam progress UI writer.

The writer is intentionally single-item and fail-fast. ``--capture-only``
intercepts the real save request and aborts it; ``--execute`` performs the save
only after the caller has obtained user approval and validated the plan.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


SENSITIVE_QUERY_KEYS = {"code", "authcode", "token", "state", "access_token"}
SAVE_PATH = "/data/okr/objective/updateKrProgress/v2"


def load_json(path: str | Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sanitize_entry_url(url: str) -> str:
    parts = urlsplit(url)
    query = urlencode(
        [(key, value) for key, value in parse_qsl(parts.query, keep_blank_values=True)
         if key.lower() not in SENSITIVE_QUERY_KEYS]
    )
    fragment = parts.fragment or "/okr/cycle"
    return urlunsplit((parts.scheme, parts.netloc, parts.path, query, fragment))


def iter_objectives(live):
    if isinstance(live.get("objectives"), list):
        return live["objectives"]
    return live.get("processed", {}).get("objectives", [])


def find_target(live, kr_id: str) -> tuple[str, str]:
    for objective in iter_objectives(live):
        objective_id = objective.get("objectiveId") or objective.get("id")
        for kr in objective.get("keyResults", []):
            candidate = kr.get("keyResultId") or kr.get("id")
            if candidate == kr_id:
                title = kr.get("title") or kr.get("content")
                if not objective_id or not title:
                    break
                return str(objective_id), str(title)
    raise ValueError(f"KR not found in live OKR: {kr_id}")


def build_note(update) -> str:
    parts = [str(update.get("note") or "")]
    if update.get("risk"):
        parts.append("风险：" + str(update["risk"]))
    if update.get("nextStep"):
        parts.append("下阶段：" + str(update["nextStep"]))
    evidence_titles = []
    for evidence in update.get("evidence", []):
        title = evidence.get("display") or evidence.get("label") or evidence.get("title")
        if title:
            evidence_titles.append(f"{title}（待补可读链接）")
    if evidence_titles:
        parts.append("证据：" + "；".join(evidence_titles))
    return "\n".join(part for part in parts if part)


def find_live_progress(live, kr_id: str) -> int | None:
    for objective in iter_objectives(live):
        for kr in objective.get("keyResults", []):
            candidate = kr.get("keyResultId") or kr.get("id")
            if candidate == kr_id and isinstance(kr.get("progress"), (int, float)):
                return int(float(kr["progress"]))
    return None


def iter_objects(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from iter_objects(child)
    elif isinstance(value, list):
        for child in value:
            yield from iter_objects(child)


def exact_update_already_recorded(live, kr_id: str, progress: int, note: str) -> bool:
    """Return true only when both the percentage and full note already exist."""
    expected = note.strip()
    if not expected:
        return False
    for item in iter_objects(live):
        candidate = item.get("krId") or item.get("keyResultId")
        candidate_progress = item.get("krProgress")
        history = item.get("krDetailsUpdatesAggregated")
        if (
            candidate == kr_id
            and isinstance(candidate_progress, (int, float))
            and int(float(candidate_progress)) == progress
            and isinstance(history, str)
            and expected in history
        ):
            return True
    return False


def launch_context(playwright, profile_dir: Path, *, headless: bool):
    kwargs = {
        "user_data_dir": str(profile_dir),
        "headless": headless,
        "viewport": {"width": 1600, "height": 1200},
    }
    try:
        return playwright.chromium.launch_persistent_context(channel="chrome", **kwargs)
    except Exception:
        return playwright.chromium.launch_persistent_context(**kwargs)


def complete_dingtalk_login(page, *, timeout_ms: int) -> None:
    """Confirm the recognized DingTalk account and wait for the OKR origin."""
    deadline = time.monotonic() + timeout_ms / 1000
    okr_stable_since = None
    while time.monotonic() < deadline:
        host = urlsplit(page.url).netloc
        if host == "login.dingtalk.com":
            okr_stable_since = None
            login = page.get_by_role("button", name="立即登录", exact=True)
            if login.is_visible():
                login.click()
                page.wait_for_url("https://dingokr.dingteam.com/**", timeout=timeout_ms)
        elif host == "dingokr.dingteam.com":
            if okr_stable_since is None:
                okr_stable_since = time.monotonic()
            elif time.monotonic() - okr_stable_since >= 10:
                return
        else:
            okr_stable_since = None
        page.wait_for_timeout(500)
    raise RuntimeError("DingTalk login did not reach a stable Dingteam OKR page")


def open_progress_dialog(page, objective_id: str, title: str):
    scope = page.locator(f"[id='{objective_id}']")
    target = scope.get_by_text(title, exact=True)
    target.wait_for(state="visible", timeout=60000)
    row = target.locator("xpath=ancestor::div[starts-with(@data-testid,'KrItem-')]").first
    row.get_by_role("progressbar").click()
    dialog = page.get_by_role("dialog")
    dialog.wait_for(state="visible", timeout=10000)
    return dialog


def clear_local_draft(page, objective_id: str, title: str):
    dialog = open_progress_dialog(page, objective_id, title)
    editor = dialog.locator("[contenteditable=true]").first
    editor.click()
    page.keyboard.press("Meta+a")
    page.keyboard.press("Backspace")
    dialog.get_by_role("button", name="取 消", exact=True).click()
    dialog.wait_for(state="hidden", timeout=10000)


def input_progress(page, number, target: int) -> int:
    current = int(float(number.input_value() or "0"))
    number.click()
    page.keyboard.press("Meta+a")
    number.press_sequentially(str(target), delay=50)
    number.press("Tab")
    page.wait_for_timeout(700)
    actual = int(float(number.input_value() or "0"))
    if actual != target:
        raise RuntimeError("progress value did not enter the controlled number input exactly")
    return current


def input_note(page, editor, note: str) -> None:
    for attempt in range(2):
        editor.click()
        page.keyboard.press("Meta+a")
        page.keyboard.press("Backspace")
        editor.press_sequentially("临", delay=10)
        page.keyboard.press("Meta+a")
        page.keyboard.press("Backspace")
        page.evaluate("async text => navigator.clipboard.writeText(text)", note)
        editor.press("Meta+v")
        page.wait_for_timeout(700)
        if editor.inner_text() == note:
            return
        if attempt == 0:
            continue
    raise RuntimeError("approved note did not enter the Slate editor exactly")


def safe_response_body(response):
    try:
        body = response.json()
    except Exception:
        return None
    if not isinstance(body, dict):
        return {"type": type(body).__name__}
    return {key: body[key] for key in ("code", "success", "msg", "message", "traceId")
            if key in body}


def cmd_login(args) -> int:
    from playwright.sync_api import sync_playwright

    entry_url = sanitize_entry_url(args.entry_url)
    profile_dir = Path(args.profile_dir).expanduser()
    captured = False
    with sync_playwright() as playwright:
        context = launch_context(playwright, profile_dir, headless=False)
        try:
            def on_request(request):
                nonlocal captured
                if "/data/okr/" in request.url:
                    captured = True

            context.on("request", on_request)
            page = context.pages[0] if context.pages else context.new_page()
            page.goto(entry_url, wait_until="domcontentloaded", timeout=60000)
            complete_dingtalk_login(page, timeout_ms=args.wait_seconds * 1000)
            deadline = time.monotonic() + args.wait_seconds
            while time.monotonic() < deadline and not captured:
                page.wait_for_timeout(800)
        finally:
            context.close()
    if not captured:
        print("Dingteam login was not verified before timeout", file=sys.stderr)
        return 1
    print("Dingteam login verified. No credentials were printed.")
    return 0


def select_update(plan, *, index: int | None, kr_id: str | None):
    updates = plan.get("updates", [])
    if index is not None:
        return updates[index]
    for update in updates:
        if update.get("krId") == kr_id:
            return update
    raise ValueError(f"KR not found in plan: {kr_id}")


def cmd_write_one(args) -> int:
    from playwright.sync_api import sync_playwright

    plan = load_json(args.plan)
    live = load_json(args.okr)
    update = select_update(plan, index=args.index, kr_id=args.kr_id)
    objective_id, title = find_target(live, str(update["krId"]))
    target_progress = int(update["progress"])
    note = build_note(update)
    live_progress = find_live_progress(live, str(update["krId"]))
    if exact_update_already_recorded(live, str(update["krId"]), target_progress, note):
        raise ValueError("exact progress and note update is already recorded; skip duplicate write")
    entry_url = sanitize_entry_url(args.entry_url)
    profile_dir = Path(args.profile_dir).expanduser()

    with sync_playwright() as playwright:
        context = launch_context(playwright, profile_dir, headless=not args.headed)
        try:
            context.grant_permissions(
                ["clipboard-read", "clipboard-write"], origin="https://dingokr.dingteam.com"
            )
            page = context.pages[0] if context.pages else context.new_page()
            page.goto(entry_url, wait_until="domcontentloaded", timeout=60000)
            complete_dingtalk_login(page, timeout_ms=60000)
            clear_local_draft(page, objective_id, title)
            dialog = open_progress_dialog(page, objective_id, title)
            number = dialog.locator("input.ant-input-number-input")
            current_progress = input_progress(page, number, target_progress)
            editor = dialog.locator("[contenteditable=true]").first
            input_note(page, editor, note)
            save = dialog.get_by_role("button", name="更新进度", exact=True)
            if save.is_disabled():
                raise RuntimeError("update button remained disabled")

            captured_payloads = []
            responses = []
            if args.capture_only:
                def capture_and_abort(route):
                    payload = route.request.post_data_json
                    captured_payloads.append(payload if isinstance(payload, dict) else {})
                    route.abort()

                page.route(f"**{SAVE_PATH}", capture_and_abort)
            else:
                page.on(
                    "response",
                    lambda response: responses.append(response)
                    if response.request.method != "GET" and response.url.endswith(SAVE_PATH)
                    else None,
                )

            save.click()
            page.wait_for_timeout(2500 if args.capture_only else 8000)

            if args.capture_only:
                if not captured_payloads:
                    raise RuntimeError("no progress-save request was captured")
                payload = captured_payloads[-1]
                rich = payload.get("richTextContent")
                rich_text = rich if isinstance(rich, str) else json.dumps(rich, ensure_ascii=False)
                print(json.dumps({
                    "captureOnly": True,
                    "krId": payload.get("krId"),
                    "currentValue": payload.get("currentValue"),
                    "sameProgressWithUpdatedNote": live_progress == target_progress,
                    "richTextHasNote": str(update["note"])[:20] in rich_text,
                    "richTextHasRisk": str(update.get("risk") or "")[:20] in rich_text,
                }, ensure_ascii=False, indent=2))
                page.unroute(f"**{SAVE_PATH}", capture_and_abort)
                page.close()
                return 0

            if not responses:
                raise RuntimeError("no observable progress-save response")
            response = responses[-1]
            body = safe_response_body(response) or {}
            if response.status != 200 or body.get("code") != 0:
                raise RuntimeError("progress-save response was not successful")

            page.reload(wait_until="domcontentloaded", timeout=60000)
            target = page.locator(f"[id='{objective_id}']").get_by_text(title, exact=True)
            target.wait_for(state="visible", timeout=60000)
            row = target.locator("xpath=ancestor::div[starts-with(@data-testid,'KrItem-')]").first
            refreshed = int(float(row.get_by_role("progressbar").get_attribute("aria-valuenow") or "0"))
            if refreshed != target_progress:
                raise RuntimeError("saved progress did not survive page reload")
            print(json.dumps({
                "krId": update["krId"],
                "fromProgress": live_progress,
                "toProgress": target_progress,
                "editorInitialValue": current_progress,
                "sameProgressWithUpdatedNote": live_progress == target_progress,
                "reloadProgress": refreshed,
                "saveResponse": body,
            }, ensure_ascii=False, indent=2))
            return 0
        finally:
            try:
                context.close()
            except Exception:
                pass


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    login = subparsers.add_parser("login", help="open a headful persistent login session")
    login.add_argument("--entry-url", required=True)
    login.add_argument("--profile-dir", default=str(Path.home() / ".dingteam-okr-profile"))
    login.add_argument("--wait-seconds", type=int, default=240)
    login.set_defaults(func=cmd_login)

    write = subparsers.add_parser("write-one", help="capture or execute one approved KR update")
    write.add_argument("--plan", required=True)
    write.add_argument("--okr", required=True)
    target = write.add_mutually_exclusive_group(required=True)
    target.add_argument("--index", type=int)
    target.add_argument("--kr-id")
    mode = write.add_mutually_exclusive_group(required=True)
    mode.add_argument("--capture-only", action="store_true")
    mode.add_argument("--execute", action="store_true")
    write.add_argument("--entry-url", required=True)
    write.add_argument("--profile-dir", default=str(Path.home() / ".dingteam-okr-profile"))
    write.add_argument(
        "--headed",
        action="store_true",
        help="use a visible browser when DingTalk rejects headless SSO reuse",
    )
    write.set_defaults(func=cmd_write_one)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
