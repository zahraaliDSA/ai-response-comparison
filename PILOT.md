# Pilot plan

The question: do people prefer the faster or cheaper answer when they can't see which model wrote it?

## What to collect

Start with 30 live blind comparisons. There are five preset prompts and three possible model pairs. Run each pair on each prompt twice, with a new generation each time (5 x 3 x 2 = 30). If the free quotas allow it, a third round brings it to 45. No need to finish in one day. If a model isn't available for free, use the two available models and record the change.

Ask a few volunteers to vote without seeing which models were selected, if possible. Explain that the answers, ratings and preferences will be saved, but don't collect names or private prompts. If you do the voting yourself, describe it as a self-evaluation, not a user study. Don't vote on both sides of the same comparison more than once.

Use the same prompts and settings throughout. Keep failed requests out of the completed vote count. Write down how many people actually participated and any changes to the plan separately. Export the live results as JSON after each session.

## What to look at

- How many comparisons were completed? How many chose A, B, tie or neither?
- For each model pair, how often did each model win? Include the number of comparisons. Don't turn small or unbalanced samples into a leaderboard.
- In comparisons with both times recorded, how often was the preferred answer also the faster one? Do the same for estimated cost. Leave out ties, neither and missing metrics, and report how many comparisons were eligible for each calculation. Report equal times or costs separately.
- Is there a noticeable imbalance in A vs B votes? Use the position chart for a first look. This alone doesn't establish bias.
- For maths, coding and science, check the answers against a known solution where possible. A perceived accuracy rating isn't a correctness test.

Keep archived demo votes separate. Replaying the same answers is not another independent generation. Votes by the same person or on the same prompt are not independent evidence either.

## After the pilot

Write down what actually happened, including the comparisons that failed and the limits of the sample. Save a few non-private live comparisons for the public demo using `capture_demo.py`. Leave live mode off when deploying. If there is enough varied, connected pairwise data later, look into Bradley–Terry or Elo rather than adding a ranking based on a handful of votes.

No votes or results have been collected for this plan yet.
