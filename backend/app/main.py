"""Study Suspects backend. Run `alembic upgrade head` before starting."""
import os
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi import HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app import config  # load backend/.env before application modules
from app.api.routes import router

app = FastAPI(title='Study Suspects API', version='0.2.0')
app.add_middleware(
    CORSMiddleware,
    allow_origins=[s.strip() for s in os.getenv('FRONTEND_ORIGIN', 'http://localhost:3000').split(',') if s.strip()],
    allow_credentials=False,
    allow_methods=['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS'],
    allow_headers=['Authorization', 'Content-Type', 'Idempotency-Key', 'X-Request-ID'],
    expose_headers=['Retry-After'],
)

@app.exception_handler(RequestValidationError)
async def bad_validation(_request: Request, exc: RequestValidationError):
    # Do not echo submitted lecture text, questions or credentials into response/logs.
    return JSONResponse(status_code=422, content={'error_code': 'INVALID_INPUT', 'message': 'Check the required fields and input format.'})

@app.exception_handler(HTTPException)
async def api_error(_request: Request, exc: HTTPException):
    if isinstance(exc.detail, dict) and 'error_code' in exc.detail:
        return JSONResponse(status_code=exc.status_code, content=exc.detail, headers=exc.headers)
    if exc.status_code == 404:
        return JSONResponse(status_code=404, content={'error_code': 'NOT_FOUND', 'message': 'Resource not found.'})
    return JSONResponse(status_code=exc.status_code, content={'error_code': 'HTTP_ERROR', 'message': str(exc.detail)}, headers=exc.headers)

app.include_router(router)
