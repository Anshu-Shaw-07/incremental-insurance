import json
from pathlib import Path

import bcrypt
import streamlit as st

from src.frontend.api_client import (
    chat,
    submit_claim,
    assess_claim,
    review_claim,
    get_pending_reviews,
    get_assessment,
    get_review_history
)
from src.frontend.api_client import (
    chat,
    submit_claim,
    assess_claim,
    review_claim,
    get_pending_reviews,
    get_assessment,
    get_review_history,
    get_claims
)


st.set_page_config(
    page_title="KnowledgeHub Insurance",
    layout="wide"
)


# ==================================================
# STYLING
# ==================================================

st.markdown("""
<style>

/* Main application background */
.stApp {
    background-color: #F7F0E6;
    color: #35252A;
}

/* Main page title */
h1 {
    color: #681C32 !important;
    font-size: 2.8rem !important;
    font-weight: 800 !important;
}

/* Section headings */
h2 {
    color: #681C32 !important;
    font-size: 2rem !important;
    font-weight: 700 !important;
}

h3 {
    color: #8C4557 !important;
    font-size: 1.5rem !important;
}

/* General text */
p, label {
    font-size: 1.05rem !important;
}

/* Tabs */
.stTabs [data-baseweb="tab"] {
    font-size: 1.15rem;
    font-weight: 600;
    padding: 14px 24px;
    color: #681C32;
}

/* Active tab */
.stTabs [aria-selected="true"] {
    color: #681C32 !important;
    border-bottom: 3px solid #681C32;
}

/* Buttons */
.stButton button,
.stFormSubmitButton button {
    background-color: #681C32;
    color: #FFFFFF;
    border-radius: 10px;
    padding: 10px 24px;
    font-size: 1rem;
    font-weight: 600;
    border: none;
}

/* Button hover */
.stButton button:hover,
.stFormSubmitButton button:hover {
    background-color: #8C4557;
    color: #FFFFFF;
}

/* Input fields */
.stTextInput input,
.stTextArea textarea {
    background-color: #FFFCF7;
    border-radius: 8px;
    font-size: 1.05rem;
}

/* Chat messages */
[data-testid="stChatMessage"] {
    background-color: #FFFCF7;
    border: 1px solid #E2D2C4;
    border-radius: 12px;
    padding: 12px;
}

/* Form containers */
[data-testid="stForm"] {
    background-color: #FFFCF7;
    border: 1px solid #E2D2C4;
    border-radius: 14px;
    padding: 20px;
}

/* Metrics */
[data-testid="stMetric"] {
    background-color: #FFFCF7;
    border-left: 5px solid #681C32;
    border-radius: 10px;
    padding: 16px;
}

/* Divider */
hr {
    border-color: #C9A6A9;
}

</style>
""", unsafe_allow_html=True)


st.title("🚗 KnowledgeHub Insurance Claims Assistant")


# ==================================================
# DOCUMENT NAMES
# ==================================================

@st.cache_data
def load_document_names():

    path = Path("data/metadata/document_metadata.json")

    if not path.exists():
        return {}

    with open(path, encoding="utf-8") as file:
        documents = json.load(file)

    return {
        item["document_id"]: item.get("title", item["document_id"])
        for item in documents
    }


DOCUMENT_NAMES = load_document_names()


def show_sources(sources):

    seen = set()

    for source in sources:

        doc_id = source.get("document_id")
        page = source.get("page")

        key = (doc_id, page)

        if key not in seen:

            title = DOCUMENT_NAMES.get(doc_id, doc_id)

            st.caption(
                f"{title} ({doc_id}), Page {page}"
            )

            seen.add(key)


# ==================================================
# REVIEW STATUS DISPLAY
# ==================================================

def show_review_status(status):

    if status == "pending":
        st.info("⏳ Awaiting Human Review")

    elif status == "approved":
        st.success("✅ Preliminary Assessment Approved")

    elif status == "rejected":
        st.error("❌ Preliminary Assessment Rejected")

    elif status == "amended":
        st.warning("✏️ Preliminary Assessment Amended")


# ==================================================
# REVIEWER LOGIN
# ==================================================

def verify_reviewer(reviewer_id, password):

    with open(
        "data/reviewer_users.json",
        encoding="utf-8"
    ) as file:

        data = json.load(file)

    for reviewer in data["reviewers"]:

        if reviewer["reviewer_id"] == reviewer_id:

            return bcrypt.checkpw(
                password.encode(),
                reviewer["password_hash"].encode()
            )

    return False


if "reviewer_logged_in" not in st.session_state:
    st.session_state.reviewer_logged_in = False

if "reviewer_id" not in st.session_state:
    st.session_state.reviewer_id = None


# ==================================================
# TABS
# ==================================================

# ==================================================
# THREE ROLE-BASED TABS
# ==================================================

tab1, tab2, tab3 = st.tabs([
    "👤 Customer Portal",
    "📋 Claims Officer",
    "✅ Human Review"
])


# ==================================================
# TAB 1: CUSTOMER PORTAL
# ==================================================

with tab1:
    st.header("👤 Customer Portal")

    st.subheader("💬 Insurance Chatbot")

    session_id = st.text_input(
        "Session ID",
        value="user01"
    )

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

            if message.get("sources"):
                show_sources(message["sources"])

    question = st.chat_input(
        "Ask about insurance policies or claims"
    )

    if question:
        st.session_state.chat_history.append({
            "role": "user",
            "content": question
        })

        with st.chat_message("user"):
            st.write(question)

        with st.chat_message("assistant"):
            with st.spinner("Getting answer..."):
                result = chat(question, session_id)

            if "error" in result:
                st.error(result["error"])
            else:
                answer = result.get("answer", "")
                sources = result.get("sources", [])

                st.markdown(answer)
                show_sources(sources)

                st.session_state.chat_history.append({
                    "role": "assistant",
                    "content": answer,
                    "sources": sources
                })

    st.divider()

    st.subheader("🔍 Track Claim Status")

    customer_claim_id = st.text_input(
        "Enter your Claim ID",
        help="Your Claim ID is provided when the claims officer registers your claim."
    )

    if st.button("Check Claim Status"):
        if not customer_claim_id.strip():
            st.warning("Please enter a Claim ID.")
        else:
            response = get_claims(search=customer_claim_id.strip())

            if "error" in response:
                st.error(response["error"])
            else:
                claims = response.get("claims", [])

                claim = next(
                    (
                        item for item in claims
                        if item["claim_id"].upper()
                        == customer_claim_id.strip().upper()
                    ),
                    None
                )

                if claim:
                    st.success("Claim found")
                    st.write("Claim ID:", claim["claim_id"])
                    st.write(
                        "Claim Status:",
                        claim.get("claim_status", "Unknown")
                    )
                else:
                    st.warning("Claim not found.")


# ==================================================
# TAB 2: CLAIMS OFFICER DASHBOARD
# ==================================================

with tab2:
    st.header("📋 Claims Officer Dashboard")

    # ==========================================
    # 1. REGISTER NEW CLAIM
    # ==========================================

    st.subheader("📝 Register New Claim")

    policy_path = Path("data/synthetic_db/policies.json")

    with st.expander("📚 Available Sample Policies"):
        if policy_path.exists():
            with open(policy_path, encoding="utf-8") as file:
                policy_data = json.load(file)

            if isinstance(policy_data, list):
                policies = policy_data
            elif isinstance(policy_data, dict):
                policies = policy_data.get("policies", [])
            else:
                policies = []

            if isinstance(policies, dict):
                policies = list(policies.values())

            if policies:
                for policy in policies:
                    if isinstance(policy, dict):
                        st.write(
                            policy.get("policy_number", "Unknown"),
                            "|",
                            policy.get("policy_type", "Unknown")
                        )
            else:
                st.info("No sample policies available.")
        else:
            st.warning("Policy file not found.")

    with st.form("claim_form"):
        policy_number = st.text_input(
            "Policy Number",
            help="Enter a policy number from the available sample policies."
        )

        incident_date = st.date_input("Incident Date")

        vehicle_type = st.selectbox(
            "Vehicle Type",
            ["hatchback", "sedan", "SUV"]
        )

        damage_type = st.selectbox(
            "Damage Type",
            [
                "front_bumper",
                "rear_bumper",
                "windscreen",
                "rear_door",
                "side_mirror",
                "front_fender",
                "engine_failure",
                "theft",
                "fire_damage"
            ]
        )

        severity = st.selectbox(
            "Severity",
            ["minor", "moderate", "major"]
        )

        description = st.text_area("Accident Description")

        submitted = st.form_submit_button("📤 Register Claim")

    if submitted:
        if not policy_number.strip() or not description.strip():
            st.warning("Enter policy number and description.")
        else:
            result = submit_claim({
                "policy_number": policy_number.strip(),
                "incident_date": str(incident_date),
                "vehicle_type": vehicle_type,
                "damage_type": damage_type,
                "severity": severity,
                "reported_description": description
            })

            if "error" in result:
                st.error(result["error"])
            else:
                st.success("Claim registered successfully!")
                st.write("New Claim ID:", result["claim_id"])

    st.divider()

    # ==========================================
    # 2. PRELIMINARY ASSESSMENT
    # ==========================================

    st.subheader("🤖 Preliminary Claim Assessment")

    claim_id = st.text_input(
        "Enter Claim ID for Assessment",
        value="CLM-1004"
    )

    if st.button("Start Assessment"):
        with st.spinner("Running LangGraph assessment..."):
            result = assess_claim(claim_id.strip())

        if "error" in result:
            st.error(result["error"])
        else:
            st.session_state.assessment = result

    if "assessment" in st.session_state:
        result = st.session_state.assessment

        report = result.get("report") or {}
        policy = report.get("policy_result") or {}
        estimate = report.get("estimate") or {}

        st.subheader("Assessment Result")

        st.write("Claim ID:", result.get("claim_id"))
        st.write("Workflow Status:", result.get("status"))
        st.write("Coverage:", policy.get("coverage_result"))
        st.write("Policy Explanation:", policy.get("explanation"))

        st.metric(
            "Indicative Repair Estimate",
            f"₹{estimate.get('total', 0):,.2f}"
        )

        missing = report.get("missing_information", [])

        if missing:
            st.warning(
                "Missing/conditional evidence: " + ", ".join(missing)
            )

        latest = get_assessment(result["claim_id"])

        if "error" not in latest:
            show_review_status(
                latest.get("review_status", "pending")
            )
        elif result.get("awaiting_review"):
            st.info("Awaiting Human Review")

        with st.expander("Policy References"):
            show_sources(result.get("citations", []))

    st.divider()

    # ==========================================
    # 3. TRACK ASSESSMENT
    # ==========================================

    st.subheader("📊 Track Assessment")

    track_id = st.text_input("Claim ID to Track")

    if st.button("Check Assessment Status"):
        if not track_id.strip():
            st.warning("Enter a Claim ID.")
        else:
            st.session_state.tracked_assessment = get_assessment(
                track_id.strip()
            )

    if "tracked_assessment" in st.session_state:
        tracked = st.session_state.tracked_assessment

        if "error" in tracked:
            st.error(tracked["error"])
        else:
            st.write("Claim ID:", tracked.get("claim_id"))
            st.write("Workflow Status:", tracked.get("status"))

            show_review_status(
                tracked.get("review_status", "pending")
            )

    st.divider()

    # ==========================================
    # 4. ALL CLAIMS
    # ==========================================

    st.subheader("📂 All Claims")

    col1, col2 = st.columns(2)

    with col1:
        search = st.text_input(
            "Search Claim ID or Policy Number"
        )

    with col2:
        status = st.selectbox(
            "Filter by Claim Status",
            [
                "All",
                "registered",
                "under_review",
                "pending_documents",
                "closed"
            ]
        )

    response = get_claims(
        search=search,
        status="" if status == "All" else status
    )

    if "error" in response:
        st.error(response["error"])
    else:
        claims = response.get("claims", [])

        st.metric("Matching Claims", len(claims))

        if claims:
            import pandas as pd

            df = pd.DataFrame(claims)

            columns = [
                "claim_id",
                "policy_number",
                "claim_status",
                "damage_type",
                "incident_date"
            ]

            df = df[
                [column for column in columns if column in df.columns]
            ]

            st.dataframe(
                df,
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("No matching claims.")

# ==================================================
# TAB 3: HUMAN REVIEW
# ==================================================

with tab3:
    if not st.session_state.reviewer_logged_in:
        st.header("🔐 Reviewer Login")

        reviewer_id = st.text_input(
            "Reviewer ID",
            key="login_reviewer_id"
        )

        password = st.text_input(
            "Password",
            type="password",
            key="login_password"
        )

        if st.button("Login"):
            if verify_reviewer(reviewer_id, password):
                st.session_state.reviewer_logged_in = True
                st.session_state.reviewer_id = reviewer_id
                st.rerun()
            else:
                st.error("Invalid reviewer ID or password")

    else:
        st.header("✅ Human Review Dashboard")

        st.write("Logged in as:", st.session_state.reviewer_id)

        if st.button("Logout"):
            st.session_state.reviewer_logged_in = False
            st.session_state.reviewer_id = None
            st.rerun()

        pending = get_pending_reviews()

        if isinstance(pending, dict) and "error" in pending:
            st.error(pending["error"])

        elif not pending:
            st.info("No pending assessments.")

        else:
            st.subheader("Pending Assessments")

            selected = st.selectbox(
                "Select Assessment",
                pending,
                format_func=lambda item: (
                    f"{item['claim_id']} | "
                    f"{item['status']} | "
                    f"{item['thread_id'][:8]}"
                )
            )

            review_claim_id = selected["claim_id"]
            thread_id = selected["thread_id"]

            st.write("Claim ID:", review_claim_id)
            st.write("Assessment Status:", selected["status"])

            details = get_assessment(review_claim_id)

            if "error" in details:
                st.error(details["error"])
            else:
                report = details.get("report") or {}
                policy = report.get("policy_result") or {}
                estimate = report.get("estimate") or {}

                st.subheader("Preliminary Assessment")

                st.write("Summary:", report.get("summary"))
                st.write("Coverage:", policy.get("coverage_result"))
                st.write("Explanation:", policy.get("explanation"))

                st.metric(
                    "Indicative Repair Estimate",
                    f"₹{estimate.get('total', 0):,.2f}"
                )

                missing = report.get("missing_information", [])

                if missing:
                    st.warning(
                        "Missing/conditional evidence: "
                        + ", ".join(missing)
                    )

                with st.expander("Policy References"):
                    show_sources(report.get("citations", []))

                st.divider()
                st.subheader("Submit Review")

                st.write("Reviewer:", st.session_state.reviewer_id)

                decision = st.selectbox(
                    "Review Decision",
                    ["approved", "rejected", "amended"]
                )

                comments = st.text_area("Reviewer Comments")

                if st.button("Submit Review"):
                    result = review_claim(
                        review_claim_id,
                        {
                            "thread_id": thread_id,
                            "reviewer_id": st.session_state.reviewer_id,
                            "decision": decision,
                            "comments": comments
                        }
                    )

                    if "error" in result:
                        st.error(result["error"])
                    else:
                        st.success("Review completed successfully!")
                        st.session_state.pop("assessment", None)
                        st.rerun()

        st.divider()
        st.subheader("📜 Review History")

        history = get_review_history()

        if isinstance(history, list) and history:
            import pandas as pd

            df = pd.DataFrame(history)

            df["reviewed_at"] = pd.to_datetime(
                df["reviewed_at"],
                utc=True
            )

            df = df.sort_values(
                "reviewed_at",
                ascending=False
            )

            latest = df.drop_duplicates(
                subset=["claim_id"],
                keep="first"
            )

            show_all = st.checkbox("Show full review history")

            display_df = (
                df if show_all else latest
            ).copy()

            display_df["reviewed_at"] = (
                display_df["reviewed_at"]
                .dt.tz_convert("Asia/Kolkata")
                .dt.strftime("%d-%m-%Y %I:%M %p")
            )

            display_df = display_df.rename(columns={
                "claim_id": "Claim ID",
                "reviewer_id": "Reviewer",
                "decision": "Decision",
                "comments": "Comments",
                "reviewed_at": "Reviewed At"
            })

            st.dataframe(
                display_df,
                use_container_width=True,
                hide_index=True
            )

        elif isinstance(history, dict) and "error" in history:
            st.error(history["error"])

        else:
            st.info("No review history available.")