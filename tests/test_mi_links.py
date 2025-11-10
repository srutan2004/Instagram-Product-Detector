#!/usr/bin/env python3
import json
import os
from dotenv import load_dotenv
import serpapi

load_dotenv()

def test_product_details():
    print("Testing SerpAPI product details to find actual seller links...")
    
    # First get shopping results
    params = {
        "engine": "google_shopping",
        "q": "Redmi Note 14 Pro site:mi.com",  # Force search on mi.com
        "location": "India"
    }
    
    SERPAPI_KEY = os.getenv('SERPAPI_KEY')
    results = serpapi.Client(api_key=SERPAPI_KEY).search(params).as_dict()
    
    print(f"Search results for 'site:mi.com':")
    if 'shopping_results' in results and results['shopping_results']:
        for i, result in enumerate(results['shopping_results'][:3]):
            print(f"\nResult {i+1}:")
            print(f"Source: {result.get('source', 'N/A')}")
            print(f"Title: {result.get('title', 'N/A')}")
            print(f"Product Link: {result.get('product_link', 'N/A')}")
            
            # Check if we have a product_id to get more details
            if 'product_id' in result:
                print(f"Getting product details for ID: {result['product_id']}")
                
                prod_params = {
                    "engine": "google_product",
                    "product_id": result['product_id'],
                    "location": "India"
                }
                
                try:
                    prod_data = serpapi.Client(api_key=SERPAPI_KEY).search(prod_params).as_dict()
                    
                    # Look for seller links in product details
                    if 'sellers' in prod_data:
                        print(f"Found {len(prod_data['sellers'])} sellers:")
                        for seller in prod_data['sellers'][:3]:  # First 3 sellers
                            print(f"  - {seller.get('name', 'Unknown')}: {seller.get('link', 'No link')}")
                    
                except Exception as e:
                    print(f"Error getting product details: {e}")
    else:
        print("No shopping results found for mi.com")
        
    # Try a different approach - general search
    print("\n" + "="*50)
    print("Trying general search...")
    
    general_params = {
        "engine": "google_shopping", 
        "q": "Redmi Note 14 Pro Mi.com",
        "location": "India"
    }
    
    general_results = serpapi.Client(api_key=SERPAPI_KEY).search(general_params).as_dict()
    
    if 'shopping_results' in general_results:
        print(f"Found {len(general_results['shopping_results'])} general results")
        for i, result in enumerate(general_results['shopping_results'][:3]):
            source = result.get('source', 'N/A')
            if 'mi.com' in source.lower() or 'xiaomi' in source.lower():
                print(f"\nMi.com Result {i+1}:")
                print(f"Source: {source}")
                print(f"Product Link: {result.get('product_link', 'N/A')}")
                
                # Try to extract actual link from product details
                if 'product_id' in result:
                    try:
                        prod_params = {
                            "engine": "google_product",
                            "product_id": result['product_id'],
                            "location": "India"
                        }
                        prod_data = serpapi.Client(api_key=SERPAPI_KEY).search(prod_params).as_dict()
                        
                        print(f"Product data keys: {list(prod_data.keys())}")
                        
                        # Check for various link fields
                        for key in ['canonical_link', 'product_url', 'buy_link', 'seller_link']:
                            if key in prod_data:
                                print(f"{key}: {prod_data[key]}")
                                
                    except Exception as e:
                        print(f"Error: {e}")

if __name__ == "__main__":
    test_product_details()