from relay.engines import call

C = "sci7.ch10."
NEW = [C + "c4", C + "c5", C + "c6"]
CARRIED = [C + "c2", C + "c3"]


def run_persona(cur, persona):
    state = call.start(cur, NEW, CARRIED, persona.title())
    for _ in range(20):
        if state["done"]:
            return state
        state = call.answer(cur, state, call.sample_answer(cur, persona, state["prompt"]))
    raise AssertionError("call did not finish")


def credits(state):
    return {c["id"].split(".")[-1]: c["credit"] for c in state["concepts"]}


def test_riya_worked_example(cur):
    state = run_persona(cur, "riya")
    assert credits(state) == {"c2": 1.0, "c3": 0.6, "c4": 0.8, "c5": 0.6, "c6": 0.35}
    assert state["pct"] == 64
    assert state["misconceptions"] == []
    assert [t["phase"] for t in state["turns"]][-2:] == ["trap", "stretch"]


def test_aman_worked_example(cur):
    state = run_persona(cur, "aman")
    assert credits(state) == {"c2": 0.2, "c3": 0.0, "c4": 0.0, "c5": 0.0, "c6": 0.0}
    assert state["pct"] == 3
    assert [m["concept_id"] for m in state["misconceptions"]] == [C + "c2"]
    assert not state["stretch_done"]


def test_pooja_is_strong(cur):
    state = run_persona(cur, "pooja")
    assert 85 <= state["pct"] <= 95
    assert not any(t["phase"] == "probe" for t in state["turns"])


def test_dont_know_gives_no_evidence(cur):
    assert call.evidence(cur, C + "c5", "Pata nahi, oxygen?") is None


def test_devanagari_matches(cur):
    assert call.evidence(cur, C + "c5", "ऑक्सीजन निकलती है") == "recalls"


def test_probes_are_capped_at_three(cur):
    state = call.start(cur, NEW, CARRIED, "X")
    for _ in range(25):
        if state["done"]:
            break
        state = call.answer(cur, state, "pata nahi")
    assert len({t["concept_id"] for t in state["turns"] if t["phase"] == "probe"}) == 3
    assert state["pct"] == 0


def test_choice_judging(cur):
    spec = cur.bank[C + "c4"]["call"]
    assert call.judge_choice(spec, "Carbon dioxide")
    assert call.judge_choice(spec, "pehla wala")
    assert not call.judge_choice(spec, "Oxygen")
    assert not call.judge_choice(spec, "carbon dioxide ya oxygen")
