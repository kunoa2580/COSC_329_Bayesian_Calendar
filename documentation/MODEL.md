# Bayesian study planner · Model guide

The goal is to ease high cramming stress before an exam while giving the student a good chance of passing. Each action earns a benefit for passing and a penalty for high cramming stress. A shorter review or a rest day can therefore score higher than intensive study.

## How the planner reaches a decision

For example, save an exam ten calendar days from today. On **Current Topic Mastery**, load **Two hard**, choose a planning day two days before the exam, and set overall stress to 3/5 and cramming stress to 4/5. Consider light review at penalty 8.

1. **Inputs.** Soonness u = 1 − D/T = 1 − 2/10 = .8. The gap table gives P(substantial gap) = GAP_HIGH[2][2] = .46 and P(small gap) = 1 − .46 = .54. The assigned rating values are 3/5 = .60 and 4/5 = .80. To find the combined current stress level, use c = (3 − 1)/4 = .50 and r = (4 − 1)/4 = .75. Their mean m = (.50 + .75)/2 = .625.
2. **Passing within each gap.** P(pass | gap) = (1 − u) × first-day value + u × exam-day value. Under a small gap this gives .2 × .97 + .8 × .96 = .962. Under a substantial gap it gives .2 × .74 + .8 × .52 = .564.
3. **Overall passing probability.** P(pass) = P(small gap) × P(pass | small gap) + P(substantial gap) × P(pass | substantial gap) = .54 × .962 + .46 × .564 = .519480 + .259440 = **.778920**.
4. **High cramming stress within each gap.** Under a small gap, first-day risk = .375 × .16 + .625 × .33 = .26625 and exam-day risk = .375 × .30 + .625 × .42 = .375. Weighting by time gives .2 × .26625 + .8 × .375 = .35325. Under a substantial gap, first-day risk = .375 × .35 + .625 × .53 = .4625 and exam-day risk = .375 × .65 + .625 × .73 = .70. Weighting by time gives .2 × .4625 + .8 × .70 = .65250.
5. **Overall high cramming stress.** P(high) = P(small gap) × P(high | small gap) + P(substantial gap) × P(high | substantial gap) = .54 × .35325 + .46 × .65250 = .190755 + .300150 = **.490905**.
6. **Score and choose.** EU(review) = 10 × P(pass) − w × P(high) = 10 × .778920 − 8 × .490905 = **3.861960**. With free calendar space the model selects review. Its closest competitor is the retrieval quiz at 3.710840.

## How the Bayesian network is built

![Directed graph of the ten variables in the study planner](bayes-net.svg)

Each arrow points from a parent variable to a child whose probabilities depend on it. The four concept variables point to **Gap**. **Gap** and **Action** each point to **Pass** and **CramStress**. **StressNow** and **ReportedCram** also point to **CramStress**. There are ten variables and ten directed edges.

The dark nodes are the two query variables. The gold node is the preparation gap estimated from the concept ratings. **Utility** at the top is the course topic the student rates. The expected utility calculation uses the two query results after inference. The preparation date sets the CPT values before inference.

## 1. Variables

The four concept nodes record eight user inputs in four variables. Each topic has a **difficulty** (easy or hard) and a **mastery** rating (learning or secure). Secure means the student can solve an exam-style question on that topic unaided. For each topic, `student_evidence()` encodes its state as 2 × hard + secure, with each input equal to 0 or 1. For example, hard and still learning gives 2 × 1 + 0 = 2.

| Variable in model/bayesian.py | Possible values |
|---|---|
| BayesNets | 0 easy/learning, 1 easy/secure, 2 hard/learning, 3 hard/secure |
| Inference | Same four values |
| Utility | Same four values |
| DecisionTrees | Same four values |
| StressNow | Current overall stress, 1 (very low) through 5 (very high) |
| ReportedCram | Current cramming stress, 1 (very low) through 5 (very high) |
| Action | 0 rest, 1 quiz, 2 review, 3 mock exam, 4 intensive study |
| Gap | 0 small, 1 substantial |
| Pass | 0 fail, 1 pass |
| CramStress | High cramming stress by exam time, 0 false or 1 true |

### Two stress ratings

Current overall stress and current cramming stress are **observed variables**. The user chooses a rating for each. The five levels divide the scale from 0 to 1 into equal intervals. Each interval has width 0.2, so the five widths add up to 1. The value assigned to a rating is the upper end of its interval. For example, rating 4 has value 4/5 = 0.8.

| User rating | Meaning | Interval | Assigned value |
|---:|---|---|---:|
| 1 | Very low | [0, 0.2] | .2 |
| 2 | Low | (0.2, 0.4] | .4 |
| 3 | Moderate | (0.4, 0.6] | .6 |
| 4 | High | (0.6, 0.8] | .8 |
| 5 | Very high | (0.8, 1] | 1.0 |

### Timing from the preparation window

Let T be the total calendar days from the start of preparation to the exam and D the calendar-day difference from the selected study day to the exam, in Vancouver time. The remaining fraction is D/T. **Soonness u = 1 − D/T** increases from 0 at the preparation start to 1 on exam day. With two days left, a four-day window gives u = .50 and a twenty-day window gives u = .90. Fractional values are used directly. This date-derived parameter sets the outcome CPTs when building the network and adds no node.

D must lie between 0 and T. A zero-day window is valid on exam day and sets u = 1. The scheduler still enforces the actual exam time. The first page calculates the countdown as exam start time minus the current time. For the network, T counts Vancouver calendar dates from first setup to the exam. CalDAV stores T so returning tomorrow preserves the original starting day. When reopening an exam, the frontend reads its saved window. For an older exam with no saved window, or a window too short to include today, it saves the current calendar-day difference.

## 2. Probability tables

A conditional probability table (CPT) gives the probability of each value of a variable for each combination of its parents’ values. The study planner uses handcrafted probabilities. Each topic starts with probability ¼ for each possible value. Each stress input and action starts with probability ⅕ for each possible value. The user supplies the topic and stress evidence, and the planner evaluates one action at a time.

### GAP_HIGH — probability of a substantial preparation gap

Read **down** to select how many topics are secure and **across** to select how many are hard. One topic can contribute to both counts. The four subjects have equal weight in this CPT.

| Secure topics | 0 hard | 1 hard | 2 hard | 3 hard | 4 hard |
|---:|---:|---:|---:|---:|---:|
| 0 | .52 | .66 | .79 | .91 | .99 |
| 1 | .24 | .42 | .61 | .81 | .98 |
| 2 | .05 | .24 | .46 | .70 | .96 |
| 3 | .03 | .13 | .26 | .47 | .70 |
| 4 | .02 | .04 | .08 | .13 | .20 |

More difficulty increases the assumed chance of a substantial gap. More mastery lowers it. For example, at two hard topics, the probability falls from .79 with zero secure to .46 with two secure. The code expands the lookup into all 256 combinations of the four topic nodes. For each combination, the probability of a small gap is one minus the displayed value.

### PASS_ANCHORS — passing under each action

Read the action column down the two rows for the same gap. The first row uses the first day of preparation and the second uses exam day. For the chosen action and gap, **P(pass given gap) = (1 − u) × first-day value + u × exam-day value**. A substantial gap makes losing preparation time more consequential.

| Gap | Day in the preparation period | Rest | Quiz | Review | Mock exam | Intensive |
|---|---|---:|---:|---:|---:|---:|
| Small | First day of preparation | .94 | .95 | .97 | .98 | .99 |
| Small | Exam day | .92 | .94 | .96 | .96 | .98 |
| Substantial | First day of preparation | .50 | .62 | .74 | .82 | .90 |
| Substantial | Exam day | .25 | .41 | .52 | .70 | .87 |

### CRAM_ANCHORS — probability of high cramming stress

**Day in the preparation period** tells you when the student would take the action. **Combined current stress level** refers to the two inputs the student reports before taking that action (current overall stress and current cramming stress). The lowest row uses 1/5 for both inputs. The highest row uses 5/5 for both. Each action column gives the probability of high cramming stress **by exam time**.

For other ratings, calculate c = (overall rating − 1)/4 and r = (cramming rating − 1)/4. Their mean m = (c + r)/2 gives equal weight to the two ratings. For example, ratings of 2/5 and 4/5 give m = (.25 + .75)/2 = .50, halfway between the lowest and highest rows.

| Gap | Day in the preparation period | Combined current stress level | Rest | Quiz | Review | Mock exam | Intensive |
|---|---|---|---:|---:|---:|---:|---:|
| Small | First day of preparation | Lowest (both ratings 1/5) | .05 | .09 | .16 | .32 | .62 |
| Small | First day of preparation | Highest (both ratings 5/5) | .11 | .15 | .33 | .52 | .83 |
| Small | Exam day | Lowest (both ratings 1/5) | .08 | .16 | .30 | .46 | .76 |
| Small | Exam day | Highest (both ratings 5/5) | .16 | .24 | .42 | .65 | .92 |
| Substantial | First day of preparation | Lowest (both ratings 1/5) | .62 | .46 | .35 | .43 | .68 |
| Substantial | First day of preparation | Highest (both ratings 5/5) | .72 | .57 | .53 | .64 | .85 |
| Substantial | Exam day | Lowest (both ratings 1/5) | .86 | .72 | .65 | .76 | .91 |
| Substantial | Exam day | Highest (both ratings 5/5) | .93 | .78 | .73 | .86 | .98 |

For each of the two days, use the same action column and calculate risk = (1 − m) × value in the lowest row + m × value in the highest row. For example, for light review on the first day with a small gap and m = .50, the risk is .50 × .16 + .50 × .33 = .245. For the actual planning date, use h = (1 − u) × first-day risk + u × exam-day risk. Rest can reduce pressure for a prepared student, while unfinished work can make rest costly near the exam. Intensive study has its own workload cost.

The two values in each column of the CramStress CPT are P(false) = 1 − h and P(true) = h. Here “true” means the student experiences high or very high cramming stress by exam time.

## 3. Inference

**Inference task.** Fix the date-specific CPTs, four concept states, both self-reported stress ratings and one candidate action. Query **Pass** (fail/pass) and **CramStress** (high cramming stress, false/true). Use pgmpy’s built-in junction tree inference algorithm, `BeliefPropagation`, to query each marginal probability given the evidence. Repeat for all five actions. Only the stress query needs the two observed stress ratings because their sole child is CramStress.

Hold the chosen action, date and student reports fixed throughout these equations. The vertical bar means “given.” P(pass | small gap) is the pass probability from the small-gap row for that action and date. P(pass | substantial gap) comes from the other row. The four concept reports are observed. The overall preparation gap is inferred because the student supplies those reports without directly selecting a gap state.

- P(substantial gap) = GAP_HIGH[number secure][number hard]. P(small gap) = 1 − P(substantial gap).
- **P(pass) = P(small gap) × P(pass | small gap) + P(substantial gap) × P(pass | substantial gap).**
- **P(high cramming stress) = P(small gap) × P(high cramming stress | small gap) + P(substantial gap) × P(high cramming stress | substantial gap).**

**Implementation.** In `model/bayesian.py`, `build_model()` uses the concept counts and date to populate the gap and outcome CPTs. `high_stress_probability()` sets the probability of high cramming stress for each combination of gap, action and stress ratings. In `decide()`, pgmpy sums over the two possible gap values. The code reads the probability of state 1 from each query and passes both probabilities to `expected_utility()`. The frontend reads the selected action’s table values from the response so you can reproduce the inference by hand.

## 4. Actions and utility

| Action state | Action | Calendar effect |
|---:|---|---|
| 0 | Rest day | Add an all-day rest event and free this exam’s study slot |
| 1 | Retrieval quiz | 30 minutes answering questions from memory and checking errors |
| 2 | Light review | 60 minutes reviewing notes and worked examples |
| 3 | Timed mock exam | 90 minutes completing and grading exam-style problems |
| 4 | Intensive study | One five-hour study block |

For a realized outcome, **U = 10 × pass − w × high cramming stress**, with each outcome encoded 0 or 1. The student sets the stress penalty *w* between 1 and 10. At the default *w* = 8, failing with low stress earns 0, failing with high stress earns −8, passing with low stress earns 10, and passing with high stress earns 2.

Taking the expectation gives **EU(a) = 10 × P(pass given a and evidence) − w × P(high cramming stress given a and evidence)**. Because the utility is additive, these two marginal probabilities suffice even when passing and stress are dependent. Changing *w* changes the scores. The predicted probabilities come from the Bayesian network and do not depend on *w*.

## 5. Calendar and demonstration

With the same two secure topics, both stress ratings at 1, a fourteen-day preparation window, zero days remaining, penalty 8 and an available study window, changing only the difficulty ratings produces the following scores. The cells in bold are the selected actions.

| Hard topics | Rest | Quiz | Review | Mock exam | Intensive |
|---:|---:|---:|---:|---:|---:|
| 0 | **7.9130** | 7.6310 | 6.8400 | 5.6700 | 3.6050 |
| 1 | 5.4544 | **5.7728** | 5.4720 | 4.7200 | 3.1680 |
| 2 | 2.6076 | 3.6212 | **3.8880** | 3.6200 | 2.6620 |
| 3 | −0.4980 | 1.2740 | 2.1600 | **2.4200** | 2.1100 |
| 4 | −3.8624 | −1.2688 | 0.2880 | 1.1200 | **1.5120** |

Selection rule: choose the action with the largest EU among those that fit the calendar. `decide()` compares unrounded EU values. `model/planning.py` chooses the highest-EU action that fits, with shorter actions winning exact ties. For study sessions, it prioritizes a concept still being learned, then one rated hard. Equal priorities follow the displayed concept order.

**Study start (optional).** Enter a Vancouver time on the planning day to require that exact start, to the minute. Leaving it empty uses the earliest available start on a half-hour boundary. For either option the whole session must fit after the current time, within 09:00–21:00, by the exam start and around existing events. Rest has no time requirement. If every study action is unavailable at the requested time, preview shows rest. You can choose another time before applying.

For example, in the light-review scenario above, enter 15:15 on a free planning day. A 60-minute review occupies 15:15–16:15. Its EU is 3.861960. Changing the clock time on the same day only filters which action durations fit. The Bayesian network uses the calendar-day difference for soonness.

**Implementation.** The form sends `studyStart` as a local HH:MM string in both preview and apply requests. An empty or omitted field selects automatic scheduling. In `backend/server.py`, `study_start()` combines the time with the planning date in America/Vancouver and checks the date and time limits. In `model/planning.py`, `available_slot()` tests each action’s full duration and `choose_feasible()` compares the EU of the actions that fit. **Apply to calendar** checks availability again. For a requested exact start, a change in the winning action requires a fresh preview. Automatic scheduling checks the available slots again when applying.

**Calendar writes.** The local CalDAV API reads events with REPORT and saves the chosen action with PUT. A rest day appears as an all-day event marked free. Switching between rest and study updates the same event for that exam and date.
