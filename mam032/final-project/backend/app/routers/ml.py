import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from ..config import settings
from ..security import require_staff

router = APIRouter(prefix="/ml", tags=["ml"])


class DuplicateRequest(BaseModel):
    # This used to be {text, location, room}, which never matched what the ML
    # service expects ({text, campus, apartment, building_no}) -> always 422.
    text: str
    campus: str | None = None
    apartment: str | None = None
    building_no: int | None = None


@router.post("/find-duplicates", dependencies=[Depends(require_staff)])
async def find_duplicates(req: DuplicateRequest):
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            res = await client.post(
                f"{settings.ML_SERVICE_URL}/find-duplicates",
                json=req.model_dump(),
            )
            res.raise_for_status()
            return res.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise HTTPException(status_code=503, detail="ML service unavailable") from exc
