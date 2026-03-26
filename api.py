"""
FastAPI Backend for Agentic Green Cloud Optimizer Demo

Provides REST API endpoints for the optimization agent and dashboard.
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import List, Dict, Any
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import uvicorn

from agentic_green_optimizer.agent import Agent

# Prevent overlapping cycles from running concurrently
cycle_lock = asyncio.Lock()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Agentic Green Cloud Optimizer API", version="1.0.0")

# Global agent instance
agent = Agent(simulation=True)

# In-memory storage for demo
metrics_history = []
actions_history = []
logs_history = []

# Initialize with at least one sample action to show data is flowing
def _initialize_demo_data():
    """Initialize with sample data for demo."""
    global actions_history
    actions_history.append({
        "timestamp": datetime.utcnow().isoformat(),
        "action_type": "initial_optimization",
        "target": "demo-infrastructure",
        "reason": "System initialized - awaiting first optimization cycle",
        "expected_savings": 25.0,
        "risk_level": "low",
        "status": "pending"
    })

class MetricsResponse(BaseModel):
    timestamp: str
    cpu_utilization: float
    gpu_utilization: float
    memory_usage: float
    network_io: float
    cost_per_hour: float
    energy_consumption: float
    carbon_emissions: float

class ActionResponse(BaseModel):
    timestamp: str
    action_type: str
    target: str
    reason: str
    expected_savings: float
    risk_level: str
    status: str

class LogEntry(BaseModel):
    timestamp: str
    level: str
    message: str
    action_id: str = None

@app.get("/")
async def root():
    """Root endpoint."""
    return {"message": "Agentic Green Cloud Optimizer API", "version": "1.0.0"}

@app.get("/metrics", response_model=List[MetricsResponse])
async def get_metrics(limit: int = 100):
    """Get recent metrics history."""
    return metrics_history[-limit:] if metrics_history else []

@app.get("/metrics/latest")
async def get_latest_metrics():
    """Get the most recent metrics."""
    if not metrics_history:
        # Generate initial metrics
        await run_agent_cycle()
    return metrics_history[-1] if metrics_history else {}

@app.get("/actions", response_model=List[ActionResponse])
async def get_actions(limit: int = 50):
    """Get recent actions history."""
    return actions_history[-limit:] if actions_history else []

@app.get("/logs", response_model=List[LogEntry])
async def get_logs(limit: int = 100):
    """Get recent audit logs."""
    return logs_history[-limit:] if logs_history else []

@app.post("/cycle")
async def run_agent_cycle():
    """Manually trigger an agent optimization cycle."""
    if cycle_lock.locked():
        raise HTTPException(status_code=409, detail="Optimization cycle already running")

    async with cycle_lock:
        try:
            # Run agent cycle (it's already async)
            await agent.run_cycle()

            # Collect latest data
            observations = agent.observer.observe()

            # Store metrics
            metrics = {
                "timestamp": observations.get("timestamp", datetime.utcnow().isoformat()),
                "cpu_utilization": observations.get("metrics", {}).get("cpu_util", {}).get("average", 0),
                "gpu_utilization": 0.0,  # Add GPU metrics
                "memory_usage": 65.0,  # Synthetic
                "network_io": 150.0,   # Synthetic
                "cost_per_hour": sum(observations.get("costs", {}).values()) / 24 if observations.get("costs") else 0,
                "energy_consumption": 2.5,  # kWh
                "carbon_emissions": observations.get("carbon", {}).get("estimated_co2_kg", 0)
            }
            metrics_history.append(metrics)

            # Store actions (simplified)
            if hasattr(agent, 'last_actions_taken') and agent.last_actions_taken:
                for action_result in agent.last_actions_taken:
                    action_data = {
                        "timestamp": datetime.utcnow().isoformat(),
                        "action_type": action_result.get("action", {}).get("type", "unknown"),
                        "target": action_result.get("action", {}).get("target", "unknown"),
                        "reason": action_result.get("action", {}).get("reason", "Optimization"),
                        "expected_savings": action_result.get("action", {}).get("expected_savings", 0),
                        "risk_level": action_result.get("action", {}).get("risk", "low"),
                        "status": action_result.get("status", "completed")
                    }
                    actions_history.append(action_data)

            # Add log entry
            log_entry = {
                "timestamp": datetime.utcnow().isoformat(),
                "level": "INFO",
                "message": "Agent optimization cycle completed",
                "action_id": f"cycle_{len(metrics_history)}"
            }
            logs_history.append(log_entry)

            return {
                "status": "success",
                "message": "Cycle completed",
                "dashboard": {
                    "metrics": metrics_history[-20:],
                    "actions": actions_history[-10:],
                    "logs": logs_history[-20:],
                    "summary": {
                        "total_cycles": len(metrics_history),
                        "total_actions": len(actions_history),
                        "total_savings": sum(a.get("expected_savings", 0) for a in actions_history),
                        "avg_cpu": sum(m.get("cpu_utilization", 0) for m in metrics_history) / len(metrics_history) if metrics_history else 0
                    }
                }
            }

        except Exception as e:
            logger.error(f"Error in agent cycle: {e}")
            raise HTTPException(status_code=500, detail=str(e))

@app.get("/stream/metrics")
async def stream_metrics():
    """Server-sent events for real-time metrics streaming."""
    async def event_generator():
        while True:
            if metrics_history:
                data = json.dumps(metrics_history[-1])
                yield f"data: {data}\n\n"
            await asyncio.sleep(5)  # Update every 5 seconds

    return StreamingResponse(event_generator(), media_type="text/event-stream")

@app.get("/stream/actions")
async def stream_actions():
    """Server-sent events for real-time actions streaming."""
    async def event_generator():
        last_count = 0
        while True:
            if len(actions_history) > last_count:
                new_actions = actions_history[last_count:]
                data = json.dumps(new_actions)
                yield f"data: {data}\n\n"
                last_count = len(actions_history)
            await asyncio.sleep(2)

    return StreamingResponse(event_generator(), media_type="text/event-stream")

@app.get("/dashboard/data")
async def get_dashboard_data():
    """Get all data needed for dashboard in one request."""
    return {
        "metrics": metrics_history[-20:] if metrics_history else [],
        "actions": actions_history[-10:] if actions_history else [],
        "logs": logs_history[-20:] if logs_history else [],
        "summary": {
            "total_cycles": len(metrics_history),
            "total_actions": len(actions_history),
            "total_savings": sum(a.get("expected_savings", 0) for a in actions_history),
            "avg_cpu": sum(m.get("cpu_utilization", 0) for m in metrics_history) / len(metrics_history) if metrics_history else 0
        }
    }

if __name__ == "__main__":
    # Initialize with demo data
    _initialize_demo_data()
    # Run initial cycle
    asyncio.run(run_agent_cycle())
    uvicorn.run(app, host="0.0.0.0", port=8000)