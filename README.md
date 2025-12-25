# ReviewScrapper

A smart web automation and scraping tool powered by AI agents using Playwright and AWS Bedrock.

## Features

- Natural language web automation
- AI-powered element detection using AWS Bedrock
- Structured data extraction with Pydantic schemas
- Automated test generation
- Stealth mode for bot detection avoidance

## Quick Start

### Prerequisites
- Python 3.8+
- AWS Account with Bedrock access
- AWS credentials configured

### Installation

1. Clone the repository:
```bash
git clone https://github.com/rutuja395/SmartScrapper.git
cd ReviewScrapper/openagent-web
```

2. Create virtual environment:
```bash
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Linux/Mac
```

3. Install dependencies:
```bash
pip install -r requirements.txt
playwright install chromium
```

4. Configure environment:
```bash
# Create .env file
AWS_ACCESS_KEY_ID=<your-aws-access-key>
AWS_SECRET_ACCESS_KEY=<your-aws-secret-key>
AWS_REGION=us-east-1
BEDROCK_MODEL=anthropic.claude-3-sonnet-20240229-v1:0
```

## Usage

### Command Line

```bash
# Navigate to project directory
cd ReviewScrapper/openagent-web

# Test Bedrock integration
python test_bedrock.py

# Run the main agent with search query
python maps_agent.py "Avis budget group car rental JFK Airport"

# Clear cache and run fresh scraping
python maps_agent.py "Avis budget group car rental JFK Airport" --clear-cache

# Store reviews in vector database
python store_reviews_vectordb.py reviews_Avis_budget_group_car_rental_J.json --business "Avis JFK"

# Run tests
python -m pytest

# Run specific test file
python run_tests.py
```

### Python Code

```python
import asyncio
from smartagent import SmartAgent

async def main():
    agent = SmartAgent()
    await agent.start()
    
    try:
        await agent.go_to("https://example.com")
        await agent.act("Click the search button")
        data = await agent.scrape("Extract product information")
        print(data)
    finally:
        await agent.stop()

asyncio.run(main())
```

## Documentation

- [Quick Start Guide](openagent-web/QUICKSTART.md) - Get started in 5 minutes
- [Architecture](openagent-web/ARCHITECTURE.md) - Technical details

## Testing

```bash
cd openagent-web
python -m pytest
```

## Project Structure

```
ReviewScrapper/
├── openagent-web/
│   ├── .env                 # Environment variables
│   ├── requirements.txt     # Dependencies
│   ├── maps_agent.py       # Main agent implementation
│   ├── reviews_cache/      # Cached review data
│   ├── QUICKSTART.md       # Quick start guide
│   └── ARCHITECTURE.md     # Technical documentation
├── .gitignore              # Git ignore rules
└── README.md              # This file
```

## Data Storage

The application uses multiple storage systems:

### File-based Caching
- **Cache Directory**: `reviews_cache/` - Stores scraped data by query hash
- **Output Files**: `reviews_[query].json` - Human-readable review files
- **Cache Benefits**: Avoids re-scraping same queries, faster subsequent runs
- **Clear Cache**: Use `--clear-cache` flag to force fresh scraping

### Vector Database
- **Purpose**: Store reviews for semantic search and AI analysis
- **Usage**: `python store_reviews_vectordb.py [json_file] --business "Business Name"`
- **Benefits**: Enable similarity search, sentiment analysis, and AI-powered insights

## License

MIT License