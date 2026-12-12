import re

from typing import Literal
from pydantic import BaseModel, Field
from dotenv import load_dotenv

from langchain_google_genai import ChatGoogleGenerativeAI

from src.agents.policy_agent import run_policy_agent
from src.agents.tool_agent import run_agent


load_dotenv()


# Allowed routing options
class AgentRoute(BaseModel):
    agent: Literal[
        "policy_agent",
        "claims_agent",
        "direct"
    ] = Field(description="Agent selected for the user's question")


# Gemini supervisor
llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite"
)

router = llm.with_structured_output(AgentRoute)


def supervisor_agent(question, session_id="default"):

    text = question.lower().strip()

    # Handle greetings without Gemini
    if text in ["hi", "hello", "hey"]:
        return {
            "answer": "Hello! How can I help with your insurance?",
            "agent": "supervisor"
        }

    # Handle capability questions without Gemini
    if text in [
        "how can you help me",
        "what can you do",
        "what do you do"
    ]:
        return {
            "answer": (
                "I'm your KnowledgeHub Insurance Assistant. "
                "I can explain insurance policies, check claim details, "
                "and calculate indicative repair estimates. "
                "How can I help you?"
            ),
            "agent": "supervisor"
        }

    # Explicit Claim ID always goes to Claims Agent
    claim_id = re.search(
        r"\bCLM-[A-Za-z0-9]+\b",
        question,
        re.IGNORECASE
    )

    if claim_id:
        selected_agent = "claims_agent"

    else:
        # Gemini selects the appropriate specialist
        prompt = f"""
        You are a supervisor for an insurance assistant.

        Select exactly one agent:

        policy_agent:
        Questions about insurance policies, coverage wording,
        exclusions, claim procedures and required documents.

        claims_agent:
        Questions about claim status, repair estimates,
        claim-specific coverage checks and vehicle damage.

        direct:
        Greetings, general capabilities and questions
        unrelated to insurance.

        Never invent claim IDs or claim information.

        User question: {question}
        """

        try:
            decision = router.invoke(prompt)
            selected_agent = decision.agent

        except Exception:
            return {
                "answer": (
                    "I couldn't process your question right now. "
                    "Please try again."
                ),
                "agent": "supervisor"
            }

    # Claims Agent
    if selected_agent == "claims_agent":

        result = run_agent(question)

        return {
            **result,
            "agent": "claims_agent"
        }

    # Policy Agent
    if selected_agent == "policy_agent":

        result = run_policy_agent(question, session_id)

        return {
            **result,
            "agent": "policy_agent"
        }

    # Unrelated questions
    return {
        "answer": (
            "I'm your KnowledgeHub Insurance Assistant. "
            "I can help explain insurance policies, check claims, "
            "and calculate indicative repair estimates. "
            "What would you like help with?"
        ),
        "agent": "supervisor"
    }


if __name__ == "__main__":

    questions = [
        
        "What is the status of CLM-1004?"
        
    ]

    for question in questions:

        result = supervisor_agent(question)

        print("\nQuestion:", question)
        print("Selected Agent:", result["agent"])
        print("Answer:", result["answer"])
