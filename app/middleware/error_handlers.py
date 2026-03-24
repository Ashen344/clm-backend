from datetime import datetime
from fastapi import Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from app.exceptions import CLMException


async def clm_exception_handler(request: Request, exc: CLMException):
    """Mirrors AbstractController.handleSkillMentorException"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "message": exc.detail,
            "error_code": exc.error_code,
            "timestamp": datetime.utcnow().isoformat(),
        },
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Mirrors AbstractController.handleValidationExceptions"""
    errors = {}
    for error in exc.errors():
        field = ".".join(str(loc) for loc in error["loc"] if loc != "body")
        errors[field] = error["msg"]

    return JSONResponse(
        status_code=422,
        content={
            "message": "Validation failed",
            "error_code": "VALIDATION_ERROR",
            "timestamp": datetime.utcnow().isoformat(),
            "validation_errors": errors,
        },
    )


async def generic_exception_handler(request: Request, exc: Exception):
    """Mirrors AbstractController.handleGenericException"""
    return JSONResponse(
        status_code=500,
        content={
            "message": "An unexpected error occurred",
            "error_code": "INTERNAL_SERVER_ERROR",
            "timestamp": datetime.utcnow().isoformat(),
        },
    )
