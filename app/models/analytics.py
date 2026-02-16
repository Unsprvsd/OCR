from datetime import date, datetime
from sqlalchemy import Integer, Numeric, Date, JSON, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func
from app.db.base import Base

class MonthlySummary(Base):
    __tablename__ = "monthly_summary"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    month: Mapped[date] = mapped_column(Date, unique=True, index=True, nullable=False)
    total_spent: Mapped[float] = mapped_column(Numeric(12, 2), default=0.0)
    category_breakdown_json: Mapped[dict] = mapped_column(JSON, default={})
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<MonthlySummary(month={self.month}, total={self.total_spent})>"
