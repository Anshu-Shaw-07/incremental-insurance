from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from src.rag.retriever import retrieve_documents
from src.memory.session_memory import get_history, save_turn
from src.memory.query_rewriter import rewrite_query


llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    temperature=0
)

prompt = ChatPromptTemplate.from_template("""
Answer the question using only the provided context.

If the answer is not available, say:
"I don't have enough information."

Context:
{context}

Question:
{question}


Answer:
""")


def ask_question(question, session_id="default"):

    # Step 1: Get conversation history
    history = get_history(session_id)

    # Step 2: Rewrite follow-up question
    search_query = rewrite_query(question, history)

    # Step 3: Retrieve documents
    documents = retrieve_documents(search_query, k=5)

    # Step 4: Prepare context
    context = "\n\n".join(
        f"Source: {doc.metadata.get('document_id')}, "
        f"Page: {doc.metadata.get('page')}\n"
        f"{doc.page_content}"
        for doc in documents
    )

    # Step 5: Generate answer
    chain = prompt | llm | StrOutputParser()

    answer = chain.invoke({
        "context": context,
        "question": question
    })

    # Step 6: Remove duplicate source references
    sources = []
    seen = set()

    for doc in documents:
        doc_id = doc.metadata.get("document_id")
        page = doc.metadata.get("page")

        key = (doc_id, page)

        if key not in seen:
            sources.append({
                "document_id": doc_id,
                "source": doc.metadata.get("source"),
                "page": page
            })
            seen.add(key)

    # Step 7: Save conversation
    save_turn(session_id, question, answer)

    return {
        "answer": answer,
        "sources": sources
    }