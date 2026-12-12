import time
import uuid
import logging

from langgraph.graph import StateGraph, START, END

from src.workflows.checkpointer import checkpointer
from langgraph.errors import GraphInterrupt
from src.workflows.state import ClaimState

from src.workflows.nodes import (
    load_claim,
    check_policy,
    retrieve_evidence,
    calculate_estimate,
    prepare_assessment,
    human_review
)

from src.workflows.routing import route_assessment


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def trace_node(name, function):

    def wrapper(state):

        start = time.perf_counter()

        try:
            result = function(state)
            status = result.get("status", "completed")
        except GraphInterrupt:
            logger.info("Node=%s Status=awaiting_human_review", name)
            raise

        except Exception:
            logger.exception("Node failed: %s", name)
            raise

        duration = round(
            (time.perf_counter() - start) * 1000, 2
        )

        logger.info(
            "Node=%s Time=%sms Status=%s",
            name, duration, status
        )

        result["trace"] = [{
            "node": name,
            "duration_ms": duration,
            "status": status,
            "summary": "Node completed"
        }]

        return result

    return wrapper


def check_claim(state):

    if state.get("status") == "error":
        return "end"

    return "continue"


# Create graph
workflow = StateGraph(ClaimState)


# Add six nodes
workflow.add_node("load_claim", trace_node("load_claim", load_claim))
workflow.add_node("check_policy", trace_node("check_policy", check_policy))
workflow.add_node("retrieve_evidence", trace_node("retrieve_evidence", retrieve_evidence))
workflow.add_node("calculate_estimate", trace_node("calculate_estimate", calculate_estimate))
workflow.add_node("prepare_assessment", trace_node("prepare_assessment", prepare_assessment))
workflow.add_node("route_assessment", trace_node("route_assessment", route_assessment))
workflow.add_node(
    "human_review",
    trace_node("human_review", human_review)
)


# Connect nodes
workflow.add_edge(START, "load_claim")

workflow.add_conditional_edges(
    "load_claim",
    check_claim,
    {
        "end": END,
        "continue": "check_policy"
    }
)

workflow.add_edge("check_policy", "retrieve_evidence")
workflow.add_edge("retrieve_evidence", "calculate_estimate")
workflow.add_edge("calculate_estimate", "prepare_assessment")
workflow.add_edge("prepare_assessment", "route_assessment")
workflow.add_edge("route_assessment", "human_review")
workflow.add_edge("human_review", END)


# Compile with SQLite checkpoint
graph = workflow.compile(checkpointer=checkpointer)


def run_assessment(claim_id):

    result = graph.invoke(
        {
            "claim_id": claim_id,
            "errors": [],
            "trace": []
        },
        config={
            "configurable": {
                "thread_id": str(uuid.uuid4())
            },
            "recursion_limit": 15
        }
    )

    return result


if __name__ == "__main__":

    result = run_assessment("CLM-1004")

    print("\nClaim ID:", result["claim_id"])
    print("Status:", result["status"])
    print("Coverage:", result["policy_result"]["coverage_result"])
    print("Estimate:", result["estimate"]["total"])
    print("Errors:", result.get("errors"))
    print("Trace:", result.get("trace"))