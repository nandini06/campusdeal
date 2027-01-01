from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from backend.api.auth import router as auth_router
from backend.api.listings import router as listings_router

app = FastAPI(title="CampusDeal", version="0.1.0")
app.include_router(auth_router)
app.include_router(listings_router)


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    # Never echo invalid passwords, credentials or other request values in errors.
    detail = [
        {"loc": error["loc"], "msg": error["msg"], "type": error["type"]} for error in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": detail})


@app.get("/api/v1/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
