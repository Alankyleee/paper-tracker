"""聊天对话端点"""
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select

from app.api.deps import CurrentUser, DB
from app.models import ChatSession, ChatMessage
from app.schemas import (
    ChatSession as ChatSessionSchema,
    ChatSessionCreate,
    ChatMessage as ChatMessageSchema,
    ChatMessageCreate,
)

router = APIRouter()


@router.post("/sessions", response_model=ChatSessionSchema, status_code=status.HTTP_201_CREATED)
async def create_chat_session(
    session_in: ChatSessionCreate,
    current_user: CurrentUser,
    db: DB,
):
    """
    创建新的对话会话

    - **title**: 会话标题
    - **model_config_id**: 使用的 AI 模型配置 ID (可选,默认使用用户的默认配置)
    """
    # 如果没有指定模型,使用默认模型
    if not session_in.model_config_id:
        from app.models import AIProvider

        stmt = select(AIProvider).where(
            AIProvider.user_id == current_user.id,
            AIProvider.is_default == True,
        )
        result = await db.execute(stmt)
        default_provider = result.scalar_one_or_none()

        if not default_provider:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No default AI provider configured. Please configure an AI provider first.",
            )

        model_config_id = default_provider.id
    else:
        model_config_id = session_in.model_config_id

    session = ChatSession(
        user_id=current_user.id,
        title=session_in.title,
        model_config_id=model_config_id,
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)

    return ChatSessionSchema.model_validate(session)


@router.get("/sessions", response_model=list[ChatSessionSchema])
async def list_chat_sessions(
    current_user: CurrentUser,
    db: DB,
):
    """获取所有对话会话"""
    stmt = select(ChatSession).where(ChatSession.user_id == current_user.id)
    stmt = stmt.order_by(ChatSession.updated_at.desc())

    result = await db.execute(stmt)
    sessions = result.scalars().all()

    # 添加消息数量
    session_list = []
    for session in sessions:
        # 统计消息数
        count_stmt = select(ChatMessage).where(ChatMessage.session_id == session.id)
        count_result = await db.execute(count_stmt)
        message_count = len(count_result.scalars().all())

        session_dict = {
            **ChatSessionSchema.model_validate(session).model_dump(),
            "message_count": message_count,
        }
        session_list.append(ChatSessionSchema(**session_dict))

    return session_list


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_chat_session(
    session_id: str,
    current_user: CurrentUser,
    db: DB,
):
    """删除对话会话"""
    stmt = select(ChatSession).where(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id,
    )
    result = await db.execute(stmt)
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found",
        )

    await db.delete(session)
    await db.commit()

    return None


@router.post("/sessions/{session_id}/messages")
async def create_chat_message(
    session_id: str,
    message_in: ChatMessageCreate,
    current_user: CurrentUser,
    db: DB,
):
    """
    发送消息 (RAG 检索 + AI 回答)

    TODO: 实现完整的 RAG 流程
    1. 保存用户消息
    2. 基于用户消息进行向量检索 (RAG)
    3. 构建包含检索结果的 prompt
    4. 调用 AI 模型生成回答
    5. 保存 AI 回答 (包含引用)
    6. 支持流式输出 (SSE)
    """
    # 验证会话
    stmt = select(ChatSession).where(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id,
    )
    result = await db.execute(stmt)
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found",
        )

    # 保存用户消息
    user_message = ChatMessage(
        session_id=session_id,
        role="user",
        content=message_in.content,
        citations=None,
    )
    db.add(user_message)
    await db.commit()

    # TODO: 实现 RAG 检索和 AI 回答
    return {
        "message": "Chat feature is not yet fully implemented",
        "user_message_id": str(user_message.id),
        "session_id": session_id,
    }


@router.get("/sessions/{session_id}/messages", response_model=list[ChatMessageSchema])
async def get_chat_messages(
    session_id: str,
    current_user: CurrentUser,
    db: DB,
):
    """获取会话历史"""
    # 验证会话
    stmt = select(ChatSession).where(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id,
    )
    result = await db.execute(stmt)
    session = result.scalar_one_or_none()

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found",
        )

    # 获取消息
    stmt = select(ChatMessage).where(ChatMessage.session_id == session_id)
    stmt = stmt.order_by(ChatMessage.created_at.asc())

    result = await db.execute(stmt)
    messages = result.scalars().all()

    return [ChatMessageSchema.model_validate(m) for m in messages]
