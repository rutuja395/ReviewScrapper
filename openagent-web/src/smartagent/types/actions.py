"""Action type definitions."""

from enum import Enum
from typing import Optional, Any
from pydantic import BaseModel, Field


class ActionType(str, Enum):
    """Supported action types."""
    CLICK = "click"
    TYPE = "type"
    NAVIGATE = "navigate"
    SCROLL = "scroll"
    WAIT = "wait"
    EXTRACT = "extract"
    SELECT = "select"
    HOVER = "hover"


class Action(BaseModel):
    """Represents a browser action.
    
    Attributes:
        action_type: Type of action to perform
        selector: CSS/XPath selector for the target element
        value: Value to input (for type/select actions)
        reason: LLM reasoning for this action
        confidence: Confidence score (0-1)
    """
    
    action_type: ActionType
    selector: Optional[str] = None
    value: Optional[str] = None
    reason: str = Field(default="")
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    
    class Config:
        use_enum_values = True
