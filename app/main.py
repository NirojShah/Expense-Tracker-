from fastapi import FastAPI

from app.controllers.user import auth_router, router as user_router

app = FastAPI(title="Expense Tracker API", version="0.1.0")
app.include_router(user_router)
app.include_router(auth_router)


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}