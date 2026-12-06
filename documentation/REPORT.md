# Bayesian Study Planner

Lucas Liu, COSC 329 Learning Analytics, Winter 2026 Term 1

Individual project report

[Run the planner](../README.md) · [Model and probability tables](MODEL.md) · [Test cases and results](TESTING.md)

## 1. Project overview

The Bayesian Study Planner recommends one action for a student preparing for an exam. It weighs the chance of passing against the risk of high cramming stress, then checks which actions fit the student’s calendar.

The student enters the exam date and rates topic difficulty, mastery, and stress. The planner shows all five scores for the selected day. The student can inspect the calculation in **Model guide** before saving the recommendation.

## 2. Model and decision rule

### Bayesian network

![Four topic states determine Gap. Gap and Action influence Pass and CramStress. Both stress ratings also influence CramStress.](bayes-net.svg)

The network has ten variables. Each of four topic nodes combines difficulty (easy or hard) with mastery (learning or secure). A topic is secure when the student can solve an exam-style question unaided.

The four topic states determine the probability of an unobserved preparation gap, either small or substantial. The model uses counts of hard and secure topics, reducing 256 possible profiles to 25 combinations. Two hard and two secure topics give a 0.46 probability of a substantial gap.

The remaining variables are the candidate action, two current stress ratings and two binary outcomes. The model estimates whether the student will pass and whether they will experience high cramming stress by exam time.

### Probabilities and training

The [conditional probability tables](MODEL.md) were set by hand. No training or external student data were used. The tables assume that delaying study becomes riskier when the gap is substantial, while longer sessions can increase stress.

Two weights adjust the probabilities for the student’s situation.

- **Preparation time.** With $D$ days remaining in a preparation period of $T$ days, $u=1-D/T$ interpolates between the first day and exam day. A zero-day period uses $u=1$.
- **Current stress.** Overall stress $c$ and cramming pressure $r$ are each rated from 1 to 5. Their combined weight $m=(c+r-2)/8$ interpolates between the lowest and highest stress estimates. These ratings affect only the stress outcome.

### Inference and expected utility

For each action $a$, pgmpy’s built-in `BeliefPropagation` algorithm computes both outcome probabilities given the student evidence $e$. It accounts for uncertainty about the gap by summing over its two possible states. For either outcome $Y$,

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

Intensive study had the highest chance of passing. Light review won on utility. Compared with the quiz, review gained 0.6232 points from the higher passing probability and lost 0.47208 points to additional stress, a net gain of 0.15112 points.

## 4. Tests and results

### Effect of topic difficulty

Five exam-day cases used a 14-day preparation period, both stress ratings at 1 and a penalty of 8. Bayes nets and Inference were still being learned. Utility and Decision trees were secure. All actions fit. Each case added one hard topic in display order while keeping the other inputs fixed.

The table shows expected utility, with each winner in **bold**.

| Hard topics | P(large gap) | Rest | Quiz | Review | Mock | Intensive |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0.05 | **7.9130** | 7.6310 | 6.8400 | 5.6700 | 3.6050 |
| 1 | 0.24 | 5.4544 | **5.7728** | 5.4720 | 4.7200 | 3.1680 |
| 2 | 0.46 | 2.6076 | 3.6212 | **3.8880** | 3.6200 | 2.6620 |
| 3 | 0.70 | −0.4980 | 1.2740 | 2.1600 | **2.4200** | 2.1100 |
| 4 | 0.96 | −3.8624 | −1.2688 | 0.2880 | 1.1200 | **1.5120** |

As expected, more difficult material favoured longer study sessions. With all topics easy, the estimated passing probability after rest was 0.8865. With all four hard, it fell to 0.2768 and the estimated risk of high stress after rest rose to 0.8288. Under these assumptions, resting can increase cramming pressure.

### Verification

| Check | Acceptance criterion | Result |
|---|---|---|
| [Reference scores](../tests/verify.py) | Match the expected utilities above and select the correct winner in each row. | 25/25 scores and 5/5 winners matched |
| Stress ratings | Compare both inferred probabilities with direct weighted sums for 25 rating pairs and five actions. | 250/250 matched |
| [Model scenarios](../tests/evidence/decisions.csv) | Recalculate both probabilities and utility for every action, then check the expected winner. | 60/60 calculations and 12/12 winners matched |
| [Calendar insertion](../tests/evidence/calendar.csv) | Read the calendar after applying each plan and find the expected action. | 5/5 found, including Rest day |

The calendar check covers insertion only. [Test inputs, tolerances, and reproduction commands](TESTING.md)

## 5. Discussion and improvements

**Mastery changed the recommendation.** With two hard topics, marking all four secure reduced the probability of a substantial gap from 0.46 to 0.08. The choice changed from review to rest. Because the model counts topics equally, swapping which topics are secure leaves the scores unchanged. Weighting topics by their share of the exam could improve this estimate.

**Higher stress narrowed the margin.** Raising both ratings from 1 to 5 in the two-hard case increased review’s high-stress probability from 0.4610 to 0.5626. Review still won, with a lead of 0.0204 over the quiz, down from 0.2668. Showing this margin would help students recognize close decisions.

**The stress penalty changed the decision.** Using the probabilities in the worked example, intensive study wins at penalties 1–3, the mock exam at 4, and light review at 5–10. The probabilities stay fixed as the scores change. Varying the gap probabilities would show how sensitive those cutoffs are to the CPT values.

**A winning action can still carry high stress.** In the struggling student case, intensive study ranked first even though the estimated probability of high stress was 0.9705. The utility function allows a gain in passing probability to offset stress. A student who wants a firm limit could instead exclude actions above a chosen risk threshold.

**The predictions still need validation.** The tests establish agreement with the handcrafted tables on simulated inputs. Real predictive accuracy remains unknown. A follow-up study could collect consenting students’ ratings, actions, exam outcomes and later stress reports. Keep each student in only one of the training and evaluation groups. For each outcome, compare the model with a baseline that always predicts the training group’s outcome frequency. A lower mean squared probability error (Brier score) on the evaluation group would indicate better predictions.

[Project sources and AI disclosure](AI-USAGE.md)
