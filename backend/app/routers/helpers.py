import json
from typing import Type, TypeVar
from pydantic import BaseModel, ValidationError
from starlette.exceptions import HTTPException
from starlette.requests import Request

T = TypeVar("T", bound=BaseModel)


async def parse_json_body(request: Request, model_cls: Type[T]) -> T:
    try:
        raw = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON request body")
    try:
        return model_cls.model_validate(raw)
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=json.loads(exc.json()))
