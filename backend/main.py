import os

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from dotenv import load_dotenv

from exceptions import AppError
from logging_config import configure_logging
from models import CopyRequest, CopyResponse, CompetitorRequest, CompetitorResponse, ErrorResponse, HealthCheck
from services.copy_service import generate_copy_response
from services.competitor_service import get_competitors_response

# 加载环境变量
load_dotenv()
logger = configure_logging()

app = FastAPI(
    title="AmzFlow API",
    description="竞品驱动的亚马逊电商内容自动化工具API",
    version="0.1.0"
)

# 配置CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 在生产环境中应限制为特定域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def build_error_response(status_code: int, code: str, message: str, details: dict | None = None) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "details": details or {},
            }
        },
    )

@app.get("/", response_model=HealthCheck)
async def root():
    """根路径健康检查"""
    return HealthCheck()

@app.get("/health", response_model=HealthCheck)
async def health_check():
    """健康检查端点"""
    return HealthCheck()


@app.exception_handler(AppError)
async def handle_app_error(request: Request, exc: AppError):
    logger.warning("Handled app error on %s: %s", request.url.path, exc.code)
    return build_error_response(exc.status_code, exc.code, exc.message, exc.details)


@app.exception_handler(RequestValidationError)
async def handle_validation_error(request: Request, exc: RequestValidationError):
    logger.warning("Request validation failed on %s", request.url.path)
    return build_error_response(
        422,
        "VALIDATION_ERROR",
        "请求参数不合法",
        {"fields": exc.errors()},
    )


@app.exception_handler(Exception)
async def handle_unexpected_error(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s", request.url.path)
    return build_error_response(
        500,
        "INTERNAL_ERROR",
        "服务内部错误，请稍后重试",
    )


@app.post(
    "/api/competitors",
    response_model=CompetitorResponse,
    responses={
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
    },
)
async def get_competitors(request: CompetitorRequest):
    """
    获取关键词的Top 3竞品数据
    """
    return await get_competitors_response(request)


@app.post(
    "/api/copy",
    response_model=CopyResponse,
    responses={
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
)
async def generate_copy(request: CopyRequest):
    """
    基于已落盘的竞品记录生成规则版文案
    """
    return generate_copy_response(request)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=int(os.getenv("BACKEND_PORT", 8000)),
        reload=True
    )
