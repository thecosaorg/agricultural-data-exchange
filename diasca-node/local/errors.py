from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException


class Problem(BaseModel):
    field: str
    problem: str
    correction: str


class Failure(BaseModel):
    errors: list[Problem]


def install(app):
    app.version = "2.0.0-local"

    @app.exception_handler(RequestValidationError)
    async def validation(request, exc):
        return JSONResponse(status_code=422, content={"errors": [
            {"field": ".".join(map(str, e["loc"])), "problem": e["msg"],
             "correction": "Supply the required value using the OpenAPI type and constraints."}
            for e in exc.errors()]})

    @app.exception_handler(HTTPException)
    async def failure(request, exc):
        field = request.url.path
        hint = {404: "Use an existing record ID.", 409: "Check the linked record IDs and prerequisites.",
                422: "Supply valid fields and a 2D WGS84 geometry.",
                502: "Check the provider response and geometry.",
                503: "Check provider access, credentials and quota.",
                504: "Check provider availability before retrying."}.get(exc.status_code, "Check the API contract.")
        return JSONResponse(status_code=exc.status_code, content={"errors": [
            {"field": field, "problem": str(exc.detail), "correction": hint}]})
