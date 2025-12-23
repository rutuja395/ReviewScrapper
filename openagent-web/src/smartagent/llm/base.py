"""Abstract base class for LLM providers."""

from abc import ABC, abstractmethod
from typing import Dict, Any, Type, Optional
from pydantic import BaseModel

from ..types.actions import Action
from ..types.schemas import SelectorResult


class BaseLLM(ABC):
    """Abstract base class for LLM providers.
    
    All LLM implementations must inherit from this class and implement
    the required methods for DOM analysis, action generation, and extraction.
    """
    
    def __init__(self, api_key: str, model: str):
        """Initialize LLM provider.
        
        Args:
            api_key: API key for the provider
            model: Model name to use
        """
        self.api_key = api_key
        self.model = model
    
    @abstractmethod
    async def analyze_dom(self, dom_text: str, instruction: str) -> Action:
        """Analyze DOM and generate action based on instruction.
        
        Args:
            dom_text: Densified DOM representation
            instruction: Natural language instruction
            
        Returns:
            Action to perform
        """
        pass
    
    @abstractmethod
    async def infer_selector(self, dom_text: str, old_selector: str, description: str) -> SelectorResult:
        """Infer new selector when old one fails (self-healing).
        
        Args:
            dom_text: Current densified DOM
            old_selector: Previously working selector
            description: Description of target element
            
        Returns:
            New selector result with fallbacks
        """
        pass
    
    @abstractmethod
    async def extract_structured(self, dom_text: str, instruction: str, schema: Type[BaseModel]) -> Dict[str, Any]:
        """Extract structured data matching a Pydantic schema.
        
        Args:
            dom_text: Densified DOM representation
            instruction: Extraction instruction
            schema: Pydantic model schema
            
        Returns:
            Extracted data as dictionary
        """
        pass
    
    @abstractmethod
    async def generate_test_code(self, url: str, actions: list, test_name: str) -> str:
        """Generate pytest code from recorded actions.
        
        Args:
            url: Starting URL
            actions: List of actions performed
            test_name: Name for the test function
            
        Returns:
            Generated Python test code
        """
        pass
