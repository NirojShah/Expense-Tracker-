from fastapi import FastAPI

from app.controllers.auth import router as auth_router
from app.controllers.gmail import router as gmail_router
from app.controllers.sms import router as sms_router
from app.controllers.user import router as user_router
from app.controllers.user_gmail_api_key import (
    router as user_gmail_api_key_router,
)

app = FastAPI(title="Expense Tracker API", version="0.1.0")
app.include_router(auth_router)
app.include_router(gmail_router)
app.include_router(sms_router)
app.include_router(user_router)
app.include_router(user_gmail_api_key_router)


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}