import requests

BASE_URL = "http://127.0.0.1:8000"


def post_request(endpoint, data=None):
    try:
        response = requests.post(
            f"{BASE_URL}{endpoint}",
            json=data,
            timeout=60
        )
        response.raise_for_status()
        return response.json()

    except requests.RequestException as e:
        return {"error": str(e)}


def ask_question(question, session_id):
    return post_request("/ask", {
        "question": question,
        "session_id": session_id
    })


def ask_agent(question):
    return post_request("/agent", {
        "question": question
    })


def submit_claim(claim_data):
    return post_request("/claims", claim_data)


def assess_claim(claim_id):
    return post_request(
        f"/claims/{claim_id}/preliminary-assessment"
    )


def review_claim(claim_id, review_data):
    return post_request(
        f"/claims/{claim_id}/review",
        review_data
    )
def get_request(endpoint):
    try:
        response = requests.get(
            f"{BASE_URL}{endpoint}",
            timeout=30
        )
        response.raise_for_status()
        return response.json()

    except requests.RequestException as e:
        return {"error": str(e)}


def get_pending_reviews():
    return get_request("/reviews/pending")


def get_assessment(claim_id):
    return get_request(f"/claims/{claim_id}/assessment")


def get_review_history():
    return get_request("/reviews/history")

def chat(question, session_id):
    return post_request(
        "/chat",
        {
            "question": question,
            "session_id": session_id
        }
    )
def get_claims(search="", status=""):
    try:
        response = requests.get(
            f"{BASE_URL}/claims",
            params={
                "search": search,
                "status": status
            },
            timeout=30
        )

        response.raise_for_status()
        return response.json()

    except requests.RequestException as e:
        return {"error": str(e)}