from sqlalchemy import ForeignKey, BigInteger, String, Integer, Boolean
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from datetime import datetime


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "Users"

    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    username: Mapped[str | None] = mapped_column(String(50), nullable=True)

    balance: Mapped[int] = mapped_column(Integer, default=0)

    admin: Mapped[bool] = mapped_column(Boolean, default=False)
    blocked: Mapped[bool] = mapped_column(Boolean, default=False)

    tasks: Mapped[list["Task"]] = relationship(back_populates="user")


class Task(Base):
    __tablename__ = "Tasks"

    task_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("Users.user_id", ondelete="CASCADE")
    )
    user: Mapped["User"] = relationship(back_populates="tasks")

    recipient: Mapped[str] = mapped_column(String(100), default="")

    deposit: Mapped[int] = mapped_column(Integer, default=0)

    min_price: Mapped[int] = mapped_column(Integer, default=100)
    max_price: Mapped[int] = mapped_column(Integer, default=10000)

    min_supply: Mapped[int] = mapped_column(Integer, default=0)
    max_supply: Mapped[int] = mapped_column(Integer, default=20000)

    autobuy_state: Mapped[bool] = mapped_column(Boolean, default=False)


class Purchase(Base):
    __tablename__ = "purchase_history"

    purchase_id: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )

    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("Users.user_id", ondelete="CASCADE"), index=True
    )
    gift_id: Mapped[int] = mapped_column(BigInteger)
    price: Mapped[int] = mapped_column(Integer)
    recipient: Mapped[str] = mapped_column(String(100))

    date: Mapped[datetime] = mapped_column(server_default=func.now())


class SupportTicket(Base):
    __tablename__ = "support_tickets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("Users.user_id", ondelete="CASCADE"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    admin_msg_id: Mapped[int] = mapped_column(BigInteger)
    admin_rpl_id: Mapped[int] = mapped_column(BigInteger)
    photo_file_id: Mapped[str] = mapped_column(String(255))
