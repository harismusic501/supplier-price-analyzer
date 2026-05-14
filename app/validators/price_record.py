from typing import Optional

from pydantic import BaseModel, Field, field_validator


class PriceRecord(BaseModel):
    raw_item_name: str
    normalized_item_name: str
    quantity: Optional[float] = 1.0
    unit: Optional[str] = None
    normalized_unit: Optional[str] = None
    price: float
    currency: str = "MYR"
    confidence: float = Field(ge=0.0, le=1.0)

    @field_validator("price")
    @classmethod
    def price_must_be_positive(cls, v: float) -> float:
        if v is None or v <= 0:
            raise ValueError("price must be greater than 0")
        return v

    @field_validator("quantity")
    @classmethod
    def quantity_must_be_positive(cls, v: Optional[float]) -> Optional[float]:
        if v is not None and v <= 0:
            raise ValueError("quantity must be greater than 0")
        return v

    @field_validator("normalized_item_name")
    @classmethod
    def name_must_not_be_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("normalized_item_name must not be empty")
        return v.strip()
