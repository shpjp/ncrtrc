from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Vehicle(Base):
    __tablename__ = "vehicle"

    id: Mapped[int] = mapped_column(primary_key=True)
    reg_no: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    depot_id: Mapped[int] = mapped_column(ForeignKey("depot.id"), index=True)
    status: Mapped[str] = mapped_column(String(20), default="active")

    depot: Mapped["Depot"] = relationship(back_populates="vehicles")
    gps_pings: Mapped[list["GpsPing"]] = relationship(back_populates="vehicle")
