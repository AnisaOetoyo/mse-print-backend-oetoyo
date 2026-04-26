from fastapi import APIRouter

router = APIRouter()


@router.get("/yearly-by-hospital")
def yearly_by_hospital() -> dict[str, str]:
    return {"message": "Implement yearly summary here"}
