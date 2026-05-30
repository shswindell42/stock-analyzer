import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from app.database import init_db
from app.scheduler import scheduler
from app.api import router

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup Events
    print("Starting stock portfolio analyzer backend...")
    
    # 1. Initialize SQLite Database tables
    init_db()
    print("SQLite database initialized successfully.")
    
    # 2. Start background scheduler job
    await scheduler.start()
    print("Background scheduler started successfully.")
    
    yield
    
    # Shutdown Events
    print("Shutting down stock portfolio analyzer backend...")
    await scheduler.stop()
    print("Background scheduler stopped successfully.")

# Create FastAPI application
app = FastAPI(
    title="Stock Portfolio Analyzer",
    description="REST API and background analysis job for stock portfolio technical signals",
    version="1.0.0",
    lifespan=lifespan
)

# 1. Register API Router
app.include_router(router)

# 2. Setup Static Files Serving
# Ensure app/static directory exists
static_dir = os.path.join(os.path.dirname(__file__), "app", "static")
os.makedirs(static_dir, exist_ok=True)
os.makedirs(os.path.join(static_dir, "css"), exist_ok=True)
os.makedirs(os.path.join(static_dir, "js"), exist_ok=True)

# Mount the static files at the root of the app
app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    # Start the server on host 127.0.0.1 and port 8000
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
