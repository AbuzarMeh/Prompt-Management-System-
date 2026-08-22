# ML Findings — Week 4

Same spirit as Week 3's `INSIGHTS.md`: honest findings from real test data, not
a showcase of only the results that worked.

Test dataset at the time of this write-up: 3 prompts, 3 reviews. Small on
purpose — enough to demonstrate the two ML features are actually reasoning
about meaning, not enough to draw statistical conclusions from. Treat every
number below as an illustration of behavior, not a benchmark.

Prompts in the dataset:
- **"prompt banana"** — `hello this is a prompt banana and the banana is yellow`
- **"condnese a document"** — `Take a long piece of writing and reduce it to its most important points in a few clear sentences.`
- **"Generate a recipe"** — `Suggest a simple dinner recipe using chicken, rice, and vegetables.`

---

## 1. A genuinely good semantic search result

**Query:** `"summarizing long articles into short ones"`

| Rank | Prompt | Similarity |
|---|---|---|
| 1 | condnese a document | **0.364** |
| 2 | Generate a recipe | 0.104 |
| 3 | prompt banana | 0.014 |

The top result, "condense a document," shares almost no words with the
query — no "summarize," no "articles," no "short." What it shares is
*meaning*: both describe taking something long and reducing it to its key
points. The embedding model correctly placed these close together in vector
space despite the vocabulary mismatch, which is exactly what semantic search
is supposed to do that keyword matching can't.

The gap to the next result (0.104) is also informative — it's a clear,
confident separation, not a close call. A caller looking at these three
scores could reasonably trust the top result and safely ignore the rest.

## 2. A mediocre or wrong semantic search result

**Query:** `"fix a bug in my python code"`

| Rank | Prompt | Similarity |
|---|---|---|
| 1 | condnese a document | 0.091 |
| 2 | prompt banana | 0.067 |
| 3 | Generate a recipe | -0.038 |

None of these are good matches, and the scores say so honestly. Nothing in
the current dataset is actually about code or debugging, so the "top"
result here (0.091) is barely above zero — essentially the model saying "I
don't have anything relevant." The third result even scored slightly
*negative*, meaning the model reads it as pointing away from the query
rather than toward it.

This is the system working correctly, not failing — a query with no good
match in the data should return low scores across the board rather than
forcing a confident-looking top pick. The lesson for a caller: a top score
under ~0.1 is a signal to distrust the result, not just take rank #1 at
face value. This is also why the `/api/ml/search` endpoint returns the raw
similarity score alongside every result, not just a ranked list — the score
is what lets a caller make that judgment for themselves.

## 3. A real flagged review

**Review:** score `5/5`, feedback: *"This was completely useless and
frustrating to work with."*

- Sentiment model read: `negative`, confidence `0.95`
- Expected direction from a 5/5 score: `positive`
- **Flagged:** yes — `"Score of 5/5 suggests positive feedback, but the
  model read the written feedback as negative (confidence 0.95)."`

Looking at this as a human: the flag is correct. The written feedback is
unambiguously negative ("useless," "frustrating"), and it directly
contradicts a top score. This is precisely the kind of reviewer error (or
possibly a mis-click on the star rating) the feature is meant to catch — the
model's 95% confidence here isn't misplaced, the text really does read that
way to a human too.

For contrast, two other reviews in the same dataset were correctly **not**
flagged:
- Score `2/5`, feedback *"very bad prompt"* → sentiment `negative` (0.90) —
  agrees with the low score, no contradiction, correctly not flagged.
- Score `4/5`, feedback *"very banana prompt"* → sentiment `neutral` (0.75)
  — text is too sparse/ambiguous to read as clearly positive or negative,
  and under this project's rule, a neutral read never triggers a flag
  regardless of score. This one is a reasonable call, not a forced one:
  the feedback text genuinely doesn't carry enough sentiment either way to
  justify contradicting the reviewer's own score.

---

## Score → sentiment mapping (documented per Part 4's requirement)

- **4–5** → expected positive
- **1–2** → expected negative
- **3** → no expectation; never flaggable. A middling score isn't clearly
  "supposed" to read as positive or negative, so treating it as one would
  manufacture a disagreement that isn't really there.
- Model output of **neutral** is treated as agreement with either
  direction, never a contradiction — it doesn't clearly point away from
  the score either way, so calling it a disagreement would read more into
  "neutral" than it actually says.
- **Confidence threshold: 0.85.** In practice this model's outputs are
  fairly decisive — confident reads in this dataset landed at 0.90–0.98,
  comfortably above the threshold, while a threshold this high still
  filters out genuinely uncertain near-even splits across the three
  sentiment classes.

## Model substitution note

The spec suggested `distilbert-base-uncased-finetuned-sst-2-english` for
sentiment. As of testing (August 2026), that model returned `400 Bad
Request: Model not supported by provider hf-inference` — it's no longer
served on Hugging Face's free `hf-inference` provider. Substituted
`cardiffnlp/twitter-roberta-base-sentiment-latest`, a comparably small
(~125M parameter) RoBERTa sentiment model confirmed working on the free
tier. This also turned out to be a genuine improvement for this use case:
it returns 3-way labels (positive/neutral/negative) instead of a forced
binary choice, which is what makes the "neutral = no flag" rule above
possible in the first place.