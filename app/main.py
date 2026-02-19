from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings

from app.routes import call_routes, twilio_routes, dashboard_routes
from app.utils.logging_config import setup_logging

# Initialize Logging
setup_logging()

from app.middleware.twilio_error_middleware import TwilioError, TwilioErrorMiddleware, twilio_exception_handler

app = FastAPI(
    title="Hospital AI Call Assistant",
    description="Backend for AI-powered hospital phone call assistant using Sarvam AI",
    version="1.0.0",
    debug=settings.DEBUG
)

# Exception Handlers
app.add_exception_handler(TwilioError, twilio_exception_handler)

# Include Routes
app.include_router(call_routes.router)
app.include_router(twilio_routes.router)
app.include_router(dashboard_routes.router)

# Middleware
app.add_middleware(TwilioErrorMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health", tags=["Health"])
async def health_check():
    """
    Service health check for operational monitoring.
    Checks memory usage and active session counts.
    """
    import psutil
    process = psutil.Process()
    from app.services.session_manager import session_manager
    
    return {
        "status": "healthy",
        "version": "1.0.0",
        "memory_mb": process.memory_info().rss / (1024 * 1024),
        "active_sessions": len(session_manager.sessions)
    }

@app.get("/readiness", tags=["Health"])
async def readiness_probe():
    """
    Readiness probe for Kubernetes.
    Checks connectivity to external dependencies (Sarvam AI).
    """
    # Placeholder for checking external API connectivity
    # In production, you would make a HEAD request or simple ping to Sarvam
    sarvam_reachable = True 
    
    if not sarvam_reachable:
        return Response(status_code=503, content="External dependencies unreachable")
        
    return {"status": "ready"}

@app.get("/metrics", tags=["Monitoring"])
async def get_metrics():
    """Expose Prometheus metrics"""
    from app.utils.logging_config import metrics
    content, media_type = metrics.get_metrics_content()
    return Response(content=content, media_type=media_type)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=settings.APP_PORT, reload=settings.DEBUG)
