from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.db.base import Base


class History(Base):
    __tablename__ = "history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    emotion = Column(String(32), nullable=False, index=True)
    confidence = Column(Float, default=0.0, nullable=False)
    track_id = Column(String(128), nullable=True)
    track_name = Column(String(255), nullable=True)
    artist = Column(String(255), nullable=True)
    track_url = Column(String(512), nullable=True)
    source = Column(String(32), default="curated", nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    user = relationship("User", back_populates="history")
