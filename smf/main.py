import os
from collections import deque
from itertools import count

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="SMF Service")

UPF_URL = os.getenv("UPF_URL", "http://upf:8000").rstrip("/")
IP_POOL = deque(f"10.45.0.{host}" for host in range(2, 255))
SESSION_IDS = count(1)
ACTIVE_SESSIONS: dict[int, dict[str, str]] = {}


class SetupSessionRequest(BaseModel):
    imsi: str = Field(min_length=1, pattern=r"\S")


@app.get("/")
def root():
    return {"service": "smf", "status": "ok"}


@app.post("/setup-pdu-session")
async def setup_pdu_session(request: SetupSessionRequest):
    if not IP_POOL:
        raise HTTPException(status_code=503, detail="UE IP pool exhausted")

    # Reserve before the first await so concurrent requests get different IPs.
    ue_ip = IP_POOL.popleft()
    route = {"imsi": request.imsi, "ue_ip": ue_ip}
    activated = False
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.post(f"{UPF_URL}/configure-routing", json=route)
            response.raise_for_status()

        session_id = next(SESSION_IDS)
        ACTIVE_SESSIONS[session_id] = route
        activated = True
        return {"session_id": session_id, "ue_ip": ue_ip, "status": "active"}
    except httpx.RequestError as exc:
        raise HTTPException(status_code=503, detail="UPF unavailable") from exc
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=502, detail="UPF rejected route") from exc
    finally:
        if not activated:
            IP_POOL.appendleft(ue_ip)
