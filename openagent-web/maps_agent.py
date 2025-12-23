import asyncio
import sys
import os
import argparse
from urllib.parse import quote

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from openagent.agent import OpenAgent
from dotenv import load_dotenv

load_dotenv()

async def extract_reviews(search_query):
    # Check cache first
    import json
    import hashlib
    
    cache_dir = "reviews_cache"
    os.makedirs(cache_dir, exist_ok=True)
    
    # Create cache key from query
    cache_key = hashlib.md5(search_query.encode()).hexdigest()
    cache_file = os.path.join(cache_dir, f"{cache_key}.json")
    
    # Check if cached
    if os.path.exists(cache_file):
        print(f"⚡ Loading from cache: {search_query}")
        with open(cache_file, 'r', encoding='utf-8') as f:
            cached_data = json.load(f)
        
        print(f"✅ Loaded {len(cached_data['reviews'])} cached reviews!")
        print(f"💾 Cache file: {cache_file}")
        
        # Also save to readable filename
        filename = f"reviews_{search_query.replace(' ', '_')[:30]}.json"
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(cached_data, f, indent=2, ensure_ascii=False)
        print(f"📄 Also saved to: {filename}")
        
        print(f"\n📦 First 3 reviews:")
        for i, r in enumerate(cached_data['reviews'][:3], 1):
            print(f"  {i}. {r['reviewer_name']} - {r['star_rating']}⭐ - {r['review_text'][:80]}...")
        
        return cached_data['reviews']
    
    print(f"🔍 No cache found, scraping fresh data...")
    
    agent = OpenAgent(headless=False)
    
    try:
        await agent.start()
        
        # Go directly to Maps with search
        encoded_query = quote(search_query)
        maps_url = f"https://www.google.com/maps/search/{encoded_query}"
        await agent.page.goto(maps_url, wait_until="domcontentloaded")
        await asyncio.sleep(5)
        
        # Step 1: Click on business location
        print("📍 Clicking on business location...")
        await agent.act(f"Click on '{search_query}' business", max_steps=5)
        await asyncio.sleep(3)
        
        # Step 2: Click Reviews tab
        print("📋 Opening Reviews tab...")
        await agent.act("Click Reviews tab", max_steps=5)
        await asyncio.sleep(3)
        
        # Step 3: Scroll and extract reviews incrementally
        print("📜 Scrolling and extracting reviews...")
        
        all_reviews = []
        processed_reviews = set()
        scroll_num = 0
        no_new_reviews = 0
        
        # Find the scrollable container - try multiple selectors
        scrollable = None
        for selector in ['div.m6QErb[role="main"]', 'div.m6QErb.DxyBCb', '[role="main"]']:
            try:
                scrollable = agent.page.locator(selector).first
                await scrollable.wait_for(timeout=3000)
                print(f"✓ Found scrollable container: {selector}")
                break
            except:
                continue
        
        if not scrollable:
            print("❌ Could not find scrollable container")
            return
        
        while scroll_num < 200:  # Increased to 200 scrolls
            # Click "More reviews" button if it exists (multiple selectors)
            for more_selector in ['button.M77dve', 'button:has-text("More reviews")', 'button:has-text("more reviews")']:
                try:
                    more_reviews_btn = agent.page.locator(more_selector).first
                    if await more_reviews_btn.is_visible(timeout=500):
                        print(f"  ➡️ Clicking 'More reviews' button ({more_selector})...")
                        await more_reviews_btn.click()
                        await asyncio.sleep(3)
                        break
                except:
                    pass
            
            # Click all "More" buttons to expand truncated reviews
            more_buttons = await agent.page.locator('button.w8nwRe.kyuRq').all()
            clicked = 0
            for btn in more_buttons:
                try:
                    if await btn.is_visible(timeout=100):
                        await btn.click(timeout=500)
                        clicked += 1
                except:
                    pass
            if clicked > 0:
                await asyncio.sleep(0.5)
            
            # Extract currently visible reviews
            reviews = await agent.page.locator('div.jftiEf').all()
            
            new_count = 0
            for review in reviews:
                try:
                    # Get review text as unique identifier
                    review_text = await review.locator('span.wiI7pd').text_content(timeout=1000)
                    if not review_text or review_text in processed_reviews:
                        continue
                    
                    # Extract review details
                    name = await review.locator('button.al6Kxe').text_content(timeout=1000)
                    name = name.split('\n')[0] if name else "Unknown"
                    
                    # Star rating
                    stars_elem = await review.locator('span.kvMYJc').get_attribute('aria-label', timeout=1000)
                    stars = 0
                    if stars_elem:
                        import re
                        match = re.search(r'(\d+)', stars_elem)
                        if match:
                            stars = int(match.group(1))
                    
                    # Date
                    date = await review.locator('span.rsqaWe').text_content(timeout=1000)
                    
                    all_reviews.append({
                        'reviewer_name': name,
                        'star_rating': stars,
                        'review_text': review_text,
                        'review_date': date
                    })
                    
                    processed_reviews.add(review_text)
                    new_count += 1
                    
                except Exception as e:
                    continue
            
            scroll_num += 1
            print(f"  Scroll {scroll_num}: {len(all_reviews)} total reviews (+{new_count} new)")
            
            # Check if we got new reviews
            if new_count == 0:
                no_new_reviews += 1
                if no_new_reviews >= 8:  # More patience
                    # Final attempts to load more
                    print("  🔄 Final attempts to load more reviews...")
                    
                    # Try all possible "More reviews" button selectors
                    loaded_more = False
                    for more_selector in ['button.M77dve', 'button:has-text("More reviews")', 'button:has-text("more reviews")', 'button:has-text("reviews")']:
                        try:
                            more_btn = agent.page.locator(more_selector).first
                            if await more_btn.is_visible(timeout=1000):
                                print(f"  ➡️ Final click: {more_selector}")
                                await more_btn.click()
                                await asyncio.sleep(4)
                                loaded_more = True
                                no_new_reviews = 0
                                break
                        except:
                            pass
                    
                    if loaded_more:
                        continue
                    
                    print(f"✓ No more new reviews - {len(all_reviews)} total")
                    break
            else:
                no_new_reviews = 0
            
            # Scroll down - use JavaScript to scroll the container
            try:
                # Scroll to bottom of container
                await scrollable.evaluate('(el) => { el.scrollTop = el.scrollHeight; }')
                await asyncio.sleep(2)  # Wait longer for new reviews to load
            except Exception as e:
                print(f"  Scroll error: {e}")
                break
        
        # Final extraction pass
        print("\n🔍 Final extraction pass...")
        reviews = await agent.page.locator('div.jftiEf').all()
        for review in reviews:
            try:
                review_text = await review.locator('span.wiI7pd').text_content(timeout=1000)
                if review_text and review_text not in processed_reviews:
                    name = await review.locator('button.al6Kxe').text_content(timeout=1000)
                    name = name.split('\n')[0] if name else "Unknown"
                    
                    stars_elem = await review.locator('span.kvMYJc').get_attribute('aria-label', timeout=1000)
                    stars = 0
                    if stars_elem:
                        import re
                        match = re.search(r'(\d+)', stars_elem)
                        if match:
                            stars = int(match.group(1))
                    
                    date = await review.locator('span.rsqaWe').text_content(timeout=1000)
                    
                    all_reviews.append({
                        'reviewer_name': name,
                        'star_rating': stars,
                        'review_text': review_text,
                        'review_date': date
                    })
                    processed_reviews.add(review_text)
            except:
                continue
        
        # Save results
        if all_reviews:
            result = {'reviews': all_reviews, 'query': search_query}
            print(f"\n✅ Extracted {len(all_reviews)} reviews!")
            
            import json
            
            # Save to cache
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(result, f, indent=2, ensure_ascii=False)
            print(f"💾 Cached to: {cache_file}")
            
            # Save to readable filename
            filename = f"reviews_{search_query.replace(' ', '_')[:30]}.json"
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(result, f, indent=2, ensure_ascii=False)
            print(f"📄 Saved to: {filename}")
            
            print(f"\n📦 First 3 reviews:")
            for i, r in enumerate(all_reviews[:3], 1):
                print(f"  {i}. {r['reviewer_name']} - {r['star_rating']}⭐ - {r['review_text'][:80]}...")
        else:
            print("❌ No reviews extracted")
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await agent.stop()

def main():
    parser = argparse.ArgumentParser(description="Extract reviews from Google Maps")
    parser.add_argument("query", help="Search query (e.g., 'Avis JFK Airport')")
    parser.add_argument("--clear-cache", action="store_true", help="Clear cache before scraping")
    args = parser.parse_args()
    
    # Clear cache if requested
    if args.clear_cache:
        import shutil
        cache_dir = "reviews_cache"
        if os.path.exists(cache_dir):
            shutil.rmtree(cache_dir)
            print(f"🗑️  Cleared cache directory: {cache_dir}")
        else:
            print("ℹ️  No cache to clear")
    
    asyncio.run(extract_reviews(args.query))

if __name__ == "__main__":
    main()