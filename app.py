"""
EMR to DHIS2 ETL Pipeline via FHIR Mapping
Converts patient-level EMR events into program indicators for DHIS2
"""

import os
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import asyncio
import schedule
import time
from threading import Thread

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import uvicorn

from etl_pipeline import ETLPipeline
from models import EMRPatient, DHIS2DataValue, FHIRMapping
from database import DatabaseManager
from fhir_mapper import FHIRMapper
from dhis2_client import DHIS2Client

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/etl.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="EMR to DHIS2 ETL Pipeline",
    description="Convert patient-level EMR events into program indicators for DHIS2 via FHIR mapping",
    version="1.0.0"
)

# Initialize components
db_manager = DatabaseManager()
fhir_mapper = FHIRMapper()
dhis2_client = DHIS2Client()
etl_pipeline = ETLPipeline(db_manager, fhir_mapper, dhis2_client)

class ETLStatus(BaseModel):
    status: str
    last_run: Optional[datetime]
    records_processed: int
    errors: List[str]

class ETLRequest(BaseModel):
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    force_run: bool = False

@app.get("/", response_class=HTMLResponse)
async def root():
    """Main dashboard"""
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>EMR to DHIS2 ETL Pipeline</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; }
            .container { max-width: 800px; margin: 0 auto; }
            .status { padding: 20px; background: #f5f5f5; border-radius: 5px; margin: 20px 0; }
            .button { background: #007bff; color: white; padding: 10px 20px; border: none; border-radius: 5px; cursor: pointer; }
            .button:hover { background: #0056b3; }
            .logs { background: #f8f9fa; padding: 15px; border-radius: 5px; font-family: monospace; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>EMR to DHIS2 ETL Pipeline</h1>
            <p>Convert patient-level EMR events into program indicators for DHIS2 via FHIR mapping</p>
            
            <div class="status">
                <h3>System Status</h3>
                <p>ETL Pipeline: <span id="status">Loading...</span></p>
                <p>Last Run: <span id="lastRun">-</span></p>
                <p>Records Processed: <span id="records">-</span></p>
            </div>
            
            <div>
                <button class="button" onclick="runETL()">Run ETL Now</button>
                <button class="button" onclick="getStatus()">Refresh Status</button>
                <button class="button" onclick="viewLogs()">View Logs</button>
            </div>
            
            <div id="logs" class="logs" style="display: none;">
                <h3>Recent Logs</h3>
                <pre id="logContent"></pre>
            </div>
        </div>
        
        <script>
            async function runETL() {
                try {
                    const response = await fetch('/etl/run', { method: 'POST' });
                    const result = await response.json();
                    alert('ETL started: ' + result.message);
                    getStatus();
                } catch (error) {
                    alert('Error: ' + error.message);
                }
            }
            
            async function getStatus() {
                try {
                    const response = await fetch('/etl/status');
                    const status = await response.json();
                    document.getElementById('status').textContent = status.status;
                    document.getElementById('lastRun').textContent = status.last_run || '-';
                    document.getElementById('records').textContent = status.records_processed || 0;
                } catch (error) {
                    console.error('Error fetching status:', error);
                }
            }
            
            async function viewLogs() {
                try {
                    const response = await fetch('/etl/logs');
                    const logs = await response.text();
                    document.getElementById('logContent').textContent = logs;
                    document.getElementById('logs').style.display = 'block';
                } catch (error) {
                    alert('Error fetching logs: ' + error.message);
                }
            }
            
            // Load initial status
            getStatus();
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)

@app.get("/etl/status")
async def get_etl_status():
    """Get ETL pipeline status"""
    try:
        status = await etl_pipeline.get_status()
        return ETLStatus(**status)
    except Exception as e:
        logger.error(f"Error getting ETL status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/etl/run")
async def run_etl(request: ETLRequest, background_tasks: BackgroundTasks):
    """Run ETL pipeline"""
    try:
        background_tasks.add_task(
            etl_pipeline.run_etl,
            start_date=request.start_date,
            end_date=request.end_date,
            force_run=request.force_run
        )
        return {"message": "ETL pipeline started", "status": "running"}
    except Exception as e:
        logger.error(f"Error starting ETL: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/etl/logs")
async def get_etl_logs():
    """Get recent ETL logs"""
    try:
        with open('logs/etl.log', 'r') as f:
            logs = f.read()
        return logs
    except FileNotFoundError:
        return "No logs available"

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.now()}

def run_scheduler():
    """Run the ETL scheduler in a separate thread"""
    while True:
        schedule.run_pending()
        time.sleep(60)

if __name__ == "__main__":
    # Create logs directory
    os.makedirs('logs', exist_ok=True)
    
    # Schedule ETL to run daily at 2 AM
    schedule.every().day.at("02:00").do(etl_pipeline.run_etl)
    
    # Start scheduler in background thread
    scheduler_thread = Thread(target=run_scheduler, daemon=True)
    scheduler_thread.start()
    
    # Start the web server
    uvicorn.run(app, host="0.0.0.0", port=8000)