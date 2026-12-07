from fastapi import FastAPI

app = FastAPI(title="AUSF Service")

@app.get("/")
def root():
    return {"service": "ausf", "status": "ok"}