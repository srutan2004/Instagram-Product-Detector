#!/usr/bin/env python3
from ai import generate_direct_seller_link, extract_product_data

def test_direct_links():
    print("Testing direct seller link generation...")
    
    # Test cases
    test_cases = [
        ("Redmi Note 14 Pro", "Mi.com"),
        ("Xiaomi Mi Band 7", "Mi.com"),
        ("iPhone 15", "Mi.com"),  # Should still generate Mi.com link due to source
        ("Samsung Galaxy S24", "Meesho"),
        ("Nike Shoes", "Myntra"),
        ("Lipstick", "Nykaa"),
        ("Random Product", "Amazon"),  # Should return empty string
    ]
    
    for product, source in test_cases:
        link = generate_direct_seller_link(product, source)
        print(f"Product: {product} | Source: {source}")
        print(f"Generated Link: {link}")
        print("-" * 50)
    
    print("\nTesting with mock SerpAPI data...")
    
    # Mock data to test extract_product_data
    mock_data = {
        'shopping_first': {
            'title': 'Redmi Note 14 Pro 5G',
            'source': 'Mi.com',
            'price': '₹21,999',
            'rating': 4.8,
            'reviews': 10000,
            'link': '',  # Empty link to test fallback
            'thumbnail': 'test.jpg'
        },
        'product_info': {},
        'product_id': 'test123'
    }
    
    result = extract_product_data(mock_data, "Redmi Note 14 Pro")
    print(f"Extracted source_link: {result['source_link']}")
    
    # Test with existing link (should use that instead)
    mock_data['shopping_first']['link'] = 'https://www.mi.com/in/redmi-note-14-pro'
    result2 = extract_product_data(mock_data, "Redmi Note 14 Pro")
    print(f"With existing link: {result2['source_link']}")

if __name__ == "__main__":
    test_direct_links()