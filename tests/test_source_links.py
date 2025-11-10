#!/usr/bin/env python3
import json
from ai import search_product, extract_product_data

def test_mi_products():
    print("Testing Mi.com product detection...")
    
    # Test with Mi/Xiaomi products
    test_products = [
        "Xiaomi Mi Band 7",
        "Redmi Note 12 Pro",
        "Mi Air Purifier 3"
    ]
    
    for product in test_products:
        print(f"\n=== Testing: {product} ===")
        try:
            data = search_product(product)
            if data:
                result = extract_product_data(data, product)
                print(f"Source: {result.get('source', 'N/A')}")
                print(f"Source Link: {result.get('source_link', 'N/A')}")
                print(f"Amazon Link: {result.get('amazon_link', 'N/A')}")
                
                # Check if source_link exists and is valid
                if result.get('source_link'):
                    print(f"✓ Direct seller link available: {result['source_link']}")
                else:
                    print("✗ No direct seller link found")
                    
                if 'mi.com' in result.get('source_link', '').lower():
                    print("✓ Mi.com link detected")
                else:
                    print("✗ Not a Mi.com link")
                    
            else:
                print("No data returned from search")
                
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    test_mi_products()