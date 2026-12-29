import logging
import os

import httpx
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("AMF-Service")
# HTTPX logs the full query string, including the SIM key, at INFO.
logging.getLogger("httpx").setLevel(logging.WARNING)

AUSF_URL = os.getenv("AUSF_URL", "http://ausf:8000").rstrip("/")
REGISTERED_UES: set[str] = set()

app = FastAPI(title="5G AMF Service")


@app.middleware("http")
async def log_signaling_messages(request: Request, call_next):
    logger.info(f"Incoming signaling message: {request.method} {request.url.path}")
    response = await call_next(request)
    return response


class RegisterRequest(BaseModel):
    imsi: str
    key: str


class RegisterResponse(BaseModel):
    status: str
    imsi: str


class CreateSessionRequest(BaseModel):
    imsi: str
    dnn: str
    sst: int


class CreateSessionResponse(BaseModel):
    status: str
    pdu_session_id: str
    imsi: str
    ue_ip: str
    dnn: str


@app.get("/")
def root():
    return {"service": "amf", "status": "ok"}


@app.get("/health")
def health_check():
    return {"status": "AMF is running"}


@app.post("/register")
async def register_ue(ue: RegisterRequest) -> RegisterResponse:
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(
                f"{AUSF_URL}/authenticate",
                params={"imsi": ue.imsi, "key": ue.key},
            )
    except httpx.RequestError as exc:
        raise HTTPException(status_code=503, detail="AUSF unavailable") from exc

    if response.status_code == 403:
        raise HTTPException(status_code=403, detail="SIM authentication failed")
    if response.status_code != 200:
        raise HTTPException(status_code=502, detail="Unexpected AUSF response")

    REGISTERED_UES.add(ue.imsi)
    return RegisterResponse(status="registered", imsi=ue.imsi)
