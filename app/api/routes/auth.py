from fastapi import APIRouter

router = APIRouter()


@router.post("/login")
def login() -> dict[str, str]:
    return {"message": "Implement login here"}


@router.post("/duplicate-authorization")
def duplicate_authorization() -> dict[str, str]:
    return {"message": "Implement duplicate authorization here"}
