from pydantic import BaseModel
from typing import Optional


class CertificateItemIn(BaseModel):
    certificate_number: str
    hospital_name: str
    room_name: Optional[str] = None
    calibration_date: Optional[str] = None
    calibration_year: Optional[int] = None
    source_file_name: Optional[str] = None


class DuplicateCheckRequest(BaseModel):
    device_code: str
    items: list[CertificateItemIn]


class DuplicateResultItem(BaseModel):
    certificate_number: str
    is_duplicate: bool
    duplicate_reason: Optional[str] = None


class DuplicateCheckResponse(BaseModel):
    items: list[DuplicateResultItem]
    summary: dict
