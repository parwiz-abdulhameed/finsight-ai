import uuid
import datetime as dt
from datetime import date, datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

CATEGORIES = ["Market", "Yeme-İçme", "Fatura", "Ulaşım", "Giyim", "Diğer"]
Category = Literal["Market", "Yeme-İçme", "Fatura", "Ulaşım", "Giyim", "Diğer"]


# ---------- Auth ----------
class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(default="", max_length=255)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    email: str
    full_name: str


# ---------- LLM cikti semasi ----------
class ExtractedItem(BaseModel):
    name: str
    quantity: float = 1.0
    price: float = 0.0

    @field_validator("name")
    @classmethod
    def _strip(cls, v: str) -> str:
        return v.strip()[:255] or "Bilinmeyen ürün"


class ExtractedReceipt(BaseModel):
    merchant_name: str = "Bilinmeyen"
    date: dt.date
    total_amount: float
    currency: str = "TRY"
    category: Category = "Diğer"
    items: List[ExtractedItem] = []

    @field_validator("category", mode="before")
    @classmethod
    def _cat(cls, v):
        return v if v in CATEGORIES else "Diğer"


# ---------- Receipts ----------
class ItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    name: str
    quantity: float
    price: float


class ReceiptOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    status: str
    original_filename: Optional[str] = None
    merchant_name: Optional[str] = None
    receipt_date: Optional[date] = None
    total_amount: Optional[float] = None
    currency: str = "TRY"
    category: Optional[str] = None
    error_message: Optional[str] = None
    is_demo: bool = False
    created_at: datetime
    items: List[ItemOut] = []


class UploadAccepted(BaseModel):
    id: uuid.UUID
    status: str
    message: str = "Fiş alındı, arka planda işleniyor."


# ---------- Analytics ----------
class CategoryStat(BaseModel):
    category: str
    total: float
    count: int


class MonthStat(BaseModel):
    month: str  # YYYY-MM
    total: float
    count: int


class SummaryOut(BaseModel):
    month_total: float
    prev_month_total: float
    receipt_count: int
    processing_count: int
    top_category: Optional[str] = None


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    title: str
    message: str
    is_read: bool
    created_at: datetime
    receipt_id: Optional[uuid.UUID] = None


# ---------- Chat ----------
class ChatRequest(BaseModel):
    question: str = Field(min_length=2, max_length=1000)


class ChatSource(BaseModel):
    receipt_id: uuid.UUID
    merchant_name: Optional[str]
    receipt_date: Optional[date]
    total_amount: Optional[float]


class ChatResponse(BaseModel):
    answer: str
    sources: List[ChatSource] = []
    facts: dict = {}
