"""COSC 329 study planner. Run this file to compare the five difficulty cases."""

from pgmpy.models import DiscreteBayesianNetwork
from pgmpy.factors.discrete import TabularCPD
from pgmpy.inference import BeliefPropagation


# 1. Each topic has two observations: difficulty (easy/hard) and mastery
# (learning/secure). Secure means the student can solve a problem unaided.
# One node holds both observations: 0 easy/learning, 1 easy/secure,
# 2 hard/learning, 3 hard/secure.
# The lists correspond by index. CONCEPTS supplies names for study sessions.
# TOPIC_NODES supplies the matching Bayesian network identifiers.
CONCEPTS = ["Bayes nets", "Inference", "Utility", "Decision trees"]
TOPIC_NODES = ["BayesNets", "Inference", "Utility", "DecisionTrees"]

# 2. Handcrafted conditional probabilities. See documentation/MODEL.md for the rationale.
# GAP_HIGH answers: how likely is a substantial preparation gap?
# Pick the row by how many topics are secure, then the column by how many
# are hard. A topic can be both secure and hard, so it can count toward both.
# Example: GAP_HIGH[2][2] = 0.46. The other gap state (small) has P = 0.54.
GAP_HIGH = [
    # 0 hard  1 hard  2 hard  3 hard  4 hard
    [  0.52,   0.66,   0.79,   0.91,   0.99],  # 0 topics secure
    [  0.24,   0.42,   0.61,   0.81,   0.98],  # 1 topic secure
    [  0.05,   0.24,   0.46,   0.70,   0.96],  # 2 topics secure
    [  0.03,   0.13,   0.26,   0.47,   0.70],  # 3 topics secure
    [  0.02,   0.04,   0.08,   0.13,   0.20],  # 4 topics secure
]

# Pass probabilities by day in the preparation period. Each column is an action.
# Use soonness to weight the first day of preparation and exam day.
PASS_ANCHORS = [
    # Rest    Quiz   Review   Mock   Intensive
    [ 0.94,   0.95,   0.97,   0.98,   0.99],  # small gap, first day of preparation
    [ 0.92,   0.94,   0.96,   0.96,   0.98],  # small gap, exam day
    [ 0.50,   0.62,   0.74,   0.82,   0.90],  # substantial gap, first day of preparation
    [ 0.25,   0.41,   0.52,   0.70,   0.87],  # substantial gap, exam day
]

# Each cell gives P(high cramming stress by exam time) for the action in its column.
# Each row specifies the preparation gap, day in the preparation period, and
# combined current stress level (current overall stress and current cramming stress).
# Lowest means both ratings are 1/5. Highest means both are 5/5.
CRAM_ANCHORS = [
    # Rest    Quiz   Review   Mock   Intensive
    [ 0.05,   0.09,   0.16,   0.32,   0.62],  # small gap, first day of preparation, lowest (both 1/5)
    [ 0.11,   0.15,   0.33,   0.52,   0.83],  # small gap, first day of preparation, highest (both 5/5)
    [ 0.08,   0.16,   0.30,   0.46,   0.76],  # small gap, exam day, lowest (both 1/5)
    [ 0.16,   0.24,   0.42,   0.65,   0.92],  # small gap, exam day, highest (both 5/5)
    [ 0.62,   0.46,   0.35,   0.43,   0.68],  # substantial gap, first day of preparation, lowest (both 1/5)
    [ 0.72,   0.57,   0.53,   0.64,   0.85],  # substantial gap, first day of preparation, highest (both 5/5)
    [ 0.86,   0.72,   0.65,   0.76,   0.91],  # substantial gap, exam day, lowest (both 1/5)
    [ 0.93,   0.78,   0.73,   0.86,   0.98],  # substantial gap, exam day, highest (both 5/5)
]

ACTIONS = ["Rest day", "Retrieval quiz", "Light review", "Timed mock exam", "Intensive study"]
MINUTES = [0, 30, 60, 90, 300]


def preparation_pressure(total_days, days_left):
    if type(total_days) != int or type(days_left) != int or not 0 <= days_left <= total_days:
        raise ValueError("The planning day must be within the preparation window (0 ≤ days left ≤ total days).")
    if total_days == 0:
        return 1.0  # All preparation is on exam day.
    return (total_days - days_left) / total_days


def blend(start, end, fraction):
    return (1 - fraction) * start + fraction * end


def high_stress_probability(gap, action, current, cram, pressure):
    # Ratings are 1..5. Use their average position to weight the lowest and highest combined current stress rows.
    c = (current - 1) / 4
    r = (cram - 1) / 4
    load = (c + r) / 2  # equal weight for both user reports
    base = 4 * gap
    early = blend(CRAM_ANCHORS[base][action], CRAM_ANCHORS[base+1][action], load)
    late = blend(CRAM_ANCHORS[base+2][action], CRAM_ANCHORS[base+3][action], load)
    return blend(early, late, pressure)


def binary_cpt(variable, parents, parent_sizes, probabilities):
    # variable names the outcome. parents gives the CPT inputs in order.
    # parent_sizes gives each input's number of states (e.g., Action has five).
    # probabilities holds the handcrafted P(outcome=1) for each condition.
    # Our lookup tables group parent conditions into readable rows. pgmpy
    # takes one column per parent combination and one row per outcome:
    # state 0 gets 1 − p and state 1 gets p, so each column sums to one.
    yes = []
    no = []
    for group in probabilities:
        for p in group:
            yes.append(p)
            no.append(1 - p)
    return TabularCPD(variable=variable, variable_card=2, values=[no, yes],
                      evidence=parents, evidence_card=parent_sizes)


def build_model(pressure):
    # Each pair defines a directed edge from a parent to its child.
    model = DiscreteBayesianNetwork([
        ("BayesNets", "Gap"), ("Inference", "Gap"), ("Utility", "Gap"),
        ("DecisionTrees", "Gap"), ("Gap", "Pass"),
        ("Action", "Pass"), ("Gap", "CramStress"), ("ReportedCram", "CramStress"),
        ("StressNow", "CramStress"), ("Action", "CramStress")
    ])
    for node in TOPIC_NODES:
        model.add_cpds(TabularCPD(node, 4, [[.25], [.25], [.25], [.25]]))
    stress = TabularCPD("StressNow", 5, [[.2]] * 5)
    reported = TabularCPD("ReportedCram", 5, [[.2]] * 5)
    action = TabularCPD("Action", 5, [[.2]] * 5)

    # Expand the 25 handcrafted gap entries into pgmpy's 4×4×4×4 columns.
    # Rightmost parent changes fastest; states 1,3 are secure and 2,3 are hard.
    gap_probabilities = []
    for bayes in range(4):
        for inference in range(4):
            for utility in range(4):
                for trees in range(4):
                    states = [bayes, inference, utility, trees]
                    secure = states.count(1) + states.count(3)
                    hard = states.count(2) + states.count(3)
                    gap_probabilities.append(GAP_HIGH[secure][hard])
    gap = binary_cpt("Gap", TOPIC_NODES, [4, 4, 4, 4], [gap_probabilities])
    # Build date-specific outcome tables. No timing category is required.
    pass_values = []
    stress_values = []
    for g in range(2):
        pass_values.append([blend(PASS_ANCHORS[2*g][a], PASS_ANCHORS[2*g+1][a], pressure)
                            for a in range(5)])
        for current in range(1, 6):
            for reported_cram in range(1, 6):
                for a in range(5):
                    stress_values.append(high_stress_probability(g, a, current, reported_cram, pressure))
    exam_pass = binary_cpt("Pass", ["Gap", "Action"], [2, 5], pass_values)
    cram = binary_cpt("CramStress", ["Gap", "StressNow", "ReportedCram", "Action"],
                      [2, 5, 5, 5], [stress_values])

    # 3. Attach the CPTs and validate parent sets, sizes and normalization.
    model.add_cpds(stress, reported, action, gap, exam_pass, cram)
    assert model.check_model()
    return model


# 4. Fix the reported ratings and each candidate action as evidence.
def student_evidence(hard, secure, stress_now, cram_now):
    for rating in (stress_now, cram_now):
        if type(rating) != int or not 1 <= rating <= 5:
            raise ValueError("Rate current stress and cramming stress from 1 to 5.")
    evidence = {"StressNow": stress_now - 1, "ReportedCram": cram_now - 1}
    for i in range(len(TOPIC_NODES)):
        evidence[TOPIC_NODES[i]] = 2 * hard[i] + secure[i]
    return evidence


# 5. U(pass, stress) = 10 × pass − w × stress. Its expectation uses two marginals.
def expected_utility(p_pass, p_stress, stress_cost):
    return 10 * p_pass - stress_cost * p_stress


def decide(hard, secure, stress_now, cram_now, total_days, days_left, stress_cost=8):
    # 6. For each action, query P(Pass=1) and P(CramStress=1) given evidence.
    pressure = preparation_pressure(total_days, days_left)
    model = build_model(pressure)
    engine = BeliefPropagation(model)
    evidence = student_evidence(hard, secure, stress_now, cram_now)
    # Read the same CPT cells for the frontend’s explanation of each query.
    topic_states = {topic: evidence[topic] for topic in TOPIC_NODES}
    gap = model.get_cpds("Gap")
    pass_cpt = model.get_cpds("Pass")
    stress_cpt = model.get_cpds("CramStress")
    p_gap = float(gap.get_value(Gap=1, **topic_states))
    rows = []
    best = 0
    for action in range(len(ACTIONS)):
        evidence["Action"] = action
        pass_evidence = evidence.copy()
        del pass_evidence["StressNow"]  # Its only child is the stress outcome.
        del pass_evidence["ReportedCram"]
        success = engine.query(variables=["Pass"], evidence=pass_evidence)
        cramming = engine.query(variables=["CramStress"], evidence=evidence)
        # With the action and reports fixed, inference sums over both gaps.
        # P(pass) = P(small) * P(pass | small) + P(substantial) * P(pass | substantial).
        # The same sum gives P(high cramming stress) using the stress CPT.
        p_pass = float(success.values[1])
        p_stress = float(cramming.values[1])  # State 1 means high cramming stress.
        score = expected_utility(p_pass, p_stress, stress_cost)
        trace = {"gap_high": p_gap, "hard": sum(hard), "secure": sum(secure),
                 "pressure": pressure, "total_days": total_days, "days_left": days_left,
                 "stress_now": stress_now, "cram_now": cram_now,
                 "penalty": stress_cost,
                 "pass_by_gap": [], "stress_by_gap": [], "anchors": []}
        for gap_state in [0, 1]:
            # The UI shows the selected action column in the original table order.
            trace["anchors"].append({
                "pass": [row[action] for row in PASS_ANCHORS[2*gap_state:2*gap_state+2]],
                "cram": [row[action] for row in CRAM_ANCHORS[4*gap_state:4*gap_state+4]]
            })
            trace["pass_by_gap"].append(float(pass_cpt.get_value(
                Pass=1, Gap=gap_state, Action=action)))
            trace["stress_by_gap"].append(float(stress_cpt.get_value(
                CramStress=1, Gap=gap_state, StressNow=stress_now-1,
                ReportedCram=cram_now-1, Action=action)))
        rows.append({"trace": trace, "name": ACTIONS[action], "minutes": MINUTES[action],
                     "p_pass": p_pass, "p_stress": p_stress, "eu": score})
        # 7. Select the best action before rounding the scores for display.
        if score > rows[best]["eu"]:
            best = action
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
