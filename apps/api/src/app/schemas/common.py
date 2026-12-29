from pydantic import BaseModel


class Envelope[T](BaseModel):
    success: bool = True
    data: T


class ErrorBody(BaseModel):
    code: str
    message: str
    details: object | None = None


class ErrorEnvelope(BaseModel):
    success: bool = False
    error: ErrorBody


class HealthStatus(BaseModel):
    status: str
