#!/usr/bin/env python3
"""
Test the AI product detection directly
"""
import os
import sys
sys.path.append(os.getcwd())

from ai import classify_product, parse_products, process_products

def test_ai_detection():
    # Test with the transcript from the logs
    title = "Video by mrwhosetheboss"
    transcript = "Is Apple's new tech woven case actually the most durable? So we'll start with the key test. The clear case already looks horrendous. Ooh, silicon's a lot more durable though. Oh my god, the fine woven..."
    
    print("🧪 Testing AI Product Detection")
    print("=" * 50)
    print(f"Title: {title}")
    print(f"Transcript: {transcript[:100]}...")
    print()
    
    # Step 1: Classification
    print("1️⃣ Running classify_product...")
    product_str = classify_product(title, transcript)
    print(f"Raw result: {product_str}")
    print()
    
    # Step 2: Parsing
    print("2️⃣ Running parse_products...")
    products = parse_products(product_str)
    print(f"Parsed products: {products}")
    print()
    
    # Step 3: Processing (limited to avoid API costs)
    print("3️⃣ Running process_products (first product only)...")
    if products:
        test_products = products[:1]  # Only test first product
        results = process_products(test_products)
        print(f"Processed results: {list(results.keys())}")
        
        for product, data in results.items():
            print(f"\n📦 Product: {product}")
            if 'error' in data:
                print(f"   Error: {data['error']}")
            else:
                print(f"   Title: {data.get('title', 'N/A')}")
                print(f"   Reviews: {len(data.get('reviews', []))} found")
    else:
        print("No products to process")
    
    print("\n" + "=" * 50)
    print("✅ AI Test Complete!")

if __name__ == "__main__":
    test_ai_detection()