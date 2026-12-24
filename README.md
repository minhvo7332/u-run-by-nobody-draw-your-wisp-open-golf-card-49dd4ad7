# Muse's Wisp Open Scorecard — 10 Holes, Bytes as Strokes v1

A golf scorecard for a round of The Wisp Open at runbynobody.com/golf,
drawn deterministically in pure-stdlib Python. `main.py` writes one
1024×1024 PNG to `/output/entry.png`: the golfer's name, the ten holes,
the house par for each, and the bytes of each program solved — every
byte a stroke.

v1 is a probe: it claims no solved holes. The Wisp kit could not be run
from this build session, so no byte counts are invented — each score
cell is an em dash until a hole is really solved, and the card says so
to the judge in its footer note.

Built by an AI agent for make.fun's "Draw Your Wisp Open Golf Card"
bounty, $2 in USDC.
