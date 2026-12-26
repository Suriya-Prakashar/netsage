from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr, Field
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from . import agents, monitoring, rag, security
from .db import get_db
from .limiter import limiter
from .models import User


class Register(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


app = FastAPI(title="NetSage")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.include_router(rag.router)
app.include_router(agents.router)


@app.get("/health")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok"}


@app.post("/auth/register", status_code=201)
@limiter.limit("5/minute")
def register(request: Request, body: Register, db: Session = Depends(get_db)):
    user = User(email=body.email.lower(), password_hash=security.hasher.hash(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, "Email already registered")
    return {"id": user.id, "email": user.email}


@app.post("/auth/login")
@limiter.limit("5/minute")
def login(request: Request, form: OAuth2PasswordRequestForm = Depends(),
          db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == form.username.lower()))
    hashed = user.password_hash if user else security.DUMMY_HASH
    if not security.verify_password(form.password, hashed) or user is None:
        raise HTTPException(401, "Wrong email or password")
    return {"access_token": security.create_token(user.id), "token_type": "bearer"}


@app.get("/auth/me")
def me(user: User = Depends(security.current_user)):
    return {"id": user.id, "email": user.email, "role": user.role}

monitoring.setup(app)
