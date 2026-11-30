# A Colour is addressed by its book Index, never by a list position

Every command, search result, harmony and favourite names a Colour by the book's number
(1–159). Positions in the stored `Vec<Color>` never leave `dataset.rs`; `dataset::color(id)`
is the only place the two are related.

The alternative — zero-based positions inside the app, converted at the edges — was what the
first build did. It cost a mapper for each shape the interface saw (`ColorOut`, `ComboOut`,
`HarmonyOut`), a `-1` or `+1` at eleven call sites, and one real bug: the forward pass fed
three features per palette slot while the trained encoder reads four.

Chosen because the book's numbering is the only identity the user knows (the interface prints
"No. 2", not an array offset), and because a single conversion point makes an off-by-one a
compile-visible type change rather than a silent shift.

Consequence worth knowing before changing it: `Index` is a `u16` everywhere, so a harmony's
members are Indices, not slots, and the engine resolves each one through `dataset::color`.
Scores are unaffected — the net is symmetric over slots.
