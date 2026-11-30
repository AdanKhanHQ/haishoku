# Harmonies are ranked by a 23,329-parameter net, not a 1M-parameter one

The app shows harmonies the book never printed, so something has to say which of them look
like they belong in the book. That "something" is a DeepSets scorer: each palette member
through a 4→48→48 encoder, mean+max pooled, then 96→128→64→1. 23,329 parameters, 91 KB of
f32 weights, compiled into the binary, no runtime dependency.

Measured with 5-fold cross-validation over the 348 combinations (`python3 engine/train.py`,
seed 3, 30 random negatives per held-out set):

| scorer | held-out ranking |
|---|---|
| hand-written heuristic | 0.565 |
| **23,329-param DeepSets** | **0.598** |

It loses to the heuristic on 2 of the 5 folds and its training-set accuracy is 0.96, so most
of its edge is a thin, noisy prior. This is why the interface calls the number a guess at
the book's taste rather than a rating, and why harmonies are never numbered or presented as
combinations.

Two consequences are visible in the interface. The net's raw outputs are compressed near
zero: measured out of fold, each model scoring the palettes it never saw, the median is
0.003 and 69% sit below 0.10, while the same weights score their own training palettes at a
median of 1.000. So the app shows the engine's **order**, never the probability: "0.02" on
screen would read as "2% good", which is not what the number means, and "1.00" would read
as certainty about a memorised palette. And the optimiser may not trade away
the colour a harmony was built for, or it returns a palette about some other ink; that is a
tested invariant (`every_harmony_keeps_the_colour_it_was_built_for`).

Considered and rejected:

- **~1.06M-parameter flat MLP with ONNX Runtime.** On the same single split where this net
  scored 0.591, the large model scored 0.588 — no gain for 4 MB of weights plus a runtime
  that costs tens of megabytes. The larger model is the one the brief asked for; the
  measurement is why it is not what shipped.
- **Hard negatives** (a book palette with one ink swapped for a perceptual neighbour,
  which is exactly what the in-app optimiser explores): 0.585, worse than 0.598. Tried,
  measured, reverted.
- **A text model for queries like "warm autumn".** A 23K net cannot read. That query needs
  hand-written palette tags or the user's own local LLM; neither is in this build.
