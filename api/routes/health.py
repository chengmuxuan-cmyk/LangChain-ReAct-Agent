"""
健康检查接口路由
"""
from fastapi import APIRouter
from api.schemas import HealthResponse

router = APIRouter(
    prefix="/health",
    tags=["健康检查"],
    responses={404: {"description": "Not found"}}
)


@router.get("/", response_model=HealthResponse, summary="健康检查")
async def health_check():
    """
    服务健康检查接口
    
    用于监控服务是否正常运行
    """
    return HealthResponse(
        status="healthy",
        version="1.0.0"
    )
