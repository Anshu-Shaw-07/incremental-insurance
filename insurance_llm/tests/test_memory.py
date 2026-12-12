import uuid

from src.memory.session_memory import get_history, save_turn


def test_save_memory():

    session_id = str(uuid.uuid4())

    save_turn(
        session_id,
        "What is insurance?",
        "Insurance provides coverage."
    )

    history = get_history(session_id)

    assert len(history) == 1
    assert history[0]["question"] == "What is insurance?"


def test_session_isolation():

    session1 = str(uuid.uuid4())
    session2 = str(uuid.uuid4())

    save_turn(
        session1,
        "What is comprehensive insurance?",
        "It covers accidental damage."
    )

    assert len(get_history(session1)) == 1
    assert get_history(session2) == []