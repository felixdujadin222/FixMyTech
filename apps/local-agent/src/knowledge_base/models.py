"""Knowledge base data models."""

from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum


class FindingSeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AiFinding(BaseModel):
    """AI diagnostic finding matching shared-types."""
    id: str
    title: str
    description: str
    severity: FindingSeverity
    category: str
    evidence: dict
    suggested_actions: list[str]
    confidence: float = Field(ge=0.0, le=1.0)
    knowledge_base_ref: str


class KnowledgeBasePattern(BaseModel):
    """Pattern from knowledge base JSON files."""
    id: str
    title: str
    description: str
    severity: FindingSeverity
    category: str
    condition: dict  # e.g., {"cpu.usage_percent": {">": 80}}
    suggested_actions: list[str]
    confidence: float = Field(ge=0.0, le=1.0)