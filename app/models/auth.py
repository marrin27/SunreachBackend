from __future__ import annotations

"""Authentication request and response models."""

from typing import Literal

from pydantic import BaseModel, Field, field_validator
from email_validator import validate_email, EmailNotValidError

from app.models.user import PublicUserProfile


class LoginRequest(BaseModel):
    identifier: str = Field(
        ...,
        min_length=3,
        max_length=150,
        description="Email address, handle without @, or handle with @.",
        examples=["@BilbaoVigilante", "usuario@email.com", "BilbaoVigilante"],
    )
    
    @field_validator("identifier")
    @classmethod
    def validar_identificador(cls, v: str) -> str:
        # 1. Si contiene un '@' pero NO al principio, asumimos que intenta ser un Email
        if "@" in v and not v.startswith("@"):
            try:
                # Valida formato, longitudes máximas/mínimas y normaliza el email
                email_valido = validate_email(v, check_deliverability=False)
                return email_valido.email
            except EmailNotValidError as e:
                raise ValueError(f"Email inválido: {str(e)}")
        
        # 2. Si empieza por '@' o no tiene '@', es un handle. 
        # Aquí puedes añadir un regex para handles si quieres restringir caracteres (ej: solo letras/números)
        return v

    password: str = Field(
        ...,
        min_length=8,
        max_length=256,
        description="User password.",
    )

class RefreshTokenRequest(BaseModel):
    refreshToken: str = Field(
        ...,
        min_length=20,
        description="Refresh token recibido durante el login o en una renovación anterior.",
    )


class LogoutRequest(BaseModel):
    refreshToken: str = Field(
        ...,
        min_length=20,
        description="Refresh token que se desea revocar.",
    )


class TokenPairResponse(BaseModel):
    accessToken: str
    refreshToken: str
    tokenType: Literal["bearer"] = "bearer"
    expiresIn: int
    refreshExpiresIn: int


class LoginResponse(TokenPairResponse):
    user: PublicUserProfile


class RefreshTokenResponse(TokenPairResponse):
    pass


class LogoutResponse(BaseModel):
    message: str