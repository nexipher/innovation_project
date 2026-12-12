# §14.119 prompt changes (C → R)

Only the deep Instruct prompt and the controller's local-evidence hints changed.
No controller rule, fixed threshold, forced call or extra model turn was added.

## `mllm/message_builder.py`

- `DEEP_COMPACT_LOCAL_EXPLANATION`: replaced the generic "one or two natural
  sentences" wording with an ordered reading: name the original content under
  the candidate, then the measured quantity. TruFor response and same-region
  reliability are separate; PIM has hotspot position, extent and covered
  content. Local edits may be invisible. Sufficient expert quality that points
  to a concrete content region can support Tampered; a watermark/edge/texture
  exclusion must match the actual hotspot and visible structure.
- `DEEP_COMPACT_PIM`: "judge the original content under that location" became
  "read the hotspot's position, extent and covered content".
- `DEEP_COMPACT_GUIDANCE`, single-expert bullet: added the local-evidence
  decision order. A high PROBE score can support overall Fake, but a determined
  overall target does not skip the local investigation. A low/ambiguous local
  score must be checked for whether it excludes editing; if not, local stays
  Uncertain with the unresolved point named.
- `DEEP_COMPACT_GUIDANCE`, retest bullet: after one local expert returns, ask
  whether the other solves a specific question. If a TruFor hotspot remains
  suspicious while same-region reliability is low, coverage is incomplete or
  localization is unclear, and review could change the local judgment or
  location, PIM may review that region; after PIM first, TruFor may review.
  Overlapping hotspots must be checked as the same suspected content or the
  same watermark/edge/non-content structure. One sufficient expert can close.
- Removed the duplicate old local-explanation bullet; its physical-claim
  guard (SRM residuals / DCT histograms / sensor noise) was kept in the common
  guidance so the contract does not depend on a local tool being served.

## `state_machine/controller.py`

- The local follow-up hint now asks the model to compare candidate-covered
  original content with the expert's actual measurement before deciding on a
  second local expert.
- `_deep_local_evidence_note` now states the same reading and adoption order,
  the local-only basis for the local verdict, the PROBE/local independence,
  the TruFor→PIM review condition, and the overlapping-hotspot check.
- Existing `closure_review`, candidates, tool pool and output fields are
  unchanged.

## Compatibility

`FORENSIC_VISIBLE_ARTIFACT_PATHS=full` is set for this run so the visible
artifact paths match §14.115 C (session-relative). The branch default remains
the §14.117 stable basename.
