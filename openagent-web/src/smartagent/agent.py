"""Main Smart Agent - Public API."""

import os
from typing import Type, Dict, Any, Optional
from pydantic import BaseModel

from .config import AgentConfig
from .core.browser import BrowserManager
from .core.intelligence import Intelligence
from .llm.openai_llm import OpenAILLM
from .llm.bedrock_llm import BedrockLLM
from .llm.base import BaseLLM


class SmartAgent:
    """Smart Browser Agent - LLM-powered web automation.
    
    Main public API for natural language browser automation with self-healing
    capabilities and structured data extraction.
    
    Example:
        ```python
        agent = SmartAgent()
        await agent.start()
        await agent.go_to("https://example.com")
        await agent.act("Click the login button")
        data = await agent.scrape("Get product details", schema=Product)
        await agent.stop()
        ```
    
    Attributes:
        config: Agent configuration
        browser: Browser manager
        intelligence: Intelligence layer
        llm: LLM provider
    """
    
    def __init__(self, config: Optional[AgentConfig] = None):
        """Initialize Smart Agent.
        
        Args:
            config: Optional configuration. If not provided, uses defaults
                   and reads API key from environment.
        """
        if config is None:
            # Check for Bedrock credentials first
            aws_access_key = os.getenv("AWS_ACCESS_KEY_ID")
            aws_secret_key = os.getenv("AWS_SECRET_ACCESS_KEY")
            
            if aws_access_key and aws_secret_key:
                config = AgentConfig(
                    llm_provider="bedrock",
                    aws_access_key_id=aws_access_key,
                    aws_secret_access_key=aws_secret_key,
                    aws_region=os.getenv("AWS_REGION", "us-east-1"),
                    llm_model=os.getenv("BEDROCK_MODEL", "anthropic.claude-3-sonnet-20240229-v1:0")
                )
            else:
                # Fallback to OpenAI
                api_key = os.getenv("OPENAI_API_KEY")
                if not api_key:
                    raise ValueError("Either AWS credentials (AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY) or OPENAI_API_KEY must be set")
                
                config = AgentConfig(
                    llm_provider="openai",
                    llm_api_key=api_key,
                    llm_model=os.getenv("OPENAI_MODEL", "gpt-4o-mini")
                )
        
        self.config = config
        self.browser = BrowserManager(config)
        self.llm: Optional[BaseLLM] = None
        self.intelligence: Optional[Intelligence] = None
    
    async def start(self) -> None:
        """Start the browser and initialize components.
        
        Raises:
            ValueError: If LLM provider is not supported
        """
        page = await self.browser.start()
        
        # Initialize LLM
        if self.config.llm_provider == "bedrock":
            self.llm = BedrockLLM(
                aws_access_key_id=self.config.aws_access_key_id or "",
                aws_secret_access_key=self.config.aws_secret_access_key or "",
                region=self.config.aws_region,
                model=self.config.llm_model
            )
        elif self.config.llm_provider == "openai":
            self.llm = OpenAILLM(
                api_key=self.config.llm_api_key or "",
                model=self.config.llm_model
            )
        else:
            raise ValueError(f"Unsupported LLM provider: {self.config.llm_provider}")
        
        # Initialize intelligence layer
        self.intelligence = Intelligence(
            llm=self.llm,
            page=page,
            max_retries=self.config.max_retries
        )
    
    async def stop(self) -> None:
        """Stop the browser and cleanup resources."""
        await self.browser.stop()
    
    async def go_to(self, url: str) -> None:
        """Navigate to URL.
        
        Args:
            url: Target URL
            
        Raises:
            RuntimeError: If agent not started
        """
        if not self.browser.page:
            raise RuntimeError("Agent not started. Call start() first.")
        
        await self.browser.page.goto(url, wait_until="networkidle")
    
    async def act(self, instruction: str) -> bool:
        """Execute natural language instruction.
        
        Args:
            instruction: Natural language command
                Examples:
                - "Click the login button"
                - "Type 'admin' in the username field"
                - "Scroll down"
                
        Returns:
            True if action successful
            
        Raises:
            RuntimeError: If agent not started
        """
        if not self.intelligence:
            raise RuntimeError("Agent not started. Call start() first.")
        
        return await self.intelligence.execute_instruction(instruction)
    
    async def scrape(self, instruction: str, schema: Type[BaseModel]) -> Dict[str, Any]:
        """Extract structured data from current page.
        
        Args:
            instruction: Extraction instruction
            schema: Pydantic model defining expected structure
            
        Returns:
            Extracted data matching schema
            
        Example:
            ```python
            class Product(BaseModel):
                name: str
                price: float
                
            data = await agent.scrape("Get product info", schema=Product)
            ```
            
        Raises:
            RuntimeError: If agent not started
        """
        if not self.intelligence:
            raise RuntimeError("Agent not started. Call start() first.")
        
        return await self.intelligence.extract_data(instruction, schema)
    
    async def generate_test(self, filename: str) -> str:
        """Generate pytest code from recorded actions.
        
        Args:
            filename: Output filename for test
            
        Returns:
            Generated test code
            
        Raises:
            RuntimeError: If agent not started
        """
        if not self.intelligence:
            raise RuntimeError("Agent not started. Call start() first.")
        
        test_name = filename.replace(".py", "").replace("test_", "")
        code = await self.intelligence.generate_test(test_name)
        
        # Write to file
        with open(filename, "w", encoding="utf-8") as f:
            f.write(code)
        
        return code
    
    async def exists(self, text: str) -> bool:
        """Check if text exists on page.
        
        Args:
            text: Text to search for
            
        Returns:
            True if text found
            
        Raises:
            RuntimeError: If agent not started
        """
        if not self.browser.page:
            raise RuntimeError("Agent not started. Call start() first.")
        
        try:
            await self.browser.page.get_by_text(text).first.wait_for(timeout=5000)
            return True
        except:
            return False
    
    async def screenshot(self, path: str) -> None:
        """Take screenshot of current page.
        
        Args:
            path: Output file path
            
        Raises:
            RuntimeError: If agent not started
        """
        if not self.browser.page:
            raise RuntimeError("Agent not started. Call start() first.")
        
        await self.browser.page.screenshot(path=path, full_page=True)
    
    @property
    def page(self):
        """Get underlying Playwright page for advanced usage.
        
        Returns:
            Playwright Page instance
        """
        return self.browser.page
