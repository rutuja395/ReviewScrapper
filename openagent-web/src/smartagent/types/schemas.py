"""Schema definitions for DOM and extraction."""

from typing import Dict, Optional, List, Any
from pydantic import BaseModel, Field


class DOMElement(BaseModel):
    """Represents a densified DOM element.
    
    Attributes:
        element_id: Unique identifier for the element
        tag: HTML tag name
        text: Visible text content
        attributes: Element attributes (id, class, name, etc.)
        xpath: XPath selector
        css: CSS selector
        role: ARIA role if present
    """
    
    element_id: int
    tag: str
    text: str = ""
    attributes: Dict[str, str] = Field(default_factory=dict)
    xpath: str = ""
    css: str = ""
    role: Optional[str] = None


class SelectorResult(BaseModel):
    """Result of selector inference.
    
    Attributes:
        selector: The inferred selector
        selector_type: Type of selector (css, xpath, text)
        confidence: Confidence score
        fallback_selectors: Alternative selectors
    """
    
    selector: str
    selector_type: str = "css"
    confidence: float = Field(ge=0.0, le=1.0)
    fallback_selectors: List[str] = Field(default_factory=list)
