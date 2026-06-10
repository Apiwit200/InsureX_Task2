from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from lead_db import (
    LeadPayload,
    list_lead_records,
    save_lead_record,
)


mcp = FastMCP(
    "InsureX Lead Collection",
    json_response=True,
)


@mcp.tool()
def save_insurance_lead(
    thread_id: str,
    name: str,
    occupation: str,
    income: float,
    phone: str,
    interested_product: str = "unspecified",
) -> dict[str, Any]:
    """
    Validate and save an insurance-sales lead.

    Use this only after the customer explicitly confirms
    that the extracted information may be stored.
    """
    payload = LeadPayload(
        name=name,
        occupation=occupation,
        income=income,
        phone=phone,
        interested_product=interested_product,
    )

    return save_lead_record(
        payload=payload,
        thread_id=thread_id,
    )


@mcp.tool()
def list_insurance_leads(
    thread_id: str | None = None,
) -> list[dict[str, Any]]:
    """
    List stored insurance leads.

    Optionally limit the results to one conversation thread.
    """
    return list_lead_records(
        thread_id=thread_id,
    )


if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
    )
