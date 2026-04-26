from fastapi import APIRouter

router = APIRouter()


@router.post("/check-duplicates")
def check_duplicates() -> dict[str, str]:
    return {"message": "Implement duplicate check here"}


@router.post("/register")
def register_certificate() -> dict[str, str]:
    return {"message": "Implement certificate registration here"}
