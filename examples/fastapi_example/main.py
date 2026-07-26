"""FastAPI integration: capture a debug report on unhandled exceptions and
expose an authenticated /debug endpoint for on-demand snapshots.

Run with:
    pip install fastapi uvicorn
    uvicorn examples.fastapi_example.main:app --reload

Then visit http://127.0.0.1:8000/boom to trigger a captured exception, or
POST /debug to get an on-demand snapshot (guard this behind auth/an internal
network in real deployments -- it exposes environment variables, albeit
masked, and process info).
"""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from debugx import capture

app = FastAPI()


@app.exception_handler(Exception)
async def debugx_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    result = capture(
        exception=exc,
        output=["json"],
        output_directory="./crash_reports",
        extra={"path": request.url.path},
    )
    return JSONResponse(
        status_code=500,
        content={"error": "internal_server_error", "report": str(result.files["json"])},
    )


@app.get("/boom")
async def boom() -> None:
    raise RuntimeError("simulated failure for the debugx FastAPI example")


@app.post("/debug")
async def debug_snapshot() -> dict:
    """On-demand snapshot endpoint. Protect this in production."""
    result = capture(output=["json"], output_directory="./on_demand_reports")
    return result.snapshot.summary
