from fastapi import APIRouter

router = APIRouter()


@router.post("/register")
def register_device() -> dict[str, str]:
    return {"message": "Implement device registration here"}
