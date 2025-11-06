# auth.py
from fastapi import APIRouter, HTTPException, status, Depends
from schemas import UserCreate, UserLogin, Token, UserResponse
from database import supabase
from utils import hash_password, verify_password, create_access_token
from deps import get_current_user

router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate):
    # check existing email
    check = supabase.table("users").select("*").eq("email", payload.email).execute()
    if check.data:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")

    pw = hash_password(payload.password)
    resp = supabase.table("users").insert({
        "email": payload.email,
        "password": pw
    }).execute()

    if not resp.data:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Could not create user")

    user = resp.data[0]
    user.pop("password", None)
    return user

@router.post("/login", response_model=Token)
def login(payload: UserLogin):
    resp = supabase.table("users").select("*").eq("email", payload.email).limit(1).execute()
    if not resp.data:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    user = resp.data[0]
    if not verify_password(payload.password, user["password"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    user_id = user["id"]
    access = create_access_token(subject=user_id)
    return {"access_token": access, "token_type": "bearer"}

@router.get("/me", response_model=UserResponse)
def me(current_user = Depends(get_current_user)):
    return current_user
