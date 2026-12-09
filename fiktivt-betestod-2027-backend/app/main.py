"""Fiktivt betesstöd 2027 API. Everything is fictional.

Implements the contract in fiktivt-betestod-2027-openapi/openapi.yaml (spec first;
plan/spec/09-api.md). At startup it loads the input data and decides every application
with the engine (app/store.py); POST /berakna decides one application on its own.
"""

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.api_models import (
    AnsokanDetalj, BerakningRequest, BerakningResponse, BeslutLista, BeslutRad, ErrorDetail, Lan, Statistik,
)
from app.engine import BeslutTyp, berakna_stod, utbetalning
from app.store import Store, build_store, get_store

# Local dev (Expo web, any port) by default; render.yaml sets the deployed frontend's origin.
DEFAULT_CORS_ALLOW_ORIGIN_REGEX = r"http://(localhost|127\.0\.0\.1):\d+"


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # If this fails, the process stops, so Render shows a failed deploy.
    app.state.store = build_store()
    yield


app = FastAPI(title="Fiktivt betesstöd 2027 API", version="0.2.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=os.environ.get("CORS_ALLOW_ORIGIN_REGEX", DEFAULT_CORS_ALLOW_ORIGIN_REGEX),
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

StoreDep = Annotated[Store, Depends(get_store)]


class HealthResponse(BaseModel):
    status: Literal["ok"]


class HelloResponse(BaseModel):
    message: str


@app.get("/health", operation_id="health")
def health() -> HealthResponse:
    return HealthResponse(status="ok")


@app.get("/hello", operation_id="hello")
def hello() -> HelloResponse:
    return HelloResponse(message="hello betestod")


@app.post("/berakna", operation_id="berakna")
def berakna(request: BerakningRequest) -> BerakningResponse:
    b = berakna_stod(*request.till_motorn())
    return BerakningResponse.fran(b, utbetalning(b))


@app.get("/beslut", operation_id="listBeslut")
def list_beslut(
    store: StoreDep,
    beslut: BeslutTyp | None = None,
    lan: Lan | None = None,
    orsak: str | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> BeslutLista:
    total, rows = store.lista(beslut, lan, orsak, limit, offset)
    return BeslutLista(total=total, limit=limit, offset=offset, items=[BeslutRad.fran(v) for v in rows])


@app.get("/ansokan/{ansokan_id}", operation_id="getAnsokan", responses={404: {"model": ErrorDetail}})
def get_ansokan(ansokan_id: str, store: StoreDep) -> AnsokanDetalj:
    vy = store.per_id.get(ansokan_id)
    if vy is None:
        raise HTTPException(status_code=404, detail="ansokan not found")
    return AnsokanDetalj.fran(vy)


@app.get("/statistik", operation_id="getStatistik")
def get_statistik(store: StoreDep) -> Statistik:
    return Statistik.model_validate(store.statistik)
