from contextlib import asynccontextmanager
from threading import BoundedSemaphore

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .analysis import export_csv
from .engine import as_geojson, execute
from .etl import snapshot
from .planner import LocalPlanner, Planner, Question
from .sources import ROOT


def create_app(load=snapshot, planner: Planner | None = None):
    if planner is None:
        planner = LocalPlanner()
    slots = BoundedSemaphore(2)

    @asynccontextmanager
    async def lifespan(app):
        app.state.frames, app.state.manifest = load()
        app.state.layers = {key: as_geojson(frame) for key, frame in app.state.frames.items()}
        yield

    app = FastAPI(lifespan=lifespan)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"])

    @app.middleware("http")
    async def bound(request: Request, call_next):
        if request.method == "POST":
            size = request.headers.get("content-length", "")
            if (not size.isdecimal() or len(size) > 5 or int(size) > 4096
                    or "transfer-encoding" in request.headers):
                return JSONResponse({"detail": "Request exceeds limit."}, status_code=413)
            if request.headers.get("content-type", "").split(";")[0] != "application/json":
                return JSONResponse({"detail": "Send JSON."}, status_code=415)
        return await call_next(request)

    @app.get("/api/catalog")
    def catalog():
        return {"manifest": app.state.manifest, "layers": app.state.layers}

    @app.post("/api/query")
    def query(question: Question):
        if not slots.acquire(blocking=False):
            raise HTTPException(429, "Busy. Retry shortly.")
        try:
            return execute(planner.plan(question), app.state.frames, app.state.manifest["snapshot"])
        except ValidationError as exc:
            raise HTTPException(422, "Use a radius above 0 and up to 10 mi, or 1–20 sites.") from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        finally:
            slots.release()

    @app.post("/api/csv")
    def csv_download(question: Question):
        data = query(question)
        return Response(export_csv(data["results"]["features"]), media_type="text/csv")

    dist = ROOT / "frontend" / "dist"
    if dist.is_dir():
        app.mount("/", StaticFiles(directory=dist, html=True), name="web")
    return app


app = create_app()
