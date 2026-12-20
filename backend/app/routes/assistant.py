from typing import Optional
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.services.assistant_service import answer_farmer_question

router = APIRouter(prefix="/api/assistant", tags=["AI Voice Assistant"])


class AssistantQueryRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)
    language: str = "en"
    crop: Optional[str] = None
    soil_type: Optional[str] = None


@router.post("/ask")
def ask_voice_assistant(payload: AssistantQueryRequest, db: Session = Depends(get_db)):
    return answer_farmer_question(
        db,
        question=payload.question,
        preferred_lang=payload.language,
        crop=payload.crop,
        soil_type=payload.soil_type,
    )
