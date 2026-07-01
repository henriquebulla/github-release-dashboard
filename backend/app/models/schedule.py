from datetime import date, datetime

from sqlalchemy import String, Text, Date, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class ScheduledRelease(Base):
    __tablename__ = "scheduled_releases"

    id: Mapped[int] = mapped_column(primary_key=True)
    system_id: Mapped[int] = mapped_column(ForeignKey("systems.id", ondelete="CASCADE"))
    target_version: Mapped[str] = mapped_column(String(60))  # ex: 8.0.0
    data_prevista: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="planejado")  # planejado|em_andamento|entregue
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    items: Mapped[list["PlannedItem"]] = relationship(
        back_populates="release", cascade="all, delete-orphan"
    )


class PlannedItem(Base):
    __tablename__ = "planned_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    scheduled_release_id: Mapped[int] = mapped_column(
        ForeignKey("scheduled_releases.id", ondelete="CASCADE")
    )
    titulo: Mapped[str] = mapped_column(String(200))  # ex: CNPJ alfanumerico
    descricao: Mapped[str | None] = mapped_column(Text, nullable=True)
    tipo: Mapped[str] = mapped_column(String(40), default="feature")  # feature|api|fila|outro
    status: Mapped[str] = mapped_column(String(30), default="planejado")

    release: Mapped["ScheduledRelease"] = relationship(back_populates="items")
