from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Route(Base):
    __tablename__ = "route"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120))
    depot_id: Mapped[int] = mapped_column(ForeignKey("depot.id"), index=True)

    stops: Mapped[list["RouteStop"]] = relationship(back_populates="route", order_by="RouteStop.sequence")


class RouteStop(Base):
    __tablename__ = "route_stop"

    route_id: Mapped[int] = mapped_column(ForeignKey("route.id"), primary_key=True)
    stop_id: Mapped[int] = mapped_column(ForeignKey("stop.id"), primary_key=True)
    sequence: Mapped[int] = mapped_column(Integer)
    planned_offset_min: Mapped[int] = mapped_column(Integer)

    route: Mapped["Route"] = relationship(back_populates="stops")
