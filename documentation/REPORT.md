# Bayesian Study Planner

Lucas Liu, COSC 329 Learning Analytics, Winter 2026 Term 1

Individual project report

[Run the planner](../README.md) · [Model and probability tables](MODEL.md) · [Test cases and results](TESTING.md)

## 1. Project overview

The Bayesian Study Planner helps a student decide how to prepare for an exam on a selected day. It estimates the chance of passing and the risk of high last-minute stress for five actions. The student can set how much stress matters to them and see the calculations behind the recommendation.

Rest day is one of the five options. It can score highest when the student already knows the material. A student with a larger preparation gap may benefit more from studying. The planner also checks whether a study session fits before the exam.

## 2. Project steps and model

1. The student enters the exam date and time and chooses a planning day.
2. The student rates the difficulty and mastery of each topic, then rates overall stress and current cramming stress from 1 to 5.
3. The model estimates the preparation gap from the topic ratings. It then calculates the chance of passing and the risk of high cramming stress for each action.
4. The planner uses the student’s stress penalty to score all five actions and recommends the highest-scoring one that fits the calendar.
5. The student can check the calculation in **Model guide** and select **Apply to calendar** to save the recommendation.

### Bayesian network

![Four topic states determine Gap. Gap and Action influence Pass and CramStress. Both stress ratings also influence CramStress.](bayes-net.svg)

The network has ten variables. Each of four topic nodes combines difficulty (easy or hard) with mastery (learning or secure). A topic is secure when the student can solve an exam-style question unaided.

The preparation gap represents how much work the student still needs to do. The student does not report it directly. The model uses the counts of hard and secure topics to estimate whether the gap is small or substantial. This reduces 256 possible topic profiles to 25 combinations. For example, two hard and two secure topics give a 0.46 probability of a substantial gap.

The remaining variables are the candidate action, two current stress ratings and two binary outcomes. The model estimates whether the student will pass and whether they will experience high cramming stress by exam time.

### Probabilities and training

I set the conditional probability tables (CPTs) by hand. The model used no training or external student data. The tables assume that delaying study is riskier when the gap is substantial and that longer sessions can increase stress. [Full probability tables](MODEL.md#2-probability-tables)

Two weights adjust the probabilities for the student’s situation.

- **Preparation time.** With $D$ days left out of a $T$-day preparation period, the weight $u=1-D/T$ moves from 0 on the first day to 1 on exam day. A zero-day period uses $u=1$. The model uses this weight to combine the probabilities for those two days.
- **Current stress.** The overall stress rating $c$ and cramming stress rating $r$ have equal weight. The model uses $m=(c+r-2)/8$ to combine the lowest and highest estimates of high cramming stress.

### Inference and expected utility

For each action $a$, I used pgmpy’s `BeliefPropagation` to calculate the two outcome probabilities from the student’s ratings $e$. For either outcome $Y$, the model averages over the small and substantial gap states $g$, using their probabilities as weights.

$$
P(Y=1\mid e,a)=\sum_g P(Y=1\mid g,e,a)P(g\mid e,a).
$$

Passing earns 10 points. High cramming stress costs $w$ points, where the student chooses a penalty from 1 to 10 (default 8). For binary indicators $B$ (pass) and $H$ (high stress), the utility is $U(B,H)=10B-wH$. Its expectation is

$$
EU(a)=10P(B=1\mid e,a)-wP(H=1\mid e,a).
$$

The planner selects the feasible action with the highest unrounded score. An exact tie favours the shorter action.

### Calendar integration

A study session must fit before the exam without overlapping another commitment. The planner checks the requested start or searches in half-hour steps within the 09:00–21:00 Vancouver study window. It prioritizes topics still being learned, then difficult topics.

**Apply to calendar** checks availability again and saves the plan to a local Radicale calendar through CalDAV. Replanning can replace an entry for the same exam and day before the study session starts. Rest day adds an all-day reminder and leaves the time free.

## 3. Worked decision

Suppose two topics are hard, two are secure, stress ratings are 3 and 4, and two days remain out of ten. All actions fit. With $w=8$, the model gives the following results.

| Action | Time reserved | P(pass) | P(high stress) | Expected utility |
|---|---:|---:|---:|---:|
| Rest day | None | 0.636960 | 0.460980 | 2.681760 |
| Retrieval quiz | 30 min | 0.716600 | 0.431895 | 3.710840 |
| **Light review** | **60 min** | **0.778920** | **0.490905** | **3.861960** |
| Timed mock exam | 90 min | 0.853600 | 0.652395 | 3.316840 |
| Intensive study | 300 min | 0.933240 | 0.875970 | 2.324640 |

For light review, $u=0.8$ and $m=0.625$. Weighting the conditional probabilities by the small and substantial gap probabilities gives

- $P(\text{pass})=0.54(0.962)+0.46(0.564)=0.778920$
- $P(\text{high stress})=0.54(0.35325)+0.46(0.65250)=0.490905$
- $EU(\text{review})=10(0.778920)-8(0.490905)=3.861960$

Intensive study gave the highest chance of passing. Light review had the highest expected utility. Compared with the quiz, review gained 0.6232 points from the higher passing probability and lost 0.47208 points to additional stress. Its final lead was 0.15112 points.

## 4. Tests and results

### Five difficulty cases

Five exam-day cases used a 14-day preparation period, both stress ratings at 1 and a penalty of 8. Bayes nets and Inference were still being learned. Utility and Decision trees were secure. All actions fit. Each case added one hard topic in display order while keeping the other inputs fixed.

The table shows expected utility, with each winner in **bold**.

| Case | Hard topics | P(substantial gap) | Rest | Quiz | Review | Mock | Intensive |
|---|---:|---:|---:|---:|---:|---:|---:|
| `hard_0` | 0 | 0.05 | **7.9130** | 7.6310 | 6.8400 | 5.6700 | 3.6050 |
| `hard_1` | 1 | 0.24 | 5.4544 | **5.7728** | 5.4720 | 4.7200 | 3.1680 |
| `hard_2` | 2 | 0.46 | 2.6076 | 3.6212 | **3.8880** | 3.6200 | 2.6620 |
| `hard_3` | 3 | 0.70 | −0.4980 | 1.2740 | 2.1600 | **2.4200** | 2.1100 |
| `hard_4` | 4 | 0.96 | −3.8624 | −1.2688 | 0.2880 | 1.1200 | **1.5120** |

### Seven additional cases

All five actions were available in these comparisons. The `struggling` and `advanced` cases use the same 14-day period, exam-day timing, and penalty of 8 as the difficulty cases. The CSV gives both probabilities and the expected utility for every action. [Model results CSV](../tests/evidence/decisions.csv)

| Case | Input or change | Selected action | P(pass) | P(high stress) | Expected utility |
|---|---|---|---:|---:|---:|
| `worked` | Worked example above | Light review | 0.778920 | 0.490905 | 3.86196 |
| `penalty_4` | Worked example with penalty 4 | Timed mock exam | 0.853600 | 0.652395 | 5.92642 |
| `first_day` | Worked example with 10 days left | Light review | 0.864200 | 0.356525 | 5.78980 |
| `all_secure` | `hard_2` with all topics secure | Rest day | 0.866400 | 0.142400 | 7.52480 |
| `higher_stress` | `hard_2` with both ratings at 5 | Light review | 0.757600 | 0.562600 | 3.07520 |
| `struggling` | Four hard, none secure, stress ratings 4 and 5 | Intensive study | 0.871100 | 0.9705375 | 0.94670 |
| `advanced` | All easy and secure, stress ratings 3 and 1 | Rest day | 0.906600 | 0.115550 | 8.14160 |

### Checks and reproduction

| Check | Acceptance criterion | Result |
|---|---|---|
| [Reference scores](../tests/verify.py) | Match the expected utilities above and select the correct winner in each row. | 25/25 scores and 5/5 winners matched |
| Network and dates | Check the network structure, probability ranges, and valid and invalid preparation windows. | All passed |
| Worked example | Match the hand calculation for light review and check that the passing estimate changes with the preparation window. | All passed |
| Stress ratings | Compare both inferred probabilities with direct weighted sums for 25 rating pairs and five actions. | 250/250 matched |
| [Model scenarios](../tests/evidence/decisions.csv) | Recalculate both probabilities and utility for every action, then check the expected winner. | 60/60 calculations and 12/12 winners matched |
| [Calendar insertion](../tests/evidence/calendar.csv) | Read the calendar after applying each plan and find the expected action. | 5/5 found, including Rest day |

The calendar check covers insertion only. For `hard_0` through `hard_4`, it found Rest day, Retrieval quiz, Light review, Timed mock exam, and Intensive study in that order. [Calendar results CSV](../tests/evidence/calendar.csv)

After building the Docker image, run these commands to check the model and print the two generated CSVs. [Full input settings, tolerances, and reproduction steps](TESTING.md)

```sh
docker compose run --rm planner python run.py --check
docker compose run --rm planner sh -c "python -m tests.reproduce && cat reproduced/decisions.csv reproduced/calendar.csv"
```

## 5. Discussion and improvements

**Difficulty and mastery.** As expected, the model chose longer study sessions as the number of hard topics increased. The estimated chance of passing after a rest day fell from 0.8865 with zero hard topics to 0.2768 with four. In the two-hard case, making all four topics secure lowered the chance of a substantial gap from 0.46 to 0.08 and changed the recommendation from review to rest. Each topic currently counts equally. A future version could give more weight to topics that make up a larger share of the exam.

**Stress ratings.** Raising both ratings from 1 to 5 in the two-hard case increased review’s high-stress probability from 0.4610 to 0.5626. Review still won. Its lead over the quiz fell from 0.2668 to 0.0204. Showing this margin would help students see when two actions have nearly the same score.

**Stress penalty.** In the worked example, intensive study wins at penalties 1–3, the mock exam at 4, and light review at 5–10. The penalty changes the scores while the probabilities stay fixed. A future test could vary the gap probabilities to see whether the same actions still win.

**An unexpected result.** For the struggling student, intensive study ranked first with an estimated high-stress risk of about 97%. The gain in passing probability outweighed the stress cost in the score. A future version could let students set a maximum stress risk and exclude actions above that limit.

**Testing with real students.** The simulations show that the calculations match the tables. Accuracy for real students still needs to be measured. A follow-up study could collect ratings, study actions, exam outcomes, and later stress reports from students who agree to take part. One group could be used to adjust the model and a separate group to evaluate it. The comparison could use the Brier score, which measures the squared difference between a predicted probability and the observed outcome. A simple baseline would predict the same outcome frequency for every student.

[Project sources and AI disclosure](AI-USAGE.md)
