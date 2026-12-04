# Pilot notes

I wanted to check two things: when people don't know which model wrote an answer, do they usually pick the faster or cheaper one? And does putting an answer in position A or B make any difference?

## What I'd try

I'd start with **30 live blind comparisons**: five prompts, three model pairs, and two runs of each combination (5 × 3 × 2). If free API quotas allow it, I'd do a third round and bring it to 45. I wouldn't try to squeeze everything into one day.

Ideally, a few volunteers would vote without knowing which models I'd picked. I'd explain what the app saves and avoid collecting names or private prompts. If I'm the only one voting, I'd call it a self-test rather than a user study.

I'd keep the prompts and settings consistent, record any failed requests separately, and export the results to JSON after each session. If a model stops being available on the free tier, I'd write down what changed.

## What I'd look for

- How many comparisons finished, and how many votes went to A, B, tie, or neither?
- Which model was preferred in each pair? I'd show the number of comparisons next to each result, not just a percentage.
- When both timings were recorded, was the preferred answer also the faster one? I'd check estimated cost separately and leave out missing values, ties, and neither votes.
- Did A get picked noticeably more often than B? The position chart is a useful first check, but a small difference doesn't automatically mean there's a bias.
- For prompts with a known answer, especially maths and coding, how often was the preferred response actually correct?

I'd keep demo votes separate from live ones. Replaying a saved response isn't a fresh model run, and votes from the same person or on the same prompt aren't independent observations.

## After that

I'd write up what happened, including what didn't work and how many people actually voted. I'd also save a few non-private examples for the demo.

If I ever collect enough varied comparisons, I could try a pairwise ranking method like Bradley–Terry. For a small pilot, I'd rather show the raw counts than pretend I have a definitive model ranking.

**This is the plan, not a set of results.**
