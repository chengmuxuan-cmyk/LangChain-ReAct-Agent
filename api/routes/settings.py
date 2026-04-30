"""Application settings routes."""
from fastapi import APIRouter, HTTPException

from api.schemas import AppSettingsResponse, AppSettingsUpdateRequest
from api.services.app_settings import read_settings, save_settings


router = APIRouter(prefix="/settings", tags=["settings"], responses={404: {"description": "Not found"}})


@router.get("/", response_model=AppSettingsResponse, summary="get app settings")
async def get_settings():
    try:
        return AppSettingsResponse(success=True, settings=read_settings())
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"读取设置失败: {exc}") from exc


@router.put("/", response_model=AppSettingsResponse, summary="update app settings")
async def update_settings(payload: AppSettingsUpdateRequest):
    try:
        patch = payload.model_dump(exclude_none=True)
        return AppSettingsResponse(success=True, settings=save_settings(patch))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"保存设置失败: {exc}") from exc
