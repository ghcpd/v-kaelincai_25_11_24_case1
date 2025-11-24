"""
Flask server simulating Node.js behavior - Synchronous blocking handler
"""

from flask import Flask, request, jsonify
import subprocess
import json
import time
import logging

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@app.route('/ingest', methods=['POST'])
def ingest_endpoint():
    """
    Synchronous blocking endpoint - simulates child_process pipe behavior
    BLOCKS event loop while waiting for Python to finish
    """
    start_time = time.time()
    
    try:
        # Get uploaded file
        if 'file' not in request.files:
            return jsonify({"error": "No file provided"}), 400
        
        file = request.files['file']
        csv_path = f"data/upload_{int(time.time())}.csv"
        file.save(csv_path)
        
        # Call Python subprocess - BLOCKING OPERATION
        # Simulates Node.js child_process.spawn with pipe
        logger.info("Calling Python ingestor (BLOCKING)...")
        
        result = subprocess.run(
            ['python', 'src/ingestor.py', csv_path],
            capture_output=True,
            text=True,
            timeout=120  # Long timeout due to slow processing
        )
        
        if result.returncode != 0:
            logger.error(f"Python process failed: {result.stderr}")
            return jsonify({
                "status": "failed",
                "error": result.stderr,
                "latency_ms": (time.time() - start_time) * 1000
            }), 500
        
        # Parse result
        try:
            metrics = json.loads(result.stdout) if result.stdout else {}
        except json.JSONDecodeError:
            metrics = {"raw_output": result.stdout}
        
        latency = (time.time() - start_time) * 1000
        
        # During this entire time, event loop is BLOCKED
        logger.info(f"Request completed in {latency:.2f}ms (BLOCKED entire time)")
        
        return jsonify({
            "status": "success",
            "latency_ms": latency,
            "metrics": metrics,
            "event_loop_blocked": True
        }), 200
        
    except subprocess.TimeoutExpired:
        logger.error("Python process timeout")
        return jsonify({
            "status": "timeout",
            "latency_ms": (time.time() - start_time) * 1000
        }), 504
        
    except Exception as e:
        logger.error(f"Server error: {str(e)}")
        return jsonify({
            "status": "error",
            "error": str(e),
            "latency_ms": (time.time() - start_time) * 1000
        }), 500


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({"status": "healthy", "version": "baseline"}), 200


if __name__ == '__main__':
    logger.info("Starting Baseline Flask Server (Synchronous)")
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
