"""Configuration management for Smart Agent."""

from typing import Optional, List
from pydantic import BaseModel, Field


class AgentConfig(BaseModel):
    """Configuration for the Smart Agent.
    
    Attributes:
        headless: Run browser in headless mode
        stealth_mode: Enable anti-detection features
        user_agents: List of user agents to rotate
        proxy: Proxy URL (format: http://user:pass@host:port)
        llm_provider: LLM provider (openai, gemini, anthropic)
        llm_api_key: API key for LLM provider
        llm_model: Model name to use
        viewport_width: Browser viewport width
        viewport_height: Browser viewport height
        timeout: Default timeout in milliseconds
        max_retries: Maximum retry attempts for failed actions
    """
    
    headless: bool = True
    stealth_mode: bool = True
    user_agents: List[str] = Field(default_factory=lambda: [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    ])
    proxy: Optional[str] = None
    
    llm_provider: str = "bedrock"
    llm_api_key: Optional[str] = None
    llm_model: str = "anthropic.claude-3-sonnet-20240229-v1:0"
    aws_access_key_id: Optional[str] = None
    aws_secret_access_key: Optional[str] = None
    aws_region: str = "us-east-1"
    
    viewport_width: int = 1280
    viewport_height: int = 800
    timeout: int = 30000
    max_retries: int = 3
    
    class Config:
        arbitrary_types_allowed = True
