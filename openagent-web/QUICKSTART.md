# SmartAgent Quick Start Guide

## Installation (5 minutes)

### 1. Clone Repository
```bash
git clone https://github.com/rutuja395/SmartScrapper.git
cd SmartScrapper/openagent-web
```

### 2. Setup Environment
```bash
# Create virtual environment
python -m venv .venv

# Activate (Windows)
.venv\Scripts\activate

# Activate (Linux/Mac)
source .venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
playwright install chromium
```

### 4. Configure API Key
Create `.env` file:
```env
OPENAI_API_KEY=sk-your-key-here
OPENAI_MODEL=gpt-4o-mini
```

## Your First Script (2 minutes)

Create `my_first_agent.py`:

```python
import asyncio
from smartagent import SmartAgent

async def main():
    # Initialize agent
    agent = SmartAgent()
    await agent.start()
    
    try:
        # Navigate to website
        await agent.go_to("https://www.google.com")
        
        # Natural language actions
        await agent.act("Type 'Python automation' in the search box")
        await agent.act("Click the Google Search button")
        
        # Wait and verify
        await asyncio.sleep(2)
        if await agent.exists("results"):
            print("✓ Search successful!")
        
        # Take screenshot
        await agent.screenshot("result.png")
        
    finally:
        await agent.stop()

if __name__ == "__main__":
    asyncio.run(main())
```

Run it:
```bash
cd src
python my_first_agent.py
```

## Common Use Cases

### 1. Web Scraping with Schema

```python
from pydantic import BaseModel
from smartagent import SmartAgent

class Article(BaseModel):
    title: str
    author: str
    date: str

async def scrape_article():
    agent = SmartAgent()
    await agent.start()
    
    await agent.go_to("https://example.com/article")
    
    # Extract structured data
    data = await agent.scrape(
        "Extract the article information",
        schema=Article
    )
    
    print(f"Title: {data['title']}")
    print(f"Author: {data['author']}")
    
    await agent.stop()
```

### 2. Form Automation

```python
async def fill_form():
    agent = SmartAgent()
    await agent.start()
    
    await agent.go_to("https://example.com/contact")
    
    # Fill form with natural language
    await agent.act("Type 'John Doe' in the name field")
    await agent.act("Type 'john@example.com' in the email field")
    await agent.act("Type 'Hello!' in the message box")
    await agent.act("Click the submit button")
    
    # Verify submission
    if await agent.exists("Thank you"):
        print("✓ Form submitted!")
    
    await agent.stop()
```

### 3. Login Automation

```python
async def login():
    agent = SmartAgent()
    await agent.start()
    
    await agent.go_to("https://example.com/login")
    
    await agent.act("Click the login button")
    await agent.act("Type 'myusername' in the username field")
    await agent.act("Type 'mypassword' in the password field")
    await agent.act("Click the sign in button")
    
    # Verify login
    if await agent.exists("Dashboard"):
        print("✓ Logged in successfully!")
    
    await agent.stop()
```

### 4. Generate Tests

```python
async def record_and_generate():
    agent = SmartAgent()
    await agent.start()
    
    # Perform actions
    await agent.go_to("https://example.com")
    await agent.act("Click the products link")
    await agent.act("Click the first product")
    
    # Generate pytest code
    test_code = await agent.generate_test("test_product_flow.py")
    print("Test generated!")
    
    await agent.stop()
```

## Configuration Options

### Headless Mode (Show Browser)
```python
from smartagent import SmartAgent, AgentConfig

config = AgentConfig(headless=False)
agent = SmartAgent(config)
```

### Custom Timeout
```python
config = AgentConfig(
    timeout=60000,  # 60 seconds
    max_retries=5
)
agent = SmartAgent(config)
```

### Use Proxy
```python
config = AgentConfig(
    proxy="http://user:pass@proxy:8080"
)
agent = SmartAgent(config)
```

### Disable Stealth
```python
config = AgentConfig(stealth_mode=False)
agent = SmartAgent(config)
```

## Troubleshooting

### Issue: "OPENAI_API_KEY not set"
**Solution**: Create `.env` file with your API key

### Issue: "Browser not started"
**Solution**: Call `await agent.start()` before any actions

### Issue: "Selector not found"
**Solution**: The agent will auto-heal. Increase `max_retries` if needed:
```python
config = AgentConfig(max_retries=5)
```

### Issue: "Playwright not installed"
**Solution**: Run `playwright install chromium`

## Best Practices

### 1. Always Use Try-Finally
```python
agent = SmartAgent()
await agent.start()
try:
    # Your code
    pass
finally:
    await agent.stop()  # Always cleanup
```

### 2. Be Specific in Instructions
❌ Bad: `"Click button"`
✅ Good: `"Click the submit button"`

### 3. Use Schemas for Extraction
```python
# Define expected structure
class Data(BaseModel):
    field1: str
    field2: int

# Extract with validation
data = await agent.scrape("Extract data", schema=Data)
```

### 4. Check Existence Before Actions
```python
if await agent.exists("Login"):
    await agent.act("Click login")
```

### 5. Add Delays for Dynamic Content
```python
await agent.act("Click load more")
await asyncio.sleep(2)  # Wait for content
```

## Next Steps

1. **Read Full Documentation**: See `README.md`
2. **Explore Examples**: Check `src/smartagent/examples/`
3. **Review Architecture**: Read `ARCHITECTURE.md`
4. **Run Examples**:
   ```bash
   cd src
   python -m smartagent.examples.scrape_product
   python -m smartagent.examples.natural_language_demo
   ```

## Getting Help

- **Issues**: https://github.com/rutuja395/SmartScrapper/issues
- **Documentation**: See `README.md` and `ARCHITECTURE.md`

## Quick Reference

```python
# Initialize
agent = SmartAgent()
await agent.start()

# Navigate
await agent.go_to(url)

# Actions
await agent.act("instruction")

# Extract
data = await agent.scrape("instruction", schema=Schema)

# Verify
exists = await agent.exists("text")

# Screenshot
await agent.screenshot("path.png")

# Generate test
await agent.generate_test("test_file.py")

# Cleanup
await agent.stop()
```

Happy Automating! 🚀
