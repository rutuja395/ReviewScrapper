import asyncio
import json
import os
from typing import List, Optional, Dict, Any
from playwright.async_api import async_playwright, Page, BrowserContext
import boto3
from pydantic import BaseModel, Field


class Action(BaseModel):
    action_type: str = Field(..., description="Type of action: 'click', 'type', 'goto', 'scroll', 'done', 'fail'")
    selector: Optional[str] = Field(None, description="CSS selector or text content to interact with")
    value: Optional[str] = Field(None, description="Value to type or URL to go to")
    reason: str = Field(..., description="Reasoning for this action")
    output: Optional[Any] = Field(None, description="The extracted data or result to return when action_type is 'done'")

class OpenAgent:
    def __init__(self, headless: bool = False, cdp_url: Optional[str] = None):
        self.headless = headless
        self.cdp_url = cdp_url
        
        # Initialize Bedrock
        self.bedrock_client = boto3.client(
            'bedrock-runtime',
            aws_access_key_id=os.environ.get("AWS_ACCESS_KEY_ID"),
            aws_secret_access_key=os.environ.get("AWS_SECRET_ACCESS_KEY"),
            region_name=os.environ.get("AWS_REGION", "us-east-1")
        )
        self.model_id = os.environ.get("BEDROCK_MODEL", "anthropic.claude-3-sonnet-20240229-v1:0")
        
        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None
    
    def _invoke_bedrock(self, system_prompt: str, user_message: str) -> str:
        """Invoke Bedrock model with messages."""
        if "claude" in self.model_id.lower():
            prompt = f"System: {system_prompt}\n\nHuman: {user_message}\n\nAssistant:"
            
            body = json.dumps({
                "prompt": prompt,
                "max_tokens_to_sample": 4000,
                "temperature": 0,
                "stop_sequences": ["\n\nHuman:"]
            })
        else:
            body = json.dumps({
                "inputText": user_message,
                "textGenerationConfig": {
                    "maxTokenCount": 4000,
                    "temperature": 0
                }
            })
        
        response = self.bedrock_client.invoke_model(
            modelId=self.model_id,
            body=body,
            contentType='application/json'
        )
        
        response_body = json.loads(response['body'].read())
        
        if "claude" in self.model_id.lower():
            return response_body['completion'].strip()
        else:
            return response_body['results'][0]['outputText'].strip()

    async def start(self):
        """Initialize the browser session."""
        self.playwright = await async_playwright().start()
        
        if self.cdp_url:
            print(f"🔌 Connecting to existing Chrome at {self.cdp_url}...")
            self.browser = await self.playwright.chromium.connect_over_cdp(self.cdp_url)
            # Use the first existing context if available, or create one
            if self.browser.contexts:
                self.context = self.browser.contexts[0]
            else:
                self.context = await self.browser.new_context()
                
            # Use the first page if available, or create one
            if self.context.pages:
                self.page = self.context.pages[0]
            else:
                self.page = await self.context.new_page()
        else:
            # Launch with stealth settings
            self.browser = await self.playwright.chromium.launch(
                headless=self.headless,
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--disable-dev-shm-usage',
                    '--no-sandbox',
                    '--disable-setuid-sandbox',
                    '--disable-web-security',
                    '--disable-features=IsolateOrigins,site-per-process'
                ]
            )
            
            # Create context with realistic settings
            self.context = await self.browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                locale='en-US',
                timezone_id='America/New_York',
                permissions=['geolocation'],
                geolocation={'latitude': 42.3601, 'longitude': -71.0589},  # Boston coordinates
                color_scheme='light',
                extra_http_headers={
                    'Accept-Language': 'en-US,en;q=0.9',
                    'Accept-Encoding': 'gzip, deflate, br',
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                    'DNT': '1',
                    'Connection': 'keep-alive',
                    'Upgrade-Insecure-Requests': '1'
                }
            )
            
            self.page = await self.context.new_page()
            
            # Inject stealth scripts to hide automation
            await self.page.add_init_script("""
                // Override the navigator.webdriver property
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
                
                // Override the plugins property
                Object.defineProperty(navigator, 'plugins', {
                    get: () => [1, 2, 3, 4, 5]
                });
                
                // Override the languages property
                Object.defineProperty(navigator, 'languages', {
                    get: () => ['en-US', 'en']
                });
                
                // Override chrome property
                window.chrome = {
                    runtime: {}
                };
                
                // Override permissions
                const originalQuery = window.navigator.permissions.query;
                window.navigator.permissions.query = (parameters) => (
                    parameters.name === 'notifications' ?
                        Promise.resolve({ state: Notification.permission }) :
                        originalQuery(parameters)
                );
            """)

    async def stop(self):
        """Close the browser session."""
        # When connected via CDP, we generally don't want to close the browser
        # but we should close the playwright connection
        if self.cdp_url:
            if self.browser:
                await self.browser.close() # This disconnects from CDP, doesn't close Chrome
        else:
            if self.context:
                await self.context.close()
            if self.browser:
                await self.browser.close()
                
        if self.playwright:
            await self.playwright.stop()

    async def _get_page_state(self) -> str:
        """
        Capture the current state of the page.
        We use a custom JS script to get a simplified DOM tree with attributes (href, src, etc.)
        which are missing from the standard accessibility snapshot.
        """
        url = self.page.url
        title = await self.page.title()
        
        # Wait for page to fully load and dynamic content
        await asyncio.sleep(5)
        
        # Wait for any lazy-loaded content
        try:
            await self.page.wait_for_load_state("networkidle", timeout=10000)
        except:
            pass
        
        # Extract all interactive elements including hidden ones that might become visible
        simplified_dom = await self.page.evaluate("""() => {
            const elements = [];
            
            // Wait for any dynamic content to load
            // Note: Using setTimeout instead of await since this is not an async function
            
            // Get all elements, including those that might be hidden initially
            const allElements = document.querySelectorAll('*');
            
            // Also specifically look for input fields that might be in iframes or shadow DOM
            const inputs = document.querySelectorAll('input, textarea, select');
            console.log('Found inputs:', inputs.length);
            
            // Log all input elements for debugging
            inputs.forEach((input, i) => {
                console.log(`Input ${i}:`, {
                    tag: input.tagName,
                    type: input.type,
                    placeholder: input.placeholder,
                    name: input.name,
                    id: input.id,
                    visible: input.offsetParent !== null
                });
            });
            
            allElements.forEach(el => {
                const tagName = el.tagName.toLowerCase();
                const rect = el.getBoundingClientRect();
                const style = window.getComputedStyle(el);
                
                // Check for interactive elements
                const isInteractive = [
                    'a', 'button', 'input', 'textarea', 'select', 'form'
                ].includes(tagName) || 
                el.onclick || 
                el.getAttribute('role') === 'button' ||
                el.classList.contains('btn') ||
                el.classList.contains('button');
                
                if (isInteractive) {
                    // Get text content, limiting to first 100 chars to avoid noise
                    const text = (el.textContent?.trim() || el.value || el.placeholder || el.getAttribute('aria-label') || '').substring(0, 100);
                    
                    // Check visibility
                    const isVisible = rect.width > 0 && rect.height > 0 && 
                                    style.visibility !== 'hidden' && 
                                    style.display !== 'none';
                    
                    let description = '';
                    if (tagName === 'a' && el.href) {
                        description = `[LINK] text="${text}" href="${el.href}"`;
                    } else if (tagName === 'button' || el.getAttribute('role') === 'button' || (tagName === 'input' && (el.type === 'submit' || el.type === 'button'))) {
                        // For buttons, include type, text, and useful attributes
                        const btnType = el.type || 'button';
                        const btnId = el.id ? ` id="${el.id}"` : '';
                        const btnName = el.name ? ` name="${el.name}"` : '';
                        const btnValue = el.value ? ` value="${el.value}"` : '';
                        const btnClass = el.className ? ` class="${el.className}"` : '';
                        description = `[BUTTON] text="${text}" type="${btnType}"${btnId}${btnName}${btnValue}${btnClass}`;
                    } else if (tagName === 'input' || tagName === 'textarea') {
                        const type = el.type || (tagName === 'textarea' ? 'textarea' : 'text');
                        const placeholder = el.placeholder || '';
                        const name = el.name || '';
                        const id = el.id || '';
                        description = `[${tagName.toUpperCase()}-${type.toUpperCase()}] placeholder="${placeholder}" name="${name}" id="${id}"`;
                    } else if (tagName === 'textarea') {
                        description = `[TEXTAREA] placeholder="${el.placeholder || ''}" name="${el.name || ''}" id="${el.id || ''}"`;
                    } else if (tagName === 'select') {
                        description = `[SELECT] name="${el.name || ''}" id="${el.id || ''}"`;
                    } else if (tagName === 'form') {
                        description = `[FORM] id="${el.id || ''}"`;
                    }
                    
                    if (description && isVisible) {
                        // Only include visible elements to reduce noise
                        elements.push(description);
                    }
                }
            });
            
            // Also look for common form containers
            const formContainers = document.querySelectorAll('.form, [class*="form"], [id*="form"]');
            formContainers.forEach(container => {
                const formInputs = container.querySelectorAll('input, textarea, select');
                formInputs.forEach(input => {
                    const tagName = input.tagName.toLowerCase();
                    const type = input.type || 'text';
                    const placeholder = input.placeholder || '';
                    const name = input.name || '';
                    const id = input.id || '';
                    elements.push(`[FORM-${tagName.toUpperCase()}-${type.toUpperCase()}] placeholder="${placeholder}" name="${name}" id="${id}"`);
                });
            });
            
            // Prioritize buttons and inputs, then links
            const buttons = elements.filter(e => e.startsWith('[BUTTON]'));
            const inputElements = elements.filter(e => e.startsWith('[INPUT') || e.startsWith('[TEXTAREA') || e.startsWith('[SELECT'));
            const links = elements.filter(e => e.startsWith('[LINK]'));
            const others = elements.filter(e => !e.startsWith('[BUTTON]') && !e.startsWith('[INPUT') && !e.startsWith('[TEXTAREA') && !e.startsWith('[SELECT') && !e.startsWith('[LINK]'));
            
            // Return prioritized elements (buttons first, then inputs, then links)
            const prioritized = [...buttons.slice(0, 50), ...inputElements.slice(0, 30), ...links.slice(0, 20), ...others.slice(0, 10)];
            
            return prioritized.join('\\n');
        }""")        
        
        return f"URL: {url}\nTitle: {title}\n\nInteractive Elements (Visible Only, Buttons First):\n{simplified_dom}"
    
    async def _verify_element_exists(self, selector: str) -> bool:
        """Verify if element exists and is visible."""
        try:
            element = self.page.locator(selector).first
            await element.wait_for(state="visible", timeout=5000)
            return True
        except:
            return False
    
    async def _get_detailed_button_analysis(self) -> Dict[str, Any]:
        """Get detailed analysis of all buttons on the page with exact selectors."""
        print("🔍 Performing detailed button analysis...")
        
        button_data = await self.page.evaluate("""() => {
            const buttons = [];
            
            // Find all button-like elements
            const buttonSelectors = [
                'button',
                'input[type="submit"]',
                'input[type="button"]', 
                '[role="button"]',
                '.btn',
                '.button',
                'a[href]'
            ];
            
            buttonSelectors.forEach(selector => {
                const elements = document.querySelectorAll(selector);
                elements.forEach((el, index) => {
                    const rect = el.getBoundingClientRect();
                    const style = window.getComputedStyle(el);
                    const isVisible = rect.width > 0 && rect.height > 0 && 
                                    style.visibility !== 'hidden' && 
                                    style.display !== 'none';
                    
                    if (isVisible) {
                        const text = (el.textContent?.trim() || el.value || el.getAttribute('aria-label') || '').substring(0, 100);
                        
                        // Generate multiple possible selectors
                        const selectors = [];
                        
                        // By tag and index
                        selectors.push(`${el.tagName.toLowerCase()}:nth-of-type(${index + 1})`);
                        
                        // By ID
                        if (el.id) {
                            selectors.push(`#${el.id}`);
                        }
                        
                        // By name
                        if (el.name) {
                            selectors.push(`[name="${el.name}"]`);
                        }
                        
                        // By value
                        if (el.value) {
                            selectors.push(`[value="${el.value}"]`);
                        }
                        
                        // By class
                        if (el.className) {
                            const classes = el.className.split(' ').filter(c => c.trim());
                            if (classes.length > 0) {
                                selectors.push(`.${classes[0]}`);
                                if (classes.length > 1) {
                                    selectors.push(`.${classes.join('.')}`);
                                }
                            }
                        }
                        
                        // By text content
                        if (text && text.length > 0) {
                            selectors.push(`text=${text}`);
                        }
                        
                        buttons.push({
                            text: text,
                            tagName: el.tagName.toLowerCase(),
                            type: el.type || '',
                            id: el.id || '',
                            name: el.name || '',
                            value: el.value || '',
                            className: el.className || '',
                            selectors: selectors,
                            position: { x: rect.x, y: rect.y, width: rect.width, height: rect.height }
                        });
                    }
                });
            });
            
            return buttons;
        }""")
        
        print(f"📋 Found {len(button_data)} visible buttons:")
        for i, btn in enumerate(button_data):
            print(f"  {i+1}. Text: '{btn['text']}' | Tag: {btn['tagName']} | Selectors: {btn['selectors'][:3]}")
        
        return {"buttons": button_data}
    
    async def _verify_input_field(self, selector: str) -> bool:
        """Verify if input field exists and is ready for input."""
        try:
            element_count = await self.page.locator(selector).count()
            print(f"🔍 Found {element_count} elements matching '{selector}'")
            return element_count > 0
        except Exception as e:
            print(f"❌ Input field verification failed: {e}")
            return False
    
    async def _check_for_modal(self) -> bool:
        """Check if a modal or popup appeared after click."""
        try:
            # Common modal selectors
            modal_selectors = [
                "[role='dialog']",
                ".modal",
                ".popup",
                "[class*='modal']",
                "[class*='popup']",
                "[class*='overlay']"
            ]
            
            for selector in modal_selectors:
                try:
                    await self.page.wait_for_selector(selector, timeout=2000)
                    return True
                except:
                    continue
            return False
        except:
            return False

    async def _create_implementation_plan(self, goal: str) -> Dict[str, Any]:
        """Create a high-level implementation plan for the given goal."""
        system_prompt = """
        You are a task planning expert. Analyze the user's goal and create a step-by-step implementation plan.
        
        Return a JSON object with this structure:
        {
            "steps": [
                {
                    "step_number": 1,
                    "action": "navigate|click|fill|extract|wait",
                    "description": "what to do in this step",
                    "target": "what element or data to target",
                    "expected_outcome": "what should happen after this step"
                }
            ],
            "required_data": ["list of data that needs to be input"],
            "expected_output": "description of final expected result"
        }
        """
        
        user_message = f"""Create an implementation plan for this goal:
        
        GOAL: {goal}
        """
        
        try:
            content = self._invoke_bedrock(system_prompt, user_message)
            
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
            
            return json.loads(content)
        except:
            return {"steps": [], "required_data": [], "expected_output": ""}
    
    async def _analyze_available_fields(self, state_description: str) -> Dict[str, Any]:
        """Analyze what input fields are available on the current page."""
        system_prompt = """
        You are a form analysis expert. Analyze the page state and identify all available input fields.
        
        Return a JSON object with this structure:
        {
            "input_fields": [
                {
                    "type": "text|email|password|etc",
                    "selector": "best CSS selector for this field",
                    "purpose": "inferred purpose based on field attributes (placeholder, name, label, etc.)",
                    "placeholder": "placeholder text if any",
                    "visible": true/false
                }
            ],
            "buttons": [
                {
                    "text": "button text",
                    "selector": "CSS selector",
                    "purpose": "what this button likely does"
                }
            ]
        }
        """
        
        user_message = f"""Analyze this page state and identify all form fields and buttons:
        
        {state_description}
        """
        
        try:
            content = self._invoke_bedrock(system_prompt, user_message)
            
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
            
            return json.loads(content)
        except:
            return {"input_fields": [], "buttons": []}
    
    async def act(self, goal: str, max_steps: int = 10):
        """
        Main agent loop: Plan -> Analyze Fields -> Observe -> Think -> Act
        """
        print(f"🤖 Agent started with goal: {goal}")
        
        # 0. Create implementation plan
        print("📋 Creating implementation plan...")
        implementation_plan = await self._create_implementation_plan(goal)
        print(f"📝 Plan created with {len(implementation_plan.get('steps', []))} steps")
        for i, step in enumerate(implementation_plan.get('steps', []), 1):
            print(f"  {i}. {step.get('description', 'Unknown step')}")
        
        history = []
        available_fields = None
        completed_actions = set()  # Track completed actions to prevent repetition
        current_url = ""
        
        for step in range(max_steps):
            print(f"\n--- Step {step + 1}/{max_steps} ---")
            
            # 1. Observe and track state changes
            new_url = self.page.url
            url_changed = new_url != current_url
            current_url = new_url
            
            state_description = await self._get_page_state()
            
            # Let LLM determine if page changed significantly
            if url_changed:
                print(f"🔄 Page changed: {new_url}")
            
            # 2. Always analyze fields when page changes or first time
            if available_fields is None or url_changed:
                print("🔍 Analyzing available fields...")
                
                # Debug: Count actual input fields on page
                input_count = await self.page.locator("input, textarea, select").count()
                button_count = await self.page.locator("button, [role='button'], .btn").count()
                print(f"🔎 Direct count: {input_count} inputs, {button_count} buttons")
                
                # Get detailed button analysis
                detailed_buttons = await self._get_detailed_button_analysis()
                
                available_fields = await self._analyze_available_fields(state_description)
                available_fields.update(detailed_buttons)  # Add detailed button info
                print(f"📋 LLM Analysis: {len(available_fields.get('input_fields', []))} input fields and {len(available_fields.get('buttons', []))} buttons")
                
                # If LLM analysis failed but we found inputs, create better field info
                if input_count > 0 and len(available_fields.get('input_fields', [])) == 0:
                    print("⚠️ LLM analysis missed inputs, creating enhanced field info...")
                    
                    # Get actual input field details
                    input_details = await self.page.evaluate("""() => {
                        const inputs = document.querySelectorAll('input, textarea, select');
                        return Array.from(inputs).map((input, i) => ({
                            index: i,
                            tag: input.tagName.toLowerCase(),
                            type: input.type || 'text',
                            placeholder: input.placeholder || '',
                            name: input.name || '',
                            id: input.id || '',
                            className: input.className || '',
                            visible: input.offsetParent !== null
                        }));
                    }""")
                    
                    basic_fields = []
                    for i, details in enumerate(input_details):
                        # Create multiple selector options
                        selectors = [f"input:nth-of-type({i+1})"]
                        if details['id']:
                            selectors.append(f"#{details['id']}")
                        if details['name']:
                            selectors.append(f"[name='{details['name']}']")
                        if details['placeholder']:
                            selectors.append(f"[placeholder*='{details['placeholder'][:10]}']")
                        
                        # Infer purpose from field attributes (generic, not hardcoded)
                        purpose = "unknown"
                        if details['placeholder']:
                            purpose = f"field_with_placeholder_{details['placeholder'][:20]}"
                        elif details['name']:
                            purpose = f"field_named_{details['name']}"
                        elif details['id']:
                            purpose = f"field_id_{details['id']}"
                        
                        basic_fields.append({
                            "type": details['type'],
                            "selector": selectors[0],  # Primary selector
                            "alternative_selectors": selectors[1:],  # Backup selectors
                            "purpose": purpose,
                            "placeholder": details['placeholder'],
                            "visible": details['visible'],
                            "details": details
                        })
                    
                    available_fields["input_fields"] = basic_fields
                    print(f"🔧 Enhanced field info: {len(basic_fields)} fields with multiple selectors")
            
            # 2. Think
            system_prompt = """
            You are an autonomous browser agent. Your goal is to accomplish the user's task on the web page.
            
            You will receive:
            1. The user's goal.
            2. A representation of the current page state showing actual elements.
            3. A history of your previous actions.
            
            You must output a JSON object matching this schema:
            {
                "action_type": "click" | "type" | "goto" | "scroll" | "done" | "fail",
                "selector": "Playwright selector based on ACTUAL elements you see",
                "value": "text to type or URL",
                "reason": "Why you are doing this",
                "output": "REQUIRED for 'done' action: The actual extracted data as a structured JSON object"
            }
            
            CRITICAL: When the goal asks to "extract" or "get" data:
            - Use action_type: "done" when you've reached the page with the data
            - LEAVE the "output" field as null or empty string
            - The system will automatically extract the data from the page
            - DO NOT make up or hallucinate data - just signal completion with "done"
            - Example: {"action_type": "done", "reason": "Reached booking details page", "output": null}
            
            CRITICAL RULES FOR SELECTOR GENERATION:
            - ONLY use selectors for elements you can SEE in the DETAILED BUTTON ANALYSIS
            - The DETAILED BUTTON ANALYSIS shows ALL buttons with their exact selectors array
            - For each button, you have multiple selector options in the 'selectors' array
            - ALWAYS use selectors from the detailed analysis, NOT made-up selectors
            - Try selectors in this order from the analysis: ID, name, value, class, text
            - NEVER repeat the same failed action - try the NEXT selector from the array
            - If all selectors for a button fail, try a different button with similar text
            
            SELECTOR SELECTION PROCESS:
            1. Find the target button in DETAILED BUTTON ANALYSIS by EXACT text match
            2. For "Google Search": look for button with text="Google Search" (not "Search by voice")
            3. Use the first selector from its 'selectors' array
            4. If that fails, try the next selector from the same button's array
            5. AVOID buttons with "voice", "image", "upload" in their text
            6. For inputs: use [name='fieldName'] or [id='fieldId'] from the analysis
            
            ADAPTATION RULES:
            - If "text=Something" fails, look at the button list and use the ACTUAL text shown
            - If Google Search button fails, suggest pressing Enter key on search input instead
            - If form was submitted and page changed, analyze the new page
            - After filling form fields, look for submit buttons in the button list
            - NEVER assume element text that isn't shown in the page state
            - If extraction is needed, extract ALL visible data from the current page
            - Work with ANY website structure - don't assume specific field names
            - If you cannot find an element after 2 attempts, try a broader selector
            - For search forms, ALWAYS press Enter on input field instead of clicking buttons
            - Google Search: use 'press Enter on textarea[name="q"]' instead of clicking Google Search button
            - Button clicking should be last resort, prefer keyboard actions
            """
            
            # Check for repeated failures
            recent_failures = [h for h in history[-3:] if h.get('status') == 'failed']
            failure_warning = ""
            if len(recent_failures) >= 2:
                failed_selectors = [h['action'].get('selector') for h in recent_failures]
                failure_warning = f"""
                ⚠️ WARNING: Recent actions have FAILED with these selectors: {failed_selectors}
                You MUST try a COMPLETELY DIFFERENT approach. Consider:
                - Using text-based selectors (e.g., "text=Manage Booking")
                - Looking for visible button/link text instead of CSS selectors
                - Trying a different element that achieves the same goal
                - Using getByRole, getByText, or getByLabel selectors
                DO NOT use the same selector pattern again!
                """
            
            user_message = f"""
            GOAL: {goal}
            
            IMPLEMENTATION PLAN:
            {json.dumps(implementation_plan, indent=2)}
            
            PROGRESS TRACKING:
            - Current URL: {current_url}
            - URL Changed: {url_changed}
            - Completed Actions: {list(completed_actions)}
            - Step Number: {step + 1}/{max_steps}
            
            {failure_warning}
            
            AVAILABLE FIELDS:
            {json.dumps(available_fields, indent=2)}
            
            DETAILED BUTTON ANALYSIS:
            Use the 'selectors' array from the detailed button analysis above to find the exact selector for each button.
            Look for buttons with text matching 'Google Search' or similar and use their provided selectors.
            
            CURRENT STATE:
            {state_description}
            
            HISTORY (Last 5 actions):
            {json.dumps(history[-5:], indent=2)}
            """
            
            # Call LLM directly (no caching)
            content = self._invoke_bedrock(system_prompt, user_message)
            
            # Parse JSON (Naive parsing for MVP)
            try:
                # Strip markdown code blocks if present
                if "```json" in content:
                    content = content.split("```json")[1].split("```")[0].strip()
                elif "```" in content:
                    content = content.split("```")[1].split("```")[0].strip()
                
                action_data = json.loads(content)
                action = Action(**action_data)
                print(f"🤔 Thought: {action.reason}")
                print(f"👉 Action: {action.action_type} {action.selector or ''} {action.value or ''}")
                if action.output:
                    print(f"📦 Output: {str(action.output)[:100]}...")
                
            except Exception as e:
                print(f"❌ Failed to parse LLM response: {content}")
                print(e)
                continue

            # 3. Act
            try:
                if action.action_type == "goto":
                    await self.page.goto(action.value, timeout=60000, wait_until="domcontentloaded")
                
                elif action.action_type == "click":
                    # Store page state before click to detect changes
                    url_before = self.page.url
                    clicked = False
                    
                    # Try the selector provided by the LLM
                    try:
                        await self.page.click(action.selector, timeout=10000)
                        clicked = True
                        print(f"✅ Clicked with LLM selector: {action.selector}")
                    except Exception as e:
                        print(f"⚠️ LLM selector failed: {action.selector} - {e}")
                        
                        # If LLM selector failed, try alternative strategies
                        if "Google Search" in action.reason or "search" in action.reason.lower():
                            print("🔍 Trying alternative search strategies...")
                            
                            # Strategy 1: Press Enter on search input
                            search_inputs = ["textarea[name='q']", "input[name='q']", "#APjFqb"]
                            for search_input in search_inputs:
                                try:
                                    await self.page.press(search_input, "Enter")
                                    clicked = True
                                    print(f"✅ Search submitted via Enter key: {search_input}")
                                    break
                                except:
                                    continue
                            
                            if not clicked:
                                print("⚠️ All Enter key attempts failed")
                            
                            # Strategy 2: Try selectors from detailed button analysis
                            if not clicked and available_fields and 'buttons' in available_fields:
                                # First, look for exact "Google Search" match
                                google_search_buttons = []
                                for button in available_fields['buttons']:
                                    button_text = button.get('text', '').strip()
                                    button_value = button.get('value', '').strip()
                                    
                                    # Prioritize exact "Google Search" matches
                                    if button_text == 'Google Search' or button_value == 'Google Search':
                                        google_search_buttons.append(button)
                                
                                # Try Google Search buttons first
                                for button in google_search_buttons:
                                    print(f"🔍 Trying Google Search button: {button['text']} with selectors: {button['selectors'][:3]}")
                                    for selector in button['selectors']:
                                        try:
                                            await self.page.click(selector, timeout=5000)
                                            clicked = True
                                            print(f"✅ Clicked Google Search with selector: {selector}")
                                            break
                                        except:
                                            continue
                                    if clicked:
                                        break
                                
                                # If no exact match, try submit buttons
                                if not clicked:
                                    for button in available_fields['buttons']:
                                        if button.get('type') == 'submit' and 'voice' not in button.get('text', '').lower():
                                            print(f"🔍 Trying submit button: {button['text']} with selectors: {button['selectors'][:3]}")
                                            for selector in button['selectors']:
                                                try:
                                                    await self.page.click(selector, timeout=5000)
                                                    clicked = True
                                                    print(f"✅ Clicked submit button with selector: {selector}")
                                                    break
                                                except:
                                                    continue
                                            if clicked:
                                                break
                        
                        # If still not clicked, try force click and other strategies
                        if not clicked:
                            try:
                                await self.page.click(action.selector, force=True, timeout=10000)
                                clicked = True
                                print(f"✅ Force clicked: {action.selector}")
                            except:
                                try:
                                    await self.page.press(action.selector, 'Enter')
                                    clicked = True
                                    print(f"✅ Pressed Enter on: {action.selector}")
                                except:
                                    pass
                    
                    if not clicked:
                        raise Exception(f"Could not click element with any strategy: {action.selector}")
                    
                    # Verify click had effect
                    await asyncio.sleep(2)
                    url_after = self.page.url
                    if url_before != url_after:
                        print(f"✅ Click successful - Page changed: {url_after}")
                    else:
                        # Check if modal/popup appeared
                        modal_appeared = await self._check_for_modal()
                        if modal_appeared:
                            print("✅ Click successful - Modal/popup appeared")
                        else:
                            print("⚠️ Click may not have had visible effect")
                
                elif action.action_type == "type":
                    # Try multiple selector strategies
                    success = False
                    
                    # Strategy 1: Try the exact selector from LLM
                    try:
                        await self.page.fill(action.selector, action.value, timeout=10000)
                        print(f"✅ Text entered successfully: {action.value}")
                        success = True
                    except Exception as e:
                        print(f"⚠️ Primary selector failed: {e}")
                    
                    # Strategy 2: Try alternative selectors if available
                    if not success and available_fields:
                        for field in available_fields.get('input_fields', []):
                            if not success and 'alternative_selectors' in field:
                                for alt_selector in field['alternative_selectors']:
                                    try:
                                        await self.page.fill(alt_selector, action.value, timeout=5000)
                                        print(f"✅ Text entered with alternative selector {alt_selector}: {action.value}")
                                        success = True
                                        break
                                    except:
                                        continue
                    
                    # Strategy 3: Try common input selectors
                    if not success:
                        common_selectors = [
                            "input[type='text']:visible",
                            "input:not([type]):visible", 
                            "input[placeholder]:visible",
                            "textarea:visible"
                        ]
                        
                        for selector in common_selectors:
                            try:
                                count = await self.page.locator(selector).count()
                                if count > 0:
                                    # Try each matching element
                                    for i in range(count):
                                        try:
                                            element = self.page.locator(selector).nth(i)
                                            current_value = await element.input_value()
                                            if not current_value:  # Only fill empty fields
                                                await element.fill(action.value, timeout=5000)
                                                print(f"✅ Text entered with common selector {selector}[{i}]: {action.value}")
                                                success = True
                                                break
                                        except:
                                            continue
                                if success:
                                    break
                            except:
                                continue
                    
                    if not success:
                        raise Exception(f"Could not enter text '{action.value}' in any input field")
                
                elif action.action_type == "scroll":
                    await self.page.evaluate("window.scrollBy(0, 500)")
                
                elif action.action_type == "done":
                    print("✅ Task completed - Agent signaled completion")
                    
                    # Check if goal involves extraction
                    extraction_keywords = ['extract', 'get', 'retrieve', 'scrape', 'find', 'details', 'information']
                    needs_extraction = any(keyword in goal.lower() for keyword in extraction_keywords)
                    
                    if needs_extraction:
                        print("🔍 Goal requires data extraction - extracting from current page...")
                        extraction_result = await self.extract_data(
                            f"Extract ALL data related to: {goal}"
                        )
                        if extraction_result and not extraction_result.get('error'):
                            print(f"✅ Data extracted: {len(str(extraction_result))} characters")
                            return extraction_result
                        else:
                            print("⚠️ Extraction failed, returning completion status")
                            return True
                    else:
                        # No extraction needed, just return success
                        return action.output if action.output else True
                
                elif action.action_type == "fail":
                    print("🛑 Agent gave up.")
                    return False
                
                # Wait a bit for page to settle
                try:
                    await self.page.wait_for_load_state("domcontentloaded", timeout=30000)
                except:
                    pass
                await asyncio.sleep(2)
                
                # Track completed actions to prevent repetition
                action_key = f"{action.action_type}_{action.selector}_{action.value}"
                completed_actions.add(action_key)
                
                history.append({"step": step, "action": action.dict(), "status": "success"})
                
            except Exception as e:
                print(f"⚠️ Action failed: {e}")
                
                # Track failed action to prevent exact repetition
                action_key = f"{action.action_type}_{action.selector}_{action.value}"
                completed_actions.add(action_key)
                
                # Add detailed failure info to history
                history.append({
                    "step": step, 
                    "action": action.dict(), 
                    "status": "failed", 
                    "error": str(e),
                    "instruction": "DO NOT repeat this exact selector. Try a different approach or selector."
                })
                
                # If same action failed 3+ times, force page re-analysis
                recent_failures = [h for h in history[-5:] if h.get('status') == 'failed']
                if len(recent_failures) >= 3:
                    print("⚠️ Multiple failures detected - forcing page re-analysis")
                    available_fields = None  # Force re-analysis on next iteration

        print("⌛ Max steps reached. Attempting final extraction...")
        # Try to extract whatever data is available on current page
        try:
            final_data = await self.extract_data(f"Extract all available data related to: {goal}")
            if final_data and not final_data.get('error'):
                return final_data
        except:
            pass
        return False

    async def extract_data(self, instruction: str) -> Dict[str, Any]:
        """
        Extract structured data from the current page based on an instruction.
        """
        print(f"👀 Extracting data: {instruction}")
        
        # Wait for page to be fully loaded
        try:
            await self.page.wait_for_load_state("networkidle", timeout=10000)
        except:
            pass
        
        await asyncio.sleep(2)  # Extra wait for dynamic content
        
        # Expand all accordions, collapsible sections, and hidden content
        print("🔓 Expanding all accordions and hidden sections...")
        expanded_count = await self.page.evaluate("""() => {
            let count = 0;
            
            // Common accordion/collapsible selectors
            const expandableSelectors = [
                'details:not([open])',  // HTML5 details elements
                '[aria-expanded="false"]',  // ARIA accordions
                '.accordion:not(.open)',  // Common accordion classes
                '.collapse:not(.show)',  // Bootstrap collapse
                '.collapsible:not(.active)',  // Generic collapsible
                '[data-toggle="collapse"]',  // Data attributes
                'button[aria-expanded="false"]',  // Button accordions
            ];
            
            // Try to expand each type
            expandableSelectors.forEach(selector => {
                try {
                    const elements = document.querySelectorAll(selector);
                    elements.forEach(el => {
                        try {
                            // Try clicking
                            if (el.tagName === 'DETAILS') {
                                el.open = true;
                                count++;
                            } else if (el.click) {
                                el.click();
                                count++;
                            }
                            
                            // Try setting aria-expanded
                            if (el.getAttribute('aria-expanded') === 'false') {
                                el.setAttribute('aria-expanded', 'true');
                            }
                            
                            // Try adding open/show classes
                            if (el.classList) {
                                el.classList.add('open', 'show', 'active', 'expanded');
                            }
                        } catch (e) {
                            // Ignore individual element errors
                        }
                    });
                } catch (e) {
                    // Ignore selector errors
                }
            });
            
            return count;
        }""")
        
        if expanded_count > 0:
            print(f"✅ Expanded {expanded_count} hidden sections")
            await asyncio.sleep(2)  # Wait for content to load after expansion
        else:
            print("ℹ️ No hidden sections found to expand")
        
        # Get page state
        state_description = await self._get_page_state()
        
        # DEBUG: Print page state info
        print(f"🔍 DEBUG: Page State Length: {len(state_description)} characters")
        print(f"🔍 DEBUG: Page State Preview:\n{state_description[:800]}...\n")
        
        # Also get page text content for better extraction
        page_text = await self.page.evaluate("""() => {
            return document.body.innerText;
        }""")
        
        print(f"📄 DEBUG: Page Text Length: {len(page_text)} characters")
        print(f"📄 DEBUG: Page Text Preview:\n{page_text[:500]}...\n")
        
        system_prompt = """
        You are a web extraction expert. Your goal is to extract structured data from the page.
        
        You will receive:
        1. An extraction instruction
        2. Interactive elements from the page (buttons, inputs, links)
        3. Full text content from the page
        
        Extract ALL relevant information based on the instruction.
        Return ONLY a valid JSON object containing the extracted data. 
        Do not include markdown formatting or explanations.
        Be thorough - extract all visible data that matches the instruction.
        """
        
        user_message = f"""
        INSTRUCTION: {instruction}
        
        INTERACTIVE ELEMENTS:
        {state_description}
        
        PAGE TEXT CONTENT:
        {page_text[:8000]}
        
        Extract the requested data as JSON:
        """
        
        # Call LLM directly (no caching)
        content = self._invoke_bedrock(system_prompt, user_message)
        
        try:
            # Clean up potential markdown
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
            
            result = json.loads(content)
            print(f"✅ Extraction successful: {len(str(result))} characters extracted")
            return result
        except Exception as e:
            print(f"❌ Extraction failed: {e}")
            print(f"Raw LLM response: {content[:500]}")
            return {"error": "Failed to parse extraction result", "raw_content": content}
