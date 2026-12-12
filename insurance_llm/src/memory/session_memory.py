from src.memory.database import SessionLocal, ChatHistory


def get_history(session_id):

    with SessionLocal() as db:

        records = db.query(ChatHistory).filter_by(
            session_id=session_id
        ).order_by(ChatHistory.id).all()

        return [
            {
                "question": record.question,
                "answer": record.answer
            }
            for record in records
        ]


def save_turn(session_id, question, answer):

    with SessionLocal() as db:

        record = ChatHistory(
            session_id=session_id,
            question=question,
            answer=answer
        )

        db.add(record)
        db.commit()
if __name__ == "__main__":

    save_turn(
        "test_sqlite_01",
        "What is comprehensive insurance?",
        "It covers accidental damage."
    )

    print(get_history("test_sqlite_01"))