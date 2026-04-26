import uuid
from sqlalchemy import Boolean, Column, Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from database import Base


class User(Base):
    __tablename__ = 'users'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username = Column(String, unique=True, nullable=False, index=True)
    password_hash = Column(String, nullable=False)
    role = Column(String, nullable=False, default='operator')
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)


class ClientDevice(Base):
    __tablename__ = 'client_devices'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    device_code = Column(String, unique=True, nullable=False, index=True)
    pc_name = Column(String)
    windows_user = Column(String)
    app_version = Column(String)
    last_seen_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)


class Hospital(Base):
    __tablename__ = 'hospitals'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, unique=True, nullable=False, index=True)
    normalized_name = Column(String, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)


class Room(Base):
    __tablename__ = 'rooms'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    hospital_id = Column(UUID(as_uuid=True), ForeignKey('hospitals.id'), nullable=False, index=True)
    name = Column(String, nullable=False)
    normalized_name = Column(String, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    __table_args__ = (UniqueConstraint('hospital_id', 'normalized_name', name='uq_room_hospital_normalized'),)


class Certificate(Base):
    __tablename__ = 'certificates'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    certificate_number = Column(String, unique=True, nullable=False, index=True)
    hospital_id = Column(UUID(as_uuid=True), ForeignKey('hospitals.id'), nullable=False, index=True)
    room_id = Column(UUID(as_uuid=True), ForeignKey('rooms.id'))
    calibration_date = Column(Date)
    calibration_year = Column(Integer, index=True)
    source_file_name = Column(String)
    first_seen_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)


class PrintEvent(Base):
    __tablename__ = 'print_events'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    certificate_id = Column(UUID(as_uuid=True), ForeignKey('certificates.id'), nullable=False, index=True)
    printed_at = Column(DateTime(timezone=True), nullable=False, index=True)
    print_mode = Column(String, nullable=False)
    is_duplicate_print = Column(Boolean, nullable=False, default=False)
    duplicate_reason = Column(String)
    printer_1_name = Column(String)
    printer_2_name = Column(String)
    printed_by_user_id = Column(UUID(as_uuid=True), ForeignKey('users.id'))
    device_id = Column(UUID(as_uuid=True), ForeignKey('client_devices.id'))
    source_file_path = Column(Text)
    status = Column(String, nullable=False, default='success')
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class DuplicateAuthorization(Base):
    __tablename__ = 'duplicate_authorizations'
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    certificate_id = Column(UUID(as_uuid=True), ForeignKey('certificates.id'), nullable=False, index=True)
    authorized_by_user_id = Column(UUID(as_uuid=True), ForeignKey('users.id'), nullable=False)
    reason = Column(Text)
    authorized_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    batch_token = Column(String)
