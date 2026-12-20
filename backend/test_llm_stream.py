import asyncio
from app.services.llm_service import stream_chat

async def main():
    print("开始请求本地模型...\n", flush=True)

    async for chunk in stream_chat("请用三点说明烘焙连锁企业为什么需要进行库存管理。"):
        print(chunk, end="", flush=True)

    print("\n\n流式测试结束。")

asyncio.run(main())
