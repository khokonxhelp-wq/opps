"""OppsVlog REST API, dashboard, and remote MCP Streamable HTTP server."""
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlparse
import os

from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from mcp.server.transport_security import TransportSecuritySettings

from jobs import BASE_DIR, OUTPUT_DIR, JOBS, VideoRequest, make_job, process_job
from mcp_server import mcp


def build_transport_security() -> TransportSecuritySettings:
    """Build the MCP Host/Origin allowlist from the configured public URL."""
    public_url = os.getenv("PUBLIC_BASE_URL", "https://mcp-oppsvblog.onrender.com").strip()
    parsed = urlparse(public_url)
    hostname = parsed.hostname or "mcp-oppsvblog.onrender.com"
    origin = f"{parsed.scheme or 'https'}://{hostname}"
    return TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=[hostname, f"{hostname}:*"],
        allowed_origins=[origin],
    )


# Build the Streamable HTTP ASGI app through FastMCP's underlying low-level
# Server. In MCP SDK 1.30.0, the FastMCP wrapper's streamable_http_app()
# does not accept transport_security, while the underlying Server method does.
# Keep the options explicit so stateless JSON responses remain enabled.
mcp_http_app = mcp._mcp_server.streamable_http_app(
    json_response=True,
    stateless_http=True,
    transport_security=build_transport_security(),
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # The MCP session manager must run for the lifetime of the ASGI application.
    async with mcp.session_manager.run():
        yield


app = FastAPI(
    title="OppsVlog MCP Server",
    version="1.3.0",
    description="Remote MCP tools and video generation API for OppsVlog",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Mcp-Session-Id"],
)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "OppsVlog MCP Server", "version": app.version}


@app.get("/api/config")
async def config():
    base = os.getenv("PUBLIC_BASE_URL", "https://mcp-oppsvblog.onrender.com").rstrip("/")
    return {
        "service": "OppsVlog",
        "mcp_endpoint": f"{base}/mcp",
        "health_endpoint": f"{base}/health",
        "transport": "Streamable HTTP",
    }


@app.post("/api/video/jobs", status_code=202)
async def create_video(payload: VideoRequest, background_tasks: BackgroundTasks):
    job_id = make_job(payload)
    background_tasks.add_task(process_job, job_id)
    return {"job_id": job_id, "status": "queued", "status_url": f"/api/video/jobs/{job_id}"}


@app.get("/api/video/jobs/{job_id}")
async def get_video_job(job_id: str):
    if job_id not in JOBS:
        raise HTTPException(status_code=404, detail="Job not found")
    return JOBS[job_id]


@app.get("/outputs/{filename}")
async def download_video(filename: str):
    if Path(filename).name != filename or not filename.endswith(".mp4"):
        raise HTTPException(status_code=404, detail="Video not found")
    path = OUTPUT_DIR / filename
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Video not found")
    return FileResponse(path, media_type="video/mp4", filename=filename)


@app.get("/")
async def dashboard():
    return FileResponse(BASE_DIR / "index.html")


@app.get("/static/style.css")
async def dashboard_css():
    return FileResponse(BASE_DIR / "style.css", media_type="text/css")


@app.get("/static/app.js")
async def dashboard_js():
    return FileResponse(BASE_DIR / "app.js", media_type="application/javascript")


# Keep the MCP mount last so it cannot shadow the REST/dashboard routes.
# The MCP app serves its own /mcp route when mounted at the root path.
app.mount("/", mcp_http_app)
