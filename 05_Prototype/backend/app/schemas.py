"""Pydantic v2 request and response validation schemas."""
from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator


class TradeOrderRequest(BaseModel):
    user_id: int = Field(default=1, ge=1)
    stock_id: int = Field(..., ge=1)
    quantity: int = Field(..., gt=0, le=100_000, description="Positive integer share quantity")
    notes: Optional[str] = Field(default="", max_length=200)


class WatchlistToggleRequest(BaseModel):
    user_id: int = Field(default=1, ge=1)
    stock_id: int = Field(..., ge=1)


class UserRegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=80)
    email: str = Field(..., min_length=5, max_length=120)
    password: str = Field(..., min_length=6, max_length=64)
    phone: str = Field(default="", max_length=20)
    risk_profile: Literal["Conservative", "Moderate", "Aggressive"] = "Moderate"

    @field_validator("email")
    @classmethod
    def check_email(cls, v: str) -> str:
        v = v.strip().lower()
        if "@" not in v or "." not in v.split("@")[-1]:
            raise ValueError("Invalid email address format")
        return v


class UserLoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=120)
    password: str = Field(..., min_length=1, max_length=64)


class UserProfileUpdateRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=80)
    phone: str = Field(default="", max_length=20)
    risk_profile: Literal["Conservative", "Moderate", "Aggressive"] = "Moderate"


class AdminStockCreateRequest(BaseModel):
    symbol: str = Field(..., min_length=1, max_length=15)
    company_name: str = Field(..., min_length=2, max_length=100)
    sector: str = Field(..., min_length=2, max_length=50)
    current_price: float = Field(..., gt=0)
    market_cap_cr: float = Field(default=10000.0, ge=0)
    pe_ratio: float = Field(default=20.0, ge=0)
    volume: int = Field(default=500000, ge=0)
    description: str = Field(default="Simulated equity listing added via Admin Dashboard.", max_length=500)

    @field_validator("symbol")
    @classmethod
    def norm_symbol(cls, v: str) -> str:
        cleaned = v.strip().upper()
        if not cleaned.isalnum():
            raise ValueError("Stock symbol must be alphanumeric")
        return cleaned


class AdminStockUpdateRequest(BaseModel):
    company_name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    sector: Optional[str] = Field(default=None, min_length=2, max_length=50)
    current_price: Optional[float] = Field(default=None, gt=0)
    market_cap_cr: Optional[float] = Field(default=None, ge=0)
    pe_ratio: Optional[float] = Field(default=None, ge=0)
    description: Optional[str] = Field(default=None, max_length=500)
    is_active: Optional[bool] = None
