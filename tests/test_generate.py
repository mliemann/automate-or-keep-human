from placement.generate import CATALOG, DEFAULT_SEED, generate_tasks


def test_same_seed_same_tasks():
    assert generate_tasks(DEFAULT_SEED) == generate_tasks(DEFAULT_SEED)


def test_other_seed_differs():
    assert generate_tasks(1) != generate_tasks(2)


def test_one_task_per_catalog_row_with_sane_values():
    tasks = generate_tasks()
    assert len(tasks) == len(CATALOG) == len({t.task_id for t in tasks})
    for t in tasks:
        assert t.volume >= 5 and t.minutes > 0
        assert 1 <= t.severity <= 5
        assert 0 <= t.reversibility <= 100 and 0 <= t.impact <= 100
        assert 30 <= t.pilot_n <= 200 and 0 <= t.pilot_errors <= t.pilot_n
        assert 0 < t.true_error_rate < 1
