from relay.engines import suggestions, teacher_log

S, A = "sci7.ch10.s", "sci7.ch10.act"
SAMPLE = ("Aaj 7B mein air wala part karaya, page 143 se 146. Caustic soda wala experiment dikhaya aur oxygen wala bhi. "
          "Equation board pe likhwaya. Maine bola patta ek rasoi hai.")


def test_sample_log(cur):
    card = teacher_log.parse(cur, SAMPLE)
    assert card["section"] == "7B" and card["pages"] == "143-146"
    assert card["sections_covered"] == [S + "10_2_2", S + "10_2_3"]
    assert card["activities_done"] == [A + "10_4", A + "10_5"]
    assert card["teacher_examples"] == ["patta ek rasoi hai"]


def test_keywords_without_pages(cur):
    card = teacher_log.parse(cur, "Aaj stomata padhaya microscope se", section="7B")
    assert card["sections_covered"] == [S + "10_2_4"]


def test_section_number(cur):
    assert teacher_log.parse(cur, "7A mein 10.3.1 padhaya")["sections_covered"] == [S + "10_3_1"]


def test_no_class(cur):
    assert teacher_log.parse(cur, "Aaj test tha, class nahi hui", section="7B")["intent"] == "no_class"


def test_unclear(cur):
    assert teacher_log.parse(cur, "Namaste", section="7B")["intent"] == "question_or_other"


def test_maths(cur):
    card = teacher_log.parse(cur, "Aaj fraction ka guna karaya", subject="maths", section="7B")
    assert card["sections_covered"] == ["math7.ch8.s8_1"]


def test_continuity(cur):
    history = [[S + "10_1"], [S + "10_2_1"]]
    check = lambda today: teacher_log.continuity(cur, "science", history, today)
    assert check([S + "10_2_2", S + "10_2_3"]) == ("continues", [])
    assert check([S + "10_2_1"]) == ("revision", [])
    assert check([S + "10_2_3"]) == ("gap", [S + "10_2_2"])


def test_only_taught_questions_suggested(cur):
    taught = {S + n for n in ("10_1", "10_2_1", "10_2_2", "10_2_3")}
    result = suggestions.suggest(cur, taught, [S + "10_2_2", S + "10_2_3"])
    numbers = lambda ids: sorted(cur.questions[i]["number"] for i in ids)
    assert numbers(result["eligible"]) == [2, 4, 6, 7]
    assert numbers(result["hidden"]) == [1, 3, 5, 8, 9, 10]


def test_spoken_question_refs(cur):
    assert suggestions.question_refs(cur, "Q5 aur question 2 de do") == ["sci7.ch10.luol.q2", "sci7.ch10.luol.q5"]
