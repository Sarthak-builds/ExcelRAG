from excelrag.features.evaluate.eval.sweeps import Scored, choose_threshold, split_ids, sweep


def test_split_is_stable_and_disjoint() -> None:
    ids = [f"q{i}" for i in range(20)]
    first, second = split_ids(ids), split_ids(ids)
    assert first == second
    assert not set(first.train) & set(first.held_out)
    assert sorted(first.train + first.held_out) == sorted(ids)


def test_threshold_is_chosen_on_train_and_reported_on_held_out() -> None:
    rows = [Scored(id=f"a{i}", top_score=0.1, expected_decline=True) for i in range(6)]
    rows += [Scored(id=f"b{i}", top_score=0.9, expected_decline=False) for i in range(6)]
    split = split_ids([r.id for r in rows])
    result = choose_threshold(rows, [0.05, 0.5, 0.95], split)
    assert result.threshold == 0.5
    assert (result.train_f1, result.held_out_f1) == (1.0, 1.0)


def test_sweep_writes_one_row_per_config() -> None:
    table = sweep([1, 2], lambda c: {"score": c * 0.5})
    assert table == [{"config": 1, "score": 0.5}, {"config": 2, "score": 1.0}]
