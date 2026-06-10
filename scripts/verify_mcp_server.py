from __future__ import annotations

import asyncio
import json
import os
import uuid

from mcp import ClientSession
from mcp.client.streamable_http import (
    streamable_http_client,
)


MCP_SERVER_URL = os.getenv(
    "MCP_SERVER_URL",
    "http://localhost:8000/mcp",
)

THREAD_ID = os.getenv(
    "MCP_SMOKE_THREAD_ID",
    "demo-mcp-smoke-" + uuid.uuid4().hex[:8],
)


async def main() -> None:
    async with streamable_http_client(
        MCP_SERVER_URL
    ) as (
        read_stream,
        write_stream,
        _,
    ):
        async with ClientSession(
            read_stream,
            write_stream,
        ) as session:
            await session.initialize()

            tools_response = (
                await session.list_tools()
            )

            tool_names = sorted(
                tool.name
                for tool in tools_response.tools
            )

            print(
                "Available MCP tools:",
                tool_names,
            )

            required_tools = {
                "save_insurance_lead",
                "list_insurance_leads",
            }

            assert required_tools.issubset(
                set(tool_names)
            )

            save_result = await session.call_tool(
                "save_insurance_lead",
                arguments={
                    "thread_id": THREAD_ID,
                    "name": "ลูกค้าทดสอบ MCP",
                    "occupation": "วิศวกร",
                    "income": 55000,
                    "phone": "0899999999",
                    "interested_product": "คุ้มมั่งมี 18/9",
                },
            )

            print(
                "Save result is error:",
                save_result.isError,
            )

            print(
                "Save result payload:",
                json.dumps(
                    save_result.model_dump(
                        by_alias=True,
                    ),
                    ensure_ascii=False,
                    indent=2,
                    default=str,
                ),
            )

            assert not save_result.isError

            list_result = await session.call_tool(
                "list_insurance_leads",
                arguments={
                    "thread_id": THREAD_ID,
                },
            )

            print(
                "List result is error:",
                list_result.isError,
            )

            list_payload = json.dumps(
                list_result.model_dump(
                    by_alias=True,
                ),
                ensure_ascii=False,
                indent=2,
                default=str,
            )

            print(
                "List result payload:",
                list_payload,
            )

            assert not list_result.isError
            assert THREAD_ID in list_payload

            print()
            print(
                "MCP Streamable HTTP smoke test: PASS"
            )


if __name__ == "__main__":
    asyncio.run(
        main()
    )
