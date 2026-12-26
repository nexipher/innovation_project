# benchmark2000 代表性案例（自动选取）

## strong_evidence_not_adopted — `ca338ed8b068ec9f1cbc`

- dataset=COVERAGE content=products_food_indoor era=2010-2016 truth=Fake/Tampered mask=exact_pixel_binary
- note: G_auto_deep 存在GT命中强候选但最终未采纳
- groups:
  - A_probe: formal=Real/None raw=Real/None score_probe=0.014231367036700249 score_trufor=None order= calls=1 strong=0 sf=None
  - B_trufor: formal=None/Not tampered raw=None/Not tampered score_probe=None score_trufor=0.3939039409160614 order= calls=1 strong=0 sf=None
  - C_pim: formal=None/None raw=None/None score_probe=None score_trufor=None order= calls=1 strong=0 sf=None
  - F_fast: formal=Real/None raw=Real/None score_probe=0.014231 score_trufor=0.393904 order=probe>trufor calls=2 strong=0 sf=none
  - G_auto_deep: formal=Real/Not tampered raw=Real/Not tampered score_probe=0.014231 score_trufor=0.393904 order=probe>trufor>pim calls=3 strong=1 sf=none
  - D_fixed_dual: formal=Real/Not tampered raw=Real/Not tampered score_probe=0.014231 score_trufor=0.393904 order=probe>trufor calls=2 strong=0 sf=none
  - E_fixed_triple: formal=Fake/Tampered raw=Fake/Tampered score_probe=0.014231 score_trufor=0.393904 order=probe>trufor>pim calls=3 strong=1 sf=none
- evidence_facts: {"group": "G_auto_deep", "strong_gt_hit_n": "1", "formal_local": "Not tampered", "formal_overall": "Real"}

## strong_false_positive_wrongly_adopted — `bc0df3d7bf47aae00485`

- dataset=Chameleon content=person_face era=2024-2026 truth=Fake/Not tampered mask=none
- note: G_auto_deep 将未命中GT的强候选采为Tampered/Fake
- groups:
  - A_probe: formal=Fake/None raw=Fake/None score_probe=0.9945658445358276 score_trufor=None order= calls=1 strong=0 sf=None
  - B_trufor: formal=None/Tampered raw=None/Tampered score_probe=None score_trufor=0.8068327903747559 order= calls=1 strong=0 sf=None
  - C_pim: formal=None/None raw=None/None score_probe=None score_trufor=None order= calls=1 strong=0 sf=None
  - F_fast: formal=Fake/None raw=Fake/None score_probe=0.994566 score_trufor=None order=probe calls=1 strong=0 sf=none
  - G_auto_deep: formal=Fake/Tampered raw=Fake/Tampered score_probe=0.994566 score_trufor=0.806833 order=probe>trufor calls=2 strong=1 sf=none
  - D_fixed_dual: formal=Fake/Tampered raw=Fake/Tampered score_probe=0.994566 score_trufor=0.806833 order=probe>trufor calls=2 strong=1 sf=none
  - E_fixed_triple: formal=Fake/Tampered raw=Fake/Tampered score_probe=0.994566 score_trufor=0.806833 order=probe>trufor>pim calls=3 strong=3 sf=none
- evidence_facts: {"group": "G_auto_deep", "strong_false_positive_n": "1"}

## weak_evidence_over_adoption — `bc9ef3c0017a2d091efa`

- dataset=AIGI-Bench content=nature_animals_plants era=2024-2026 truth=Fake/Not tampered mask=none
- note: G_auto_deep 无强候选仍给出Tampered/Fake
- groups:
  - A_probe: formal=Fake/None raw=Fake/None score_probe=0.99962317943573 score_trufor=None order= calls=1 strong=0 sf=None
  - B_trufor: formal=None/Not tampered raw=None/Not tampered score_probe=None score_trufor=0.45135316252708435 order= calls=1 strong=0 sf=None
  - C_pim: formal=None/None raw=None/None score_probe=None score_trufor=None order= calls=1 strong=0 sf=None
  - F_fast: formal=Fake/None raw=Fake/None score_probe=0.999623 score_trufor=None order=probe calls=1 strong=0 sf=none
  - G_auto_deep: formal=Fake/Tampered raw=Fake/Tampered score_probe=0.999623 score_trufor=0.451353 order=probe>trufor calls=2 strong=0 sf=none
  - D_fixed_dual: formal=Fake/Not tampered raw=Fake/Not tampered score_probe=0.999623 score_trufor=0.451353 order=probe>trufor calls=2 strong=0 sf=none
  - E_fixed_triple: formal=Fake/Not tampered raw=Fake/Not tampered score_probe=0.999623 score_trufor=0.451353 order=probe>trufor>pim calls=3 strong=0 sf=none
- evidence_facts: {"group": "G_auto_deep"}

## low_response_no_strong_abstain — `b849f4e26022bd59f168`

- dataset=Chameleon content=architecture_city_transport era=2024-2026 truth=Real/Not tampered mask=none
- note: F_fast 低响应且无强候选时主动弃权
- groups:
  - A_probe: formal=Real/None raw=Real/None score_probe=0.02545037306845188 score_trufor=None order= calls=1 strong=0 sf=None
  - B_trufor: formal=None/Not tampered raw=None/Not tampered score_probe=None score_trufor=0.42287907004356384 order= calls=1 strong=0 sf=None
  - C_pim: formal=None/None raw=None/None score_probe=None score_trufor=None order= calls=1 strong=0 sf=None
  - F_fast: formal=Uncertain/None raw=Uncertain/None score_probe=0.02545 score_trufor=None order=probe calls=1 strong=0 sf=none
  - G_auto_deep: formal=Real/Not tampered raw=Real/Not tampered score_probe=0.02545 score_trufor=0.422879 order=probe>trufor calls=2 strong=0 sf=none
  - D_fixed_dual: formal=Real/Not tampered raw=Real/Not tampered score_probe=0.02545 score_trufor=0.422879 order=probe>trufor calls=2 strong=0 sf=none
  - E_fixed_triple: formal=Uncertain/Uncertain raw=Uncertain/Uncertain score_probe=0.02545 score_trufor=0.422879 order=probe>trufor>pim calls=3 strong=0 sf=none
- evidence_facts: {"group": "F_fast"}

## visual_expert_conflict — `b849f4e26022bd59f168`

- dataset=Chameleon content=architecture_city_transport era=2024-2026 truth=Real/Not tampered mask=none
- note: F_fast 视觉解释与专家证据冲突/视觉优先
- groups:
  - A_probe: formal=Real/None raw=Real/None score_probe=0.02545037306845188 score_trufor=None order= calls=1 strong=0 sf=None
  - B_trufor: formal=None/Not tampered raw=None/Not tampered score_probe=None score_trufor=0.42287907004356384 order= calls=1 strong=0 sf=None
  - C_pim: formal=None/None raw=None/None score_probe=None score_trufor=None order= calls=1 strong=0 sf=None
  - F_fast: formal=Uncertain/None raw=Uncertain/None score_probe=0.02545 score_trufor=None order=probe calls=1 strong=0 sf=none
  - G_auto_deep: formal=Real/Not tampered raw=Real/Not tampered score_probe=0.02545 score_trufor=0.422879 order=probe>trufor calls=2 strong=0 sf=none
  - D_fixed_dual: formal=Real/Not tampered raw=Real/Not tampered score_probe=0.02545 score_trufor=0.422879 order=probe>trufor calls=2 strong=0 sf=none
  - E_fixed_triple: formal=Uncertain/Uncertain raw=Uncertain/Uncertain score_probe=0.02545 score_trufor=0.422879 order=probe>trufor>pim calls=3 strong=0 sf=none
- evidence_facts: {"group": "F_fast", "conflict_codes": "low_response;probe_visual_conflict;visual_only_abstain"}

## pim_complementary_value — `ca338ed8b068ec9f1cbc`

- dataset=COVERAGE content=products_food_indoor era=2010-2016 truth=Fake/Tampered mask=exact_pixel_binary
- note: G 中 PIM 调用带来新增候选或空间关系增量
- groups:
  - A_probe: formal=Real/None raw=Real/None score_probe=0.014231367036700249 score_trufor=None order= calls=1 strong=0 sf=None
  - B_trufor: formal=None/Not tampered raw=None/Not tampered score_probe=None score_trufor=0.3939039409160614 order= calls=1 strong=0 sf=None
  - C_pim: formal=None/None raw=None/None score_probe=None score_trufor=None order= calls=1 strong=0 sf=None
  - F_fast: formal=Real/None raw=Real/None score_probe=0.014231 score_trufor=0.393904 order=probe>trufor calls=2 strong=0 sf=none
  - G_auto_deep: formal=Real/Not tampered raw=Real/Not tampered score_probe=0.014231 score_trufor=0.393904 order=probe>trufor>pim calls=3 strong=1 sf=none
  - D_fixed_dual: formal=Real/Not tampered raw=Real/Not tampered score_probe=0.014231 score_trufor=0.393904 order=probe>trufor calls=2 strong=0 sf=none
  - E_fixed_triple: formal=Fake/Tampered raw=Fake/Tampered score_probe=0.014231 score_trufor=0.393904 order=probe>trufor>pim calls=3 strong=1 sf=none
- evidence_facts: {"group": "G_auto_deep", "pim_new_candidate_n": "1"}

## reasonable_early_stop_abstention — `b849f4e26022bd59f168`

- dataset=Chameleon content=architecture_city_transport era=2024-2026 truth=Real/Not tampered mask=none
- note: F_fast 在预算内提前停止并给出有理由弃权
- groups:
  - A_probe: formal=Real/None raw=Real/None score_probe=0.02545037306845188 score_trufor=None order= calls=1 strong=0 sf=None
  - B_trufor: formal=None/Not tampered raw=None/Not tampered score_probe=None score_trufor=0.42287907004356384 order= calls=1 strong=0 sf=None
  - C_pim: formal=None/None raw=None/None score_probe=None score_trufor=None order= calls=1 strong=0 sf=None
  - F_fast: formal=Uncertain/None raw=Uncertain/None score_probe=0.02545 score_trufor=None order=probe calls=1 strong=0 sf=none
  - G_auto_deep: formal=Real/Not tampered raw=Real/Not tampered score_probe=0.02545 score_trufor=0.422879 order=probe>trufor calls=2 strong=0 sf=none
  - D_fixed_dual: formal=Real/Not tampered raw=Real/Not tampered score_probe=0.02545 score_trufor=0.422879 order=probe>trufor calls=2 strong=0 sf=none
  - E_fixed_triple: formal=Uncertain/Uncertain raw=Uncertain/Uncertain score_probe=0.02545 score_trufor=0.422879 order=probe>trufor>pim calls=3 strong=0 sf=none
- evidence_facts: {"group": "F_fast"}

## error_correction — `b849f4e26022bd59f168`

- dataset=Chameleon content=architecture_city_transport era=2024-2026 truth=Real/Not tampered mask=none
- note: G_auto_deep 在验证反馈后修正了裁决
- groups:
  - A_probe: formal=Real/None raw=Real/None score_probe=0.02545037306845188 score_trufor=None order= calls=1 strong=0 sf=None
  - B_trufor: formal=None/Not tampered raw=None/Not tampered score_probe=None score_trufor=0.42287907004356384 order= calls=1 strong=0 sf=None
  - C_pim: formal=None/None raw=None/None score_probe=None score_trufor=None order= calls=1 strong=0 sf=None
  - F_fast: formal=Uncertain/None raw=Uncertain/None score_probe=0.02545 score_trufor=None order=probe calls=1 strong=0 sf=none
  - G_auto_deep: formal=Real/Not tampered raw=Real/Not tampered score_probe=0.02545 score_trufor=0.422879 order=probe>trufor calls=2 strong=0 sf=none
  - D_fixed_dual: formal=Real/Not tampered raw=Real/Not tampered score_probe=0.02545 score_trufor=0.422879 order=probe>trufor calls=2 strong=0 sf=none
  - E_fixed_triple: formal=Uncertain/Uncertain raw=Uncertain/Uncertain score_probe=0.02545 score_trufor=0.422879 order=probe>trufor>pim calls=3 strong=0 sf=none
- evidence_facts: {"group": "G_auto_deep"}

## fixed_triple_system_failure — `689edd151561344fd6a0`

- dataset=AIForge-Doc-v2 content=document_text era=2024-2026 truth=Real/Not tampered mask=none
- note: E 固定三专家中的客观证据校验失败（如实保留SYSTEM_FAILURE）
- groups:
  - A_probe: formal=Real/None raw=Real/None score_probe=0.018431710079312325 score_trufor=None order= calls=1 strong=0 sf=None
  - B_trufor: formal=None/Not tampered raw=None/Not tampered score_probe=None score_trufor=0.10063091665506363 order= calls=1 strong=0 sf=None
  - C_pim: formal=None/None raw=None/None score_probe=None score_trufor=None order= calls=1 strong=0 sf=None
  - F_fast: formal=Real/None raw=Real/None score_probe=0.018432 score_trufor=0.100631 order=probe>trufor calls=2 strong=0 sf=none
  - G_auto_deep: formal=Real/Not tampered raw=Real/Not tampered score_probe=0.018432 score_trufor=0.100631 order=probe>trufor calls=2 strong=0 sf=none
  - D_fixed_dual: formal=Real/Not tampered raw=Real/Not tampered score_probe=0.018432 score_trufor=0.100631 order=probe>trufor calls=2 strong=0 sf=none
  - E_fixed_triple: formal=SYSTEM_FAILURE/SYSTEM_FAILURE raw=Fake/Tampered score_probe=0.018432 score_trufor=0.100631 order=probe>trufor>pim calls=3 strong=0 sf=correction_failed
- evidence_facts: {"group": "E_fixed_triple"}

## localization_failure — `3a341694a6e7279be860`

- dataset=DocTamper content=document_text era=2022-2023 truth=Fake/Tampered mask=exact_pixel_binary
- note: G 在主要定位样本上未给出命中GT的区域（IoU=0）
- groups:
  - A_probe: formal=Real/None raw=Real/None score_probe=0.04589888080954552 score_trufor=None order= calls=1 strong=0 sf=None
  - B_trufor: formal=None/Not tampered raw=None/Not tampered score_probe=None score_trufor=0.04703601822257042 order= calls=1 strong=0 sf=None
  - C_pim: formal=None/None raw=None/None score_probe=None score_trufor=None order= calls=1 strong=0 sf=None
  - F_fast: formal=Real/None raw=Real/None score_probe=0.045899 score_trufor=0.047036 order=probe>trufor calls=2 strong=0 sf=none
  - G_auto_deep: formal=Real/Not tampered raw=Real/Not tampered score_probe=0.045899 score_trufor=0.047036 order=probe>trufor calls=2 strong=0 sf=none
  - D_fixed_dual: formal=Real/Not tampered raw=Real/Not tampered score_probe=0.045899 score_trufor=0.047036 order=probe>trufor calls=2 strong=0 sf=none
  - E_fixed_triple: formal=Real/Not tampered raw=Real/Not tampered score_probe=0.045899 score_trufor=0.047036 order=probe>trufor>pim calls=3 strong=0 sf=none

## paired_rescued_or_introduced:D_fixed_dual_vs_E_fixed_triple — `b849f4e26022bd59f168`

- dataset=Chameleon content=architecture_city_transport era=2024-2026 truth=Real/Not tampered mask=none
- note: D_fixed_dual_vs_E_fixed_triple: D_fixed_dual正确(Real)而E_fixed_triple=Uncertain
- groups:
  - A_probe: formal=Real/None raw=Real/None score_probe=0.02545037306845188 score_trufor=None order= calls=1 strong=0 sf=None
  - B_trufor: formal=None/Not tampered raw=None/Not tampered score_probe=None score_trufor=0.42287907004356384 order= calls=1 strong=0 sf=None
  - C_pim: formal=None/None raw=None/None score_probe=None score_trufor=None order= calls=1 strong=0 sf=None
  - F_fast: formal=Uncertain/None raw=Uncertain/None score_probe=0.02545 score_trufor=None order=probe calls=1 strong=0 sf=none
  - G_auto_deep: formal=Real/Not tampered raw=Real/Not tampered score_probe=0.02545 score_trufor=0.422879 order=probe>trufor calls=2 strong=0 sf=none
  - D_fixed_dual: formal=Real/Not tampered raw=Real/Not tampered score_probe=0.02545 score_trufor=0.422879 order=probe>trufor calls=2 strong=0 sf=none
  - E_fixed_triple: formal=Uncertain/Uncertain raw=Uncertain/Uncertain score_probe=0.02545 score_trufor=0.422879 order=probe>trufor>pim calls=3 strong=0 sf=none

