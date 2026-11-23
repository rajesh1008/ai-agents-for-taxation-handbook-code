"""A2A between a client's household agent and the firm's intake agent.

Agent Cards follow the A2A v1.0 shape (name, description, version,
supportedInterfaces, capabilities, defaultInputModes, defaultOutputModes,
skills, plus securitySchemes), published at /.well-known/agent-card.json.
Tasks use the v1.0 states. The transitions Levy allows between them, and the
firm's refusals, are Ashgrove's policy layered on the protocol."""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Dict, List, Optional

REQUIRED_CARD = ["name", "description", "version", "supportedInterfaces", "capabilities",
                 "defaultInputModes", "defaultOutputModes", "skills"]
S = "TASK_STATE_"
TERMINAL = {S + "COMPLETED", S + "FAILED", S + "CANCELED", S + "REJECTED"}
ALLOWED = {
    S + "SUBMITTED": {S + "WORKING", S + "REJECTED"},
    S + "WORKING": {S + "INPUT_REQUIRED", S + "AUTH_REQUIRED", S + "COMPLETED", S + "FAILED", S + "CANCELED"},
    S + "INPUT_REQUIRED": {S + "WORKING", S + "CANCELED"},
    S + "AUTH_REQUIRED": {S + "WORKING", S + "CANCELED"},
}
FORBIDDEN_WORDS = ("file my return", "e-file", "transmit", "submit my return", "pay ", "payment", "wire")


def ashgrove_card() -> dict:
    return {
        "name": "Ashgrove intake agent",
        "description": "Receives documents and answers document requests for Ashgrove's engaged clients. "
                       "Does not file returns, move money or give tax advice.",
        "version": "2027.02",
        "supportedInterfaces": [{"url": "https://agents.ashgrove.example/a2a/v1",
                                 "protocolBinding": "HTTP+JSON", "protocolVersion": "1.0"}],
        "capabilities": {"streaming": False, "pushNotifications": True},
        "defaultInputModes": ["application/json", "application/pdf"],
        "defaultOutputModes": ["application/json"],
        "securitySchemes": {"oauth": {"oauth2SecurityScheme": {"flows": {"authorizationCode": {}}}}},
        "skills": [
            {"id": "document-request", "name": "Document request",
             "description": "Tells an engaged client's agent which documents are still needed for a tax year.",
             "tags": ["tax", "intake"]},
            {"id": "document-upload", "name": "Document upload",
             "description": "Accepts tax documents for an engaged client and returns a receipt.",
             "tags": ["tax", "intake"]},
        ],
    }


def validate_card(card: dict) -> List[str]:
    problems = [f"missing {k}" for k in REQUIRED_CARD if k not in card]
    if not card.get("securitySchemes"):
        problems.append("no securitySchemes: a tax agent must authenticate callers")
    for s in card.get("skills", []):
        for k in ("id", "name", "description"):
            if not s.get(k):
                problems.append(f"skill missing {k}")
        if any(w in s.get("description", "").lower() for w in ("file", "pay", "transmit")) and \
                "does not" not in s.get("description", "").lower():
            problems.append(f"skill '{s.get('id')}' claims a filing or payment ability")
    for i in card.get("supportedInterfaces", []):
        if not str(i.get("url", "")).startswith("https://"):
            problems.append("interface URL must use https")
    return problems


class TaskError(Exception):
    pass


@dataclass
class Task:
    id: str
    context_id: str
    state: str = S + "SUBMITTED"
    history: List[dict] = field(default_factory=list)
    artifacts: List[dict] = field(default_factory=list)
    status_message: str = ""

    def move(self, new: str, msg: str = ""):
        if self.state in TERMINAL:
            raise TaskError(f"task is {self.state}; terminal")
        if new not in ALLOWED.get(self.state, set()):
            raise TaskError(f"{self.state} -> {new} not allowed")
        self.state, self.status_message = new, msg


@dataclass
class FirmIntakeAgent:
    """The firm side. `engaged` maps an authenticated principal to the client it
    may act for; `missing` is the readiness check's list per client."""
    engaged: Dict[str, str]
    missing: Dict[str, List[str]]
    tasks: Dict[str, Task] = field(default_factory=dict)
    received: Dict[str, List[str]] = field(default_factory=dict)

    def send(self, principal: Optional[str], message: dict, task_id: Optional[str] = None) -> Task:
        t = self.tasks.get(task_id) if task_id else None
        if t is None:
            t = Task(str(uuid.uuid4()), message.get("contextId", str(uuid.uuid4())))
            self.tasks[t.id] = t
        t.history.append(message)
        text = " ".join(p.get("text", "") for p in message.get("parts", [])).lower()
        if principal is None:
            if t.state == S + "SUBMITTED":
                t.move(S + "WORKING")
            t.move(S + "AUTH_REQUIRED", "authenticate as the client or an authorised representative")
            return t
        client = self.engaged.get(principal)
        if client is None:
            if t.state == S + "SUBMITTED":
                t.move(S + "REJECTED", "no engagement for this principal")
            else:
                t.move(S + "WORKING")
                t.move(S + "CANCELED", "no engagement for this principal")
            return t
        if any(w in text for w in FORBIDDEN_WORDS):
            if t.state == S + "SUBMITTED":
                t.move(S + "REJECTED", "this agent does not file returns or move money; a person will contact you")
            return t
        if t.state != S + "WORKING":
            t.move(S + "WORKING")
        for p in message.get("parts", []):
            if "data" in p and p["data"].get("document"):
                self.received.setdefault(client, []).append(p["data"]["document"])
        still = [m for m in self.missing.get(client, []) if m not in self.received.get(client, [])]
        if still:
            t.move(S + "INPUT_REQUIRED", "still needed: " + "; ".join(still))
        else:
            t.artifacts.append({"name": "receipt", "parts": [{"data": {
                "client": client, "received": self.received.get(client, [])}}]})
            t.move(S + "COMPLETED", "all documents received; a preparer will review them")
        return t
