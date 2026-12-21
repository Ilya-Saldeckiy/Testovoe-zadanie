from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, Path, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.exceptions import HTTPException

from app.db import PDF, PUBLIC_NUMBER, engine, sessions
from app.domain import Stage
from app.repository import find_public
from app.schemas import Error, ErrorDetail, OrderView
from app.service import project


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    try:
        yield
    finally:
        await engine.dispose()


app = FastAPI(
    title="Кабинет покупателя",
    version="1.0",
    lifespan=lifespan,
    responses={code: {"model": Error} for code in (404, 422, 503, 500)},
)


def error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        Error(error=ErrorDetail(code=code, message=message)).model_dump(),
        status_code=status,
    )


@app.exception_handler(HTTPException)
async def http_error(_: Request, exc: HTTPException) -> JSONResponse:
    if exc.status_code == 503:
        return error(503, "unavailable", "Сервис временно недоступен")
    if exc.status_code == 405:
        response = error(405, "method_not_allowed", "Метод недоступен")
        if exc.headers and "Allow" in exc.headers:
            response.headers["Allow"] = exc.headers["Allow"]
        return response
    return error(exc.status_code, "not_found", "Ресурс не найден")


@app.exception_handler(RequestValidationError)
async def invalid(_: Request, exc: RequestValidationError) -> JSONResponse:
    return error(422, "invalid_request", "Проверьте параметры запроса")


@app.exception_handler(SQLAlchemyError)
async def unavailable(_: Request, exc: SQLAlchemyError) -> JSONResponse:
    return error(503, "unavailable", "Сервис временно недоступен")


@app.exception_handler(Exception)
async def failure(_: Request, exc: Exception) -> JSONResponse:
    return error(500, "internal_error", "Внутренняя ошибка сервиса")


async def database() -> AsyncIterator[AsyncSession]:
    async with sessions() as session:
        yield session


Session = Annotated[AsyncSession, Depends(database)]


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/ready")
async def ready(session: Session) -> dict[str, str]:
    data = await find_public(session, PUBLIC_NUMBER)
    if not data or not data.items or not data.history:
        raise HTTPException(503)
    return {"status": "ready"}


async def get_order(
    order_id: Annotated[str, Path(pattern=r"^[0-9]{1,32}$")],
    session: Session,
    scenario: Stage = Stage.CURRENT,
) -> OrderView:
    data = await find_public(session, order_id)
    if data is None:
        raise HTTPException(404)
    return project(data, scenario)


OrderResponse = Annotated[OrderView, Depends(get_order)]
ROUTE = "/api/v1/orders/{order_id}"


@app.get(ROUTE)
async def order(view: OrderResponse) -> OrderView:
    return view


@app.get(
    ROUTE + "/invoice/download",
    response_class=FileResponse,
    responses={200: {"content": {"application/pdf": {}}}},
)
async def download(view: OrderResponse) -> FileResponse:
    if not view.invoice.url:
        raise HTTPException(404)
    return FileResponse(
        PDF,
        media_type="application/pdf",
        filename=PDF.name,
        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"},
    )
