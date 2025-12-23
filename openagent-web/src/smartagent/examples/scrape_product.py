"""Example: Scrape product information using Smart Agent."""

import asyncio
from pydantic import BaseModel, Field
from smartagent import SmartAgent


class Product(BaseModel):
    """Product schema."""
    name: str = Field(description="Product name")
    price: float = Field(description="Product price")
    description: str = Field(default="", description="Product description")
    availability: str = Field(default="", description="Stock availability")


async def main():
    """Scrape product from e-commerce site."""
    agent = SmartAgent()
    
    try:
        await agent.start()
        
        # Navigate to product page
        await agent.go_to("https://example.com/product")
        
        # Extract structured product data
        product = await agent.scrape(
            "Extract the main product information",
            schema=Product
        )
        
        print("Product Information:")
        print(f"Name: {product['name']}")
        print(f"Price: ${product['price']}")
        print(f"Description: {product['description']}")
        print(f"Availability: {product['availability']}")
        
        # Take screenshot
        await agent.screenshot("product_page.png")
        
    finally:
        await agent.stop()


if __name__ == "__main__":
    asyncio.run(main())
