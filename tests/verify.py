from math import isclose

from model.bayesian import ACTIONS, build_model, decide, preparation_pressure


def check_model():
    model = build_model(1.0)
    assert len(model.nodes()) == len(model.get_cpds()) == 10
    stress_cpt = model.get_cpds("CramStress")
    assert stress_cpt.variable_card == 2
    for low, high in stress_cpt.get_values().T:
        assert 0 <= high <= 1 and isclose(low + high, 1)

    reference = [
        [7.9130, 7.6310, 6.8400, 5.6700, 3.6050],
        [5.4544, 5.7728, 5.4720, 4.7200, 3.1680],
        [2.6076, 3.6212, 3.8880, 3.6200, 2.6620],
        [-.4980, 1.2740, 2.1600, 2.4200, 2.1100],
        [-3.8624, -1.2688, .2880, 1.1200, 1.5120],
    ]
    secure = [0, 0, 1, 1]
    for count, expected in enumerate(reference):
        hard = [1] * count + [0] * (4 - count)
        rows, best = decide(hard, secure, 1, 1, 14, 0)
        assert len(rows) == 5 and best == count
        for row, score in zip(rows, expected):
            assert isclose(row["eu"], score, abs_tol=1e-8)
        print("Model passed:", hard, ACTIONS[best])

    assert preparation_pressure(10, 10) == 0
    assert preparation_pressure(10, 2) == preparation_pressure(20, 4) == .8
    assert preparation_pressure(10, 0) == preparation_pressure(0, 0) == 1
    for total, left in [(0, 1), (3, 4), (-1, 0), (14, -1)]:
        try:
            preparation_pressure(total, left)
        except ValueError:
            continue
        raise AssertionError("Accepted an invalid preparation window")

    inputs = [1,1,0,0]
    base = decide(inputs, secure, 3, 4, 10, 2)[0][2]
    assert isclose(base["p_pass"], .77892) and isclose(base["p_stress"], .490905)
    assert isclose(base["eu"], 3.86196)
    risk = {}
    for current in range(1, 6):
        for cram_now in range(1, 6):
            rows, _ = decide(inputs, secure, current, cram_now, 10, 2)
            for row in rows:
                for key, outcome in [("pass_by_gap", "p_pass"), ("stress_by_gap", "p_stress")]:
                    small, large = row["trace"][key]
                    assert isclose(.54 * small + .46 * large, row[outcome])
            risk[current, cram_now] = rows[2]["p_stress"]
            if current > 1:
                assert risk[current, cram_now] > risk[current - 1, cram_now]
            if cram_now > 1:
                assert risk[current, cram_now] > risk[current, cram_now - 1]
    assert not isclose(base["p_pass"], decide(inputs, secure, 3, 4, 4, 2)[0][2]["p_pass"])
    print("Model checks passed.")
