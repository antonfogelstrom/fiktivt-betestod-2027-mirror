"""Fiktivt betesstöd 2027 API.

Infrastructure smoke test for now: implements the contract in
fiktivt-betestod-2027-openapi/openapi.yaml (spec first).
"""

import os
from typing import Literal

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Local dev (Expo web, any port) by default; render.yaml sets the deployed frontend's origin.
DEFAULT_CORS_ALLOW_ORIGIN_REGEX = r"http://(localhost|127\.0\.0\.1):\d+"

app = FastAPI(title="Fiktivt betesstöd 2027 API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=os.environ.get("CORS_ALLOW_ORIGIN_REGEX", DEFAULT_CORS_ALLOW_ORIGIN_REGEX),
    allow_methods=["GET"],
)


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
