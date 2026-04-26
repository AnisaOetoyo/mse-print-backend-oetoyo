from sqlalchemy import Boolean, Column, DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
import uuid
from ...database import Base


class PrintEvent(Base):
    __tablename__ = "print_events"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    certificate_id = Column(UUID(as_uuid=True), ForeignKey("certificates.id"), nullable=False, index=True)
    printed_at = Column(DateTime(timezone=True), nullable=False, index=True)
    print_mode = Column(String, nullable=False)
    is_duplicate_print = Column(Boolean, nullable=False, default=False)
    duplicate_reason = Column(String, nullable=True)
    printer_1_name = Column(String, nullable=True)
    printer_2_name = Column(String, nullable=True)
    printed_by_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    device_id = Column(UUID(as_uuid=True), ForeignKey("client_devices.id"), nullable=True)
    source_file_path = Column(Text, nullable=True)
    status = Column(String, nullable=False, default="success")
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
