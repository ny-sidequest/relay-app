from datetime import date

from relay.engines import homework, parent, run
from relay.engines.streak import streak

C = "sci7.ch10.c"
Q2 = "sci7.ch10.luol.q2"
# New concepts of the day come first, then carried-over ones.
LEVELS = {C + "4": 3, C + "5": 2, C + "6": 1, C + "2": 4, C + "3": 2}


def hw_state(cur):
    item = {"ref": Q2, "concept_ids": cur.questions[Q2]["concept_ids"], **homework.item_from_bank(cur, Q2)}
    return homework.start([item], LEVELS)


def say(cur, state, text):
    return homework.answer(cur, state, text, LEVELS, ["patta ek rasoi hai"])


def test_half_right_tells_oxygen_story_then_passes(cur):
    state = say(cur, hw_state(cur), "We will not get food.")
    item = state["items"][0]
    assert item["verdict"] == "story_partial" and item["story"]["concept_id"] == C + "5"
    assert state["last"]["english_ok"]
    state = say(cur, state, "We will not get oxygen to breathe!")
    assert state["items"][0]["verdict"] == "passed"


def test_right_idea_in_hindi_asks_for_english(cur):
    state = say(cur, hw_state(cur), "Khana nahi milega aur saans nahi le payenge")
    assert state["items"][0]["verdict"] == "say_english"


def test_moves_on_after_three_tries(cur):
    state = hw_state(cur)
    for _ in range(3):
        state = say(cur, state, "pata nahi")
    assert state["items"][0]["verdict"] == "moved_on"
    assert homework.advance(state)["done"]


def test_own_question(cur):
    item = homework.custom_item("Ghar ke paudhe ka ek patta dekho, kaisa hai?")
    assert "leaf" in item["useful_words"] + item["keywords"]
    result = homework.judge(item, "The leaf is green and flat.")
    assert result["hit"] and result["english_ok"]


def play(cur, persona, levels, due=None):
    state, seen = run.start(cur, levels, due or {}), []
    while not state["done"]:
        seen.append(run.current(cur, state))
        state = run.answer(cur, state, run.sample_answer(cur, state, persona))
    return state, seen


def test_ladder_starts_with_weakest_and_climbs(cur):
    state, seen = play(cur, "riya", LEVELS)
    assert [(q["concept_id"][-1], q["rung"]) for q in seen[:5]] == [("6", 1), ("6", 2), ("6", 3), ("5", 2), ("5", 1)]
    assert 6 <= len(seen) <= 8
    assert run.summary(cur, state)["title"] == "Patta Expert"


def test_two_misses_mark_weak(cur):
    state = run.start(cur, {C + "5": 2}, {})
    for _ in range(2):
        state = run.answer(cur, state, "I don't know")
    assert state["results"][C + "5"]["weak"]


def test_strong_child_gets_enough_questions(cur):
    _, seen = play(cur, "pooja", {C + "4": 4, C + "5": 3, C + "6": 3, C + "2": 4, C + "3": 4})
    assert 6 <= len(seen) <= 8


def test_every_run_sample_answer_is_accepted(cur):
    for cid, bank in cur.bank.items():
        for rung, text in enumerate(bank["run_answers"], 1):
            assert run.judge(bank["run"][f"r{rung}"], text), (cid, rung, text)


def test_every_strong_homework_sample_passes(cur):
    for qid in cur.questions:
        if qid in cur.question_bank:
            item = homework.item_from_bank(cur, qid)
            result = homework.judge(item, item["samples"]["pooja"][0])
            assert len(result["hit"]) >= item["min_groups"] and result["english_ok"], qid


def test_due_dates():
    assert run.next_due(date(2026, 11, 30), 4) == date(2026, 12, 7)
    assert run.next_due(date(2026, 11, 30), 4, weak=True) == date(2026, 12, 1)


def test_streak_skips_sunday():
    done = {date(2026, 11, d) for d in (24, 25, 26, 27, 28)}
    assert streak(done, date(2026, 11, 30)) == 5
    assert streak(done | {date(2026, 11, 30)}, date(2026, 11, 30)) == 6


def test_parent_words():
    assert parent.understanding_words(70) == "achhi tarah samjha"
    assert parent.understanding_words(64) == "aadha se zyada samjha"
    assert "practice" in parent.understanding_words(3)
