# OppsVlog MCP Server — Final deployment package

This package provides:
- FastAPI dashboard and REST API
- Remote MCP Streamable HTTP endpoint at `/mcp`
- MCP tools: `create_video_plan` and `create_video_job`
- Basic 9:16 storyboard MP4 export using Pillow and FFmpeg

**Important scope note:** the renderer creates designed storyboard/title-card videos. It does not create original AI-generated footage, narration, or music.

## Render deployment

1. Upload/extract every file in this ZIP directly into the GitHub repository root (not inside an extra nested folder).
2. In Render, use a **Python 3** Web Service or Blueprint connected to this repository.
3. If using an existing Render service, open **Environment** and set `PYTHON_VERSION` to exactly `3.14.10`. If an old value exists, replace it. This dashboard value takes precedence over `.python-version`.
4. Set `PUBLIC_BASE_URL` to the exact public HTTPS URL of this Render service. The default in this package is `https://mcp-oppsvblog.onrender.com`; change it if your service URL differs.
5. Use build command: `pip install --no-cache-dir -r requirements.txt`
6. Use start command: `python -m uvicorn main:app --host 0.0.0.0 --port $PORT --proxy-headers`
7. Deploy using **Clear build cache & deploy** after updating the repository and Environment settings.
8. Verify `https://YOUR-SERVICE.onrender.com/health`, then open `/` for the dashboard.
9. MCP endpoint: `https://YOUR-SERVICE.onrender.com/mcp`.

## Important Render setting

The Python version shown in deployment logs must be `3.14.10`. If logs still show `3.14.10`, the service-level `PYTHON_VERSION` setting is overriding repository configuration, or Render is deploying a different root directory/branch/commit. Fix that before troubleshooting application code.

## Local run

Requires Python 3.14.10 and FFmpeg:

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

## Limitations

- Jobs are stored in memory and reset when the service restarts.
- Render's local filesystem may be ephemeral; use object storage for persistent output.
- This starter does not include OAuth, user accounts, a durable queue, or per-user authorization. Add those before exposing paid or private workflows publicly.
- Never commit API keys or secrets to GitHub.


## v7 compatibility correction

The MCP SDK is pinned to 1.30.0. The application creates the Streamable HTTP
ASGI app using the underlying low-level Server method because the FastMCP
wrapper method in this SDK does not accept `transport_security`. The low-level
method receives the host/origin allowlist, `json_response=True`, and
`stateless_http=True`.
