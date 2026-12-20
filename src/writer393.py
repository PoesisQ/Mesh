"""Continue a desktop-owned Codex thread through the native submission queue.
None is a pre-submission result only. A lost RPC receipt must never replay a turn.
"""
import contextlib
import time
from pathlib import Path

import history37
import ownership37
from native import Problem, check, final_rows
from wire import uid


def _same_settings(info, work, model, effort, custom, provider):
    return (Path(info.get("cwd") or ".").resolve() == Path(work).resolve()
            and info.get("model") == model
            and (not effort or info.get("reasoningEffort") == effort)
            and info.get("modelProvider") == (provider if custom else "openai"))


def _owns(item, client, text):
    return (item.get("clientUserMessageId") == client
            and [s.get("text") for s in item.get("input", [])] == [text])


def _pending(q, tid):
    return q.call("thread/queue/list", {"threadId": tid}, timeout=8)["data"]


def _match(turn, client, text):
    for item in turn.get("items", []):
        if item.get("type") == "userMessage" and item.get("clientId") == client:
            check([c.get("text") for c in item.get("content", []) if c.get("type") == "text"] == [text], "STALE")
            return True
    return False


def _withdraw(q, tid, client, text, receipt):
    """Positive confirmation required. Never pop the head of a shared queue."""
    found = [r for r in _pending(q, tid) if _owns(r, client, text)]
    if len(found) != 1 or (receipt and found[0]["id"] != receipt):
        return False
    q.call("thread/queue/delete", {"threadId": tid, "queuedSubmissionId": found[0]["id"]}, timeout=6)
    return not any(_owns(r, client, text) for r in _pending(q, tid))


def _stop_at_hook(ctl, turn):
    # The desktop writer owns this turn. Never interrupt a newer turn on this thread.
    def request():
        host = getattr(ctl.owner, "core", ctl.owner)
        hub = getattr(host, "bridge", None)
        signal = hub and hub.find(ctl.c)
        if not signal or signal["turn"] != turn:
            return
        with contextlib.suppress(Problem):
            hub.push(ctl.c, "stop", "", signal["run"], lambda: None)
    ctl.loop.call_soon_threadsafe(request)


def _progress(notify, status):
    if notify:
        notify(None)
        notify(status)


def dispatch(q, info, work, text, model, effort, custom, provider, ctl, cancel,
             progress, expected, *, pickup_seconds=22):
    """Called only on an explicit active-writer refusal, before turn/start."""
    tid = info["id"]
    # The desktop queue inherits the native session. It cannot apply a new
    # model or narrow that session to workspace-write on a per-message basis.
    if (info.get("originator") != "Codex Desktop" or ctl.mode not in ("owner", "native")
            or not _same_settings(info, work, model, effort, custom, provider)):
        return None
    try:
        if _pending(q, tid):
            return None
    except Problem:
        return None
    current = history37.live(q, tid)
    last = (current.get("turns") or [{}])[-1]
    check(last.get("id") == expected and last.get("status") != "inProgress"
          and current.get("status", {}).get("type") not in {"active", "systemError"}, "STALE")
    check(_same_settings(current, work, model, effort, custom, provider), "MODEL_MISMATCH")
    path = ownership37.source(current)
    if path:
        check(not ownership37.watch(path), "ACTIVE_ELSEWHERE")
    client = getattr(ctl, "request393", None) or uid()
    started = time.monotonic()
    receipt = turn_id = None
    stale_since = None
    accepted = False
    deadline = getattr(ctl, "deadline37", float("inf"))
    check(time.time() < deadline, "EXPIRED")
    check(not cancel.is_set(), "STOPPED")
    ctl.queue393 = True
    lifecycle = ownership37.TurnMarker()
    # The response can be lost after Codex already dequeued our request.
    # Both the ticket and the persisted user message carry the same clientId.
    try:
        try:
            submitted = q.call("thread/queue/add", dict(threadId=tid, clientUserMessageId=client,
                               input=[dict(type="text", text=text)]), timeout=10)["queuedSubmission"]
        except Problem as err:
            if str(err) in ("RPC_-32601", "RPC_-32602"):
                ctl.queue393 = False
                return None
            if str(err) != "TIMEOUT":
                raise
        else:
            check(_owns(submitted, client, text), "STALE")
            receipt = submitted["id"]
        ctl.activity("原生队列")
        _progress(progress, "已交给 Codex，正在等原对话接收。")
        while True:
            try:
                turns = history37.page(q, tid, 4)["data"]
            except Problem as error:
                if accepted and str(error) in ("TIMEOUT", "PROVIDER_OFFLINE"):
                    # The observer failed. Never treat an observer RPC timeout as
                    # an owner's time limit, which would request a real Stop.
                    raise Problem("UNCONFIRMED") from error
                raise
            turn = next((t for t in turns if _match(t, client, text)), None)
            age = time.monotonic() - started
            if turn:
                if not accepted:
                    accepted = True
                    turn_id = turn["id"]
                    ctl.desktopTurn393 = turn_id
                    if hasattr(ctl, "accepted310"):
                        ctl.accepted310(turn_id)
                    ctl.activity("原对话已接收")
                    _progress(progress, "原对话正在处理。")
                check(turn["id"] == turn_id, "STALE")
                if turn["status"] == "completed":
                    result = "\n".join(row["text"] for row in final_rows({"turns": [turn]})
                                       if row["role"] == "agent").strip()
                    check(result, "NO_REPLY")
                    # The accepted turn itself already contains the result.
                    try:
                        final = history37.meta(q, tid)
                    except Problem:
                        final = current
                    return dict(thread=tid, text=result, model=model, effective=final.get("model"),
                                effort=final.get("reasoningEffort"), proof="desktop-queue-client-id")
                if turn["status"] == "failed" or turn.get("error"):
                    raise Problem("TURN_FAILED")
                # A second app-server synthesizes 'interrupted' while the desktop
                # is writing. The lifecycle record distinguishes it from a Stop.
                if turn["status"] in ("interrupted", "inProgress"):
                    # Large outputs can push task_started far beyond the last MiB.
                    ev = lifecycle.read(path)
                    if ev == ("turn_aborted", turn_id):
                        ctl.cancellation = "confirmed"
                        raise Problem("STOPPED")
                    if turn["status"] == "inProgress" or ev == ("task_started", turn_id):
                        stale_since = None
                    else:
                        stale_since = stale_since or time.monotonic()
                        check(time.monotonic() - stale_since < 60, "UNCONFIRMED")
                else:
                    stale_since = None
            elif accepted:
                check(any(t["id"] == turn_id for t in turns) or not turns, "STALE")
            else:
                check(time.time() < deadline, "EXPIRED")
                check(age < pickup_seconds, "TIMEOUT")
            check(not cancel.is_set(), "STOPPED")
            check(not ctl.seconds or age < ctl.seconds, "TIMEOUT")
            if accepted and age > 45 and not getattr(ctl, "noticed393", False):
                ctl.noticed393 = True
                _progress(progress, "Codex 还在运行。如果原窗口在等批准，请在电脑上处理。")
            cancel.wait(.5 if age < 12 else 1.6)
    except BaseException as exc:
        if not accepted:
            try:
                if _withdraw(q, tid, client, text, receipt):
                    ctl.cancellation = "confirmed"
                    ctl.activity("已撤回未接收的消息")
                else:
                    ctl.cancellation = "unconfirmed"
            except Exception:
                ctl.cancellation = "unconfirmed"
            if ctl.cancellation == "unconfirmed":
                raise Problem("UNCONFIRMED") from exc
        elif str(exc) in ("STOPPED", "TIMEOUT") and ctl.cancellation != "confirmed":
            ctl.cancellation = "requested"
            _stop_at_hook(ctl, turn_id)
        raise
