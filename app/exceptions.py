from fastapi import HTTPException


class CLMException(HTTPException):
    """
    Custom exception — mirrors SkillMentorException pattern.
    Usage: raise CLMException(404, "Contract not found")
    """
    def __init__(self, status_code: int, message: str, error_code: str = None):
        self.error_code = error_code or self._default_error_code(status_code)
        super().__init__(status_code=status_code, detail=message)

    @staticmethod
    def _default_error_code(status_code: int) -> str:
        codes = {
            400: "BAD_REQUEST",
            401: "UNAUTHORIZED",
            403: "FORBIDDEN",
            404: "NOT_FOUND",
            409: "CONFLICT",
            422: "VALIDATION_ERROR",
            500: "INTERNAL_SERVER_ERROR",
        }
        return codes.get(status_code, "UNKNOWN_ERROR")
