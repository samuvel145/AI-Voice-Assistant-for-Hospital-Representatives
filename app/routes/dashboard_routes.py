from fastapi import APIRouter, Request, WebSocket
from fastapi.responses import HTMLResponse
import pandas as pd
from datetime import datetime, timedelta
import random
from app.services.session_manager import session_manager

router = APIRouter(prefix="/dashboard", tags=["Operational Dashboard"])

@router.get("/metrics")
async def get_real_time_metrics():
    """Returns aggregated system metrics for the dashboard."""
    # Mock analytics logic - in production, this would query Prometheus or a SQL DB
    return {
        "active_calls": len(session_manager.sessions),
        "total_calls_today": 142 + random.randint(0, 10),
        "success_rate": 94.2,
        "avg_duration": "4m 12s",
        "intents": {
            "BOOKING": 65,
            "RESCHEDULE": 20,
            "CANCELLATION": 10,
            "OTHER": 5
        }
    }

@router.get("/appointments")
async def get_appointment_analytics():
    """Returns appointment trends and doctor utilization."""
    return {
        "daily_bookings": [12, 15, 8, 19, 22, 14, 11], # Last 7 days
        "cancellation_rate": 8.5,
        "peak_hours": ["10:00", "11:00", "15:00"],
        "doctor_utilization": {
            "Dr. Smith": 85,
            "Dr. Jones": 92,
            "Dr. Sarah": 78
        }
    }

@router.get("/", response_class=HTMLResponse)
async def serve_dashboard():
    """Serves the real-time analytics dashboard UI."""
    return """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <title>Sarah AI - Operational Dashboard</title>
        <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
        <style>
            body { font-family: 'Segoe UI', sans-serif; background: #f4f6f9; margin: 20px; color: #333; }
            .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 20px; }
            .card { background: white; padding: 20px; border-radius: 12px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }
            h1 { color: #2c3e50; }
            .metric-value { font-size: 2.5em; font-weight: bold; color: #3498db; }
        </style>
    </head>
    <body>
        <h1>Sarah - Hospital AI Operational Dashboard</h1>
        <div class="grid">
            <div class="card">
                <h3>Active Calls</h3>
                <div id="active-calls" class="metric-value">0</div>
                <p>Real-time concurrent sessions</p>
            </div>
            <div class="card">
                <h3>Success Rate</h3>
                <div id="success-rate" class="metric-value">94.2%</div>
                <p>Intent fulfillment rate</p>
            </div>
            <div class="card">
                <canvas id="intentChart"></canvas>
            </div>
        </div>
        <script>
            async function updateMetrics() {
                const res = await fetch('/dashboard/metrics');
                const data = await res.json();
                document.getElementById('active-calls').innerText = data.active_calls;
            }
            setInterval(updateMetrics, 5000);
            updateMetrics();

            // Simple Chart.js placeholder
            const ctx = document.getElementById('intentChart').getContext('2d');
            new Chart(ctx, {
                type: 'doughnut',
                data: {
                    labels: ['Booking', 'Reschedule', 'Cancel', 'Other'],
                    datasets: [{
                        data: [65, 20, 10, 5],
                        backgroundColor: ['#3498db', '#2ecc71', '#e67e22', '#95a5a6']
                    }]
                },
                options: { responsive: true, plugins: { title: { display: true, text: 'Intent Distribution' }}}
            });
        </script>
    </body>
    </html>
    """
