"""Day 34: rewrite follow-up questions for retrieval."""
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser


def rewrite_query(question, history):
    if not history:
        return question

    conversation = "\n".join(
        f"User: {turn['question']}\nAssistant: {turn['answer']}"
        for turn in history[-3:]
    )

    prompt = ChatPromptTemplate.from_template(
        "Given the conversation below, rewrite the latest user question "
        "as a standalone search question. Do not answer it.\n"
        "Conversation:\n{history}\nLatest question: {question}"
    )
    llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite", temperature=0)
    response = (prompt | llm | StrOutputParser()).invoke({
    "history": conversation,
    "question": question})
    return response.strip()