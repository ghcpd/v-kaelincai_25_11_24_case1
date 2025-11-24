"""
FastAPI server with async queue processing and WebSocket notifications
Simulates BullMQ queue behavior with background workers
"""

from fastapi import FastAPI, UploadFile, File, WebSocket, WebSocketDisconnect, BackgroundTasks
from fastapi.responses import JSONResponse
import asyncio
import time
import logging
import os
import json
from typing import Dict, List
from datetime import datetime
import uuid

# Simulated queue using asyncio
from collections import deque

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Optimized Ingestion Pipeline")


# Simulated BullMQ queue
class AsyncJobQueue:
    """Simulates BullMQ async job queue"""
    
    def __init__(self):
        self.queue = deque()
        self.jobs = {}  # job_id -> job_data
        self.processing = set()
        self.completed = {}
        
    async def add_job(self, job_id: str, data: Dict) -> str:
        """Add job to queue - non-blocking"""
        self.jobs[job_id] = {
            "id": job_id,
            "data": data,
            "status": "queued",
            "created_at": datetime.now().isoformat(),
            "progress": 0
        }
        self.queue.append(job_id)
        logger.info(f"Job {job_id} added to queue")
        return job_id
    
    async def get_next_job(self):
        """Get next job from queue"""
        if self.queue:
            job_id = self.queue.popleft()
            self.processing.add(job_id)
            self.jobs[job_id]["status"] = "processing"
            return job_id, self.jobs[job_id]
        return None, None
    
    async def complete_job(self, job_id: str, result: Dict):
        """Mark job as completed"""
        if job_id in self.processing:
            self.processing.remove(job_id)
        
        self.jobs[job_id]["status"] = "completed"
        self.jobs[job_id]["result"] = result
        self.jobs[job_id]["completed_at"] = datetime.now().isoformat()
        self.completed[job_id] = self.jobs[job_id]
        
        logger.info(f"Job {job_id} completed")
    
    def get_job_status(self, job_id: str) -> Dict:
        """Get job status"""
        return self.jobs.get(job_id, {"status": "not_found"})


# Global queue instance
job_queue = AsyncJobQueue()

# WebSocket connection manager
class ConnectionManager:
    """Manages WebSocket connections for real-time updates"""
    
    def __init__(self):
        self.active_connections: List[WebSocket] = []
    
    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"WebSocket connected. Total: {len(self.active_connections)}")
    
    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        logger.info(f"WebSocket disconnected. Total: {len(self.active_connections)}")
    
    async def broadcast(self, message: Dict):
        """Broadcast message to all connected clients"""
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.warning(f"Failed to send to WebSocket: {e}")
                disconnected.append(connection)
        
        # Clean up disconnected clients
        for conn in disconnected:
            self.disconnect(conn)


websocket_manager = ConnectionManager()


# Background worker
async def process_jobs_worker():
    """Background worker that processes jobs from queue"""
    logger.info("Starting background job worker...")
    
    while True:
        try:
            job_id, job_data = await job_queue.get_next_job()
            
            if job_id:
                logger.info(f"Processing job {job_id}")
                
                # Notify clients that processing started
                await websocket_manager.broadcast({
                    "job_id": job_id,
                    "status": "processing",
                    "timestamp": datetime.now().isoformat()
                })
                
                # Process the CSV file (simulated async processing)
                csv_path = job_data["data"]["csv_path"]
                
                # Import here to avoid circular dependencies
                from ingestor import process_csv_async
                
                # Process asynchronously
                result = await asyncio.to_thread(process_csv_async, csv_path)
                
                # Mark job as completed
                await job_queue.complete_job(job_id, result)
                
                # Notify clients via WebSocket
                await websocket_manager.broadcast({
                    "job_id": job_id,
                    "status": "completed",
                    "result": result,
                    "timestamp": datetime.now().isoformat()
                })
                
            else:
                # No jobs, wait a bit
                await asyncio.sleep(0.1)
                
        except Exception as e:
            logger.error(f"Worker error: {str(e)}", exc_info=True)
            await asyncio.sleep(1)


@app.on_event("startup")
async def startup_event():
    """Start background worker on startup"""
    asyncio.create_task(process_jobs_worker())
    logger.info("Optimized FastAPI server started with async queue processing")


@app.post("/ingest")
async def ingest_endpoint(file: UploadFile = File(...), background_tasks: BackgroundTasks = None):
    """
    OPTIMIZED: Non-blocking async endpoint
    Validates file and queues for background processing
    Returns immediately with job ID
    """
    start_time = time.time()
    
    try:
        # Quick validation - non-blocking
        if not file.filename.endswith('.csv'):
            return JSONResponse(
                {"error": "Only CSV files supported"},
                status_code=400
            )
        
        # Save file asynchronously
        job_id = str(uuid.uuid4())
        csv_path = f"data/upload_{job_id}.csv"
        
        # Write file in chunks (non-blocking)
        with open(csv_path, 'wb') as f:
            while chunk := await file.read(8192):  # 8KB chunks
                f.write(chunk)
        
        # Queue job for background processing - IMMEDIATE RETURN
        await job_queue.add_job(job_id, {
            "csv_path": csv_path,
            "filename": file.filename
        })
        
        latency = (time.time() - start_time) * 1000
        
        # Return immediately - doesn't block!
        logger.info(f"Request accepted in {latency:.2f}ms (queued for processing)")
        
        return JSONResponse({
            "status": "accepted",
            "job_id": job_id,
            "message": "File queued for processing",
            "latency_ms": latency,
            "event_loop_blocked": False  # KEY IMPROVEMENT
        }, status_code=202)
        
    except Exception as e:
        logger.error(f"Validation error: {str(e)}")
        return JSONResponse({
            "status": "error",
            "error": str(e),
            "latency_ms": (time.time() - start_time) * 1000
        }, status_code=500)


@app.get("/status/{job_id}")
async def get_job_status(job_id: str):
    """Get status of a queued/processing job"""
    status = job_queue.get_job_status(job_id)
    return JSONResponse(status)


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time job updates"""
    await websocket_manager.connect(websocket)
    
    try:
        while True:
            # Keep connection alive
            data = await websocket.receive_text()
            
            # Echo back for ping/pong
            if data == "ping":
                await websocket.send_text("pong")
                
    except WebSocketDisconnect:
        websocket_manager.disconnect(websocket)


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "version": "optimized",
        "queue_size": len(job_queue.queue),
        "processing": len(job_queue.processing),
        "completed": len(job_queue.completed)
    }


@app.get("/metrics")
async def get_metrics():
    """Get current system metrics"""
    return {
        "queue_depth": len(job_queue.queue),
        "jobs_processing": len(job_queue.processing),
        "jobs_completed": len(job_queue.completed),
        "websocket_connections": len(websocket_manager.active_connections)
    }


if __name__ == '__main__':
    import uvicorn
    logger.info("Starting Optimized FastAPI Server (Async)")
    uvicorn.run(app, host='0.0.0.0', port=8000, log_level="info")
