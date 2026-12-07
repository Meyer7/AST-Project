from fastapi import FastAPI

app = FastAPI(title="AMF Service")

@app.get("/")
def root():
    return {"service": "amf", "status": "ok"}