from placement.generate import generate_tasks
from placement.outcomes import compare, evaluate, robustness
from placement.score import AUTOMATE, HUMAN, VOLUME_ONLY_POLICY, load_policy


def _rows():
    return {o.name: o for o in compare(generate_tasks(), [load_policy(),
                                                          load_policy(VOLUME_ONLY_POLICY)])}


def test_all_human_frees_nothing_and_ai_everywhere_frees_most():
    rows = _rows()
    assert rows["all_human"].hours_freed == 0
    assert rows["automate_everything"].freed_share > rows["volume_only"].freed_share


def test_headline_result_seed_42():
    """The README's key result. If this fails, update the README with the new numbers."""
    rows = _rows()
    g, v, h = rows["governed"], rows["volume_only"], rows["all_human"]
    assert round(g.freed_share, 3) == 0.566
    assert round(v.freed_share, 3) == 0.737
    assert round(g.serious, 1) == 13.7 and round(h.serious, 1) == 20.1 and round(v.serious, 1) == 31.2
    assert g.serious < h.serious < v.serious


def test_robustness_across_seeds():
    rob = robustness(load_policy(), load_policy(VOLUME_ONLY_POLICY))
    assert rob.seeds == 30
    assert rob.governed_fewer_serious_than_volume == 29
    assert rob.governed_beats_human_on_serious == 24


def test_evaluate_counts_placements():
    tasks = generate_tasks()[:3]
    o = evaluate(tasks, [AUTOMATE, HUMAN, HUMAN], "x")
    assert (o.automate, o.draft, o.human) == (1, 0, 2)
    assert 0 < o.hours_spent < o.hours_total
