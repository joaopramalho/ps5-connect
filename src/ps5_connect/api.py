"""Private HTTP API. Run on loopback or a protected container network."""
import hmac
import os
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from .cloud import CloudClient
from .credentials import load_token
from .service import BusyError, Service
from .presence import PresenceReader


class LaunchRequest(BaseModel):
    duid: str = Field(min_length=1, max_length=256)
    title_id: str = Field(min_length=1, max_length=16)


def create_app(service=None, api_key=None):
    key = api_key or os.environ.get("PS5_CONNECT_API_KEY", "")
    if len(key) < 32:
        raise RuntimeError("Set PS5_CONNECT_API_KEY to at least 32 characters")

    @asynccontextmanager
    async def lifespan(app):
        worker = service
        if worker is None:
            from psnawp_api import PSNAWP
            token = os.environ.get("PSN_NPSSO") or load_token()
            if not token:
                raise RuntimeError("Run ps5_connect login first")
            account = PSNAWP(token)
            worker = Service(CloudClient(account.authenticator, cache_ttl=300))
        app.state.worker = worker
        app.state.presence = PresenceReader(account) if service is None else getattr(worker, 'presence', None)
        try:
            yield
        finally:
            worker.close()

    def authorize(authorization: str = Header(default="")):
        if not hmac.compare_digest(authorization.encode(), ("Bearer " + key).encode()):
            raise HTTPException(401, "Unauthorized")

    app = FastAPI(lifespan=lifespan, dependencies=[Depends(authorize)],
                  docs_url=None, redoc_url=None, openapi_url=None)

    def read(fn, *args):
        try:
            return app.state.worker.read(fn, *args)
        except BusyError:
            raise HTTPException(429, "Queue full") from None
        except Exception:
            raise HTTPException(502, "PSN request failed") from None

    @app.get("/health")
    def health():
        return {"status": "running"}

    @app.get("/consoles")
    def consoles():
        rows = read(app.state.worker.client.consoles)
        return [{"duid": row["duid"], "name": (row.get("device") or {}).get("name")} for row in rows]

    @app.get("/consoles/{duid}/games")
    def games(duid: str):
        return read(app.state.worker.client.games, duid)

    @app.get("/presence")
    def presence():
        reader = app.state.presence
        if reader is None:
            raise HTTPException(503, "Presence unavailable")
        return read(reader.get)

    @app.post("/launch", status_code=202)
    def launch(body: LaunchRequest):
        try:
            return app.state.worker.launch(body.duid, body.title_id)
        except BusyError:
            raise HTTPException(429, "Queue full") from None
        except ValueError:
            raise HTTPException(422, "Invalid title ID") from None

    @app.get("/operations/{key}")
    def operation(key: str):
        row = app.state.worker.status(key)
        if row is None:
            raise HTTPException(404, "Unknown operation")
        return row

    return app
