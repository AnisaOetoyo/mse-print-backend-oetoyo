from datetime import date, datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field


class HealthOut(BaseModel):
    status: str


class LoginIn(BaseModel):
    username: str
    password: str


class LoginOut(BaseModel):
    success: bool
    username: str
    role: str


class DuplicateAuthorizationIn(BaseModel):
    username: str
    password: str
    reason: Optional[str] = None


class DuplicateAuthorizationOut(BaseModel):
    success: bool
    username: str
    role: str


class DeviceRegisterIn(BaseModel):
    device_code: str
    pc_name: Optional[str] = None
    windows_user: Optional[str] = None
    app_version: Optional[str] = None


class DeviceRegisterOut(BaseModel):
    device_code: str
    pc_name: Optional[str] = None
    windows_user: Optional[str] = None
    app_version: Optional[str] = None
    last_seen_at: datetime


class CertificateIn(BaseModel):
    certificate_number: str
    hospital_name: str
    room_name: Optional[str] = None
    calibration_date: Optional[date] = None
    calibration_year: Optional[int] = None
    source_file_name: Optional[str] = None


class CertificateOut(BaseModel):
    certificate_number: str
    hospital_name: str
    room_name: Optional[str] = None
    calibration_date: Optional[date] = None
    calibration_year: Optional[int] = None
    source_file_name: Optional[str] = None


class BatchCertificateCheckItem(BaseModel):
    certificate_number: str
    hospital_name: str
    room_name: Optional[str] = None
    calibration_date: Optional[date] = None
    calibration_year: Optional[int] = None
    source_file_name: Optional[str] = None


class BatchDuplicateCheckIn(BaseModel):
    device_code: Optional[str] = None
    items: list[BatchCertificateCheckItem]


class BatchDuplicateCheckItemOut(BaseModel):
    certificate_number: str
    is_duplicate: bool
    duplicate_reason: Optional[str] = None


class BatchDuplicateSummary(BaseModel):
    total: int
    duplicates: int
    non_duplicates: int


class BatchDuplicateCheckOut(BaseModel):
    items: list[BatchDuplicateCheckItemOut]
    summary: BatchDuplicateSummary


class PrintEventIn(BaseModel):
    certificate_number: str
    hospital_name: str
    room_name: Optional[str] = None
    calibration_date: Optional[date] = None
    calibration_year: Optional[int] = None
    printed_at: datetime
    source_file_path: Optional[str] = None
    printer_1_name: Optional[str] = None
    printer_2_name: Optional[str] = None
    print_mode: Literal['real', 'simulation']
    is_duplicate_print: bool = False
    duplicate_reason: Optional[str] = None
    device_code: Optional[str] = None
    windows_user: Optional[str] = None
    app_version: Optional[str] = None
    status: str = 'success'
    notes: Optional[str] = None


class PrintEventOut(BaseModel):
    id: str = Field(..., description='Print event UUID')
    certificate_number: str
    hospital_name: str
    room_name: Optional[str] = None
    calibration_date: Optional[date] = None
    calibration_year: Optional[int] = None
    printed_at: datetime
    print_mode: str
    is_duplicate_print: bool
    duplicate_reason: Optional[str] = None
    printer_1_name: Optional[str] = None
    printer_2_name: Optional[str] = None
    source_file_path: Optional[str] = None
    status: str
    device_code: Optional[str] = None


class YearlySummaryItem(BaseModel):
    hospital_name: str
    years: dict[str, int]
