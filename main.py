import os
from collections import Counter, defaultdict
from datetime import datetime
from typing import Generator

from fastapi import Depends, FastAPI, HTTPException, Query
from sqlalchemy.orm import Session

from database import Base, SessionLocal, engine
from models import Certificate, ClientDevice, DuplicateAuthorization, Hospital, PrintEvent, Room, User
from schemas import (
    BatchDuplicateCheckIn,
    BatchDuplicateCheckItemOut,
    BatchDuplicateCheckOut,
    BatchDuplicateSummary,
    CertificateIn,
    CertificateOut,
    DeviceRegisterIn,
    DeviceRegisterOut,
    DuplicateAuthorizationIn,
    DuplicateAuthorizationOut,
    HealthOut,
    LoginIn,
    LoginOut,
    PrintEventIn,
    PrintEventOut,
    YearlySummaryItem,
)
from security import hash_password, verify_password

Base.metadata.create_all(bind=engine)

app = FastAPI(title='PT. MSE Printing Backend', version='1.0.0')


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def normalize_text(value: str | None) -> str:
    return (value or '').strip().lower()


def ensure_default_admin(db: Session) -> None:
    username = os.getenv('DEFAULT_ADMIN_USERNAME', 'mseadmin')
    password = os.getenv('DEFAULT_ADMIN_PASSWORD', 'mse12345')
    existing = db.query(User).filter(User.username == username).first()
    if existing:
        return
    db.add(User(username=username, password_hash=hash_password(password), role='admin', is_active=True))
    db.commit()


@app.on_event('startup')
def startup_seed() -> None:
    db = SessionLocal()
    try:
        ensure_default_admin(db)
    finally:
        db.close()


@app.get('/', response_model=HealthOut)
def root() -> HealthOut:
    return HealthOut(status='ok')


@app.post('/auth/login', response_model=LoginOut)
def login(payload: LoginIn, db: Session = Depends(get_db)) -> LoginOut:
    user = db.query(User).filter(User.username == payload.username).first()
    if not user or not verify_password(payload.password, user.password_hash) or not user.is_active:
        raise HTTPException(status_code=401, detail='Invalid credentials')
    return LoginOut(success=True, username=user.username, role=user.role)


@app.post('/auth/duplicate-authorization', response_model=DuplicateAuthorizationOut)
def duplicate_authorization(payload: DuplicateAuthorizationIn, db: Session = Depends(get_db)) -> DuplicateAuthorizationOut:
    user = db.query(User).filter(User.username == payload.username).first()
    if not user or not verify_password(payload.password, user.password_hash) or not user.is_active:
        raise HTTPException(status_code=401, detail='Invalid credentials')
    if user.role not in {'admin', 'supervisor'}:
        raise HTTPException(status_code=403, detail='User is not allowed to authorize duplicate printing')
    return DuplicateAuthorizationOut(success=True, username=user.username, role=user.role)


@app.post('/devices/register', response_model=DeviceRegisterOut)
def register_device(payload: DeviceRegisterIn, db: Session = Depends(get_db)) -> DeviceRegisterOut:
    device = db.query(ClientDevice).filter(ClientDevice.device_code == payload.device_code).first()
    now = datetime.utcnow()
    if not device:
        device = ClientDevice(
            device_code=payload.device_code,
            pc_name=payload.pc_name,
            windows_user=payload.windows_user,
            app_version=payload.app_version,
            last_seen_at=now,
        )
        db.add(device)
    else:
        device.pc_name = payload.pc_name
        device.windows_user = payload.windows_user
        device.app_version = payload.app_version
        device.last_seen_at = now
    db.commit()
    db.refresh(device)
    return DeviceRegisterOut(
        device_code=device.device_code,
        pc_name=device.pc_name,
        windows_user=device.windows_user,
        app_version=device.app_version,
        last_seen_at=device.last_seen_at,
    )


def get_or_create_hospital(db: Session, hospital_name: str) -> Hospital:
    normalized = normalize_text(hospital_name)
    hospital = db.query(Hospital).filter(Hospital.normalized_name == normalized).first()
    if hospital:
        return hospital
    hospital = Hospital(name=hospital_name.strip(), normalized_name=normalized)
    db.add(hospital)
    db.flush()
    return hospital



def get_or_create_room(db: Session, hospital_id, room_name: str | None) -> Room | None:
    if not room_name:
        return None
    normalized = normalize_text(room_name)
    room = db.query(Room).filter(Room.hospital_id == hospital_id, Room.normalized_name == normalized).first()
    if room:
        return room
    room = Room(hospital_id=hospital_id, name=room_name.strip(), normalized_name=normalized)
    db.add(room)
    db.flush()
    return room


@app.post('/certificates/register', response_model=CertificateOut)
def register_certificate(payload: CertificateIn, db: Session = Depends(get_db)) -> CertificateOut:
    cert = db.query(Certificate).filter(Certificate.certificate_number == payload.certificate_number).first()
    hospital = get_or_create_hospital(db, payload.hospital_name)
    room = get_or_create_room(db, hospital.id, payload.room_name)

    if not cert:
        cert = Certificate(
            certificate_number=payload.certificate_number,
            hospital_id=hospital.id,
            room_id=room.id if room else None,
            calibration_date=payload.calibration_date,
            calibration_year=payload.calibration_year,
            source_file_name=payload.source_file_name,
        )
        db.add(cert)
    else:
        cert.hospital_id = hospital.id
        cert.room_id = room.id if room else cert.room_id
        cert.calibration_date = payload.calibration_date or cert.calibration_date
        cert.calibration_year = payload.calibration_year or cert.calibration_year
        cert.source_file_name = payload.source_file_name or cert.source_file_name

    db.commit()
    db.refresh(cert)
    return CertificateOut(
        certificate_number=cert.certificate_number,
        hospital_name=hospital.name,
        room_name=room.name if room else payload.room_name,
        calibration_date=cert.calibration_date,
        calibration_year=cert.calibration_year,
        source_file_name=cert.source_file_name,
    )


@app.post('/certificates/check-duplicates', response_model=BatchDuplicateCheckOut)
def check_duplicates(payload: BatchDuplicateCheckIn, db: Session = Depends(get_db)) -> BatchDuplicateCheckOut:
    numbers = [item.certificate_number for item in payload.items]
    batch_counter = Counter(numbers)
    existing_numbers = {
        row[0] for row in db.query(Certificate.certificate_number).filter(Certificate.certificate_number.in_(numbers)).all()
    }

    results: list[BatchDuplicateCheckItemOut] = []
    duplicates = 0

    for item in payload.items:
        reasons = []
        if item.certificate_number in existing_numbers:
            reasons.append('history')
        if batch_counter[item.certificate_number] > 1:
            reasons.append('batch')

        is_duplicate = bool(reasons)
        if is_duplicate:
            duplicates += 1

        results.append(
            BatchDuplicateCheckItemOut(
                certificate_number=item.certificate_number,
                is_duplicate=is_duplicate,
                duplicate_reason='+'.join(reasons) if reasons else None,
            )
        )

    return BatchDuplicateCheckOut(
        items=results,
        summary=BatchDuplicateSummary(
            total=len(results),
            duplicates=duplicates,
            non_duplicates=len(results) - duplicates,
        ),
    )


@app.post('/print-events', response_model=PrintEventOut)
def create_print_event(payload: PrintEventIn, db: Session = Depends(get_db)) -> PrintEventOut:
    hospital = get_or_create_hospital(db, payload.hospital_name)
    room = get_or_create_room(db, hospital.id, payload.room_name)

    cert = db.query(Certificate).filter(Certificate.certificate_number == payload.certificate_number).first()
    if not cert:
        cert = Certificate(
            certificate_number=payload.certificate_number,
            hospital_id=hospital.id,
            room_id=room.id if room else None,
            calibration_date=payload.calibration_date,
            calibration_year=payload.calibration_year,
            source_file_name=(payload.source_file_path or '').split('/')[-1] if payload.source_file_path else None,
        )
        db.add(cert)
        db.flush()
    else:
        cert.hospital_id = hospital.id
        cert.room_id = room.id if room else cert.room_id
        cert.calibration_date = payload.calibration_date or cert.calibration_date
        cert.calibration_year = payload.calibration_year or cert.calibration_year

    device = None
    if payload.device_code:
        device = db.query(ClientDevice).filter(ClientDevice.device_code == payload.device_code).first()
        if not device:
            device = ClientDevice(
                device_code=payload.device_code,
                pc_name=None,
                windows_user=payload.windows_user,
                app_version=payload.app_version,
                last_seen_at=datetime.utcnow(),
            )
            db.add(device)
            db.flush()
        else:
            device.windows_user = payload.windows_user or device.windows_user
            device.app_version = payload.app_version or device.app_version
            device.last_seen_at = datetime.utcnow()

    event = PrintEvent(
        certificate_id=cert.id,
        printed_at=payload.printed_at,
        print_mode=payload.print_mode,
        is_duplicate_print=payload.is_duplicate_print,
        duplicate_reason=payload.duplicate_reason,
        printer_1_name=payload.printer_1_name,
        printer_2_name=payload.printer_2_name,
        device_id=device.id if device else None,
        source_file_path=payload.source_file_path,
        status=payload.status,
        notes=payload.notes,
    )
    db.add(event)
    db.commit()
    db.refresh(event)

    if payload.is_duplicate_print and payload.windows_user:
        user = db.query(User).filter(User.username == payload.windows_user).first()
        if user:
            auth = DuplicateAuthorization(
                certificate_id=cert.id,
                authorized_by_user_id=user.id,
                reason=payload.duplicate_reason,
                batch_token=None,
            )
            db.add(auth)
            db.commit()

    return PrintEventOut(
        id=str(event.id),
        certificate_number=cert.certificate_number,
        hospital_name=hospital.name,
        room_name=room.name if room else payload.room_name,
        calibration_date=cert.calibration_date,
        calibration_year=cert.calibration_year,
        printed_at=event.printed_at,
        print_mode=event.print_mode,
        is_duplicate_print=event.is_duplicate_print,
        duplicate_reason=event.duplicate_reason,
        printer_1_name=event.printer_1_name,
        printer_2_name=event.printer_2_name,
        source_file_path=event.source_file_path,
        status=event.status,
        device_code=payload.device_code,
    )


@app.get('/print-events', response_model=list[PrintEventOut])
def list_print_events(
    hospital_name: str | None = Query(default=None),
    certificate_number: str | None = Query(default=None),
    calibration_year: int | None = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(PrintEvent, Certificate, Hospital, Room, ClientDevice).join(
        Certificate, PrintEvent.certificate_id == Certificate.id
    ).join(Hospital, Certificate.hospital_id == Hospital.id).outerjoin(Room, Certificate.room_id == Room.id).outerjoin(ClientDevice, PrintEvent.device_id == ClientDevice.id)

    if hospital_name:
        query = query.filter(Hospital.name == hospital_name)
    if certificate_number:
        query = query.filter(Certificate.certificate_number == certificate_number)
    if calibration_year is not None:
        query = query.filter(Certificate.calibration_year == calibration_year)

    rows = query.order_by(PrintEvent.printed_at.desc()).all()
    results = []
    for event, cert, hospital, room, device in rows:
        results.append(PrintEventOut(
            id=str(event.id),
            certificate_number=cert.certificate_number,
            hospital_name=hospital.name,
            room_name=room.name if room else None,
            calibration_date=cert.calibration_date,
            calibration_year=cert.calibration_year,
            printed_at=event.printed_at,
            print_mode=event.print_mode,
            is_duplicate_print=event.is_duplicate_print,
            duplicate_reason=event.duplicate_reason,
            printer_1_name=event.printer_1_name,
            printer_2_name=event.printer_2_name,
            source_file_path=event.source_file_path,
            status=event.status,
            device_code=device.device_code if device else None,
        ))
    return results


@app.get('/summaries/yearly-by-hospital', response_model=list[YearlySummaryItem])
def yearly_by_hospital(db: Session = Depends(get_db)) -> list[YearlySummaryItem]:
    rows = db.query(Certificate, Hospital).join(Hospital, Certificate.hospital_id == Hospital.id).all()
    summary = defaultdict(lambda: defaultdict(int))
    seen = set()
    for cert, hospital in rows:
        year = str(cert.calibration_year) if cert.calibration_year is not None else 'UNKNOWN'
        dedupe_key = (hospital.name, year, cert.certificate_number)
        if dedupe_key in seen:
            continue
        seen.add(dedupe_key)
        summary[hospital.name][year] += 1

    result = []
    for hospital_name, years in sorted(summary.items(), key=lambda x: x[0].lower()):
        result.append(YearlySummaryItem(hospital_name=hospital_name, years=dict(sorted(years.items()))))
    return result
