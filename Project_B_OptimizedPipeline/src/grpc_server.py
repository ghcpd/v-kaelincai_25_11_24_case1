"""
gRPC server for streaming CSV ingestion
Demonstrates connection reuse and lower serialization overhead
"""

import grpc
from concurrent import futures
import time
import logging
import sys
import os

# Add generated proto files to path
sys.path.insert(0, os.path.dirname(__file__))

try:
    import ingestion_pb2
    import ingestion_pb2_grpc
except ImportError:
    logging.warning("gRPC proto files not generated yet. Run setup.sh first.")
    ingestion_pb2 = None
    ingestion_pb2_grpc = None

from ingestor import OptimizedIngestor

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class IngestionServicer:
    """gRPC service implementation for CSV ingestion"""
    
    def __init__(self):
        self.ingestor = OptimizedIngestor()
        self.active_jobs = {}
    
    def IngestCSV(self, request_iterator, context):
        """
        Stream CSV chunks via gRPC
        Demonstrates reusable connection and efficient serialization
        """
        if not ingestion_pb2:
            raise NotImplementedError("gRPC not initialized")
        
        start_time = time.time()
        job_id = None
        chunks = []
        
        try:
            # Collect streaming chunks
            for chunk in request_iterator:
                if not job_id:
                    job_id = chunk.job_id
                    logger.info(f"Starting gRPC stream for job {job_id}")
                
                chunks.append(chunk.data)
                
                if chunk.is_last:
                    logger.info(f"Received last chunk for job {job_id}")
                    break
            
            # Process chunks using optimized ingestor
            chunk_iterator = (c for c in chunks)
            result = self.ingestor.ingest_csv_chunks(chunk_iterator)
            
            processing_time = (time.time() - start_time) * 1000
            
            # Return response
            return ingestion_pb2.IngestionResponse(
                job_id=job_id,
                status=result.get("status", "unknown"),
                rows_processed=result.get("total_rows", 0),
                processing_time_ms=processing_time,
                error=result.get("error", "")
            )
            
        except Exception as e:
            logger.error(f"gRPC ingestion failed: {str(e)}")
            return ingestion_pb2.IngestionResponse(
                job_id=job_id or "unknown",
                status="failed",
                rows_processed=0,
                processing_time_ms=(time.time() - start_time) * 1000,
                error=str(e)
            )
    
    def GetStatus(self, request, context):
        """Get status of a job"""
        if not ingestion_pb2:
            raise NotImplementedError("gRPC not initialized")
        
        job_id = request.job_id
        job_data = self.active_jobs.get(job_id, {})
        
        return ingestion_pb2.StatusResponse(
            job_id=job_id,
            status=job_data.get("status", "not_found"),
            progress_percent=job_data.get("progress", 0),
            message=job_data.get("message", "")
        )


def serve(port: int = 50051):
    """Start gRPC server"""
    if not ingestion_pb2_grpc:
        logger.error("gRPC proto files not available. Run setup.sh to generate.")
        return
    
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    
    servicer = IngestionServicer()
    ingestion_pb2_grpc.add_IngestionServiceServicer_to_server(servicer, server)
    
    server.add_insecure_port(f'[::]:{port}')
    server.start()
    
    logger.info(f"gRPC server started on port {port}")
    
    try:
        server.wait_for_termination()
    except KeyboardInterrupt:
        logger.info("Shutting down gRPC server...")
        server.stop(0)


if __name__ == '__main__':
    serve()
