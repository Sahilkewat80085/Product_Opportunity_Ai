import os
import requests
from bs4 import BeautifulSoup
import urllib.parse
from dotenv import load_dotenv

load_dotenv()

SCRAPER_API_KEY = os.getenv("SCRAPER_API_KEY")

def get_page_content(target_url):
    """
    Fetches the page content. If SCRAPER_API_KEY is available, uses ScraperAPI.
    Otherwise, uses standard requests.
    """
    if SCRAPER_API_KEY:
        payload = {
            'api_key': SCRAPER_API_KEY,
            'url': target_url,
            'render': 'true' # sometimes needed for dynamic content, but slows down
        }
        try:
            response = requests.get('https://api.scraperapi.com/', params=payload, timeout=60)
            return response.text
        except Exception as e:
            print(f"Error using Scraper API: {e}")
            return None
    else:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36'
        }
        try:
            response = requests.get(target_url, headers=headers, timeout=15)
            return response.text
        except Exception as e:
            print(f"Error using regular requests: {e}")
            return None

def parse_best_sellers(html):
    """
    Parses Amazon Best Sellers page HTML to extract top 10 products.
    """
    soup = BeautifulSoup(html, 'html.parser')
    products = []
    
    # Try different common selectors for Amazon best sellers
    items = soup.select('.a-carousel-card, .zg-grid-general-faceout, .p13n-gridRow .a-column')
    if not items:
        # Fallback to general list items if standard selectors fail
        items = soup.select('div[id^="p13n-asin-index"]')
    
    for item in items[:10]:
        try:
            title_el = item.select_one('.p13n-sc-truncate-desktop-type2, ._cDEzb_p13n-sc-css-line-clamp-3_g3dy1')
            title = title_el.text.strip() if title_el else "Unknown Title"
            
            link_el = item.select_one('a.a-link-normal')
            url = "https://www.amazon.com" + link_el['href'] if link_el and 'href' in link_el.attrs else ""
            
            price_el = item.select_one('.p13n-sc-price, ._cDEzb_p13n-sc-price_3mJ9Z')
            price = price_el.text.strip() if price_el else "$0.00"
            
            rating_el = item.select_one('.a-icon-alt')
            rating = rating_el.text.strip() if rating_el else "N/A"
            
            reviews_el = item.select_one('.a-size-small')
            reviews = reviews_el.text.strip() if reviews_el else "0"
            
            # Clean up price (remove $ and commas)
            clean_price = price.replace('$', '').replace(',', '').strip()
            try:
                price_val = float(clean_price)
            except:
                price_val = 0.0
                
            # Clean up reviews
            clean_reviews = reviews.replace(',', '')
            try:
                reviews_val = int(clean_reviews)
            except:
                reviews_val = 0
                
            products.append({
                'title': title,
                'url': url,
                'price': price_val,
                'rating': rating,
                'reviews_count': reviews_val
            })
        except Exception as e:
            print(f"Error parsing an item: {e}")
            
    return products

def parse_product_reviews(html):
    """
    Parses an Amazon product page or reviews page to extract review text.
    """
    soup = BeautifulSoup(html, 'html.parser')
    reviews = []
    review_blocks = soup.select('[data-hook="review"]')
    
    for block in review_blocks:
        body_el = block.select_one('[data-hook="review-body"]')
        if body_el:
            reviews.append(body_el.text.strip())
            
    return reviews
