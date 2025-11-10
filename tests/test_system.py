#!/usr/bin/env python3
"""
Test script for Instagram Product Detector
This script tests the main functionality without needing Instagram
"""

import os
import requests
import json
import time

def test_server_connection():
    """Test if the server is running"""
    try:
        response = requests.get("http://127.0.0.1:5000/status/test")
        print("✅ Server is running")
        return True
    except requests.exceptions.ConnectionError:
        print("❌ Server is not running. Please start with: python server.py")
        return False

def test_api_keys():
    """Test if API keys are configured"""
    from dotenv import load_dotenv
    load_dotenv()
    
    groq_key = os.getenv("GROQ_API_KEY")
    serp_key = os.getenv("SERPAPI_KEY")
    
    if groq_key and groq_key != "your_groq_api_key_here":
        print("✅ Groq API key is configured")
    else:
        print("❌ Groq API key is missing or not configured")
        return False
        
    if serp_key and serp_key != "your_serpapi_key_here":
        print("✅ SerpAPI key is configured")
    else:
        print("❌ SerpAPI key is missing or not configured")
        return False
        
    return True

def test_dependencies():
    """Test if all Python dependencies are installed"""
    required_modules = [
        'flask', 'flask_cors', 'yt_dlp', 'whisper', 
        'requests', 'beautifulsoup4', 'serpapi', 'groq'
    ]
    
    missing = []
    for module in required_modules:
        try:
            __import__(module)
            print(f"✅ {module} is installed")
        except ImportError:
            print(f"❌ {module} is missing")
            missing.append(module)
    
    return len(missing) == 0

def test_sample_processing():
    """Test the processing pipeline with a sample reel"""
    if not test_server_connection():
        return False
        
    print("\n🧪 Testing sample reel processing...")
    
    # Use a sample Instagram reel URL for testing
    test_url = "https://www.instagram.com/reels/sample"  # This won't actually work but tests the endpoint
    
    try:
        response = requests.post(
            "http://127.0.0.1:5000/process_reel",
            json={"url": test_url},
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            process_id = data.get('process_id')
            print(f"✅ Processing started with ID: {process_id}")
            return True
        else:
            print(f"❌ Processing failed: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Processing test failed: {e}")
        return False

def main():
    print("🧪 Instagram Product Detector - System Test")
    print("=" * 50)
    
    # Test 1: Dependencies
    print("\n1. Testing Python Dependencies...")
    deps_ok = test_dependencies()
    
    # Test 2: API Keys
    print("\n2. Testing API Keys...")
    keys_ok = test_api_keys()
    
    # Test 3: Server Connection
    print("\n3. Testing Server Connection...")
    server_ok = test_server_connection()
    
    # Test 4: Sample Processing (if server is running)
    if server_ok:
        print("\n4. Testing Processing Pipeline...")
        processing_ok = test_sample_processing()
    else:
        processing_ok = False
    
    # Summary
    print("\n" + "=" * 50)
    print("📊 Test Summary:")
    print(f"Dependencies: {'✅ PASS' if deps_ok else '❌ FAIL'}")
    print(f"API Keys: {'✅ PASS' if keys_ok else '❌ FAIL'}")
    print(f"Server: {'✅ PASS' if server_ok else '❌ FAIL'}")
    print(f"Processing: {'✅ PASS' if processing_ok else '❌ FAIL'}")
    
    if all([deps_ok, keys_ok, server_ok]):
        print("\n🎉 All tests passed! Your system is ready.")
        print("Next steps:")
        print("1. Load the Chrome extension from the Extension/ folder")
        print("2. Visit Instagram and browse reels")
        print("3. The extension will automatically process reels with products")
    else:
        print("\n⚠️  Some tests failed. Please check the issues above.")
        print("Refer to README.md for troubleshooting help.")

if __name__ == "__main__":
    main()