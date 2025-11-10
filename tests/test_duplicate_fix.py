#!/usr/bin/env python3
"""
Test script to verify the duplicate download fix
"""
import requests
import time
import json

SERVER_URL = "http://127.0.0.1:5000"
TEST_URL = "https://www.instagram.com/reel/test123/"

def test_duplicate_requests():
    print("🧪 Testing duplicate request prevention...")
    
    # Send first request
    print("\n1️⃣ Sending first request...")
    response1 = requests.post(f"{SERVER_URL}/process_reel", 
                             json={"url": TEST_URL})
    
    if response1.status_code == 200:
        data1 = response1.json()
        process_id1 = data1.get('process_id')
        print(f"✅ First request successful: {process_id1}")
    else:
        print(f"❌ First request failed: {response1.status_code}")
        return
    
    # Send duplicate request immediately
    print("\n2️⃣ Sending duplicate request immediately...")
    response2 = requests.post(f"{SERVER_URL}/process_reel", 
                             json={"url": TEST_URL})
    
    if response2.status_code == 200:
        data2 = response2.json()
        process_id2 = data2.get('process_id')
        message2 = data2.get('message')
        print(f"✅ Second request response: {process_id2}")
        print(f"📝 Message: {message2}")
        
        # Check if it's the same process ID (should be for duplicates)
        if process_id1 == process_id2:
            print("🎉 SUCCESS: Duplicate request returned same process ID!")
        else:
            print("⚠️  WARNING: Different process IDs - potential duplicate processing")
            
    else:
        print(f"❌ Second request failed: {response2.status_code}")
    
    # Wait a moment and send another duplicate
    print("\n3️⃣ Waiting 1 second and sending another duplicate...")
    time.sleep(1)
    
    response3 = requests.post(f"{SERVER_URL}/process_reel", 
                             json={"url": TEST_URL})
    
    if response3.status_code == 200:
        data3 = response3.json()
        process_id3 = data3.get('process_id')
        message3 = data3.get('message')
        print(f"✅ Third request response: {process_id3}")
        print(f"📝 Message: {message3}")
        
        # Check if it's still the same process ID
        if process_id1 == process_id3:
            print("🎉 SUCCESS: All requests returned same process ID!")
        else:
            print("⚠️  WARNING: Different process ID after delay")

def test_server_health():
    print("🏥 Testing server health...")
    try:
        response = requests.get(f"{SERVER_URL}/status/health", timeout=5)
        if response.status_code == 200:
            print("✅ Server is healthy")
            return True
        else:
            print(f"❌ Server health check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Server is not responding: {e}")
        return False

if __name__ == "__main__":
    print("🔧 Testing duplicate download fix")
    print("=" * 50)
    
    if test_server_health():
        test_duplicate_requests()
    else:
        print("❌ Cannot run tests - server is not available")
    
    print("\n" + "=" * 50)
    print("✅ Test completed!")