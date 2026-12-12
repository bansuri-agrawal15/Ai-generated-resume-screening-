
from bson import ObjectId
from pymongo.errors import DuplicateKeyError
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
import jwt

from app.database import get_database
from app.core.config import settings
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
)
from app.schemas.auth import (
    RecruiterRegister,
    RecruiterResponse,
    RecruiterUpdate,
    TokenResponse,
)


router = APIRouter(prefix="/auth", tags=["Authentication"])

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


@router.post(
    "/register",
    response_model=RecruiterResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register_recruiter(recruiter: RecruiterRegister):
    db = get_database()

    email = recruiter.email.lower()

    await db.users.create_index("email", unique=True)

    existing_user = await db.users.find_one({"email": email})

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered.",
        )

    user_data = {
        "name": recruiter.name,
        "email": email,
        "company": recruiter.company,
        "role": recruiter.role,
        "password_hash": hash_password(recruiter.password),
    }

    try:
        result = await db.users.insert_one(user_data)
    except DuplicateKeyError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered.",
        )

    return RecruiterResponse(
        id=str(result.inserted_id),
        name=recruiter.name,
        email=email,
        company=recruiter.company,
        role=recruiter.role,
    )


@router.post("/login", response_model=TokenResponse)
async def login_recruiter(
    recruiter: OAuth2PasswordRequestForm = Depends(),
):
    db = get_database()

    email = recruiter.username.lower()

    user = await db.users.find_one({"email": email})

    if not user or not verify_password(
        recruiter.password,
        user["password_hash"],
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(
        data={"sub": str(user["_id"])}
    )

    return TokenResponse(access_token=access_token)


async def get_current_recruiter(
    token: str = Depends(oauth2_scheme),
):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm],
        )

        recruiter_id = payload.get("sub")

        if not recruiter_id:
            raise credentials_exception

    except jwt.InvalidTokenError:
        raise credentials_exception

    if not ObjectId.is_valid(recruiter_id):
        raise credentials_exception

    db = get_database()

    recruiter = await db.users.find_one(
        {"_id": ObjectId(recruiter_id)}
    )

    if recruiter is None:
        raise credentials_exception

    return recruiter


def _recruiter_response(recruiter: dict) -> RecruiterResponse:
    return RecruiterResponse(
        id=str(recruiter["_id"]),
        name=recruiter["name"],
        email=recruiter["email"],
        company=recruiter.get("company", ""),
        role=recruiter.get("role", ""),
    )


@router.get("/me", response_model=RecruiterResponse)
async def get_my_profile(
    recruiter: dict = Depends(get_current_recruiter),
):
    return _recruiter_response(recruiter)


@router.patch("/me", response_model=RecruiterResponse)
async def update_my_profile(
    update: RecruiterUpdate,
    recruiter: dict = Depends(get_current_recruiter),
):
    changes = update.model_dump(exclude_unset=True, exclude_none=True)

    if changes:
        db = get_database()
        await db.users.update_one(
            {"_id": recruiter["_id"]},
            {"$set": changes},
        )
        recruiter = {**recruiter, **changes}

    return _recruiter_response(recruiter)
