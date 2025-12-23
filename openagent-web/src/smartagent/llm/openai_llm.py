"""OpenAI LLM implementation."""

import json
from typing import Dict, Any, Type
from pydantic import BaseModel
from openai import AsyncOpenAI

from .base import BaseLLM
from ..types.actions import Action, ActionType
from ..types.schemas import SelectorResult


class OpenAILLM(BaseLLM):
    """OpenAI implementation of LLM provider."""
    
    def __init__(self, api_key: str, model: str = "gpt-4o-mini"):
        """Initialize OpenAI client.
        
        Args:
            api_key: OpenAI API key
            model: Model name
        """
        super().__init__(api_key, model)
        self.client = AsyncOpenAI(api_key=api_key)
    
    async def analyze_dom(self, dom_text: str, instruction: str) -> Action:
        """Analyze DOM and generate action.
        
        Args:
            dom_text: Densified DOM
            instruction: User instruction
            
        Returns:
            Action to perform
        """
        system_prompt = """You are a browser automation expert. Analyze the DOM and generate the appropriate action.

Return ONLY valid JSON matching this schema:
{
    "action_type": "click" | "type" | "navigate" | "scroll" | "select" | "hover",
    "selector": "CSS selector or XPath",
    "value": "value for type/select actions (optional)",
    "reason": "brief explanation",
    "confidence": 0.0-1.0
}

Rules:
- Use CSS selectors from the provided DOM elements
- For "type" actions, include the text in "value"
- For "click", identify the best matching button/link
- Be precise and confident"""

        user_prompt = f"""Instruction: {instruction}

DOM Elements:
{dom_text[:4000]}

Generate the action:"""

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0,
            response_format={"type": "json_object"}
        )
        
        content = response.choices[0].message.content
        data = json.loads(content)
        
        return Action(**data)
    
    async def infer_selector(self, dom_text: str, old_selector: str, description: str) -> SelectorResult:
        """Infer new selector for self-healing.
        
        Args:
            dom_text: Current DOM
            old_selector: Failed selector
            description: Element description
            
        Returns:
            New selector result
        """
        system_prompt = """You are a selector recovery expert. Find the new selector for an element.

Return ONLY valid JSON:
{
    "selector": "new CSS selector",
    "selector_type": "css" | "xpath" | "text",
    "confidence": 0.0-1.0,
    "fallback_selectors": ["alternative1", "alternative2"]
}"""

        user_prompt = f"""The selector "{old_selector}" failed.
Element description: {description}

Current DOM:
{dom_text[:3000]}

Find the new selector:"""

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0,
            response_format={"type": "json_object"}
        )
        
        content = response.choices[0].message.content
        data = json.loads(content)
        
        return SelectorResult(**data)
    
    async def extract_structured(self, dom_text: str, instruction: str, schema: Type[BaseModel]) -> Dict[str, Any]:
        """Extract structured data matching schema.
        
        Args:
            dom_text: Densified DOM
            instruction: Extraction instruction
            schema: Pydantic schema
            
        Returns:
            Extracted data
        """
        schema_json = schema.model_json_schema()
        
        system_prompt = f"""You are a data extraction expert. Extract information from the DOM matching the schema.

Target Schema:
{json.dumps(schema_json, indent=2)}

Return ONLY valid JSON matching this exact schema. No explanations."""

        user_prompt = f"""Instruction: {instruction}

DOM Elements:
{dom_text[:4000]}

Extract the data:"""

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0,
            response_format={"type": "json_object"}
        )
        
        content = response.choices[0].message.content
        data = json.loads(content)
        
        # Validate against schema
        validated = schema(**data)
        return validated.model_dump()
    
    async def generate_test_code(self, url: str, actions: list, test_name: str) -> str:
        """Generate pytest code.
        
        Args:
            url: Starting URL
            actions: Recorded actions
            test_name: Test function name
            
        Returns:
            Python test code
        """
        actions_str = json.dumps(actions, indent=2)
        
        system_prompt = """You are a test automation expert. Generate clean pytest code using the SmartAgent library.

Requirements:
- Use async/await
- Use SmartAgent methods: go_to(), act(), scrape()
- Include assertions
- Add docstrings
- Handle errors gracefully
- Use self-healing selectors

Return ONLY the Python code, no markdown."""

        user_prompt = f"""Generate a pytest test function named "{test_name}".

Starting URL: {url}
Actions performed:
{actions_str}

Generate the test code:"""

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0
        )
        
        return response.choices[0].message.content
