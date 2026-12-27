from typing import Optional
from pydantic import BaseModel


class RegisterReq(BaseModel):
    name: str
    email: str
    password: str
    role: str
    venue_name: Optional[str] = None
    district: Optional[str] = "САО (Сокол / Аэропорт)"
    address: Optional[str] = "г. Москва"


class LoginReq(BaseModel):
    email: str
    password: str


class CreateLotReq(BaseModel):
    title: str
    description: str
    ingredients: str
    allergens: str
    portions: int
    price: int
    pickup_window: str
    expires_at: str


class ConfirmCodeReq(BaseModel):
    code: str


class ComplaintReq(BaseModel):
    lot_id: int
    reason: str