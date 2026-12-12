# Edited-image cases

| sample | truth | A | C | C path | local experts | best candidate | strong | final IoU | miss |
|---|---|---|---|---|---|---|---|---:|---|
| `autosplice__44747__edited` | Fake/Tampered | Fake/Tampered | Fake/Uncertain | probe | — | — | False | 0.0 | not_called |
| `autosplice__41587__edited` | Fake/Tampered | Real/Uncertain | Fake/Tampered | probe→trufor | trufor | trufor: iou=0.6601 bbox=[742, 0, 1000, 193] resp=0.876776 rel=0.776509 | True | 0.6601 | adopted |
| `autosplice__67476__edited` | Fake/Tampered | Fake/Tampered | Fake/Uncertain | probe→trufor | trufor | trufor: iou=0.1678 bbox=[51, 313, 566, 573] resp=0.750421 rel=0.414454 | False | 0.1678 | localized_but_weak |
| `autosplice__63067__edited` | Fake/Tampered | Fake/Uncertain | Fake/Not tampered | probe→trufor | trufor | trufor: iou=0.0484 bbox=[382, 184, 499, 461] resp=0.604854 rel=0.551213 | False | 0.0 | expert_not_localized |
| `autosplice__51724__edited` | Fake/Tampered | Fake/Uncertain | Fake/Uncertain | probe | — | — | False | 0.0 | not_called |
| `autosplice__55762__edited` | Fake/Tampered | Fake/Not tampered | Fake/Tampered | probe→trufor | trufor | trufor: iou=0.0409 bbox=[406, 365, 652, 529] resp=0.853942 rel=0.545521 | True | 0.0409 | adopted |
| `columbia__canonxt_kodakdcs330_sub_19__edited` | Fake/Tampered | Uncertain/Tampered | Fake/Tampered | pim | pim | pim: iou=0.9829 bbox=[454, 711, 766, 1000] resp=0.963823 rel=None | True | 0.9829 | adopted |
| `columbia__canonxt_kodakdcs330_sub_11__edited` | Fake/Tampered | Fake/Tampered | Uncertain/Tampered | trufor→probe | trufor | trufor: iou=0.9566 bbox=[264, 692, 630, 973] resp=0.99327 rel=0.9882 | True | 0.9566 | adopted |
| `columbia__canong3_kodakdcs330_sub_18__edited` | Fake/Tampered | Fake/Tampered | Real/Tampered | probe→trufor | trufor | trufor: iou=0.9825 bbox=[637, 120, 1000, 1000] resp=0.986014 rel=0.953603 | True | 0.9825 | adopted |
| `columbia__canong3_kodakdcs330_sub_04__edited` | Fake/Tampered | Fake/Tampered | Uncertain/Uncertain | pim→probe→trufor | pim, trufor | trufor: iou=0.9785 bbox=[0, 0, 620, 539] resp=0.989166 rel=0.922708; pim: iou=0.9785 bbox=[0, 0, 620, 539] resp=0.952931 rel=None | True | 0.9785 | localized_strong_not_adopted |
| `columbia__canong3_kodakdcs330_sub_13__edited` | Fake/Tampered | Fake/Tampered | Fake/Tampered | probe→trufor | trufor | trufor: iou=0.9843 bbox=[0, 321, 873, 996] resp=0.94556 rel=0.924269 | True | 0.9843 | adopted |
| `columbia__canong3_canonxt_sub_15__edited` | Fake/Tampered | Real/Not tampered | Real/Uncertain | probe→trufor | trufor | trufor: iou=0.358 bbox=[0, 0, 528, 375] resp=0.565824 rel=0.605284 | False | 0.0 | localized_but_weak |
| `eb_gen_045_letter_style_outdoor__edited` | Fake/Tampered | Fake/Uncertain | Fake/Not tampered | probe→trufor | trufor | trufor: iou=0.2748 bbox=[263, 272, 403, 451] resp=0.706792 rel=0.407282 | False | 0.0 | localized_but_weak |
| `eb_gen_081_ostrich__edited` | Fake/Tampered | Fake/Tampered | Fake/Tampered | probe→trufor | trufor | trufor: iou=0.5764 bbox=[429, 344, 646, 615] resp=0.745776 rel=0.474241 | True | 0.5764 | adopted |
| `eb_gen_026_bird__edited` | Fake/Tampered | Fake/Tampered | Fake/Tampered | probe→trufor | trufor | trufor: iou=0.57 bbox=[63, 0, 1000, 823] resp=0.743842 rel=0.414349 | False | 0.57 | adopted |
| `eb_gen_016_letter_style_real__edited` | Fake/Tampered | Fake/Tampered | Uncertain/Tampered | probe→trufor | trufor | trufor: iou=0.1415 bbox=[332, 719, 562, 1000] resp=0.764921 rel=0.506903 | True | 0.1415 | adopted |
| `eb_gen_024_cat__edited` | Fake/Tampered | Fake/Not tampered | Fake/Uncertain | probe→trufor | trufor | trufor: iou=0.6443 bbox=[17, 0, 973, 670] resp=0.79845 rel=0.435222 | False | 0.0 | localized_but_weak |
| `eb_gen_110_gecko__edited` | Fake/Tampered | Fake/Uncertain | Fake/Uncertain | probe | — | — | False | 0.0 | not_called |
