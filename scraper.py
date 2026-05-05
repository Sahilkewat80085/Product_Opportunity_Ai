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
            payload = {
                'api_key': SCRAPER_API_KEY, 
                'url': url, 
                'premium': 'true',
                'country_code': 'in'
            }
            # Note: Removed 'render': 'true' as it can trigger bot detection on Amazon
            try:
                print(f"Requesting (Premium Only): {url}")
                response = requests.get('https://api.scraperapi.com/', params=payload, timeout=60)
                return response.text, response.status_code
            except Exception as e:
                print(f"ScraperAPI Exception: {e}")
                return None, 500
        else:
            headers = {'User-Agent': 'Mozilla/5.0'}
            res = requests.get(url, headers=headers, timeout=15)
            return res.text, res.status_code

    # If review request, try a very specific Amazon India review URL
    if is_review_request and asin_match:
        asin = asin_match.group(1)
        target_url = f"https://www.amazon.in/product-reviews/{asin}/ref=cm_cr_arp_d_viewopt_sr?sortBy=recent&reviewerType=all_reviews"

    data, status = fetch(target_url)
    
    if status == 200:
        return data, None
    
    # Fallback to original URL if the custom review URL failed
    if is_review_request and target_url != original_url:
        data, status = fetch(original_url)
        if status == 200:
            return data, None

    return None, f"Status {status}"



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
            
            # Aggressive rating extraction using regex on raw HTML
            raw_html = str(item)
            rating_match = re.search(r'(\d[\.\,]\d)\s+out of 5 stars', raw_html, re.IGNORECASE)
            if rating_match:
                rating = rating_match.group(1).replace(',', '.')
            else:
                rating_el = item.select_one('.a-icon-alt, i[class*="a-icon-star"] span')
                rating = rating_el.text.strip() if rating_el else "N/A"
            
            # Aggressive reviews extraction
            reviews_el = item.select_one('a.a-link-normal .a-size-small, .a-icon-row .a-size-small')
            reviews = reviews_el.text.strip() if reviews_el else "0"
            if reviews == "0":
                # Look for a number next to the rating
                rev_match = re.search(r'out of 5 stars.*?</span>.*?<span[^>]*>([\d,]+)</span>', raw_html, re.IGNORECASE)
                if rev_match:
                    reviews = rev_match.group(1)
            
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
    Optimized for Amazon.in and standard review pages.
    """
    soup = BeautifulSoup(html, 'html.parser')
    reviews = []
    
    # 1. Look for review body data-hooks (most accurate)
    bodies = soup.find_all(attrs={"data-hook": "review-body"})
    for b in bodies:
        text = b.get_text(separator=' ', strip=True)
        if len(text) > 20:
            reviews.append(text)
            
    # 2. Look for review text content classes (fallback)
    if not reviews:
        texts = soup.select('.review-text-content, .review-text, .a-size-base.review-text')
        for t in texts:
            text = t.get_text(separator=' ', strip=True)
            if len(text) > 20:
                reviews.append(text)
                
    # 3. Look for individual review blocks (last resort)
    if not reviews:
        blocks = soup.find_all('div', id=re.compile(r'customer_review', re.I))
        for block in blocks:
            text = block.get_text(separator=' ', strip=True)
            if len(text) > 20:
                reviews.append(text)

    # 4. Extreme Regex Fallback (if BS4 fails)
    if not reviews:
        # Look for text inside data-hook="review-body" using regex
        regex_matches = re.findall(r'data-hook="review-body"[^>]*>(.*?)<\/span>', html, re.S)
        for match in regex_matches:
            # Strip HTML tags from the match
            text = re.sub('<[^<]+?>', '', match).strip()
            if len(text) > 30:
                reviews.append(text)
                
    # 5. Global text search (look for anything that smells like a review)
    if not reviews:
        # Find all spans/divs with review in class
        for el in soup.find_all(['span', 'div', 'p'], class_=re.compile(r'review', re.I)):
            text = el.get_text(strip=True)
            if len(text) > 50 and "verified purchase" not in text.lower():
                reviews.append(text)

    # Final cleanup
    final_list = []
    for r in reviews:
        r = r.replace('Read more', '').strip()
        if r and len(r) > 20 and r not in final_list:
            final_list.append(r)
            
    print(f"Final Parser Count: {len(final_list)}")
    return final_list[:20]




