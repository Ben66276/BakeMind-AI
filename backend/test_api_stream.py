import asyncio
import time

import httpx


API_URL = "http://127.0.0.1:8000/api/v1/assistant/chat/stream"


async def main():
    print("正在请求 FastAPI 流式接口...\n")

    start_time = time.perf_counter()
    first_chunk = True

    async with httpx.AsyncClient(timeout=None) as client:
        async with client.stream(
            "POST",
            API_URL,
            json={
                "message": "请用三点说明烘焙连锁企业为什么需要进行库存管理。"
            }
        ) as response:

            print("HTTP 状态码：", response.status_code)
            response.raise_for_status()

            async for chunk in response.aiter_text():
                if chunk:
                    if first_chunk:
                        elapsed = time.perf_counter() - start_time
                        print(f"\n首段内容耗时：{elapsed:.2f} 秒\n")
                        first_chunk = False

                    print(chunk, end="", flush=True)

    total_time = time.perf_counter() - start_time
    print(f"\n\n请求完成，总耗时：{total_time:.2f} 秒")


if __name__ == "__main__":
    asyncio.run(main())