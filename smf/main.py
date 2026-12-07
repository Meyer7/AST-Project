from fastapi import FastAPI

app = FastAPI(title="SMF Service")

@app.get("/")
def root():
    return {"service": "smf", "status": "ok"}