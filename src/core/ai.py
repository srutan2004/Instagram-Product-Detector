import os
import json
import re
import random
from typing import Dict, Any, List, Optional

import requests
from bs4 import BeautifulSoup
import serpapi
from dotenv import load_dotenv
from groq import Groq

load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
SERPAPI_KEY = os.getenv("SERPAPI_KEY", "")
client = Groq(api_key=GROQ_API_KEY)

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
def classify_product(title: str, transcript: str) -> str:
    prompt = [
        {"role": "system", "content": "You are an expert product analyst. Only extract explicitly mentioned products as a Python list."},
        {"role": "user", "content": f"TITLE: {title}\nTRANSCRIPT: {transcript}"}
    ]
    try:
        resp = client.chat.completions.create(messages=prompt, model="llama-3.3-70b-versatile")
        return resp.choices[0].message.content.strip().lower()
    except Exception as e:
        print(f"[Warning] classify_product failed: {e}")
        return "['nill']"

def parse_products(input_str: str) -> List[str]:
    patterns = [r"'([^']+)'", r'"([^"]+)"', r'\[([^\]]+)\]']
    products = []
    for pattern in patterns:
        matches = re.findall(pattern, input_str)
        if matches:
            products.extend(matches)
            break
    if not products:
        cleaned = re.sub(r'[\[\]\'"]', '', input_str)
        products = [p.strip() for p in cleaned.split(',') if p.strip()]
    return [p for p in products if p.lower() not in ['nill', 'null', '']]

# ————— SerpApi —————
def fetch_product_info(query: str) -> Optional[Dict[str, Any]]:
    try:
        # First try shopping search
        params = {"engine": "google_shopping", "q": query, "gl": "in", "hl": "en", "api_key": SERPAPI_KEY}
        result = serpapi.Client(api_key=SERPAPI_KEY).search(params).as_dict()
    except Exception as e:
        print(f"[Error] SerpApi failed for '{query}': {e}")
        return None
    
    shopping_items = result.get("shopping_results", [])
    if not shopping_items:
        return None
    
    first = shopping_items[0]
    product_id = first.get("product_id")
    prod_info = {}
    
    # Get detailed product info
    if product_id:
        try:
            prod_params = {"engine": "google_product", "product_id": product_id, "gl": "in", "hl": "en", "api_key": SERPAPI_KEY}
            prod_data = serpapi.Client(api_key=SERPAPI_KEY).search(prod_params).as_dict()
            prod_info = prod_data.get("product_results", {})
        except Exception as e:
            print(f"[Warning] Failed to fetch detailed info for {product_id}: {e}")
    
    # Try to get organic results for direct seller links
    organic_link = None
    try:
        # Search for organic results that might contain direct seller links
        source = first.get("source", "").lower()
        if source and any(seller in source for seller in ["mi.com", "meesho", "myntra", "nykaa"]):
            # Search specifically for that seller's site
            organic_params = {"engine": "google", "q": f"{query} site:{source}", "gl": "in", "hl": "en", "api_key": SERPAPI_KEY}
            organic_result = serpapi.Client(api_key=SERPAPI_KEY).search(organic_params).as_dict()
            organic_results = organic_result.get("organic_results", [])
            
            if organic_results:
                # Find the first result from the actual seller domain
                for org_result in organic_results:
                    link = org_result.get("link", "")
                    if source.replace(".com", "") in link.lower():
                        organic_link = link
                        break
    except Exception as e:
        print(f"[Warning] Failed to fetch organic results: {e}")
    
    # Add organic link to first shopping result if found
    if organic_link:
        first["link"] = organic_link
    
    return {
        "original_query": query,
        "corrected_query": result.get("corrected_query", query),
        "shopping_first": first,
        "product_info": prod_info,
        "product_id": product_id
    }

# ————— Helpers —————
def safe_get(d, key, default=None):
    try: return d.get(key, default)
    except: return default

def clean_price(price_str):
    if not price_str: return None
    cleaned = re.sub(r'\\u[0-9a-fA-F]{4}', '', str(price_str))
    currency_match = re.search(r'([₹$€£¥])', cleaned)
    currency = currency_match.group(1) if currency_match else None
    numeric_match = re.search(r'[\d,]+\.?\d*', cleaned.replace(',', ''))
    numeric_value = float(numeric_match.group().replace(',', '')) if numeric_match else None
    return {"original": price_str, "currency": currency, "value": numeric_value, "formatted": cleaned.strip()}

def generate_marketplace_links(product_name: str) -> Dict[str, str]:
    encoded_name = product_name.replace(" ", "+")
    return {
        "amazon_link": f"https://www.amazon.in/s?k={encoded_name}",
        "flipkart_link": f"https://www.flipkart.com/search?q={encoded_name}"
    }

# ————— Scrape Reviews —————
def scrape_amazon_reviews(search_url: str, max_reviews: int = 5) -> List[str]:
    try:
        resp = requests.get(search_url, headers=HEADERS, timeout=10)
        soup = BeautifulSoup(resp.text, "html.parser")
        link_tag = soup.select_one("a.a-link-normal.a-text-normal")
        if not link_tag: return []
        product_url = link_tag['href']
        if not product_url.startswith("http"):
            product_url = "https://www.amazon.in" + product_url
        resp = requests.get(product_url, headers=HEADERS, timeout=10)
        soup = BeautifulSoup(resp.text, "html.parser")
        reviews = [r.get_text(strip=True) for r in soup.select(".review-text-content span")]
        random.shuffle(reviews)
        return reviews[:max_reviews]
    except Exception as e:
        print(f"[Warning] Amazon scraping failed: {e}")
        return []

def scrape_flipkart_reviews(search_url: str, max_reviews: int = 5) -> List[str]:
    try:
        resp = requests.get(search_url, headers=HEADERS, timeout=10)
        soup = BeautifulSoup(resp.text, "html.parser")
        link_tag = soup.select_one("a.s1Q9rs")
        if not link_tag: return []
        product_url = link_tag['href']
        if not product_url.startswith("http"):
            product_url = "https://www.flipkart.com" + product_url
        resp = requests.get(product_url, headers=HEADERS, timeout=10)
        soup = BeautifulSoup(resp.text, "html.parser")
        reviews = [r.get_text(strip=True) for r in soup.select("div._16PBlm span")]
        random.shuffle(reviews)
        return reviews[:max_reviews]
    except Exception as e:
        print(f"[Warning] Flipkart scraping failed: {e}")
        return []

# ————— Extract Product Data —————
def generate_direct_seller_link(product_name: str, source: str) -> str:
    """Generate direct links to seller websites based on source and product"""
    source_lower = source.lower()
    product_lower = product_name.lower()
    
    # Mi.com / Xiaomi products
    if 'mi.com' in source_lower or ('xiaomi' in product_lower or 'redmi' in product_lower or 'mi ' in product_lower):
        # Generate Mi.com search link
        search_term = product_name.replace(' ', '+')
        return f"https://www.mi.com/in/search?q={search_term}"
    
    # Meesho products
    elif 'meesho' in source_lower:
        search_term = product_name.replace(' ', '%20')
        return f"https://www.meesho.com/search?q={search_term}"
    
    # Myntra products
    elif 'myntra' in source_lower:
        search_term = product_name.replace(' ', '-').lower()
        return f"https://www.myntra.com/{search_term}"
    
    # Nykaa products
    elif 'nykaa' in source_lower:
        search_term = product_name.replace(' ', '%20')
        return f"https://www.nykaa.com/search/result?q={search_term}"
    
    # Default: return empty string if no direct link available
    return ""

def extract_product_data(data: Dict[str, Any], product_name: str) -> Dict[str, Any]:
    first = safe_get(data, 'shopping_first', {})
    info = safe_get(data, 'product_info', {})
    source = safe_get(first, 'source', '')
    
    # Get direct link - now properly extracted from organic results or fallback
    direct_link = safe_get(first, 'link', '')
    if not direct_link:
        direct_link = generate_direct_seller_link(product_name, source)
    
    result = {
        "product_id": safe_get(data, 'product_id'),
        "original_query": safe_get(data, 'original_query', ''),
        "corrected_query": safe_get(data, 'corrected_query', ''),
        "title": safe_get(info, 'title') or safe_get(first, 'title', ''),
        "rating": safe_get(info, 'rating') or safe_get(first, 'rating') or None,
        "reviews_count": safe_get(info, 'reviews') or safe_get(first, 'reviews') or 0,
        "description": safe_get(info, 'description', ''),
        "price": clean_price(safe_get(first, 'price', '')),
        "source": source,
        "source_link": direct_link,
        "thumbnail": safe_get(first, 'thumbnail', '')
    }
    links = generate_marketplace_links(product_name)
    result.update(links)

    # Scrape reviews
    reviews = scrape_amazon_reviews(links['amazon_link'], 5)
    if len(reviews) < 5:
        reviews += scrape_flipkart_reviews(links['flipkart_link'], 5 - len(reviews))
    result['reviews'] = reviews
    return result

# ————— Process Products —————
def process_products(products: List[str]) -> Dict[str, Any]:
    results = {}
    for p in products:
        if p.upper() == "NILL":
            results[p] = {"message": "No product detected"}
            continue
        info = fetch_product_info(p)
        if info is None:
            results[p] = {"error": "No data fetched"}
            continue
        extracted = extract_product_data(info, p)
        results[p] = extracted
    return results

# ————— Main —————
def main():
    with open('audio_transcription.txt', 'r', encoding='utf-8') as f:
        transcript = f.read().strip()
    with open('title.txt', 'r', encoding='utf-8') as f:
        title = f.read().strip()

    product_str = classify_product(title, transcript)
    products = parse_products(product_str)
    print("Detected products:", products)

    results = process_products(products)
    print(json.dumps(results, indent=2, ensure_ascii=False))

    with open("product_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

if __name__ == "__main__":
    main()