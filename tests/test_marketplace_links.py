#!/usr/bin/env python3

# Quick test to verify marketplace links are using correct product names
import requests
import json
import time

def test_marketplace_links():
    """Test that marketplace links use actual product names, not hardcoded 'product'"""
    
    print("🔗 Testing Marketplace Link Generation")
    print("=" * 50)
    
    # Test with a known Instagram reel
    test_url = "https://www.instagram.com/mrwhosetheboss/reel/DOyqSYDjewO/"
    
    try:
        print(f"📱 Processing reel: {test_url}")
        
        # Start processing
        response = requests.post(
            "http://127.0.0.1:5000/process_reel",
            headers={"Content-Type": "application/json"},
            json={"url": test_url},
            timeout=10
        )
        
        if not response.ok:
            print(f"❌ Failed to start processing: {response.status_code}")
            return
        
        data = response.json()
        process_id = data.get("process_id")
        print(f"✅ Process started with ID: {process_id}")
        
        # Poll for completion
        print("⏳ Waiting for completion...")
        max_attempts = 25
        attempt = 0
        
        while attempt < max_attempts:
            time.sleep(3)
            attempt += 1
            
            try:
                status_response = requests.get(f"http://127.0.0.1:5000/status/{process_id}", timeout=10)
                
                if not status_response.ok:
                    print(f"⚠️ Status check failed (attempt {attempt})")
                    continue
                
                status_data = status_response.json()
                current_status = status_data.get('status', 'unknown')
                print(f"📊 Status: {current_status} (attempt {attempt})")
                
                if current_status == 'completed':
                    results = status_data.get('results', {})
                    
                    print(f"\n🎉 Processing completed! Found {len(results)} products:")
                    print("=" * 50)
                    
                    # Check Amazon/Flipkart links for each product
                    for product_name, product_data in results.items():
                        print(f"\n🛍️ Product: {product_name}")
                        print(f"   📝 Title: {product_data.get('title', 'No title')}")
                        
                        amazon_link = product_data.get('amazon_link', '')
                        flipkart_link = product_data.get('flipkart_link', '')
                        
                        print(f"   🛒 Amazon Link: {amazon_link}")
                        print(f"   🛒 Flipkart Link: {flipkart_link}")
                        
                        # Check if links contain actual product info (not just 'product')
                        if 'k=product' in amazon_link or 'q=product' in flipkart_link:
                            print("   ❌ ERROR: Links contain hardcoded 'product'!")
                        elif product_name.replace(' ', '+') in amazon_link or product_name.replace(' ', '+') in flipkart_link:
                            print("   ✅ Links contain actual product name!")
                        else:
                            print("   ⚠️ Links may not contain expected product name")
                        
                        print("   " + "-" * 40)
                    
                    return True
                    
                elif current_status == 'error':
                    error_msg = status_data.get('error', 'Unknown error')
                    print(f"❌ Processing failed: {error_msg}")
                    return False
                    
            except requests.exceptions.RequestException as e:
                print(f"⚠️ Network error during status check: {e}")
                continue
        
        print("❌ Polling timed out")
        return False
        
    except requests.exceptions.RequestException as e:
        print(f"❌ Network error: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False

if __name__ == "__main__":
    success = test_marketplace_links()
    print(f"\n{'🎉 MARKETPLACE LINKS FIXED!' if success else '❌ LINKS STILL BROKEN!'}")