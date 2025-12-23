"""Browser management with stealth capabilities."""

import random
from typing import Optional
from playwright.async_api import async_playwright, Browser, BrowserContext, Page, Playwright

from ..config import AgentConfig


class BrowserManager:
    """Manages browser lifecycle with stealth features.
    
    Attributes:
        config: Agent configuration
        playwright: Playwright instance
        browser: Browser instance
        context: Browser context
        page: Active page
    """
    
    def __init__(self, config: AgentConfig):
        """Initialize browser manager.
        
        Args:
            config: Agent configuration
        """
        self.config = config
        self.playwright: Optional[Playwright] = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
    
    async def start(self) -> Page:
        """Start browser with stealth configuration.
        
        Returns:
            Active page instance
        """
        self.playwright = await async_playwright().start()
        
        launch_options = {
            "headless": self.config.headless,
            "args": [
                "--disable-blink-features=AutomationControlled",
                "--disable-dev-shm-usage",
                "--no-sandbox",
                "--disable-setuid-sandbox",
            ]
        }
        
        if self.config.proxy:
            launch_options["proxy"] = {"server": self.config.proxy}
        
        self.browser = await self.playwright.chromium.launch(**launch_options)
        
        # Context with random user agent
        user_agent = random.choice(self.config.user_agents)
        self.context = await self.browser.new_context(
            user_agent=user_agent,
            viewport={
                "width": self.config.viewport_width,
                "height": self.config.viewport_height
            },
            locale="en-US",
            timezone_id="America/New_York"
        )
        
        self.page = await self.context.new_page()
        
        # Apply stealth patches
        if self.config.stealth_mode:
            await self._apply_stealth()
        
        return self.page
    
    async def _apply_stealth(self) -> None:
        """Apply stealth JavaScript patches to avoid detection."""
        stealth_js = """
        () => {
            // Override navigator.webdriver
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
            
            // Override plugins
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5]
            });
            
            // Override languages
            Object.defineProperty(navigator, 'languages', {
                get: () => ['en-US', 'en']
            });
            
            // Chrome runtime
            window.chrome = {
                runtime: {}
            };
            
            // Permissions
            const originalQuery = window.navigator.permissions.query;
            window.navigator.permissions.query = (parameters) => (
                parameters.name === 'notifications' ?
                    Promise.resolve({ state: Notification.permission }) :
                    originalQuery(parameters)
            );
        }
        """
        await self.page.add_init_script(stealth_js)
    
    async def stop(self) -> None:
        """Close browser and cleanup resources."""
        if self.page:
            await self.page.close()
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
    
    async def new_page(self) -> Page:
        """Create a new page in the current context.
        
        Returns:
            New page instance
        """
        if not self.context:
            raise RuntimeError("Browser not started. Call start() first.")
        
        self.page = await self.context.new_page()
        if self.config.stealth_mode:
            await self._apply_stealth()
        
        return self.page
