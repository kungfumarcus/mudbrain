"""Pydantic models for MudBrain data structures."""

from pydantic import BaseModel
from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum

class AgentStatus(str, Enum):
    CREATED = "created"
    ACTIVE = "active"
    TRAINING = "training"
    PAUSED = "paused"
    TERMINATED = "terminated"

class AgentModel(BaseModel):
    agent_id: str
    agent_name: str
    status: AgentStatus
    created_at: datetime
    neo4j_database: str
    current_character_name: Optional[str] = None

class MudMessageModel(BaseModel):
    message_id: int
    agent_id: str
    message_text: str
    message_type: str
    timestamp: datetime
    character_name: Optional[str] = None

class AgentActionModel(BaseModel):
    action_id: int
    agent_id: str
    action_type: str
    action_data: Dict[str, Any]
    timestamp: datetime
    success: bool
