"""Google Maps Review Scraper - Reusable module with caching."""

import asyncio
import json
import os
from typing import List, Dict
from urllib.parse import quote


class GoogleMapsReviewScraper:
    """Scrapes reviews from Google Maps with intelligent scrolling and caching."""
    
    # Cached selectors that work for Google Maps
    SELECTORS = {
        'scrollable_container': ['div.m6QErb[role="main"]', 'div.m6QErb.DxyBCb', '[role="main"]'],
        'review_item': 'div.jftiEf',
        'review_text': 'span.wiI7pd',
        'reviewer_name': 'button.al6Kxe',
        'star_rating': 'span.kvMYJc',
        'review_date': 'span.rsqaWe',
        'more_button': 'button.w8nwRe.kyuRq'
    }
    
    def __init__(self, agent, headless=False):
        """Initialize scraper with OpenAgent instance."""
        self.agent = agent
        self.headless = headless
    
    async def scrape_reviews(self, search_query: str, max_scrolls: int = 100) -> List[Dict]:
        """
        Scrape all reviews for a business on Google Maps.
        
        Args:
            search_query: Business name to search for
            max_scrolls: Maximum number of scroll attempts
            
        Returns:
            List of review dictionaries with name, rating, text, date
        """
        print(f"🔍 Searching for: {search_query}")
        
        # Navigate to Google Maps
        encoded_query = quote(search_query)
        maps_url = f"https://www.google.com/maps/search/{encoded_query}"
        await self.agent.page.goto(maps_url, wait_until="domcontentloaded")
        await asyncio.sleep(5)
        
        # Click on business
        print("📍 Clicking business location...")
        await self.agent.act(f"Click on '{search_query}' business", max_steps=5)
        await asyncio.sleep(3)
        
        # Click Reviews tab
        print("📋 Opening Reviews tab...")
        await self.agent.act("Click Reviews tab", max_steps=5)
        await asyncio.sleep(3)
        
        # Find scrollable container
        scrollable = await self._find_scrollable_container()
        if not scrollable:
            print("❌ Could not find scrollable container")
            return []
        
        # Scroll and extract reviews
        print("📜 Scrolling and extracting reviews...")
        all_reviews = []
        processed_reviews = set()
        scroll_num = 0
        no_new_reviews = 0
        
        while scroll_num < max_scrolls:
            # Expand collapsed reviews
            await self._click_more_buttons()
            
            # Extract visible reviews
            new_reviews = await self._extract_visible_reviews(processed_reviews)
            
            new_count = len(new_reviews)
            all_reviews.extend(new_reviews)
            processed_reviews.update(r['review_text'] for r in new_reviews)
            
            scroll_num += 1
            print(f"  Scroll {scroll_num}: {len(all_reviews)} total (+{new_count} new)")
            
            # Check if done
            if new_count == 0:
                no_new_reviews += 1
                if no_new_reviews >= 3:
                    print(f"✓ Reached end - {len(all_reviews)} total reviews")
                    break
            else:
                no_new_reviews = 0
            
            # Scroll down
            await scrollable.evaluate('(el) => { el.scrollBy(0, 500); }')
            await asyncio.sleep(1.5)
        
        # Final extraction pass
        print("🔍 Final extraction pass...")
        final_reviews = await self._extract_visible_reviews(processed_reviews)
        all_reviews.extend(final_reviews)
        
        print(f"\n✅ Extracted {len(all_reviews)} reviews!")
        return all_reviews
    
    async def _find_scrollable_container(self):
        """Find the scrollable reviews container."""
        for selector in self.SELECTORS['scrollable_container']:
            try:
                scrollable = self.agent.page.locator(selector).first
                await scrollable.wait_for(timeout=3000)
                print(f"✓ Found container: {selector}")
                return scrollable
            except:
                continue
        return None
    
    async def _click_more_buttons(self):
        """Click all 'More' buttons to expand truncated reviews."""
        more_buttons = await self.agent.page.locator(self.SELECTORS['more_button']).all()
        for btn in more_buttons:
            try:
                await btn.click(timeout=500)
            except:
                pass
    
    async def _extract_visible_reviews(self, processed_reviews: set) -> List[Dict]:
        """Extract all currently visible reviews that haven't been processed."""
        reviews = await self.agent.page.locator(self.SELECTORS['review_item']).all()
        new_reviews = []
        
        for review in reviews:
            try:
                # Get review text (unique identifier)
                review_text = await review.locator(self.SELECTORS['review_text']).text_content(timeout=1000)
                if not review_text or review_text in processed_reviews:
                    continue
                
                # Extract details
                name = await review.locator(self.SELECTORS['reviewer_name']).text_content(timeout=1000)
                name = name.split('\n')[0] if name else "Unknown"
                
                # Star rating
                stars_elem = await review.locator(self.SELECTORS['star_rating']).get_attribute('aria-label', timeout=1000)
                stars = self._extract_star_rating(stars_elem)
                
                # Date
                date = await review.locator(self.SELECTORS['review_date']).text_content(timeout=1000)
                
                new_reviews.append({
                    'reviewer_name': name,
                    'star_rating': stars,
                    'review_text': review_text,
                    'review_date': date
                })
            except:
                continue
        
        return new_reviews
    
    @staticmethod
    def _extract_star_rating(aria_label: str) -> int:
        """Extract numeric star rating from aria-label."""
        if not aria_label:
            return 0
        import re
        match = re.search(r'(\d+)', aria_label)
        return int(match.group(1)) if match else 0
    
    @staticmethod
    def save_to_json(reviews: List[Dict], filename: str):
        """Save reviews to JSON file."""
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump({'reviews': reviews}, f, indent=2, ensure_ascii=False)
        print(f"💾 Saved to {filename}")
