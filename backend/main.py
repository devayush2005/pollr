from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os

from backend.middleware.cors import add_cors
from backend.routers import auth, polls, votes

app = FastAPI(
    title="Pollr API",
    description="REST API for creating polls, casting votes, and viewing real-time results.",
    version="1.0.0",
)

add_cors(app)

# Routers
app.include_router(auth.router)
app.include_router(polls.router)
app.include_router(votes.router)

# Serve frontend static files
static_dir = os.path.join(os.path.dirname(__file__), "..", "frontend", "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/", include_in_schema=False)
def serve_index():
    index = os.path.join(os.path.dirname(__file__), "..", "frontend", "templates", "index.html")
    return FileResponse(index)


@app.get("/health")
def health():
    return {"status": "ok"}
