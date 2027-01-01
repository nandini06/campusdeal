from fastapi import APIRouter, Depends, Request, Response

from backend.services.auth import (
    COOKIE_NAME,
    SESSION_TTL,
    CurrentPrincipal,
    SessionDependency,
    authenticate,
    cookie_secure,
    create_user,
    get_user,
    profile,
    sign_in,
    sign_out,
    update_profile,
    verify_browser_origin,
)
from contracts.schemas import LoginRequest, ProfileUpdate, RegisterRequest, UserProfile

router = APIRouter(prefix="/api/v1", tags=["Authentication"])
mutation = [Depends(verify_browser_origin)]


def _session_response(response: Response, result: UserProfile, new_token: str):
    response.set_cookie(
        COOKIE_NAME,
        new_token,
        max_age=int(SESSION_TTL.total_seconds()),
        httponly=True,
        secure=cookie_secure(),
        samesite="strict",
        path="/",
    )
    response.headers["Cache-Control"] = "no-store"
    return result


@router.post("/auth/register", response_model=UserProfile, status_code=201, dependencies=mutation)
def register(data: RegisterRequest, response: Response, db: SessionDependency, request: Request):
    result, token = sign_in(db, create_user(db, data), request.cookies.get(COOKIE_NAME))
    return _session_response(response, result, token)


@router.post("/auth/login", response_model=UserProfile, dependencies=mutation)
def login(data: LoginRequest, response: Response, db: SessionDependency, request: Request):
    user = authenticate(db, data.email, data.password.get_secret_value())
    result, token = sign_in(db, user, request.cookies.get(COOKIE_NAME))
    return _session_response(response, result, token)


@router.post("/auth/logout", status_code=204, dependencies=mutation)
def logout(db: SessionDependency, request: Request):
    sign_out(db, request.cookies.get(COOKIE_NAME))
    response = Response(status_code=204)
    response.delete_cookie(COOKIE_NAME, secure=cookie_secure(), httponly=True, samesite="strict")
    response.headers["Cache-Control"] = "no-store"
    return response


@router.get("/me", response_model=UserProfile)
def me(response: Response, db: SessionDependency, principal: CurrentPrincipal):
    response.headers["Cache-Control"] = "no-store"
    return profile(get_user(db, principal.user_id))


@router.patch("/me", response_model=UserProfile)
def update_me(
    data: ProfileUpdate, response: Response, db: SessionDependency, principal: CurrentPrincipal
):
    result = update_profile(db, principal.user_id, data)
    response.headers["Cache-Control"] = "no-store"
    return result
