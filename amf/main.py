import logging
from fastapi import FastAPI, Request
from pydantic import BaseModel

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("AMF-Service")

app = FastAPI(title="5G AMF Service")


@app.middleware("http")
async def log_signaling_messages(request: Request, call_next):
    logger.info(f"Incoming signaling message: {request.method} {request.url.path}")
    response = await call_next(request)
    return response


class RegisterRequest(BaseModel):
    imsi: str
    auth_token: str
    serving_network: str


class RegisterResponse(BaseModel):
    status: str
    imsi: str
    guti: str
    message: str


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