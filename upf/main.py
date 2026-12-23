import logging

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger("UPF-Service")

app = FastAPI(title="UPF Service")

# Stores active user IP addresses and their IMSI identifiers
ROUTING_TABLE = {}


class RoutingRequest(BaseModel):
    imsi: str
    ue_ip: str


class SendDataRequest(BaseModel):
    ue_ip: str
    destination: str
    payload: str


@app.get("/")
def root():
    return {"service": "upf", "status": "ok"}


@app.post("/configure-routing")
def configure_routing(request: RoutingRequest):
    ROUTING_TABLE[request.ue_ip] = request.imsi

    logger.info(
        f"Route configured: UE IP {request.ue_ip}, IMSI {request.imsi}"
    )

    return {"status": "route_configured"}


@app.post("/send-data")
def send_data(request: SendDataRequest):

    if request.ue_ip not in ROUTING_TABLE:
        logger.warning(
            f"Packet rejected: no active PDU session for IP {request.ue_ip}"
        )
        raise HTTPException(
            status_code=403,
            detail="No active PDU session for this IP"
        )

    imsi = ROUTING_TABLE[request.ue_ip]

    logger.info(
        f"Forwarding packet: IMSI={imsi}, "
        f"UE IP={request.ue_ip}, "
        f"Destination={request.destination}, "
        f"Payload={request.payload}"
    )

    return {
        "status": "delivered",
        "reply": "ACK from Internet"
    }
