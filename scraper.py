import os
import requests
from bs4 import BeautifulSoup
import urllib.parse
from dotenv import load_dotenv

def get_page_content(target_url):
    """
    Fetches the page content. If SCRAPER_API_KEY is available, uses ScraperAPI.
    Otherwise, uses standard requests.
    Returns: (html_content, error_message)
    """
    # Reload dotenv to get the latest keys without needing to restart Streamlit
    load_dotenv(override=True)
    SCRAPER_API_KEY = os.getenv("SCRAPER_API_KEY")

    if SCRAPER_API_KEY and SCRAPER_API_KEY != "your_scraper_api_key_here":
        payload = {
            'api_key': SCRAPER_API_KEY,
            'url': target_url,
            'render': 'true' # sometimes needed for dynamic content, but slows down
        }
        try:
            response = requests.get('https://api.scraperapi.com/', params=payload, timeout=60)
            if response.status_code == 200:
                return response.text, None
            else:
                return None, f"Scraper API Error: {response.status_code} - {response.text}"
        except Exception as e:
            print(f"Error using Scraper API: {e}")
            return None, f"Request Exception: {str(e)}"
    else:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36'
        }
        try:
            response = requests.get(target_url, headers=headers, timeout=15)
            if response.status_code == 200:
                return response.text, None
            else:
                return None, f"HTTP Error {response.status_code}"
        except Exception as e:
            print(f"Error using regular requests: {e}")
            return None, f"Request Exception: {str(e)}"

def parse_best_sellers(html):
    """
    Parses Amazon Best Sellers page HTML to extract up to 50 products.
    """
    import re
    soup = BeautifulSoup(html, 'html.parser')
    products = []
    seen_urls = set()
    
    # Try different common selectors for Amazon best sellers
    items = soup.select('.a-carousel-card, .zg-grid-general-faceout, .p13n-gridRow .a-column')
    if not items:
        # Fallback to general list items if standard selectors fail
        items = soup.select('div[id^="p13n-asin-index"]')
        
    # If still not found, try grid items
    if not items:
        items = soup.select('[data-a-carousel-card]')
    
    for item in items:
        if len(products) >= 50:
            break
            
        try:
            link_el = item.select_one('a.a-link-normal')
            if not link_el or 'href' not in link_el.attrs:
                continue
                
            href = link_el['href']
            # Clean URL to avoid duplicate variants
            base_url = href.split('?')[0]
            url = "https://www.amazon.com" + base_url if not href.startswith('http') else href
            
            if base_url in seen_urls:
                continue
            seen_urls.add(base_url)
            
            title_el = item.select_one('.p13n-sc-truncate-desktop-type2, ._cDEzb_p13n-sc-css-line-clamp-3_g3dy1, .p13n-sc-truncate-desktop-type2, .p13n-sc-truncate')
            # Fallback title extraction (Amazon sometimes puts it in a span inside the link)
            if not title_el:
                title_el = item.select_one('a.a-link-normal > span > div')
            
            title = title_el.text.strip() if title_el else "Unknown Title"
            if title == "Unknown Title" or not title:
                # Try getting image alt text
                img_el = item.select_one('img')
                if img_el and 'alt' in img_el.attrs:
                    title = img_el['alt']
                else:
                    continue # Skip empty items
            
            # Robust price extraction
            price_el = item.select_one('.p13n-sc-price, ._cDEzb_p13n-sc-price_3mJ9Z, .a-price span.a-offscreen')
            price = price_el.text.strip() if price_el else "0.00"
            
            rating_el = item.select_one('.a-icon-alt')
            rating = rating_el.text.strip() if rating_el else "N/A"
            
            reviews_el = item.select_one('.a-size-small, .a-icon-row .a-size-small')
            reviews = reviews_el.text.strip() if reviews_el else "0"
            
            # Clean up price (remove currency symbols like $, ₹, €, commas)
            # Find all numbers and dot
            clean_price_match = re.search(r'[\d,]+\.?\d*', price)
            if clean_price_match:
                clean_price = clean_price_match.group().replace(',', '')
                try:
                    price_val = float(clean_price)
                except ValueError:
                    price_val = 0.0
            else:
                price_val = 0.0
                
            # Clean up reviews
            clean_reviews_match = re.search(r'[\d,]+', reviews)
            if clean_reviews_match:
                clean_reviews = clean_reviews_match.group().replace(',', '')
                try:
                    reviews_val = int(clean_reviews)
                except ValueError:
                    reviews_val = 0
            else:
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
