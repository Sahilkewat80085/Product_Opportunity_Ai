import os
import requests
import re
from bs4 import BeautifulSoup
import urllib.parse
from dotenv import load_dotenv

def get_page_content(target_url, is_review_request=False):
    """
    Fetches the page content. If SCRAPER_API_KEY is available, uses ScraperAPI.
    Otherwise, uses standard requests.
    Returns: (html_content, error_message)
    """
    load_dotenv(override=True)
    SCRAPER_API_KEY = os.getenv("SCRAPER_API_KEY")
    
    original_url = target_url
    
    # If it's a review request, try to find the direct reviews page
    if is_review_request:
        try:
            asin_match = re.search(r'/(?:dp|gp/product|gp/aw/d|product|d|ref=sr_1_1)/([A-Z0-9]{10})', target_url)
            if asin_match:
                asin = asin_match.group(1)
                domain_match = re.search(r'amazon\.([a-z.]+)', target_url)
                domain = domain_match.group(1) if domain_match else "com"
                # Simpler reviews URL
                target_url = f"https://www.amazon.{domain}/product-reviews/{asin}"
                print(f"Constructed review URL: {target_url}")
        except Exception as e:
            print(f"URL transformation failed: {e}")

    def fetch(url):
        if SCRAPER_API_KEY and SCRAPER_API_KEY != "your_scraper_api_key_here":
            # Maxing out permissions: Premium + Render + Country Targeting
            payload = {
                'api_key': SCRAPER_API_KEY, 
                'url': url, 
                'render': 'true',
                'premium': 'true',
                'country_code': 'in' # Target India for best results on amazon.in
            }
            try:
                print(f"Requesting (MAX POWER): {url}")
                response = requests.get('https://api.scraperapi.com/', params=payload, timeout=120)
                return response
            except Exception as e:
                print(f"ScraperAPI Exception: {e}")
                return None
        else:
            headers = {'User-Agent': 'Mozilla/5.0'}
            return requests.get(url, headers=headers, timeout=15)

    # First attempt
    res = fetch(target_url)
    if res and res.status_code == 200:
        return res.text, None
    
    # Fallback to original URL if first attempt (transformed URL) failed with 404 or other error
    if is_review_request and target_url != original_url:
        print(f"Primary review URL failed ({res.status_code if res else 'Error'}). Falling back to original product URL...")
        res = fetch(original_url)
        if res and res.status_code == 200:
            return res.text, None

    error_msg = f"Status {res.status_code if res else 'Unknown Error'}"
    return None, error_msg

def parse_best_sellers(html):
    """
    Parses Amazon Best Sellers page HTML to extract up to 50 products.
    """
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
    Extracts review text from Amazon product page HTML.
    Uses multiple selectors to handle different Amazon regions and page types.
    """
    soup = BeautifulSoup(html, 'html.parser')
    reviews = []
    
    # Try multiple selectors in order of reliability
    selectors = [
        {"data-hook": "review-body"}, # Standard
        {"class": re.compile(r'review-text', re.I)}, # Legacy
        {"id": re.compile(r'customer_review', re.I)}, # Individual review container
        {"class": "a-expander-content reviewText"} # Mobile/Alternative
    ]
    
    elements = []
    for selector in selectors:
        if "class" in selector:
            elements = soup.find_all(class_=selector["class"])
        elif "id" in selector:
            elements = soup.find_all(id=selector["id"])
        else:
            elements = soup.find_all(attrs=selector)
            
        if elements:
            break

    for el in elements:
        text = el.get_text(separator=' ', strip=True)
        # Remove common "noise" text
        text = text.replace('Read more', '').replace('Showing 1-10 of 0 reviews', '').strip()
        if len(text) > 20:
            reviews.append(text)
            
    # Deduplicate while preserving order
    return list(dict.fromkeys(reviews))[:20]
