"""AI 提供商配置端点"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select

from app.api.deps import CurrentUser, DB
from app.core.security import encrypt_api_key
from app.models import AIProvider
from app.schemas import (
    AIProvider as AIProviderSchema,
    AIProviderCreate,
    AIProviderUpdate,
    SupportedModelsResponse,
)

router = APIRouter()


@router.get("", response_model=list[AIProviderSchema])
async def list_ai_providers(
    current_user: CurrentUser,
    db: DB,
):
    """获取用户配置的所有 AI 提供商"""
    stmt = select(AIProvider).where(AIProvider.user_id == current_user.id)
    result = await db.execute(stmt)
    providers = result.scalars().all()

    return [AIProviderSchema.model_validate(p) for p in providers]


@router.post("", response_model=AIProviderSchema, status_code=status.HTTP_201_CREATED)
async def create_ai_provider(
    provider_in: AIProviderCreate,
    current_user: CurrentUser,
    db: DB,
):
    """
    添加新的 AI 提供商配置

    - **provider**: 提供商类型 (openai, anthropic, deepseek, google, mistral, custom)
    - **model_name**: 模型名称
    - **base_url**: API base URL (可选,custom 时必填)
    - **api_key**: API key (会被加密存储)
    - **is_default**: 是否设为默认
    """
    # 如果设为默认,取消其他默认
    if provider_in.is_default:
        stmt = select(AIProvider).where(
            AIProvider.user_id == current_user.id,
            AIProvider.is_default == True,
        )
        result = await db.execute(stmt)
        defaults = result.scalars().all()
        for d in defaults:
            d.is_default = False

    # 创建配置
    provider = AIProvider(
        user_id=current_user.id,
        provider=provider_in.provider,
        model_name=provider_in.model_name,
        base_url=provider_in.base_url,
        api_key_encrypted=encrypt_api_key(provider_in.api_key),
        is_default=provider_in.is_default,
    )
    db.add(provider)
    await db.commit()
    await db.refresh(provider)

    return AIProviderSchema.model_validate(provider)


@router.put("/{provider_id}", response_model=AIProviderSchema)
async def update_ai_provider(
    provider_id: str,
    provider_in: AIProviderUpdate,
    current_user: CurrentUser,
    db: DB,
):
    """更新 AI 提供商配置"""
    stmt = select(AIProvider).where(
        AIProvider.id == provider_id,
        AIProvider.user_id == current_user.id,
    )
    result = await db.execute(stmt)
    provider = result.scalar_one_or_none()

    if not provider:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider not found",
        )

    # 如果设为默认,取消其他默认
    if provider_in.is_default and not provider.is_default:
        stmt = select(AIProvider).where(
            AIProvider.user_id == current_user.id,
            AIProvider.is_default == True,
        )
        result = await db.execute(stmt)
        defaults = result.scalars().all()
        for d in defaults:
            d.is_default = False

    # 更新字段
    update_data = provider_in.model_dump(exclude_unset=True)

    # 加密 API key
    if "api_key" in update_data:
        update_data["api_key_encrypted"] = encrypt_api_key(update_data.pop("api_key"))

    for field, value in update_data.items():
        setattr(provider, field, value)

    await db.commit()
    await db.refresh(provider)

    return AIProviderSchema.model_validate(provider)


@router.delete("/{provider_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_ai_provider(
    provider_id: str,
    current_user: CurrentUser,
    db: DB,
):
    """删除 AI 提供商配置"""
    stmt = select(AIProvider).where(
        AIProvider.id == provider_id,
        AIProvider.user_id == current_user.id,
    )
    result = await db.execute(stmt)
    provider = result.scalar_one_or_none()

    if not provider:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider not found",
        )

    await db.delete(provider)
    await db.commit()

    return None


@router.get("/supported", response_model=SupportedModelsResponse)
async def get_supported_models():
    """
    获取支持的模型列表

    返回系统内置的推荐模型配置
    """
    return SupportedModelsResponse()
