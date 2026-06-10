# Copyright 2026 Anthropic PBC
# SPDX-License-Identifier: Apache-2.0
"""
Fraud Detector — fraud investigation agent.
Seven functions, each a single Managed Agents API call.
"""
import json
import uuid

import anthropic
import streamlit as st
from dotenv import load_dotenv

from provided import DATA, SYSTEM, TOOLS, CASES, CLUSTERS

load_dotenv()
client = anthropic.Anthropic()


# ── 1. Agent ──────────────────────────────────────────────────────────────────
@st.cache_resource
def setup_agent() -> str:
    agent = client.beta.agents.create(
        name="Sentinel", model="claude-opus-4-7", system=SYSTEM, tools=TOOLS,
    )
    return agent.id


# ── 2. Environment ────────────────────────────────────────────────────────────
@st.cache_resource
def setup_environment() -> str:
    env = client.beta.environments.create(
        name=f"fraud-{uuid.uuid4().hex[:6]}",
        config={"type": "cloud", "networking": {"type": "unrestricted"}},
    )
    return env.id


# ── 3. Upload cases ───────────────────────────────────────────────────────────
@st.cache_resource
def upload_cases() -> str:
    with open(DATA / "cases.json", "rb") as f:
        return client.beta.files.upload(file=f).id


# ── 4. Session ────────────────────────────────────────────────────────────────
def start_session(agent_id: str, env_id: str, cases_file_id: str) -> str:
    session = client.beta.sessions.create(
        agent=agent_id,
        environment_id=env_id,
        resources=[{
            "type": "file",
            "file_id": cases_file_id,
            "mount_path": "/mnt/session/uploads/cases.json",
        }],
    )
    return session.id


# ── 5. Stream loop ────────────────────────────────────────────────────────────
def stream_reply(session_id: str, user_text: str):
    with client.beta.sessions.events.stream(session_id) as stream:
        client.beta.sessions.events.send(
            session_id,
            events=[{"type": "user.message", "content": [{"type": "text", "text": user_text}]}],
        )
        for ev in stream:
            if ev.type == "agent.custom_tool_use":
                result = handle_tool(ev.name, ev.input)
                client.beta.sessions.events.send(
                    session_id,
                    events=[{
                        "type": "user.custom_tool_result",
                        "custom_tool_use_id": ev.id,
                        "content": [{"type": "text", "text": result}],
                    }],
                )
            yield ev


# ── 6. Local tool handlers ────────────────────────────────────────────────────
def handle_tool(name: str, args: dict) -> str:
    if name == "get_case":
        case = CASES.get(args.get("case_id", ""))
        if not case:
            return json.dumps({"error": f"case {args.get('case_id')} not found"})
        return json.dumps(case)

    if name == "get_similar_cases":
        cluster_id = args.get("cluster_id", "")
        results = []
        for case in CASES.values():
            if case.get("cluster") == cluster_id:
                results.append({
                    "id": case["id"],
                    "user": case["user"]["name"],
                    "riskScore": case["riskScore"],
                    "aiVerdict": case["aiVerdict"],
                    "similar": case.get("similar", []),
                })
        return json.dumps(results or {"message": f"no cases found for cluster {cluster_id}"})

    if name == "list_queue":
        status_filter = args.get("status", "").lower()
        level_filter = args.get("risk_level", "").lower()
        results = []
        for case in CASES.values():
            if status_filter and case["status"].lower() != status_filter:
                continue
            if level_filter and case["riskLevel"].lower() != level_filter:
                continue
            results.append({
                "id": case["id"],
                "user": case["user"]["name"],
                "riskScore": case["riskScore"],
                "riskLevel": case["riskLevel"],
                "reason": case["reason"],
                "status": case["status"],
                "sla": case["sla"],
                "confidence": case["confidence"],
            })
        results.sort(key=lambda x: x["riskScore"], reverse=True)
        return json.dumps(results)

    if name == "get_cluster_info":
        cluster_id = args.get("cluster_id", "")
        cluster = CLUSTERS.get(cluster_id)
        if not cluster:
            return json.dumps({"error": f"cluster {cluster_id} not found"})
        return json.dumps({"id": cluster_id, **cluster})

    return json.dumps({"error": f"unknown tool: {name}"})


# ── 7. Delete session ─────────────────────────────────────────────────────────
def delete_session(session_id: str) -> None:
    client.beta.sessions.delete(session_id)
