from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.copilot import CopilotRequest, CopilotResponse
from app.services.copilot import answer_copilot_question
from app.core.logging import logger

from app.auth.dependencies import get_current_user
from app.models.user import User

router = APIRouter(prefix="/copilot", tags=["copilot"])


@router.post("/{transaction_id}/ask", response_model=CopilotResponse)
def ask_copilot(
    transaction_id: str,
    payload: CopilotRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    POST /api/copilot/{transaction_id}/ask
    Ask natural-language questions about the current case.
    Grounded on case context, advisory only.
    """
    try:
        return answer_copilot_question(db, transaction_id, payload.question)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Copilot processing failed for {transaction_id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Copilot processing failed. Please verify AI provider configuration.")
