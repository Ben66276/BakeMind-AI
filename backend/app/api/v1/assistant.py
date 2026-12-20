
import logging

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from app.core.database import get_db
from app.services.assistant_service import chat
from app.services.llm_service import stream_chat


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/assistant",
    tags=["AI经营助手"]
)


class ChatRequest(BaseModel):
    message: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="用户输入的经营问题"
    )


# =====================================================
# 原有接口：基于规则和数据库的经营分析
# =====================================================

@router.post("/chat")
def assistant_chat(
    request: ChatRequest,
    db: Session = Depends(get_db)
):
    try:
        result = chat(db, request.message.strip())
        return result

    except SQLAlchemyError:
        logger.exception("[Assistant] 经营数据库查询失败")

        raise HTTPException(
            status_code=500,
            detail="经营数据库查询失败，请检查数据库连接。"
        )

    except Exception:
        logger.exception("[Assistant] 经营分析服务异常")

        raise HTTPException(
            status_code=500,
            detail="AI经营分析服务暂时不可用。"
        )


# =====================================================
# 新接口：DeepSeek Function Calling + MySQL + 流式回答
# =====================================================

@router.post("/chat/stream")
async def assistant_chat_stream(
    request: ChatRequest,
    db: Session = Depends(get_db)
):
    message = request.message.strip()

    if not message:
        raise HTTPException(
            status_code=400,
            detail="问题内容不能为空。"
        )

    async def generate():
        try:
            async for chunk in stream_chat(message, db):
                yield chunk

        except Exception:
            logger.exception(
                "[Assistant] Function Calling 流式服务异常"
            )

            yield (
                "\n\n[AI经营分析服务暂时不可用，"
                "请检查模型服务和数据库连接后重试。]"
            )

    return StreamingResponse(
        generate(),
        media_type="text/plain; charset=utf-8",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )
