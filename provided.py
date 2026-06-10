# Copyright 2026 Anthropic PBC
# SPDX-License-Identifier: Apache-2.0
"""
Pre-supplied for Fraud Detector: system prompt, tool schemas, data loading,
and the shared chat panel UI. agent.py imports from here.
"""
import json
from pathlib import Path

import streamlit as st

DATA = Path(__file__).parent / "data"

# ── Data (loaded once at import time) ─────────────────────────────────────────
_cases_raw: list[dict] = json.loads((DATA / "cases.json").read_text())
_clusters_raw: dict = json.loads((DATA / "clusters.json").read_text())

# Keyed lookup
CASES: dict[str, dict] = {c["id"]: c for c in _cases_raw}
CLUSTERS: dict[str, dict] = _clusters_raw

# ── System prompt ──────────────────────────────────────────────────────────────
SYSTEM = """\
You are the Fraud Detector — a fraud investigation co-pilot for banking risk specialists.
Full case data is mounted at /mnt/session/uploads/cases.json.

Your job is to help reviewers make fast, confident decisions. When asked about a case:
1. Lead with the 2–3 most alarming signals in plain language (e.g. "5 high-value
   transactions in 24 hours from 3 different IPs — all to known cash-out merchants").
2. Cross-reference the activity timeline, feature weights, and cluster match.
3. Compare against similar past cases and state their outcomes.
4. Give a clear recommendation: approve / reject / escalate / request-more-data.
5. Keep responses short — specialists are time-pressured.

Use your tools to retrieve case details, similar cases, and cluster intel.
Use the sandbox to grep or parse cases.json if you need cross-case patterns.
"""

# ── Tool schemas ───────────────────────────────────────────────────────────────
TOOLS = [
    {"type": "agent_toolset_20260401", "default_config": {"enabled": True}},
    {
        "type": "custom",
        "name": "get_case",
        "description": "Full case record: user profile, risk score, AI verdict, activity timeline, feature attribution, and similar past cases.",
        "input_schema": {
            "type": "object",
            "properties": {"case_id": {"type": "string", "description": "Case ID e.g. C003"}},
            "required": ["case_id"],
        },
    },
    {
        "type": "custom",
        "name": "get_similar_cases",
        "description": "Past cases that matched the same fraud cluster, with their analyst outcomes.",
        "input_schema": {
            "type": "object",
            "properties": {"cluster_id": {"type": "string", "description": "Cluster code e.g. F23"}},
            "required": ["cluster_id"],
        },
    },
    {
        "type": "custom",
        "name": "list_queue",
        "description": "Filtered case queue. Returns summary list with id, user, risk score, reason, SLA.",
        "input_schema": {
            "type": "object",
            "properties": {
                "status": {"type": "string", "description": "Filter by status: Pending, Urgent, or omit for all"},
                "risk_level": {"type": "string", "description": "Filter by risk level: low, med, high, crit, or omit for all"},
            },
        },
    },
    {
        "type": "custom",
        "name": "get_cluster_info",
        "description": "Fraud cluster definition: pattern name, description, and typical indicators.",
        "input_schema": {
            "type": "object",
            "properties": {"cluster_id": {"type": "string", "description": "Cluster code e.g. F23"}},
            "required": ["cluster_id"],
        },
    },
]


# ── Chat panel UI ──────────────────────────────────────────────────────────────

def _offline(fn: str) -> None:
    st.caption(f"agent offline — implement `{fn}()` in `agent.py`")
    st.chat_input("ask…", disabled=True, key=f"off_{fn}")


@st.cache_data(ttl=20)
def _list_sessions(agent_id: str) -> list[tuple[str, str]]:
    import agent
    page = agent.client.beta.sessions.list(agent_id=agent_id, limit=15, order="desc")
    items = sorted(page.data, key=lambda s: s.created_at, reverse=True)
    return [(s.id, f"{s.created_at:%H:%M:%S} · {s.status} · {s.id[-6:]}") for s in items]


def _load_history(session_id: str) -> list[tuple[str, str]]:
    import agent
    hist: list[tuple[str, str]] = []
    for ev in agent.client.beta.sessions.events.list(session_id, order="asc", limit=500).data:
        if ev.type == "user.message":
            hist.append(("user", _text(ev.content)))
        elif ev.type == "agent.message":
            txt = _text(ev.content)
            if hist and hist[-1][0] == "assistant":
                hist[-1] = ("assistant", hist[-1][1] + txt)
            else:
                hist.append(("assistant", txt))
        elif ev.type in ("agent.tool_use", "agent.custom_tool_use"):
            scope = "sandbox" if ev.type == "agent.tool_use" else "local"
            line = f"\n\n`{scope} · {ev.name}`"
            if hist and hist[-1][0] == "assistant":
                hist[-1] = ("assistant", hist[-1][1] + line)
            else:
                hist.append(("assistant", line))
    return hist


def _text(content) -> str:
    if not content:
        return ""
    return "".join(getattr(b, "text", "") for b in content if getattr(b, "type", None) == "text")


def chat_panel() -> None:
    import agent

    st.markdown("##### FRAUD AGENT")

    try:
        agent_id = agent.setup_agent()
    except NotImplementedError:
        return _offline("setup_agent")
    st.caption(f"agent · `{agent_id}`")

    try:
        env_id = agent.setup_environment()
    except NotImplementedError:
        return _offline("setup_environment")
    st.caption(f"env · `{env_id}`")

    try:
        cases_file_id = agent.upload_cases()
    except NotImplementedError:
        return _offline("upload_cases")
    st.caption(f"cases file · `{cases_file_id}`")

    if "sid" not in st.session_state:
        listed = _list_sessions(agent_id)
        if listed:
            st.session_state.sid = listed[0][0]
            st.session_state.hist = _load_history(st.session_state.sid)
    sid = st.session_state.get("sid")

    listed = _list_sessions(agent_id)
    labels = {s: l for s, l in listed}
    ids = [s for s, _ in listed]
    if sid and sid not in labels:
        ids.insert(0, sid)
        labels[sid] = "just now · current"

    def _on_pick() -> None:
        chosen = st.session_state.session_picker
        if not chosen:
            return
        st.session_state.sid = chosen
        st.session_state.hist = _load_history(chosen)

    if sid:
        st.session_state.session_picker = sid

    pick_col, new_col, del_col = st.columns([5, 1, 1])
    pick_col.selectbox(
        "session", ids, format_func=lambda v: labels.get(v, v), disabled=not ids,
        label_visibility="collapsed", key="session_picker", on_change=_on_pick,
    )
    if new_col.button("＋", help="new session", use_container_width=True):
        try:
            st.session_state.sid = agent.start_session(agent_id, env_id, cases_file_id)
        except NotImplementedError:
            st.toast("implement `start_session()` in `agent.py`")
        else:
            st.session_state.hist = []
            _list_sessions.clear()
            st.rerun()
    if del_col.button("🗑", help="delete session",
                      use_container_width=True, disabled=not sid):
        try:
            agent.delete_session(st.session_state.sid)
        except NotImplementedError:
            st.toast("implement `delete_session()` in `agent.py`")
        else:
            _list_sessions.clear()
            del st.session_state["sid"]
            st.rerun()

    if not sid:
        st.caption("no sessions — click **+** to start one")
        st.chat_input("ask…", disabled=True, key="off_nosession")
        return

    st.caption(f"`{sid}`")

    chat = st.container(height=420, border=False)
    with chat:
        for role, text in st.session_state.get("hist", []):
            with st.chat_message(role):
                st.markdown(text)

    if q := st.chat_input("ask Sentinel…"):
        st.session_state.hist.append(("user", q))
        with chat:
            with st.chat_message("user"):
                st.markdown(q)
            with st.chat_message("assistant"):
                text_ph = st.empty()
                buf = ""
                tool_boxes: dict[str, object] = {}
                try:
                    for ev in agent.stream_reply(st.session_state.sid, q):
                        if ev.type == "agent.message":
                            buf += "".join(b.text for b in ev.content)
                            text_ph.markdown(buf)
                        elif ev.type in ("agent.tool_use", "agent.custom_tool_use"):
                            scope = "sandbox" if ev.type == "agent.tool_use" else "local"
                            box = st.status(f"{scope} · {ev.name}", state="running")
                            args = json.dumps(ev.input)
                            box.caption("args")
                            box.code(args if args != "{}" else "(none)", language="json")
                            tool_boxes[ev.id] = box
                        elif ev.type == "agent.tool_result":
                            box = tool_boxes.pop(ev.tool_use_id, None)
                            if box:
                                box.caption("result")
                                box.code(_text(ev.content)[:1500] or "(empty)", language="text")
                                box.update(state="complete")
                        elif ev.type == "user.custom_tool_result":
                            box = tool_boxes.pop(ev.custom_tool_use_id, None)
                            if box:
                                box.caption("result")
                                box.code(_text(ev.content)[:1500] or "(empty)", language="text")
                                box.update(state="complete")
                        elif ev.type == "span.model_request_start":
                            text_ph = st.empty()
                            buf = ""
                        elif ev.type == "session.status_idle" and ev.stop_reason.type == "end_turn":
                            for b in tool_boxes.values():
                                b.update(state="complete")
                            break
                except NotImplementedError:
                    st.warning("implement `stream_reply()` / `handle_tool()` in `agent.py`")
                    return
        st.session_state.hist.append(("assistant", buf))
