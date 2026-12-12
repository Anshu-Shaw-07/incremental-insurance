from src.rag.rag_chain import ask_question


def run_policy_agent(question, session_id="default"):

    result = ask_question(
        question,
        session_id
    )

    return {
        "answer": result["answer"],
        "sources": result["sources"],
        "agent": "policy_agent"
    }


if __name__ == "__main__":

    result = run_policy_agent(
        "Does comprehensive insurance cover bumper damage?",
        "test_policy_agent"
    )

    print("Answer:", result["answer"])
    print("Sources:", result["sources"])