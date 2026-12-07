from fastapi import FastAPI

app = FastAPI(title="UPF Service")

@app.get("/")
def root():
    return {"service": "upf", "status": "ok"}