import logging
import os
from ipaddress import IPv4Address

import httpx
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, ValidationError

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("AMF-Service")
# HTTPX logs the full query string, including the SIM key, at INFO.
logging.getLogger("httpx").setLevel(logging.WARNING)

AUSF_URL = os.getenv("AUSF_URL", "http://ausf:8000").rstrip("/")
SMF_URL = os.getenv("SMF_URL", "http://smf:8000").rstrip("/")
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


class CreateSessionResponse(BaseModel):
    session_id: int
    ue_ip: IPv4Address
    status: str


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


@app.post("/create-session")
async def create_session(ue: CreateSessionRequest) -> CreateSessionResponse:
    if ue.imsi not in REGISTERED_UES:
        raise HTTPException(status_code=401, detail="UE is not registered")

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                f"{SMF_URL}/setup-pdu-session", json={"imsi": ue.imsi}
            )
    except httpx.RequestError as exc:
        raise HTTPException(status_code=503, detail="SMF unavailable") from exc

    if response.status_code == 503:
        raise HTTPException(status_code=503, detail="PDU session unavailable")
    if response.status_code != 200:
        raise HTTPException(status_code=502, detail="SMF failed to create session")

    try:
        return CreateSessionResponse.model_validate_json(response.content)
    except ValidationError as exc:
        raise HTTPException(status_code=502, detail="Invalid SMF response") from exc
