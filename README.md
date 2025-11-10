# Instagram Product Detector

A Chrome extension that automatically detects and finds products mentioned in Instagram Reels. Never miss a product recommendation again!

## What it does

- 🎥 Watches Instagram Reels and detects products mentioned in them
- 🔍 Finds exact or similar products on popular shopping sites
- 💰 Shows price comparisons across different platforms
- ⭐ Displays product ratings and reviews
- 🛍️ Provides direct links to Amazon, Flipkart, and official stores

## Quick Start

1. Install dependencies:

```bash
pip install -r requirements.txt
```

2. Set up your environment:

- Copy the sample .env file
- Add your API keys for GROQ and SerpAPI

3. Start the server:

```bash
python src/api/server.py
```

4. Install the Chrome extension:

- Open Chrome Extensions (chrome://extensions/)
- Enable Developer Mode
- Load unpacked → select the `Extension` folder

## How it works

When you watch an Instagram Reel, the extension:

1. Captures the audio and transcribes it
2. Uses AI to identify products mentioned
3. Searches for these products across various e-commerce sites
4. Shows all the information in a clean sidebar

## Tech Stack

- Python (Flask, Whisper AI, Groq)
- Chrome Extension (JavaScript)
- Google Shopping API via SerpAPI

## Note

This is a personal project created for educational purposes. Make sure you have the necessary API keys before using.
