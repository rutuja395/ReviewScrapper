"""AWS Bedrock LLM implementation."""

import json
from typing import Dict, Any, Type
from pydantic import BaseModel
import boto3

from .base import BaseLLM
from ..types.actions import Action, ActionType
from ..types.schemas import SelectorResult


class BedrockLLM(BaseLLM):
    """AWS Bedrock implementation of LLM provider."""
    
    def __init__(self, aws_access_key_id: str, aws_secret_access_key: str, 
                 region: str = "us-east-1", model: str = "anthropic.claude-3-sonnet-20240229-v1:0"):
        """Initialize Bedrock client.
        
        Args:
            aws_access_key_id: AWS access key ID
            aws_secret_access_key: AWS secret access key
            region: AWS region
            model: Model name
        """
        super().__init__(aws_access_key_id, model)
        self.client = boto3.client(
            'bedrock-runtime',
            aws_access_key_id=aws_access_key_id,
            aws_secret_access_key=aws_secret_access_key,
            region_name=region
        )
        self.region = region
    
    def _invoke_model(self, messages: list, system_prompt: str = None) -> str:
        """Invoke Bedrock model with messages."""
        # Format for Claude
        if "claude" in self.model.lower():
            prompt = ""
            if system_prompt:
                prompt += f"System: {system_prompt}\n\n"
            
            for msg in messages:
                role = "Human" if msg["role"] == "user" else "Assistant"
                prompt += f"{role}: {msg['content']}\n\n"
            
            prompt += "Assistant:"
            
            body = json.dumps({
                "prompt": prompt,
                "max_tokens_to_sample": 4000,
                "temperature": 0,
                "stop_sequences": ["\n\nHuman:"]
            })
        else:
            # Generic format
            body = json.dumps({
                "inputText": messages[-1]["content"],
                "textGenerationConfig": {
                    "maxTokenCount": 4000,
                    "temperature": 0
                }
            })
        
        response = self.client.invoke_model(
            modelId=self.model,
            body=body,
            contentType='application/json'
        )
        
        response_body = json.loads(response['body'].read())
        
        if "claude" in self.model.lower():
            return response_body['completion'].strip()
        else:
            return response_body['results'][0]['outputText'].strip()
    
    async def analyze_dom(self, dom_text: str, instruction: str) -> Action:
        """Analyze DOM and generate action."""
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

        messages = [{"role": "user", "content": user_prompt}]
        content = self._invoke_model(messages, system_prompt)
        
        # Extract JSON from response
        try:
            if '{' in content:
                json_start = content.find('{')
                json_end = content.rfind('}') + 1
                json_str = content[json_start:json_end]
                data = json.loads(json_str)
            else:
                raise ValueError("No JSON found in response")
        except:
            # Fallback action
            data = {
                "action_type": "click",
                "selector": "body",
                "reason": "Failed to parse response",
                "confidence": 0.1
            }
        
        return Action(**data)
    
    async def infer_selector(self, dom_text: str, old_selector: str, description: str) -> SelectorResult:
        """Infer new selector for self-healing."""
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

        messages = [{"role": "user", "content": user_prompt}]
        content = self._invoke_model(messages, system_prompt)
        
        try:
            if '{' in content:
                json_start = content.find('{')
                json_end = content.rfind('}') + 1
                json_str = content[json_start:json_end]
                data = json.loads(json_str)
            else:
                raise ValueError("No JSON found")
        except:
            data = {
                "selector": old_selector,
                "selector_type": "css",
                "confidence": 0.1,
                "fallback_selectors": []
            }
        
        return SelectorResult(**data)
    
    async def extract_structured(self, dom_text: str, instruction: str, schema: Type[BaseModel]) -> Dict[str, Any]:
        """Extract structured data matching schema."""
        schema_json = schema.model_json_schema()
        
        system_prompt = f"""You are a data extraction expert. Extract information from the DOM matching the schema.

Target Schema:
{json.dumps(schema_json, indent=2)}

Return ONLY valid JSON matching this exact schema. No explanations."""

        user_prompt = f"""Instruction: {instruction}

DOM Elements:
{dom_text[:4000]}

Extract the data:"""

        messages = [{"role": "user", "content": user_prompt}]
        content = self._invoke_model(messages, system_prompt)
        
        try:
            if '{' in content:
                json_start = content.find('{')
                json_end = content.rfind('}') + 1
                json_str = content[json_start:json_end]
                data = json.loads(json_str)
            else:
                raise ValueError("No JSON found")
        except:
            # Return empty data matching schema
            data = {}
        
        # Validate against schema
        try:
            validated = schema(**data)
            return validated.model_dump()
        except:
            return {}
    
    async def generate_test_code(self, url: str, actions: list, test_name: str) -> str:
        """Generate pytest code."""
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

        messages = [{"role": "user", "content": user_prompt}]
        content = self._invoke_model(messages, system_prompt)
        
        return content