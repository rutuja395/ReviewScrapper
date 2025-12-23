# SmartAgent Architecture

## Overview

SmartAgent is a production-grade, LLM-augmented browser automation framework built on three core principles:

1. **Natural Language Interface**: Users describe what they want, not how to do it
2. **Self-Healing**: Automatically recovers from DOM changes and selector failures
3. **Intelligence**: LLM-powered decision making for robust automation

## System Architecture

```
┌─────────────────────────────────────────────────────────┐
│                     SmartAgent API                       │
│  (go_to, act, scrape, generate_test)                    │
└────────────────────┬────────────────────────────────────┘
                     │
         ┌───────────┴───────────┐
         │                       │
┌────────▼────────┐    ┌────────▼────────┐
│  BrowserManager │    │  Intelligence   │
│  - Playwright   │    │  - NL→Actions   │
│  - Stealth      │    │  - Self-Healing │
│  - Lifecycle    │    │  - Extraction   │
└────────┬────────┘    └────────┬────────┘
         │                      │
         │             ┌────────▼────────┐
         │             │   DOMDensifier  │
         │             │  - HTML→Tokens  │
         │             │  - 90% Reduction│
         │             └────────┬────────┘
         │                      │
         │             ┌────────▼────────┐
         │             │    LLM Layer    │
         │             │  - OpenAI       │
         │             │  - Gemini       │
         │             │  - Anthropic    │
         └─────────────┴─────────────────┘
```

## Core Components

### 1. SmartAgent (agent.py)

**Purpose**: Main public API and orchestration layer

**Responsibilities**:
- Initialize and manage component lifecycle
- Provide clean, async API
- Handle errors and exceptions
- Coordinate between browser and intelligence layers

**Key Methods**:
```python
await agent.start()           # Initialize browser + LLM
await agent.act(instruction)  # Execute natural language command
await agent.scrape(schema)    # Extract structured data
await agent.generate_test()   # Create pytest code
```

### 2. BrowserManager (core/browser.py)

**Purpose**: Manage Playwright browser with stealth capabilities

**Responsibilities**:
- Launch and configure browser
- Apply anti-detection patches
- Manage browser context and pages
- Handle proxy and user-agent rotation

**Stealth Features**:
- Override `navigator.webdriver`
- Inject Chrome runtime objects
- Randomize user agents
- Disable automation flags

### 3. Intelligence (core/intelligence.py)

**Purpose**: Natural language understanding and action execution

**Responsibilities**:
- Convert NL instructions to browser actions
- Execute actions with retry logic
- Implement self-healing when selectors fail
- Maintain action history for test generation

**Self-Healing Algorithm**:
```
1. Try action with current selector
2. If fails:
   a. Get fresh densified DOM
   b. Ask LLM: "Find new selector for X"
   c. Update action with new selector
   d. Retry
3. Repeat up to max_retries
```

### 4. DOMDensifier (core/densifier.py)

**Purpose**: Reduce HTML to semantic, actionable elements

**Algorithm**:
```python
1. Parse HTML with BeautifulSoup
2. Remove: <script>, <style>, <svg>, comments
3. Extract interactive elements:
   - <button>, <a>, <input>, <select>
   - Elements with role=button/link
   - Semantic tags with meaningful text
4. For each element, extract:
   - Tag name
   - Visible text
   - Attributes (id, class, name, etc.)
   - CSS selector
   - XPath
5. Format as compact semantic blocks
```

**Token Reduction**: 90% reduction from raw HTML

**Example Output**:
```
Element 42:
  tag: button
  text: "Submit"
  attributes: {id="submit-btn", class="btn primary"}
  css: "#submit-btn"
  xpath: //*[@id='submit-btn']
```

### 5. LLM Layer (llm/)

**Purpose**: Abstract interface for multiple LLM providers

**Interface** (base.py):
```python
class BaseLLM(ABC):
    async def analyze_dom(dom, instruction) -> Action
    async def infer_selector(dom, old_selector) -> SelectorResult
    async def extract_structured(dom, schema) -> Dict
    async def generate_test_code(actions) -> str
```

**Implementations**:
- `OpenAILLM`: Uses OpenAI API with structured outputs
- `GeminiLLM`: (Future) Google Gemini
- `AnthropicLLM`: (Future) Claude

## Data Flow

### Action Execution Flow

```
User: "Click the login button"
    ↓
SmartAgent.act(instruction)
    ↓
Intelligence.execute_instruction()
    ↓
DOMDensifier.densify(page) → Semantic DOM
    ↓
LLM.analyze_dom(dom, instruction) → Action
    ↓
Intelligence._execute_action(action)
    ↓
[If fails] → Self-healing:
    ↓
    DOMDensifier.densify() → Fresh DOM
    ↓
    LLM.infer_selector() → New selector
    ↓
    Retry with new selector
```

### Extraction Flow

```
User: agent.scrape("Get product", schema=Product)
    ↓
Intelligence.extract_data(instruction, schema)
    ↓
DOMDensifier.densify(page) → Semantic DOM
    ↓
LLM.extract_structured(dom, schema) → Raw JSON
    ↓
Pydantic validation → Typed data
    ↓
Return validated Dict
```

## Design Patterns

### 1. Strategy Pattern (LLM Providers)
- Abstract `BaseLLM` interface
- Concrete implementations: `OpenAILLM`, `GeminiLLM`
- Easy to add new providers

### 2. Singleton Pattern (Browser)
- Single browser instance per agent
- Reuse context across actions
- Efficient resource management

### 3. Template Method (Action Execution)
- Base execution logic in `Intelligence`
- Specific actions in `_execute_action()`
- Retry logic wraps all actions

### 4. Facade Pattern (SmartAgent)
- Simple API hides complex subsystems
- Users don't need to know about densification, LLM calls, etc.

## Error Handling

### Retry Strategy
```python
for attempt in range(max_retries):
    try:
        execute_action()
        break
    except Exception:
        if attempt < max_retries - 1:
            heal_selector()  # Self-healing
        else:
            raise
```

### Exception Hierarchy
```
SmartAgentException
├── BrowserException
│   ├── BrowserNotStartedException
│   └── NavigationException
├── ActionException
│   ├── SelectorNotFoundException
│   └── ActionTimeoutException
└── ExtractionException
    ├── SchemaValidationException
    └── LLMException
```

## Performance Optimizations

1. **DOM Densification**: 90% token reduction
2. **Async/Await**: Non-blocking I/O
3. **Selector Caching**: Reuse successful selectors
4. **Lazy Loading**: Initialize components on-demand
5. **Connection Pooling**: Reuse browser contexts

## Security Considerations

1. **API Key Management**: Environment variables only
2. **Stealth Mode**: Anti-detection by default
3. **Proxy Support**: Route traffic through proxies
4. **No Credential Storage**: Never log sensitive data
5. **Sandboxing**: Browser runs in isolated context

## Testing Strategy

### Unit Tests
- Test each component in isolation
- Mock LLM responses
- Mock Playwright page

### Integration Tests
- Test component interactions
- Use real browser (headless)
- Mock LLM for consistency

### End-to-End Tests
- Test full workflows
- Use real LLM (with test API key)
- Verify against real websites

## Extensibility Points

### Adding New LLM Provider

```python
from smartagent.llm.base import BaseLLM

class GeminiLLM(BaseLLM):
    async def analyze_dom(self, dom, instruction):
        # Implement using Gemini API
        pass
```

### Custom Actions

```python
class CustomIntelligence(Intelligence):
    async def _execute_action(self, action):
        if action.action_type == "custom":
            # Custom logic
            pass
        else:
            await super()._execute_action(action)
```

### Custom Densification

```python
class CustomDensifier(DOMDensifier):
    @staticmethod
    def _should_include(tag):
        # Custom inclusion logic
        pass
```

## Future Enhancements

1. **Multi-page Sessions**: Handle multiple tabs
2. **Visual Understanding**: Screenshot analysis with vision models
3. **Learning Mode**: Improve from user corrections
4. **Parallel Execution**: Run multiple agents concurrently
5. **Cloud Integration**: Deploy to AWS Lambda, GCP Functions
6. **Monitoring**: Built-in telemetry and logging
7. **Plugin System**: Community-contributed extensions

## Deployment

### Docker
```dockerfile
FROM python:3.11-slim
RUN pip install smartagent
RUN playwright install chromium
CMD ["python", "your_script.py"]
```

### CI/CD
```yaml
- name: Run SmartAgent Tests
  run: |
    pip install smartagent
    playwright install chromium
    pytest tests/
```

## Conclusion

SmartAgent is designed for:
- **Simplicity**: Natural language API
- **Reliability**: Self-healing selectors
- **Performance**: Optimized token usage
- **Extensibility**: Pluggable architecture
- **Production-Ready**: Error handling, logging, testing
