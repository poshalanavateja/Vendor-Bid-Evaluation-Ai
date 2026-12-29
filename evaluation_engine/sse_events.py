"""
SSE Events - Server-Sent Events for Real-time Streaming

This module defines event types and utilities for streaming
agent progress to the frontend in real-time.
"""

import json
from datetime import datetime
from typing import Literal, TypedDict, AsyncGenerator
from dataclasses import dataclass, asdict


# Event Types
EventType = Literal[
    "agent_start",
    "agent_progress", 
    "agent_complete",
    "clause_extracted",
    "rfp_complete",
    "vendor_parsing",
    "vendor_complete",
    "compliance_update",
    "score_update",
    "error",
    "done"
]


@dataclass
class SSEEvent:
    """Base SSE event structure."""
    event_type: EventType
    data: dict
    timestamp: str = None
    
    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()
    
    def to_sse(self) -> str:
        """Format as SSE message."""
        payload = {
            "type": self.event_type,
            "timestamp": self.timestamp,
            **self.data
        }
        return f"data: {json.dumps(payload)}\n\n"


# Convenience functions for creating events

def agent_start(agent_name: str, message: str) -> SSEEvent:
    """Agent has started processing."""
    return SSEEvent(
        event_type="agent_start",
        data={
            "agent": agent_name,
            "message": message
        }
    )


def agent_progress(agent_name: str, message: str, progress: int = None) -> SSEEvent:
    """Agent is making progress."""
    data = {"agent": agent_name, "message": message}
    if progress is not None:
        data["progress"] = progress
    return SSEEvent(event_type="agent_progress", data=data)


def agent_complete(agent_name: str, message: str, summary: dict = None) -> SSEEvent:
    """Agent has completed its work."""
    data = {"agent": agent_name, "message": message}
    if summary:
        data["summary"] = summary
    return SSEEvent(event_type="agent_complete", data=data)


def clause_extracted(clause: dict) -> SSEEvent:
    """A clause has been extracted from the RFP."""
    return SSEEvent(
        event_type="clause_extracted",
        data={"clause": clause}
    )


def rfp_complete(total_clauses: int, mandatory: int, ambiguous: int) -> SSEEvent:
    """RFP processing is complete."""
    return SSEEvent(
        event_type="rfp_complete",
        data={
            "total_clauses": total_clauses,
            "mandatory_count": mandatory,
            "ambiguous_count": ambiguous
        }
    )


def vendor_parsing(vendor_id: str, vendor_name: str, message: str) -> SSEEvent:
    """Vendor document is being parsed."""
    return SSEEvent(
        event_type="vendor_parsing",
        data={
            "vendor_id": vendor_id,
            "vendor_name": vendor_name,
            "message": message
        }
    )


def vendor_complete(vendor_id: str, vendor_name: str, status: str) -> SSEEvent:
    """Vendor parsing is complete."""
    return SSEEvent(
        event_type="vendor_complete",
        data={
            "vendor_id": vendor_id,
            "vendor_name": vendor_name,
            "status": status
        }
    )


def compliance_update(
    vendor_id: str, 
    clause_id: str, 
    status: str, 
    confidence: float,
    reasoning: str = None
) -> SSEEvent:
    """Compliance evaluation update for a vendor-clause pair."""
    data = {
        "vendor_id": vendor_id,
        "clause_id": clause_id,
        "status": status,
        "confidence": confidence
    }
    if reasoning:
        data["reasoning"] = reasoning[:200]  # Truncate for streaming
    return SSEEvent(event_type="compliance_update", data=data)


def score_update(vendor_id: str, score: dict) -> SSEEvent:
    """Vendor score has been calculated."""
    return SSEEvent(
        event_type="score_update",
        data={
            "vendor_id": vendor_id,
            "score": score
        }
    )


def error_event(message: str, details: str = None) -> SSEEvent:
    """An error occurred."""
    data = {"message": message}
    if details:
        data["details"] = details
    return SSEEvent(event_type="error", data=data)


def done_event(message: str = "Processing complete") -> SSEEvent:
    """All processing is complete."""
    return SSEEvent(event_type="done", data={"message": message})


class EventEmitter:
    """
    Collects events and allows async iteration for SSE streaming.
    Used to pass events from agents to the API layer.
    """
    
    def __init__(self):
        self.events: list[SSEEvent] = []
        self._closed = False
    
    def emit(self, event: SSEEvent):
        """Add an event to the queue."""
        if not self._closed:
            self.events.append(event)
    
    def emit_agent_start(self, agent_name: str, message: str):
        self.emit(agent_start(agent_name, message))
    
    def emit_agent_progress(self, agent_name: str, message: str, progress: int = None):
        self.emit(agent_progress(agent_name, message, progress))
    
    def emit_agent_complete(self, agent_name: str, message: str, summary: dict = None):
        self.emit(agent_complete(agent_name, message, summary))
    
    def emit_clause(self, clause: dict):
        self.emit(clause_extracted(clause))
    
    def emit_compliance(self, vendor_id: str, clause_id: str, status: str, confidence: float, reasoning: str = None):
        self.emit(compliance_update(vendor_id, clause_id, status, confidence, reasoning))
    
    def emit_error(self, message: str, details: str = None):
        self.emit(error_event(message, details))
    
    def close(self):
        """Mark the emitter as closed."""
        self._closed = True
    
    def get_all_events(self) -> list[SSEEvent]:
        """Get all events and clear the queue."""
        events = self.events.copy()
        self.events = []
        return events
