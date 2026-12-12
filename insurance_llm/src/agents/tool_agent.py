import json
import time
import logging
import re

from dotenv import load_dotenv
from pydantic import ValidationError

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.tools import tool
from langchain_core.messages import (
    HumanMessage,
    SystemMessage,
    ToolMessage
)
from langchain_core.output_parsers import StrOutputParser

from src.schemas.tool_schemas import (
    ClaimRequest,
    PolicyRequest,
    EstimateRequest
)

from src.tools.claims import get_claim_details
from src.tools.policy import lookup_policy_coverage
from src.tools.estimates import calculate_repair_estimate


load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Tool 1: Claim details
@tool(args_schema=ClaimRequest)
def claim_details(claim_id: str) -> dict:
    """Get stored claim details for a specific Claim ID."""
    return get_claim_details(claim_id)


# Tool 2: Policy coverage
@tool(args_schema=PolicyRequest)
def policy_coverage(
    policy_number: str,
    incident_date: str,
    damage_type: str
) -> dict:
    """Check policy coverage using deterministic Python rules."""
    return lookup_policy_coverage(
        policy_number,
        incident_date,
        damage_type
    )


# Tool 3: Repair estimate
@tool(args_schema=EstimateRequest)
def repair_estimate(
    damage_type: str,
    vehicle_type: str,
    severity: str
) -> dict:
    """Calculate an indicative repair estimate using the rate card."""
    return calculate_repair_estimate(
        damage_type,
        vehicle_type,
        severity
    )


tools = [
    claim_details,
    policy_coverage,
    repair_estimate
]

tool_map = {
    "claim_details": (ClaimRequest, get_claim_details),
    "policy_coverage": (PolicyRequest, lookup_policy_coverage),
    "repair_estimate": (EstimateRequest, calculate_repair_estimate)
}


llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite"
)

agent = llm.bind_tools(tools)


SYSTEM_PROMPT = """
You are an insurance claims assistant.

Rules:

1. Never invent or guess Claim IDs.
2. Only retrieve claim details when the user provides a Claim ID.
3. For claim-specific coverage, use the stored claim details.
4. For general repair estimates, ask for missing vehicle type
   and severity.
5. Use deterministic tools for coverage and repair calculations.
6. Never invent claim details or repair amounts.
7. All assessments are preliminary and require human review.
8. Never automatically approve, reject or settle claims.
Currency Rules:
All monetary amounts in the synthetic insurance dataset are in INR.
Always display amounts using ₹ or INR, never USD.

The claim's estimated_damage_amount is the stored reported estimate.
The calculate_repair_estimate tool returns a separate indicative repair estimate.

Never confuse these two amounts.
Never invent or convert currencies.
"""


def run_agent(question):

    # Extract explicitly provided Claim ID
    claim_ids = re.findall(
        r"\bCLM-[A-Za-z0-9]+\b",
        question,
        re.IGNORECASE
    )

    text = question.lower()

    # General estimate question without Claim ID
    if not claim_ids:

        estimate_words = [
            "estimate",
            "amount",
            "cost",
            "repair",
            "price"
        ]

        if any(word in text for word in estimate_words):

            return {
                "answer": (
                    "I can calculate an indicative repair estimate. "
                    "Please provide your vehicle type "
                    "(hatchback, sedan or SUV) and damage severity "
                    "(minor, moderate or major). "
                    "You can also provide an existing Claim ID."
                ),
                "tool_trace": []
            }

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=question)
    ]

    trace = []

    # Maximum 5 tool-calling rounds
    for step in range(5):

        response = agent.invoke(messages)
        messages.append(response)

        # No tool requested
        if not response.tool_calls:
            return {
                "answer": StrOutputParser().invoke(response),
                "tool_trace": trace
            }

        for call in response.tool_calls:

            name = call["name"]
            args = call["args"]

            start = time.perf_counter()

            try:
                if name not in tool_map:
                    result = {
                        "ok": False,
                        "error_code": "UNKNOWN_TOOL"
                    }
                    valid_args = {}

                else:
                    schema, function = tool_map[name]

                    validated = schema.model_validate(args)
                    valid_args = validated.model_dump(mode="json")

                    # Prevent guessed Claim IDs
                    if name == "claim_details":
                        requested_id = valid_args["claim_id"]

                        if requested_id.upper() not in [
                            cid.upper() for cid in claim_ids
                        ]:
                            result = {
                                "ok": False,
                                "error_code": "CLAIM_ID_NOT_PROVIDED"
                            }
                        else:
                            result = function(**valid_args)

                    else:
                        result = function(**valid_args)

            except ValidationError:
                valid_args = {}
                result = {
                    "ok": False,
                    "error_code": "INVALID_ARGUMENTS"
                }

            except Exception:
                valid_args = {}
                result = {
                    "ok": False,
                    "error_code": "TOOL_FAILED"
                }

            duration = round(
                (time.perf_counter() - start) * 1000,
                2
            )

            logger.info(
                "Tool=%s Args=%s Status=%s Time=%sms Error=%s",
                name,
                valid_args,
                result.get("ok"),
                duration,
                result.get("error_code")
            )

            trace.append({
                "tool": name,
                "status": result.get("ok"),
                "duration_ms": duration,
                "error_code": result.get("error_code")
            })

            messages.append(
                ToolMessage(
                    content=json.dumps(result),
                    tool_call_id=call["id"]
                )
            )

            # Handle unknown claim
            if result.get("error_code") == "CLAIM_NOT_FOUND":
                return {
                    "answer": "Claim not found.",
                    "tool_trace": trace
                }

            if result.get("error_code") == "CLAIM_ID_NOT_PROVIDED":
                return {
                    "answer": (
                        "Please provide your Claim ID so I can "
                        "retrieve the correct claim details."
                    ),
                    "tool_trace": trace
                }

    return {
        "answer": "Maximum tool execution steps reached.",
        "tool_trace": trace
    }


if __name__ == "__main__":

    question = (
        "Review claim CLM-1004 and provide "
        "an indicative repair estimate."
    )

    result = run_agent(question)

    print("\nAnswer:")
    print(result["answer"])

    print("\nTool Trace:")
    print(result["tool_trace"])