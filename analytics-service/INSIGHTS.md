# Analytics Insights Write-Up
**Prompt Manager — Week 3 Analytics Service**
**Data as of:** August 2026
**Dataset:** 11 prompts, 7 reviews, 4 reviewers

---

## Upfront Disclaimer

The dataset used to generate these findings is intentionally small — created
during development and testing of the system, not production usage. 11 prompts
and 7 reviews is not enough data to draw statistically meaningful conclusions
about any of the patterns described below. Every finding in this document is
prefaced with that caveat rather than dressed up as a real trend. This is the
honest answer the data supports, and per the project's own stated values, a
correct "insufficient data" statement is worth more than a confident claim not
backed by evidence.

---

## Finding 1: Tag Performance — c++ and java lead, but the sample is too small to trust

The `/api/analytics/tags` endpoint shows `c++` and `java` tied at the highest
average review score (4.2), followed by `internal`, `summary`, and `writing`
all tied at 3.0. Seven tags (`css`, `engineering`, `hiring`, `html`,
`marketing`, `node`, `react`) have zero reviews entirely.

**What the data actually shows:** The 4.2 average for `c++` and `java` comes
from a single prompt ("reddis name") that carries both tags and received 5
reviews. This means the "tag performance" ranking is entirely driven by one
prompt's score, not a genuine signal about whether c++ or java prompts perform
better as a category. With only one data point per tag at the top, this ranking
is not meaningful — it would change entirely if that one prompt's score shifted
or if a second c++/java prompt with different reviews was added.

**Conclusion:** Cannot draw any real conclusion about tag performance from this
data. A minimum of 5–10 reviewed prompts per tag would be needed before tag
rankings become trustworthy.

---

## Finding 2: Submission Trends — a single burst, not a real trend

The `/api/analytics/trends` endpoint shows the following activity over the last
30 days:

- **July 13–19:** 2 prompts created, 0 reviews
- **July 20–26:** 1 prompt created, 0 reviews
- **July 27–Aug 2:** 8 prompts created, 7 reviews (bulk of all activity)
- **Aug 3–8:** 0 prompts, 0 reviews

**What the data actually shows:** This is not a trend — it is a single burst of
activity during the testing phase of Week 3 development, where prompts and
reviews were created in bulk to populate the system. The sharp drop to zero
after August 2 confirms this was deliberate test data creation, not organic
usage over time. There is no meaningful submission trend to report.

**Conclusion:** With fewer than 4 weeks of data and no sustained usage, trend
analysis is not applicable here. A real trend would require at minimum several
weeks of consistent, organic usage — not a one-time test data population event.

---

## Finding 3: Correlation — insufficient data, result withheld

The `/api/analytics/correlation` endpoint returned `pearsonCorrelation: null`
with `sampleSize: 2`. Only 2 prompts had enough reviews to be included as data
points (the ≥1 review requirement for pairing a prompt with a score), which is
below the minimum threshold of 3 required to compute a meaningful Pearson
coefficient.

**Why the result was withheld:** With 2 data points, Pearson correlation always
produces exactly +1.0 or -1.0 regardless of any real relationship — two points
always form a perfect line mathematically. Returning that number with a caveat
would still be misleading, since the caveat would need to say "this number means
nothing" — at which point the number itself adds no value and actively risks
being misread. Returning `null` with an explanation is the more honest choice.

**What would be needed:** At minimum 10–15 prompts each with 2+ reviews, with
genuine variation in both content length and review scores, before a correlation
coefficient would be worth computing. Even then, with fewer than 30 data points,
the result should be treated as exploratory rather than conclusive.

**Conclusion:** No finding on prompt length vs. review score is possible from
this dataset. This is the correct answer given the data available.

---

## Summary

| Finding | Conclusion |
|---|---|
| Tag performance | Driven by one prompt; not meaningful at this sample size |
| Submission trends | Single test-data burst; no real trend present |
| Length vs. score correlation | Insufficient data; result correctly withheld |

The most transferable insight from this exercise is not a data finding — it is
the discipline of saying "the data does not support a conclusion" rather than
reporting whatever numbers the math produces. All three findings above are
examples of that discipline applied to a real (if small) dataset.