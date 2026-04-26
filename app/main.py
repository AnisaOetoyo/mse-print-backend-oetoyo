from fastapi import FastAPI
from .database import Base, engine
from .api.routes import auth, certificates, devices, print_events, summaries

Base.metadata.create_all(bind=engine)

app = FastAPI(title="PT. MSE Print Backend")
app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(devices.router, prefix="/devices", tags=["devices"])
app.include_router(certificates.router, prefix="/certificates", tags=["certificates"])
app.include_router(print_events.router, prefix="/print-events", tags=["print-events"])
app.include_router(summaries.router, prefix="/summaries", tags=["summaries"])


@app.get("/")
def root() -> dict[str, str]:
    return {"message": "PT. MSE Print Backend running"}
