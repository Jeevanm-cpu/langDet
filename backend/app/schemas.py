from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class DetectRequest(BaseModel):
    text: str = Field(..., max_length=20000)
    mode: Literal["document", "segments"] = "document"


class BatchRequest(BaseModel):
    texts: List[str] = Field(..., min_length=1, max_length=50)
    mode: Literal["document", "segments"] = "document"


class Alternative(BaseModel):
    language: str
    code: str
    probability: float


class DetectResponse(BaseModel):
    language: Optional[str]
    native_name: Optional[str]
    iso_code: Optional[str]
    confidence: float
    script: str
    status: Literal["ok", "uncertain", "insufficient"]
    message: str
    alternatives: List[Alternative]
    stats: dict
    model: str
    calibrated: bool
    detection_ms: float
    segments: Optional[List[dict]] = None
