"""Intelligence layer - Natural language to actions with self-healing."""

import asyncio
from typing import Type, Dict, Any, Optional
from pydantic import BaseModel
from playwright.async_api import Page, TimeoutError as PlaywrightTimeout

from ..llm.base import BaseLLM
from ..types.actions import Action, ActionType
from ..types.schemas import DOMElement
from .densifier import DOMDensifier
from .utils import random_delay, bezier_mouse_move


class Intelligence:
    """Handles natural language understanding and self-healing actions.
    
    Attributes:
        llm: LLM provider instance
        page: Playwright page
        max_retries: Maximum retry attempts
        action_history: History of performed actions
    """
    
    def __init__(self, llm: BaseLLM, page: Page, max_retries: int = 3):
        """Initialize intelligence layer.
        
        Args:
            llm: LLM provider
            page: Playwright page
            max_retries: Max retry attempts
        """
        self.llm = llm
        self.page = page
        self.max_retries = max_retries
        self.action_history = []
    
    async def execute_instruction(self, instruction: str) -> bool:
        """Execute natural language instruction.
        
        Args:
            instruction: Natural language command
            
        Returns:
            True if successful
        """
        # Get densified DOM
        elements = await DOMDensifier.densify(self.page)
        dom_text = DOMDensifier.format_for_llm(elements)
        
        # Get action from LLM
        action = await self.llm.analyze_dom(dom_text, instruction)
        
        # Execute with retry
        success = await self._execute_action_with_retry(action, instruction)
        
        if success:
            self.action_history.append({
                "instruction": instruction,
                "action": action.model_dump(),
                "status": "success"
            })
        
        return success
    
    async def _execute_action_with_retry(self, action: Action, instruction: str) -> bool:
        """Execute action with self-healing retry logic.
        
        Args:
            action: Action to execute
            instruction: Original instruction
            
        Returns:
            True if successful
        """
        for attempt in range(self.max_retries):
            try:
                await self._execute_action(action)
                await random_delay(200, 500)
                return True
                
            except Exception as e:
                if attempt < self.max_retries - 1:
                    # Self-healing: infer new selector
                    action = await self._heal_selector(action, instruction)
                else:
                    raise Exception(f"Action failed after {self.max_retries} attempts: {e}")
        
        return False
    
    async def _execute_action(self, action: Action) -> None:
        """Execute a single action.
        
        Args:
            action: Action to execute
        """
        if action.action_type == ActionType.CLICK:
            element = self.page.locator(action.selector).first
            await element.wait_for(state="visible", timeout=10000)
            
            # Get element position for natural mouse movement
            box = await element.bounding_box()
            if box:
                current_pos = await self.page.evaluate("() => [window.mouseX || 0, window.mouseY || 0]")
                target_pos = (box["x"] + box["width"]/2, box["y"] + box["height"]/2)
                await bezier_mouse_move(self.page, current_pos, target_pos)
            
            await element.click()
            
        elif action.action_type == ActionType.TYPE:
            element = self.page.locator(action.selector).first
            await element.wait_for(state="visible", timeout=10000)
            await element.click()
            await element.fill(action.value or "")
            
        elif action.action_type == ActionType.NAVIGATE:
            await self.page.goto(action.value or "", wait_until="networkidle")
            
        elif action.action_type == ActionType.SCROLL:
            await self.page.evaluate(f"window.scrollBy(0, {action.value or 500})")
            
        elif action.action_type == ActionType.SELECT:
            await self.page.locator(action.selector).first.select_option(action.value or "")
            
        elif action.action_type == ActionType.HOVER:
            element = self.page.locator(action.selector).first
            await element.hover()
    
    async def _heal_selector(self, failed_action: Action, instruction: str) -> Action:
        """Self-heal failed selector.
        
        Args:
            failed_action: Action that failed
            instruction: Original instruction
            
        Returns:
            Action with healed selector
        """
        # Get fresh DOM
        elements = await DOMDensifier.densify(self.page)
        dom_text = DOMDensifier.format_for_llm(elements)
        
        # Ask LLM to find new selector
        selector_result = await self.llm.infer_selector(
            dom_text,
            failed_action.selector or "",
            instruction
        )
        
        # Create new action with healed selector
        healed_action = failed_action.model_copy()
        healed_action.selector = selector_result.selector
        
        return healed_action
    
    async def extract_data(self, instruction: str, schema: Type[BaseModel]) -> Dict[str, Any]:
        """Extract structured data from page.
        
        Args:
            instruction: Extraction instruction
            schema: Pydantic schema for validation
            
        Returns:
            Extracted and validated data
        """
        elements = await DOMDensifier.densify(self.page)
        dom_text = DOMDensifier.format_for_llm(elements)
        
        data = await self.llm.extract_structured(dom_text, instruction, schema)
        
        return data
    
    async def generate_test(self, test_name: str) -> str:
        """Generate pytest code from action history.
        
        Args:
            test_name: Name for test function
            
        Returns:
            Generated test code
        """
        url = self.page.url
        code = await self.llm.generate_test_code(url, self.action_history, test_name)
        
        return code
