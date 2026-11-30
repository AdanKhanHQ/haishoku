# Haishoku

A local desktop dictionary of colour combinations: the 159 named colours and 348
printed combinations of *A Dictionary of Color Combinations* (Sanzo Wada), plus
harmonies the app derives from them.

## Language

**Colour**:
One of the 159 named inks in the dictionary, identified by an index (1–159), a name,
and its CMYK, RGB and HEX values.
_Avoid_: swatch, chip, tone, hue, shade

**Combination**:
One of the 348 sets of 2–4 colours printed in the book, numbered 1–348. A combination
is authored: it exists because the book published it, and it is never invented by the app.
_Avoid_: palette, scheme, combo, set, pairing

**Ink**:
The printed form of a Colour — the word the interface uses when it means "the book's own
pigments rather than a screen sample". Interface copy only; never a type name.
_Avoid_: pigment, paint, swatch

**Harmony**:
A colour set the app derives itself (complementary, analogous, and so on). A harmony is
never numbered, and never presented as though it came from the book.
_Avoid_: generated combination, suggestion, algorithm palette

**Index**:
The dictionary's own numbering — colours 1–159, combinations 1–348 — and the browseable
plate of all 159 colours. A Colour's number *is* its identity: the app never addresses a
Colour by anything else, so "Index 2" and "Corinthian Pink" are the same thing seen twice.
_Avoid_: catalogue, list, library, id, position

**Favourite**:
A colour or combination the user has marked for later. Stored on the user's machine only.
_Avoid_: bookmark, save, star, pin

**Engine ranking**:
The order the engine puts a colour's harmonies in, best first. A judgement about taste, not
a fact about the book, and never shown as a probability — the underlying number is not
calibrated, so the app shows the order instead.
_Avoid_: score, confidence, rating, AI score, match percentage
