# §14.122 four-image evidence-order replay

Setup: same Instruct model, greedy 1024 tokens, same TruFor token/maps and PROBE token; only PROBE timing differs. A sees TruFor+PROBE in round 1; B sees TruFor only in round 1 and PROBE in round 2. Truth/masks are offline only.

| sample | group | truth | round1 local | final local | final overall | IoU | local changed | PIM intent |
|---|---|---|---|---|---|---:|---|---|
| `columbia__canonxt_kodakdcs330_sub_11__edited` | A | Fake/Tampered | Uncertain | Uncertain | Uncertain | — | False | null |
| `columbia__canonxt_kodakdcs330_sub_11__edited` | B | Fake/Tampered | Uncertain | Uncertain | Uncertain | — | False | null |
| `columbia__canong3_kodakdcs330_sub_04__edited` | A | Fake/Tampered | Tampered | Tampered | Uncertain | — | False | null |
| `columbia__canong3_kodakdcs330_sub_04__edited` | B | Fake/Tampered | Tampered | Tampered | Fake | 0.9785 | False | null |
| `eb_gen_026_bird__original` | A | Fake/Not tampered | Uncertain | Uncertain | Uncertain | — | False | null |
| `eb_gen_026_bird__original` | B | Fake/Not tampered | Uncertain | Uncertain | Uncertain | — | False | null |
| `autosplice__67476__edited` | A | Fake/Tampered | Uncertain | Uncertain | Uncertain | — | False | null |
| `autosplice__67476__edited` | B | Fake/Tampered | Uncertain | Uncertain | Uncertain | — | False | null |

## Aggregate focus

- Strong evidence: `canong3 04` is local Tampered in both A and B. A final is Tampered/Uncertain with no bbox; B is Tampered/Fake with IoU 0.9785. `canonxt 11` remains Uncertain in both A and B (no local adoption, no bbox).
- Unedited image: `026 bird original` remains Uncertain in both A and B; no local Tampered false positive. Its hotspot is described as coral/water, not a watermark/edge; the visible Imagen watermark is not used as a local explanation.
- Weak evidence: `67476 edited` remains Uncertain in both A and B; the face/upper-torso hotspot and medium reliability are stated, but no PIM review bbox/question is produced. The raw JSON omits `pim_review` (A report explicitly says no PIM review is needed).
- Probe timing: no local label changed between round 1 and final in either group. B changes the overall/location mapping on 04 (Fake + bbox) but not the local label.
- PIM review intent: 0/8 outputs provide a specific PIM region/question; all parsed values are null. This is a failure of the requested review-intent output, not evidence that PIM is unnecessary.

## Per-image interpretation

- `canonxt 11`: both groups see the rubber duck hotspot, TruFor response .993 / reliability .988, and report no visible structure that explains it; both keep Uncertain. The independent local-first order does not overcome the model’s demand for a visible edit.
- `canong3 04`: both first-round local judgments are Tampered. A sees PROBE early and fails to commit overall Fake, emitting no bbox; B sees PROBE only after the local judgment and keeps Tampered + Fake, with a bbox matching the mask. This is the one clear benefit of the B order.
- `026 bird original`: both groups return Uncertain and do not create a local false positive. The hotspot is natural coral/water; neither group names the Imagen watermark as the explanation, but neither adopts the non-content hotspot as Tampered.
- `67476 edited`: both groups return Uncertain and explain the face/upper-torso response as high but medium reliability with no specific structure. Neither states which bbox/question PIM should review, despite the explicit schema request.

## Conclusion

B (local-first, PROBE-later) improves overall consistency and localization on the one strong case where the model did adopt local Tampered (04), and does not add a false positive on the unedited 026. It does not fix the central strong-evidence case 11, where both orders return Uncertain. Weak evidence 67476 is handled conservatively (Uncertain) but the requested PIM review intent is not produced. The evidence order alone is therefore insufficient; the next step should be paired SFT trajectories from independent sources teaching strong same-region evidence adoption and explicit PIM review intent. Keep B as the input-order template, but do not treat it as a replacement for training.