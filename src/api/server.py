from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import time
import sys
import traceback
import re
import json
import yt_dlp
import whisper
from threading import Thread

app = Flask(__name__)
CORS(app)

DOWNLOAD_DIR = os.path.join(os.getcwd(), 'temp_downloads')
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

processing_status = {}
active_urls = {}

@app.route('/process_reel', methods=['POST'])
def process_reel():
    data = request.get_json()
    url = data.get('url')
    
    if not url:
        return jsonify({'error': 'No URL provided'}), 400
    
    # Check if this URL is already being processed
    if url in active_urls:
        existing_process_id = active_urls[url]
        print(f"[INFO] URL already being processed: {url} (process_id: {existing_process_id})")
        return jsonify({
            'process_id': existing_process_id,
            'message': 'Already processing'
        }), 200
    
    # Generate unique ID for this processing request
    process_id = str(int(time.time() * 1000))
    
    # Mark URL as being processed
    active_urls[url] = process_id
    
    processing_status[process_id] = {
        'status': 'started',
        'step': 'downloading',
        'progress': 10
    }
    
    # Start processing in background
    thread = Thread(target=process_reel_pipeline, args=(url, process_id))
    thread.daemon = True
    thread.start()
    
    return jsonify({
        'process_id': process_id,
        'message': 'Processing started'
    }), 200

@app.route('/status/<process_id>', methods=['GET'])
def get_status(process_id):
    status = processing_status.get(process_id, {'status': 'not_found'})
    return jsonify(status)

@app.route('/status/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'healthy',
        'message': 'Instagram Product Detector server is running',
        'timestamp': time.time()
    })

def process_reel_pipeline(url, process_id):
    try:
        # Clean up any existing files for this process first
        cleanup_existing_files(process_id)
        
        # Step 1: Download audio and get metadata
        processing_status[process_id].update({
            'status': 'processing',
            'step': 'downloading',
            'progress': 20
        })
        
        audio_path, title, description = download_audio_and_metadata(url, process_id)
        print(f"[INFO] Audio downloaded: {audio_path}")
        
        # Step 2: Transcribe audio
        processing_status[process_id].update({
            'step': 'transcribing',
            'progress': 40
        })
        
        transcript = transcribe_audio_file(audio_path)
        print(f"[INFO] Transcription completed: {transcript[:100]}...")
        
        # Step 3: Analyze for products
        processing_status[process_id].update({
            'step': 'analyzing',
            'progress': 60
        })
        
        # Update Python path to include core directory
        core_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'core')
        sys.path.append(core_dir)
        
        product_results = analyze_products(title, transcript)
        
        # Handle case where product_results might be a string (error case)
        if isinstance(product_results, str):
            product_results = {"error": product_results}
        elif not isinstance(product_results, dict):
            product_results = {"error": "Invalid product analysis result"}
            
        print(f"[INFO] Product analysis completed: {list(product_results.keys())}")
        
        # Step 4: Finalize results
        processing_status[process_id].update({
            'step': 'finalizing',
            'progress': 80
        })
        
        # Check if any products were found
        has_products = False
        if 'error' not in product_results:
            has_products = any(not isinstance(v, dict) or 'error' not in v for v in product_results.values())
        
        if has_products:
            processing_status[process_id].update({
                'status': 'completed',
                'results': product_results,
                'progress': 100
            })
        else:
            processing_status[process_id].update({
                'status': 'completed',
                'results': {'message': 'No products detected'},
                'progress': 100
            })
        
        # Clean up files only after everything is complete
        cleanup_files(process_id)
        
        # Save processing results to JSON for reference
        save_processing_log(process_id, url, {
            'status': 'completed',
            'title': title,
            'transcript_length': len(transcript),
            'has_products': has_products,
            'results': product_results,
            'timestamp': time.time()
        })
        
    except Exception as e:
        print(f"[ERROR] Pipeline failed for {process_id}: {e}")
        processing_status[process_id].update({
            'status': 'error',
            'error': str(e),
            'progress': 0
        })
        cleanup_files(process_id)
        
        # Save error log
        save_processing_log(process_id, url, {
            'status': 'error',
            'error': str(e),
            'timestamp': time.time()
        })
        
    finally:
        # Remove URL from active processing list
        if url in active_urls:
            del active_urls[url]
        print(f"[INFO] Finished processing {process_id}, removed from active URLs")

def download_audio_and_metadata(url, process_id):
    print(f"[INFO] Starting download for: {url}")
    
    # Step 1: Get metadata
    ydl_opts_meta = {
        'quiet': True,
        'skip_download': True,
    }

    with yt_dlp.YoutubeDL(ydl_opts_meta) as ydl:
        info = ydl.extract_info(url, download=False)
        title = info.get('title', 'untitled')
        description = info.get('description', 'No description')
        print(f"[INFO] Video title: {title}")
        
        safe_title = sanitize_filename(f"{process_id}_{title}")
        output_basename = os.path.join(DOWNLOAD_DIR, safe_title)

    # Define final audio path
    audio_path = f"{output_basename}.mp3"
    print(f"[INFO] Audio will be saved to: {audio_path}")
    
    # Remove any existing file with the same name to prevent duplicates
    if os.path.exists(audio_path):
        print(f"[INFO] Removing existing file: {audio_path}")
        os.remove(audio_path)
    
    # Step 2: Download only audio
    ydl_opts_audio = {
        'quiet': True,  # Keep quiet to reduce noise
        'format': 'bestaudio/best',
        'outtmpl': output_basename,  # Remove .mp3 extension, let postprocessor add it
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }],
        'postprocessor_args': ['-avoid_negative_ts', 'make_zero'],  # Avoid timestamp issues
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts_audio) as ydl:
            ydl.download([url])
        
        # Verify file exists
        if os.path.exists(audio_path):
            print(f"[INFO] Audio downloaded successfully: {audio_path}")
            return audio_path, title, description
        else:
            raise Exception(f"Audio file not found after download: {audio_path}")
        
    except Exception as e:
        print(f"[ERROR] Download failed: {e}")
        # Clean up any partial files
        cleanup_existing_files(process_id)
        raise e

def transcribe_audio_file(audio_path):
    """Transcribe audio file using Whisper"""
    try:
        print(f"[INFO] Starting transcription of: {audio_path}")
        
        # Check if file exists and is not empty
        if not os.path.exists(audio_path):
            raise FileNotFoundError(f"Audio file not found: {audio_path}")
        
        file_size = os.path.getsize(audio_path)
        if file_size == 0:
            raise ValueError(f"Audio file is empty: {audio_path}")
        
        print(f"[INFO] Loading Whisper model...")
        model = whisper.load_model("base")
        
        print(f"[INFO] Transcribing audio file ({file_size} bytes)...")
        result = model.transcribe(audio_path)
        
        transcript = result['text'].strip()
        print(f"[INFO] Transcription completed: {len(transcript)} characters")
        print(f"[INFO] Transcript preview: {transcript[:200]}...")
        
        return transcript
    except Exception as e:
        print(f"[ERROR] Transcription failed: {e}")
        if not os.path.exists(audio_path):
            print("[ERROR] Audio file does not exist!")
        traceback.print_exc()
        return ""

def analyze_products(title, transcript):
    """Run the AI analysis to detect products"""
    try:
        # Import AI functions
        from ai import classify_product, parse_products, process_products
        
        print(f"[INFO] Starting product analysis for: {title[:50]}...")
        print(f"[INFO] Transcript length: {len(transcript)} characters")
        
        product_str = classify_product(title, transcript)
        print(f"[INFO] Raw AI classification: {product_str}")
        
        products = parse_products(product_str)
        print(f"[INFO] Parsed products: {products}")
        
        if not products:
            print("[INFO] No products detected")
            return {"message": "No products detected"}
        
        results = process_products(products)
        print(f"[INFO] Processed {len(results)} products successfully")
        
        if isinstance(results, dict):
            return results
        else:
            return {"error": "Invalid processing result"}
            
    except ImportError as e:
        print(f"[ERROR] AI module import failed: {e}")
        # Return a fallback result when AI analysis isn't available
        return {
            "product_1": {
                "title": "AI Analysis Unavailable",
                "error": "Required AI modules not installed (groq, etc.)",
                "status": "skipped"
            }
        }
    except Exception as e:
        print(f"[ERROR] Product analysis failed: {e}")
        traceback.print_exc()
        return {"error": str(e)}

def cleanup_existing_files(process_id):
    """Clean up any existing files for this process ID"""
    try:
        pattern = f"{process_id}_"
        for filename in os.listdir(DOWNLOAD_DIR):
            if filename.startswith(pattern):
                file_path = os.path.join(DOWNLOAD_DIR, filename)
                try:
                    os.remove(file_path)
                    print(f"[INFO] Removed existing file: {file_path}")
                except Exception as e:
                    print(f"[WARNING] Failed to remove file {file_path}: {e}")
    except Exception as e:
        print(f"[WARNING] Cleanup of existing files failed: {e}")

def cleanup_files(process_id):
    """Clean up files after processing"""
    try:
        # Remove files associated with this process ID
        pattern = f"{process_id}_"
        for filename in os.listdir(DOWNLOAD_DIR):
            if filename.startswith(pattern):
                file_path = os.path.join(DOWNLOAD_DIR, filename)
                try:
                    os.remove(file_path)
                    print(f"[INFO] Cleaned up: {file_path}")
                except Exception as e:
                    print(f"[WARNING] Failed to clean up {file_path}: {e}")
        
        # Also clean up from processing_status after some time
        def delayed_cleanup():
            time.sleep(3600)  # Keep status for 1 hour
            processing_status.pop(process_id, None)
        
        cleanup_thread = Thread(target=delayed_cleanup)
        cleanup_thread.daemon = True
        cleanup_thread.start()
        
    except Exception as e:
        print(f"[WARNING] File cleanup failed: {e}")

def save_processing_log(process_id, url, data):
    """Save processing results to JSON file for reference"""
    try:
        # Create logs directory if it doesn't exist
        logs_dir = os.path.join(os.getcwd(), 'processing_logs')
        os.makedirs(logs_dir, exist_ok=True)
        
        # Save individual log file
        log_file = os.path.join(logs_dir, f"{process_id}.json")
        log_data = {
            'process_id': process_id,
            'url': url,
            'processing_data': data,
            'created_at': time.strftime('%Y-%m-%d %H:%M:%S')
        }
        
        with open(log_file, 'w', encoding='utf-8') as f:
            json.dump(log_data, f, indent=2, ensure_ascii=False)
            
        # Also append to master log file
        master_log = os.path.join(logs_dir, 'master_log.jsonl')
        with open(master_log, 'a', encoding='utf-8') as f:
            f.write(json.dumps(log_data) + '\n')
            
        print(f"[INFO] Saved processing log: {log_file}")
        
    except Exception as e:
        print(f"[WARNING] Failed to save processing log: {e}")

def sanitize_filename(name):
    return re.sub(r'[^\w\-_.() ]', '', name).strip()[:100]

if __name__ == '__main__':
    app.run(port=5000, debug=True)