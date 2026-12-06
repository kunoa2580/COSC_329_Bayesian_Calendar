# Bayesian Study Planner

Lucas Liu, COSC 329 Learning Analytics, Winter 2026 Term 1

Individual project report

[Run the planner](../README.md) · [Model and probability tables](MODEL.md) · [Test cases and results](TESTING.md)

## 1. Purpose and outcome

A student with an exam this afternoon could spend the morning taking a mock exam, reviewing one topic or resting. More study may improve the chance of passing, but it can also increase the pressure the student feels before the exam. The planner makes this trade-off explicit and checks whether the recommended activity fits the student’s calendar.

In a controlled experiment, increasing the number of difficult topics from zero to four produced five different recommendations. With two difficult topics, the planner selected a one-hour review. With four, it selected five hours of study. When only an hour remained before the exam, the same four-topic case returned to light review. The calendar tests confirmed each change by reading back the saved event.

## 2. From student inputs to a decision

### Student profile and preparation time

The student enters an exam start, a planning date and an optional exact study time. For Bayes nets, Inference, Utility and Decision trees, the student rates difficulty as easy or hard and mastery as learning or secure. Secure means being able to solve an exam-style question without help. A student can find a topic hard and still be secure in it.

Two separate ratings from 1 to 5 capture current overall stress and current cramming pressure. A penalty from 1 to 10 expresses how strongly the student wants to avoid high cramming stress by exam time. Separating the penalty from the ratings lets two students with identical estimates make different choices.

### Bayesian network

![Four topic states determine the preparation gap. Gap and Action influence Pass and CramStress. Both current stress reports also influence CramStress.](bayes-net.svg)

The network has ten variables and ten directed edges. The four topic nodes each combine difficulty and mastery into four states. The two stress reports and the candidate action are also observed during inference. The remaining variables are the unobserved preparation gap and the two binary outcomes, passing and experiencing high cramming stress. The node labelled Utility refers to a course topic. The decision score is calculated separately.

The gap summarizes how much preparation the student may still need. Counting hard and secure topics reduces 256 possible topic profiles to 25 combinations of counts. For example, two hard and two secure topics give a 0.46 probability of a substantial gap. Keeping difficulty fixed and increasing mastery to four secure topics lowers it to 0.08. This simplification gives all topics equal weight.

Let $T$ be the number of calendar days from the start of preparation to the exam, and $D$ the number remaining on the selected day. The fraction $u=1-D/T$ determines how far preparation has progressed. On exam day, including a zero-day window, $u=1$. The model interpolates between first-day and exam-day probabilities using $u$. This allows time to affect both outcomes while keeping the network at ten nodes.

For stress ratings $c$ and $r$, the interpolation weight is $m=((c-1)/4+(r-1)/4)/2$. The lowest pair gives zero and the highest pair gives one. This weight interpolates between the low and high stress rows for each date endpoint. A rating of 4 occupies position 0.75 in this calculation. The questionnaire’s upper interval label of 0.8 describes the rating scale only.

### Parameters and training

The [conditional probability tables](MODEL.md) are handcrafted. No training, fitted parameters or external student records were involved. The root distributions are uniform, and each decision conditions on the reported values and one action at a time. The tables encode two assumptions. Unfinished material makes delaying study risky, and long sessions can create pressure even for a prepared student. These assumptions allow rest to be helpful in one situation and stressful in another.

### Queries and expected utility

For each action $a$, pgmpy’s built-in belief propagation algorithm uses a junction tree to compute two marginal probabilities given the student evidence $e$ and the date-specific tables. Both queries sum over the small and substantial gap states. Current stress affects only the stress query in this network.

$$
P(Y=1\mid e,a)=\sum_g P(Y=1\mid g,e,a)P(g\mid e,a)
$$

Here $Y$ is either Pass or CramStress. Let $P$ and $H$ denote the corresponding binary outcomes. Passing earns 10 points and high cramming stress costs $w$ points, so the utility of a realized outcome is $U(P,H)=10P-wH$. At the default penalty of 8, passing under high stress earns 2 points and failing under high stress earns −8.

$$
EU(a)=10P(P=1\mid e,a)-wP(H=1\mid e,a)
$$

Linearity of expectation allows the two marginals to be used even when the outcomes share a cause. The planner compares unrounded scores and chooses the highest among feasible actions. Exact ties retain the earlier, shorter action.

| Action | Time reserved | Intended activity |
|---|---:|---|
| Rest day | None | Release the previous study slot and show an all-day reminder. |
| Retrieval quiz | 30 min | Recall answers and check mistakes. |
| Light review | 60 min | Review notes and worked examples. |
| Timed mock exam | 90 min | Practise and grade exam-style questions. |
| Intensive study | 300 min | Reserve one uninterrupted study block. |

### Worked decision

Consider two hard topics, two secure topics, stress ratings of 3 and 4, two days remaining in a ten-day window and $w=8$. All actions fit. Here $u=0.8$ and $m=0.625$. For review, the date-adjusted passing probabilities are 0.962 for a small gap and 0.564 for a substantial gap. The corresponding high-stress probabilities are 0.35325 and 0.65250.

- Passing probability is $0.54(0.962)+0.46(0.564)=0.778920$.
- High-stress probability is $0.54(0.35325)+0.46(0.65250)=0.490905$.
- Expected utility is $10(0.778920)-8(0.490905)=3.861960$.

| Action | P(pass) | P(high stress) | Expected utility |
|---|---:|---:|---:|
| Rest | 0.636960 | 0.460980 | 2.681760 |
| Quiz | 0.716600 | 0.431895 | 3.710840 |
| **Review** | **0.778920** | **0.490905** | **3.861960** |
| Mock exam | 0.853600 | 0.652395 | 3.316840 |
| Intensive | 0.933240 | 0.875970 | 2.324640 |

Review gains 0.06232 in passing probability over the quiz. That gain is worth 0.6232 points. The extra stress costs 0.47208 points, leaving a narrow advantage of 0.15112. Intensive study gives the highest passing probability but its stress cost outweighs the gain.

## 3. Scheduling and calendar integration

The planner reads events from a local Radicale calendar through CalDAV. Automatic scheduling checks half-hour start times between 09:00 and 21:00 in Vancouver. An exact start restricts the search to that minute. A session must fit continuously, avoid other commitments and finish by the exam start. The scheduler prioritizes a topic still being learned, then a hard topic, then the first topic in display order.

Generating a plan previews the decision. Applying it checks availability again and writes an iCalendar event. A stable identifier for the exam and planning date lets a new plan replace the previous entry. Conditional writes protect against overwriting a changed event. For rest, the planner writes a date-only event marked transparent and skips it in later availability checks. Other commitments and the exam remain intact.

## 4. Experiments and results

### Does difficulty alone change the recommendation?

The exam was scheduled at 17:00 on the final day of a 14-day window. Bayes nets and Inference were still being learned. Utility and Decision trees were secure. Both stress ratings were 1, the penalty was 8 and all actions fit. Starting with all topics easy, each successive case changed one more topic to hard in display order.

The table gives expected utility. Bold marks the action selected and saved in each row.

| Hard topics | P(large gap) | Rest | Quiz | Review | Mock | Intensive |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0.05 | **7.9130** | 7.6310 | 6.8400 | 5.6700 | 3.6050 |
| 1 | 0.24 | 5.4544 | **5.7728** | 5.4720 | 4.7200 | 3.1680 |
| 2 | 0.46 | 2.6076 | 3.6212 | **3.8880** | 3.6200 | 2.6620 |
| 3 | 0.70 | −0.4980 | 1.2740 | 2.1600 | **2.4200** | 2.1100 |
| 4 | 0.96 | −3.8624 | −1.2688 | 0.2880 | 1.1200 | **1.5120** |

The progression was expected. When all topics are easy, rest already gives a passing probability of 0.8865. With four hard topics, that estimate falls to 0.2768 and resting carries a high stress risk of 0.8288. Under those assumptions, avoiding study no longer protects the student from cramming pressure.

### What changes when the calendar becomes tight?

The four-hard case was repeated with different start constraints. The Bayesian scores stayed fixed. Each row below comes from a [calendar readback](../tests/evidence/calendar.csv).

| Requested start | Saved plan | Explanation |
|---|---|---|
| Automatic | Intensive, 09:00–14:00 | The highest-scoring action fits. |
| 16:00 | Review, 16:00–17:00 | Review beats the shorter feasible choices. |
| 16:30 | Quiz, 16:30–17:00 | Only the quiz and rest fit. |
| 16:45 | All-day rest, zero minutes reserved | No timed action fits. |

Across all eight writes, the calendar contained exactly two entries, the exam and one plan. The plan kept its identifier. At 16:45, rest had the lowest score in the entire row. This explains why a rest day may appear even for a struggling student. The user can try an earlier start before applying it.

### Verification

The [original checks](../tests/verify.py) passed, including all 25 reference scores, the two marginal calculations across 25 stress pairs, invalid time inputs, conflict handling and the rest-day regression. A [separate reproduction script](../tests/reproduce.py) produced [60 action rows](../tests/evidence/decisions.csv) across 12 scenarios and verified eight calendar updates. The [test record](TESTING.md) specifies the criteria and distinguishes automated checks from the manual interface walkthrough.

## 5. Discussion

**Mastery can reverse the choice.** With two hard topics, changing the two remaining learning ratings to secure reduced the probability of a substantial gap from 0.46 to 0.08. The recommendation moved from review to rest. However, swapping which topics are secure while preserving both counts leaves the scores unchanged. Only the suggested focus topic may change. This is a cost of using counts to keep the table small.

**An increase in stress can leave the decision unchanged.** Raising both ratings from 1 to 5 in the two-hard exam-day case increased the estimated high-stress probability for review from 0.4610 to 0.5626. Review still won, but its lead over the quiz shrank from 0.2668 to 0.0204. Such a small margin gives little reason to insist on review. Displaying the runner-up and score difference would help the student judge whether the choice is sensitive.

**Preferences and timing have different effects.** In the worked example, lowering the penalty from 8 to 4 changed the winner to a mock exam, with a score of 5.92642. The probabilities stayed fixed. Conversely, moving the decision to the first day of the same preparation window changed review’s passing estimate from 0.77892 to 0.86420 and stress risk from 0.490905 to 0.356525, while review remained the winner. A change in the preferred action alone would miss this effect.

**The best available action can still carry high risk.** In the struggling preset, intensive study wins with expected utility 0.9467 despite an estimated 0.9705375 probability of high stress. The additive utility permits a sufficiently large passing benefit to outweigh stress. A student who considers that risk unacceptable could set a maximum risk threshold. If every option exceeds it, the interface could explain the conflict and invite an earlier planning date.

### Validity and improvements

The tests establish that the implementation follows the specified tables and scheduling rules. The five-case progression partly reflects the chosen parameters. Agreement with those reference scores cannot establish predictive accuracy or a causal benefit from studying.

A follow-up evaluation could collect consenting students’ ratings, chosen actions, exam outcomes and later stress reports. Split by student to keep one person’s repeated observations together. Compare the two predicted probabilities against observed frequencies and a constant base-rate predictor using the Brier score for each outcome. Sparse combinations could use smoothed estimates. Observational comparisons would need to account for students selecting their own actions.

A second experiment could vary the gap probabilities and stress penalty around their current values and count how often the winner changes. Comparing a topic-weighted model against the current equal-weight model on held-out students would test whether extra complexity helps. Finally, repeated mastery checks after each session could support multi-day planning. The current planner makes one decision at a time and relies on the student to update the evidence.

[Project sources and AI disclosure](AI-USAGE.md)
