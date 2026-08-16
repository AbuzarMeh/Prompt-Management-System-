from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class ErrorResponse(BaseModel):
    """
    Flat error shape matching prompt-service/prompt-review-service's
    JwtAuthenticationFilter.java output and analytics-service's
    ErrorResponse — kept identical here so ml-service's 401s look
    the same as the other three services to any caller.
    """
    timestamp: datetime
    status: int
    error: str
    message: str
    path: str
    validationErrors: Optional[dict] = None