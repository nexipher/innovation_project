# §14.116 Thinking 32768-token diagnostic run

Status: interrupted after 2/16 samples at 2026-12-11 20:05:29.
The third sample, `columbia__canonxt_kodakdcs330_sub_19__edited`, ran for
more than 72 minutes without producing a trace; GPU was ~96% and VRAM
~24/32.8 GB, with no OOM. It was stopped as a persistent reasoning anomaly.

Completed samples:
- 0858: Real/Not tampered, 174.5 s, 0 truncation, 3,098 generated tokens.
- 51724 authentic: Real/Not tampered, 161.4 s, 0 truncation, 3,900 generated tokens.

This is not the formal D arm. The previous 8192 diagnostic is in
`../rep14_116_thinking_8192_partial_20261211/`.
