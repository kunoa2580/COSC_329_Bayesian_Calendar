from itertools import product

from pgmpy.models import DiscreteBayesianNetwork
from pgmpy.factors.discrete import TabularCPD
from pgmpy.inference import BeliefPropagation

CONCEPTS = ["Bayes nets", "Inference", "Utility", "Decision trees"]
TOPIC_NODES = ["BayesNets", "Inference", "Utility", "DecisionTrees"]

GAP_HIGH = [
    [0.52, 0.66, 0.79, 0.91, 0.99],
    [0.24, 0.42, 0.61, 0.81, 0.98],
    [0.05, 0.24, 0.46, 0.70, 0.96],
    [0.03, 0.13, 0.26, 0.47, 0.70],
    [0.02, 0.04, 0.08, 0.13, 0.20],
]

PASS_ANCHORS = [
    [0.94, 0.95, 0.97, 0.98, 0.99],
    [0.92, 0.94, 0.96, 0.96, 0.98],
    [0.50, 0.62, 0.74, 0.82, 0.90],
    [0.25, 0.41, 0.52, 0.70, 0.87],
]

CRAM_ANCHORS = [
    [0.05, 0.09, 0.16, 0.32, 0.62],
    [0.11, 0.15, 0.33, 0.52, 0.83],
    [0.08, 0.16, 0.30, 0.46, 0.76],
    [0.16, 0.24, 0.42, 0.65, 0.92],
    [0.62, 0.46, 0.35, 0.43, 0.68],
    [0.72, 0.57, 0.53, 0.64, 0.85],
    [0.86, 0.72, 0.65, 0.76, 0.91],
    [0.93, 0.78, 0.73, 0.86, 0.98],
]

ACTIONS = ["Rest day", "Retrieval quiz", "Light review", "Timed mock exam", "Intensive study"]
MINUTES = [0, 30, 60, 90, 300]


def preparation_pressure(total_days, days_left):
    if type(total_days) != int or type(days_left) != int or not 0 <= days_left <= total_days:
        raise ValueError("The planning day must be within the preparation window (0 ≤ days left ≤ total days).")
    if total_days == 0:
        return 1.0
    return (total_days - days_left) / total_days


def blend(start, end, fraction):
    return (1 - fraction) * start + fraction * end


def high_stress_probability(gap, action, current, cram, pressure):
    load = (current + cram - 2) / 8
    base = 4 * gap
    early = blend(CRAM_ANCHORS[base][action], CRAM_ANCHORS[base+1][action], load)
    late = blend(CRAM_ANCHORS[base+2][action], CRAM_ANCHORS[base+3][action], load)
    return blend(early, late, pressure)


def binary_cpt(variable, parents, parent_sizes, probabilities):
    no = [1 - p for p in probabilities]
    return TabularCPD(variable=variable, variable_card=2, values=[no, probabilities],
                      evidence=parents, evidence_card=parent_sizes)


def build_model(pressure):
    model = DiscreteBayesianNetwork()
    for node in TOPIC_NODES:
        model.add_edge(node, "Gap")
        model.add_cpds(TabularCPD(node, 4, [[0.25]] * 4))
    stress_parents = ["Gap", "StressNow", "ReportedCram", "Action"]
    model.add_edges_from([("Gap", "Pass"), ("Action", "Pass")])
    for node in stress_parents:
        model.add_edge(node, "CramStress")
    for node in ("StressNow", "ReportedCram", "Action"):
        model.add_cpds(TabularCPD(node, 5, [[0.2]] * 5))

    gap_values = []
    for states in product(range(4), repeat=len(TOPIC_NODES)):
        secure = states.count(1) + states.count(3)
        hard = states.count(2) + states.count(3)
        gap_values.append(GAP_HIGH[secure][hard])

    actions = range(len(ACTIONS))
    pass_values = [
        blend(PASS_ANCHORS[2 * gap][a], PASS_ANCHORS[2 * gap + 1][a], pressure)
        for gap, a in product(range(2), actions)
    ]
    ratings = range(1, 6)
    stress_values = [
        high_stress_probability(gap, a, current, cram, pressure)
        for gap, current, cram, a in product(range(2), ratings, ratings, actions)
    ]
    model.add_cpds(
        binary_cpt("Gap", TOPIC_NODES, [4] * len(TOPIC_NODES), gap_values),
        binary_cpt("Pass", ["Gap", "Action"], [2, 5], pass_values),
        binary_cpt("CramStress", stress_parents, [2, 5, 5, 5], stress_values),
    )
    model.check_model()
    return model


def student_evidence(hard, secure, stress_now, cram_now):
    for rating in (stress_now, cram_now):
        if type(rating) != int or not 1 <= rating <= 5:
            raise ValueError("Rate current stress and cramming stress from 1 to 5.")
    evidence = {"StressNow": stress_now - 1, "ReportedCram": cram_now - 1}
    for i, node in enumerate(TOPIC_NODES):
        evidence[node] = 2 * hard[i] + secure[i]
    return evidence


def expected_utility(p_pass, p_stress, stress_cost):
    return 10 * p_pass - stress_cost * p_stress


def decide(hard, secure, stress_now, cram_now, total_days, days_left, stress_cost=8):
    pressure = preparation_pressure(total_days, days_left)
    model = build_model(pressure)
    engine = BeliefPropagation(model)
    evidence = student_evidence(hard, secure, stress_now, cram_now)

    topic_states = {topic: evidence[topic] for topic in TOPIC_NODES}
    gap = model.get_cpds("Gap")
    pass_cpt = model.get_cpds("Pass")
    stress_cpt = model.get_cpds("CramStress")
    p_gap = float(gap.get_value(Gap=1, **topic_states))
    rows = []
    for action, name in enumerate(ACTIONS):
        evidence["Action"] = action
        success = engine.query(variables=["Pass"], evidence={**topic_states, "Action": action})
        cramming = engine.query(variables=["CramStress"], evidence=evidence)

        p_pass = float(success.values[1])
        p_stress = float(cramming.values[1])
        score = expected_utility(p_pass, p_stress, stress_cost)
        trace = {"gap_high": p_gap, "hard": sum(hard), "secure": sum(secure),
                 "pressure": pressure, "total_days": total_days,
                 "stress_now": stress_now, "cram_now": cram_now,
                 "penalty": stress_cost,
                 "pass_by_gap": [], "stress_by_gap": [], "anchors": []}
        for gap_state in range(2):
            trace["anchors"].append({
                "pass": [row[action] for row in PASS_ANCHORS[2*gap_state:2*gap_state+2]],
                "cram": [row[action] for row in CRAM_ANCHORS[4*gap_state:4*gap_state+4]]
            })
            trace["pass_by_gap"].append(float(pass_cpt.get_value(
                Pass=1, Gap=gap_state, Action=action)))
            trace["stress_by_gap"].append(float(stress_cpt.get_value(
                CramStress=1, Gap=gap_state, StressNow=stress_now-1,
                ReportedCram=cram_now-1, Action=action)))
        rows.append({"trace": trace, "name": name, "minutes": MINUTES[action],
                     "p_pass": p_pass, "p_stress": p_stress, "eu": score})

    best = max(range(len(rows)), key=lambda i: rows[i]["eu"])
    return rows, best


if __name__ == "__main__":
    for n in range(5):
        hard = [1] * n + [0] * (4 - n)
        rows, best = decide(hard, [0, 0, 1, 1], 1, 1, 14, 0)
        print(f"\n{n} hard concepts")
        for row in rows:
            print(f"{row['name']:16} EU = 10 × {row['p_pass']:.4f} "
                  f"− 8 × {row['p_stress']:.4f} = {row['eu']:.4f}")
        print("Selected:", rows[best]["name"])
