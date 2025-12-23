# SmartAgent Test Suite

Comprehensive test suite for the SmartAgent browser automation framework.

## Test Structure

```
tests/
├── conftest.py                      # Pytest fixtures and configuration
├── test_config.py                   # Configuration tests (unit)
├── test_smartagent_basic.py         # Basic SmartAgent tests
├── test_smartagent_actions.py       # Natural language action tests
├── test_smartagent_extraction.py    # Data extraction tests
├── test_openagent_basic.py          # OpenAgent MVP tests
└── test_integration.py              # End-to-end integration tests
```

## Running Tests

### Run All Tests
```bash
cd openagent-web
pytest
```

### Run Specific Test File
```bash
pytest tests/test_smartagent_basic.py
```

### Run Specific Test
```bash
pytest tests/test_smartagent_basic.py::test_agent_initialization
```

### Run Only Fast Tests (Skip Slow)
```bash
pytest -m "not slow"
```

### Run Only Integration Tests
```bash
pytest -m integration
```

### Run with Verbose Output
```bash
pytest -v
```

### Run with Coverage
```bash
pytest --cov=smartagent --cov-report=html
```

## Test Categories

### Unit Tests
- **test_config.py**: Configuration management
- Fast, no external dependencies
- Run with: `pytest -m unit`

### Basic Tests
- **test_smartagent_basic.py**: Core functionality
- **test_openagent_basic.py**: MVP implementation
- Browser initialization, navigation, screenshots

### Action Tests
- **test_smartagent_actions.py**: Natural language actions
- Click, type, scroll operations
- Marked as `slow` (requires LLM calls)

### Extraction Tests
- **test_smartagent_extraction.py**: Data scraping
- Schema-based extraction
- Pydantic validation

### Integration Tests
- **test_integration.py**: Complete workflows
- Multi-step scenarios
- Error recovery
- Marked as `integration` and `slow`

## Prerequisites

### 1. Install Test Dependencies
```bash
pip install pytest pytest-asyncio python-dotenv
```

### 2. Set Environment Variables
Create `.env` file in `openagent-web/`:
```env
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-4o-mini
```

### 3. Install Playwright Browsers
```bash
playwright install chromium
```

## Test Markers

- `@pytest.mark.slow` - Tests that take longer (LLM calls, complex interactions)
- `@pytest.mark.integration` - End-to-end integration tests
- `@pytest.mark.unit` - Fast unit tests
- `@pytest.mark.requires_api` - Tests requiring API key

## Writing New Tests

### Basic Test Template
```python
import pytest
from smartagent import SmartAgent, AgentConfig

@pytest.mark.asyncio
async def test_my_feature(api_key):
    config = AgentConfig(llm_api_key=api_key, headless=True)
    agent = SmartAgent(config)
    
    try:
        await agent.start()
        # Your test code here
        assert True
    finally:
        await agent.stop()
```

### Using Fixtures
```python
@pytest.mark.asyncio
async def test_with_fixtures(api_key, test_url):
    # api_key and test_url are provided by conftest.py
    pass
```

## Continuous Integration

### GitHub Actions Example
```yaml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - uses: actions/setup-python@v2
        with:
          python-version: '3.11'
      - run: pip install -r requirements.txt
      - run: pip install pytest pytest-asyncio
      - run: playwright install chromium
      - run: pytest -m "not slow"
        env:
          OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
```

## Troubleshooting

### Tests Fail with "OPENAI_API_KEY not set"
- Ensure `.env` file exists in `openagent-web/`
- Check API key is valid

### Browser Launch Fails
```bash
playwright install chromium --force
```

### Async Tests Not Running
```bash
pip install pytest-asyncio
```

### Tests Timeout
- Increase timeout in `pytest.ini`
- Or run specific tests: `pytest tests/test_config.py`

## Test Coverage Goals

- ✅ Unit tests: Configuration, utilities
- ✅ Basic tests: Browser lifecycle, navigation
- ✅ Action tests: Natural language commands
- ✅ Extraction tests: Data scraping with schemas
- ✅ Integration tests: Complete workflows
- 🔄 Performance tests: (TODO)
- 🔄 Security tests: (TODO)

## Best Practices

1. **Always cleanup**: Use try/finally to stop agent
2. **Use fixtures**: Reuse common setup code
3. **Mark slow tests**: Use `@pytest.mark.slow`
4. **Mock when possible**: Reduce external dependencies
5. **Test edge cases**: Invalid inputs, errors, timeouts
6. **Keep tests isolated**: Each test should be independent

## Performance

- Fast tests (unit): < 1 second
- Basic tests: 5-10 seconds
- Action tests: 30-60 seconds (LLM calls)
- Integration tests: 1-3 minutes

## Next Steps

1. Run basic tests: `pytest tests/test_config.py`
2. Run SmartAgent tests: `pytest tests/test_smartagent_basic.py`
3. Run full suite: `pytest`
4. Add coverage: `pytest --cov=smartagent`
