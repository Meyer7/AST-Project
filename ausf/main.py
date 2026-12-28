from fastapi import FastAPI, HTTPException, Query

app = FastAPI(title="AUSF Service")

# База данных SIM-карт (IMSI: секретный ключ)
VALID_SIMS = {
    "260010000000001": "secret_key_1",
    "260010000000002": "secret_key_2",
    "260010000000003": "secret_key_3",
    "260010000000004": "secret_key_4",
    "001010000000001": "secret_key_123",  # совпадает с тестовым IMSI в ue/ue.py
}

@app.get("/")
def root():
    return {"service": "ausf", "status": "ok"}

@app.get("/authenticate")
def authenticate(
    imsi: str = Query(..., description="Идентификатор SIM-карты (IMSI)"),
    key: str = Query(..., description="Секретный ключ аутентификации"),
):
    """
    Проверяет, есть ли IMSI в базе VALID_SIMS и совпадает ли секретный ключ.
    """
    stored_key = VALID_SIMS.get(imsi)

    if stored_key is None or stored_key != key:
        raise HTTPException(
            status_code=403,
            detail="SIM authentication failed",
        )

    return {
        "authenticated": True,
        "auth_token": "5g-token-xyz",
    }