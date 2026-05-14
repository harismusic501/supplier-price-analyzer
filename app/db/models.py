from datetime import datetime, date as date_type

from sqlalchemy import (
    BigInteger, CheckConstraint, Date, DateTime, ForeignKey, Index,
    Integer, Numeric, String, Text, UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class Supplier(Base):
    __tablename__ = "suppliers"
    __table_args__ = (UniqueConstraint("supplier_name", name="uq_suppliers_name"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    supplier_name: Mapped[str] = mapped_column(String(255), nullable=False)
    contact_person: Mapped[str | None] = mapped_column(String(255))
    contact_number: Mapped[str | None] = mapped_column(String(100))
    email: Mapped[str | None] = mapped_column(String(255))
    address: Mapped[str | None] = mapped_column(Text)
    country: Mapped[str | None] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    files: Mapped[list["SupplierFile"]] = relationship(back_populates="supplier")
    weekly_prices: Mapped[list["WeeklyPrice"]] = relationship(back_populates="supplier")


class SupplierFile(Base):
    __tablename__ = "supplier_files"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    supplier_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("suppliers.id"), nullable=False
    )
    file_name: Mapped[str] = mapped_column(String(500), nullable=False)
    file_type: Mapped[str | None] = mapped_column(String(50))
    file_path: Mapped[str | None] = mapped_column(Text)
    processing_status: Mapped[str] = mapped_column(String(50), default="PENDING")
    extraction_method: Mapped[str | None] = mapped_column(String(100))
    extraction_confidence: Mapped[float | None] = mapped_column(Numeric(5, 2))
    processed_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    supplier: Mapped["Supplier"] = relationship(back_populates="files")
    weekly_prices: Mapped[list["WeeklyPrice"]] = relationship(back_populates="supplier_file")


class MasterProductCatalog(Base):
    __tablename__ = "master_product_catalog"
    __table_args__ = (
        UniqueConstraint("canonical_name", name="uq_product_catalog_canonical_name"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    canonical_name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str | None] = mapped_column(String(100))
    default_unit: Mapped[str | None] = mapped_column(String(50))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    aliases: Mapped[list["ProductAlias"]] = relationship(back_populates="product")
    weekly_prices: Mapped[list["WeeklyPrice"]] = relationship(back_populates="product")


class ProductAlias(Base):
    __tablename__ = "product_aliases"
    __table_args__ = (
        UniqueConstraint("alias_name", "language", name="uq_product_aliases_alias_lang"),
        Index("idx_product_aliases_alias_name", "alias_name"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    product_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("master_product_catalog.id"), nullable=False
    )
    alias_name: Mapped[str] = mapped_column(String(255), nullable=False)
    language: Mapped[str | None] = mapped_column(String(50))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    product: Mapped["MasterProductCatalog"] = relationship(back_populates="aliases")


class WeeklyPrice(Base):
    __tablename__ = "weekly_prices"
    __table_args__ = (
        CheckConstraint("price > 0", name="chk_weekly_prices_price_positive"),
        Index("idx_weekly_prices_normalized_item", "normalized_item_name"),
        Index("idx_weekly_prices_extracted_date", "extracted_date"),
        Index("idx_weekly_prices_supplier_id", "supplier_id"),
        Index("idx_weekly_prices_product_id", "product_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    supplier_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("suppliers.id"), nullable=False
    )
    supplier_file_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("supplier_files.id")
    )
    raw_item_name: Mapped[str | None] = mapped_column(String(255))
    normalized_item_name: Mapped[str] = mapped_column(String(255), nullable=False)
    product_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("master_product_catalog.id")
    )
    quantity: Mapped[float] = mapped_column(Numeric(12, 2), default=1)
    unit: Mapped[str | None] = mapped_column(String(50))
    normalized_unit: Mapped[str | None] = mapped_column(String(50))
    price: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(20), default="MYR")
    extraction_confidence: Mapped[float | None] = mapped_column(Numeric(5, 2))
    source_language: Mapped[str | None] = mapped_column(String(50))
    extracted_date: Mapped[date_type] = mapped_column(Date, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    supplier: Mapped["Supplier"] = relationship(back_populates="weekly_prices")
    supplier_file: Mapped["SupplierFile"] = relationship(back_populates="weekly_prices")
    product: Mapped["MasterProductCatalog"] = relationship(back_populates="weekly_prices")


class ExtractionLog(Base):
    __tablename__ = "extraction_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    file_name: Mapped[str | None] = mapped_column(String(500))
    stage: Mapped[str | None] = mapped_column(String(100))
    status: Mapped[str | None] = mapped_column(String(50))
    message: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
