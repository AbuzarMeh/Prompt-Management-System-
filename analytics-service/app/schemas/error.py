from datetime import datetime
from typing import Optional
from pydantic import BaseModel


class ErrorResponse(BaseModel):
    """
    Mirrors com.ats.prompt_service.exception.ErrorResponse /
    com.ats.prompt_review_service.prompt_review.exception.ErrorResponse,
    so a client handling errors from all three services sees one
    consistent shape regardless of which service responded.
    """
    timestamp: datetime
    status: int
    error: str
    message: str
    path: str
    validationErrors: Optional[dict] = None