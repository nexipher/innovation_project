# benchmark2000 代表性案例（自动选取）

## strong_evidence_adopted — `60c23ef47ac6a10d4e33`

- dataset=OpenForensics content=person_face era=2017-2021 truth=Fake/Tampered mask=polygon_rasterized
- note: G 自主深判采纳强候选并给出局部 Tampered
- groups:
  - A_probe: formal=Real/None raw=Real/None score_probe=0.016784513369202614 score_trufor=None order= calls=1 strong=0 sf=None
  - B_trufor: formal=None/Tampered raw=None/Tampered score_probe=None score_trufor=0.9914085268974304 order= calls=1 strong=0 sf=None
  - C_pim: formal=None/None raw=None/None score_probe=None score_trufor=None order= calls=1 strong=0 sf=None
  - F_fast: formal=Real/None raw=Real/None score_probe=0.016785 score_trufor=0.991409 order=probe>trufor calls=2 strong=1 sf=none
  - G_auto_deep: formal=Fake/Tampered raw=Fake/Tampered score_probe=0.016785 score_trufor=0.991409 order=probe>trufor calls=2 strong=1 sf=none
  - D_fixed_dual: formal=Fake/Tampered raw=Fake/Tampered score_probe=0.016785 score_trufor=0.991409 order=probe>trufor calls=2 strong=1 sf=none
  - E_fixed_triple: formal=Fake/Tampered raw=Fake/Tampered score_probe=0.016785 score_trufor=0.991409 order=probe>trufor>pim calls=3 strong=2 sf=none
- evidence_facts: {"group": "G_auto_deep", "strong_gt_hit_n": "1"}

## strong_evidence_not_adopted — `60c23ef47ac6a10d4e33`

- dataset=OpenForensics content=person_face era=2017-2021 truth=Fake/Tampered mask=polygon_rasterized
- note: F_fast 存在GT命中强候选但最终未采纳
- groups:
  - A_probe: formal=Real/None raw=Real/None score_probe=0.016784513369202614 score_trufor=None order= calls=1 strong=0 sf=None
  - B_trufor: formal=None/Tampered raw=None/Tampered score_probe=None score_trufor=0.9914085268974304 order= calls=1 strong=0 sf=None
  - C_pim: formal=None/None raw=None/None score_probe=None score_trufor=None order= calls=1 strong=0 sf=None
  - F_fast: formal=Real/None raw=Real/None score_probe=0.016785 score_trufor=0.991409 order=probe>trufor calls=2 strong=1 sf=none
  - G_auto_deep: formal=Fake/Tampered raw=Fake/Tampered score_probe=0.016785 score_trufor=0.991409 order=probe>trufor calls=2 strong=1 sf=none
  - D_fixed_dual: formal=Fake/Tampered raw=Fake/Tampered score_probe=0.016785 score_trufor=0.991409 order=probe>trufor calls=2 strong=1 sf=none
  - E_fixed_triple: formal=Fake/Tampered raw=Fake/Tampered score_probe=0.016785 score_trufor=0.991409 order=probe>trufor>pim calls=3 strong=2 sf=none
- evidence_facts: {"group": "F_fast", "strong_gt_hit_n": "1", "formal_local": "", "formal_overall": "Real"}

## strong_false_positive_correctly_excluded — `65fc314f5174a91231c5`

- dataset=WildRF content=nature_animals_plants era=2024-2026 truth=Real/Not tampered mask=none
- note: F_fast 对未命中GT的强候选未过度采纳
- groups:
  - A_probe: formal=Real/None raw=Real/None score_probe=0.005965735297650099 score_trufor=None order= calls=1 strong=0 sf=None
  - B_trufor: formal=None/Not tampered raw=None/Not tampered score_probe=None score_trufor=0.4511772692203522 order= calls=1 strong=0 sf=None
  - C_pim: formal=None/None raw=None/None score_probe=None score_trufor=None order= calls=1 strong=0 sf=None
  - F_fast: formal=Real/None raw=Real/None score_probe=0.005966 score_trufor=0.451177 order=probe>trufor calls=2 strong=1 sf=none
  - G_auto_deep: formal=Real/Not tampered raw=Real/Not tampered score_probe=0.005966 score_trufor=0.451177 order=probe>trufor>pim calls=3 strong=2 sf=none
  - D_fixed_dual: formal=Real/Not tampered raw=Real/Not tampered score_probe=0.005966 score_trufor=0.451177 order=probe>trufor calls=2 strong=1 sf=none
  - E_fixed_triple: formal=Real/Not tampered raw=Real/Not tampered score_probe=0.005966 score_trufor=0.451177 order=probe>trufor>pim calls=3 strong=2 sf=none
- evidence_facts: {"group": "F_fast", "strong_false_positive_n": "1"}

## strong_false_positive_wrongly_adopted — `0c0bd123bacda258b949`

- dataset=Korus content=activity_sports_news_complex era=2010-2016 truth=Fake/Tampered mask=exact_pixel_3level
- note: F_fast 将未命中GT的强候选采为Tampered/Fake
- groups:
  - A_probe: formal=Real/None raw=Real/None score_probe=0.0012713790638372302 score_trufor=None order= calls=1 strong=0 sf=None
  - B_trufor: formal=None/Tampered raw=None/Tampered score_probe=None score_trufor=0.9919174313545227 order= calls=1 strong=0 sf=None
  - C_pim: formal=None/None raw=None/None score_probe=None score_trufor=None order= calls=1 strong=0 sf=None
  - F_fast: formal=Fake/None raw=Fake/None score_probe=0.001271 score_trufor=0.991917 order=probe>trufor calls=2 strong=2 sf=none
  - G_auto_deep: formal=Real/Uncertain raw=Real/Uncertain score_probe=0.001271 score_trufor=0.991917 order=probe>trufor>pim calls=3 strong=4 sf=none
  - D_fixed_dual: formal=Fake/Tampered raw=Fake/Tampered score_probe=0.001271 score_trufor=0.991917 order=probe>trufor calls=2 strong=2 sf=none
  - E_fixed_triple: formal=Fake/Tampered raw=Fake/Tampered score_probe=0.001271 score_trufor=0.991917 order=probe>trufor>pim calls=3 strong=4 sf=none
- evidence_facts: {"group": "F_fast", "strong_false_positive_n": "1"}

## weak_evidence_over_adoption — `9c5d5b00dd53864a2efd`

- dataset=Synthbuster/RAISE-1k content=nature_animals_plants era=2022-2023 truth=Real/Not tampered mask=none
- note: F_fast 无强候选仍给出Tampered/Fake
- groups:
  - A_probe: formal=Real/None raw=Real/None score_probe=0.007149562705308199 score_trufor=None order= calls=1 strong=0 sf=None
  - B_trufor: formal=None/Tampered raw=None/Tampered score_probe=None score_trufor=0.6912839412689209 order= calls=1 strong=0 sf=None
  - C_pim: formal=None/None raw=None/None score_probe=None score_trufor=None order= calls=1 strong=0 sf=None
  - F_fast: formal=Fake/None raw=Fake/None score_probe=0.00715 score_trufor=0.691284 order=probe>trufor calls=2 strong=0 sf=none
  - G_auto_deep: formal=Real/Not tampered raw=Real/Not tampered score_probe=0.00715 score_trufor=0.691284 order=probe>trufor calls=2 strong=0 sf=none
  - D_fixed_dual: formal=Fake/Tampered raw=Fake/Tampered score_probe=0.00715 score_trufor=0.691284 order=probe>trufor calls=2 strong=0 sf=none
  - E_fixed_triple: formal=Real/Uncertain raw=Real/Uncertain score_probe=0.00715 score_trufor=0.691284 order=probe>trufor>pim calls=3 strong=0 sf=none
- evidence_facts: {"group": "F_fast"}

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

## evidence_citation — `bcf2fc7b2c50b0d1021f`

- dataset=CoCoGlide content=architecture_city_transport era=2022-2023 truth=Fake/Tampered mask=exact_pixel_binary
- note: G 最终报告引用证据ID并通过证据校验
- groups:
  - A_probe: formal=Fake/None raw=Fake/None score_probe=0.9473040103912354 score_trufor=None order= calls=1 strong=0 sf=None
  - B_trufor: formal=None/Not tampered raw=None/Not tampered score_probe=None score_trufor=0.1995580494403839 order= calls=1 strong=0 sf=None
  - C_pim: formal=None/None raw=None/None score_probe=None score_trufor=None order= calls=1 strong=0 sf=None
  - F_fast: formal=Fake/None raw=Fake/None score_probe=0.947304 score_trufor=None order=probe calls=1 strong=0 sf=none
  - G_auto_deep: formal=Fake/Uncertain raw=Fake/Uncertain score_probe=0.947304 score_trufor=0.199558 order=probe>trufor calls=2 strong=0 sf=none
  - D_fixed_dual: formal=Fake/Not tampered raw=Fake/Not tampered score_probe=0.947304 score_trufor=0.199558 order=probe>trufor calls=2 strong=0 sf=none
  - E_fixed_triple: formal=Fake/Tampered raw=Fake/Tampered score_probe=0.947304 score_trufor=0.199558 order=probe>trufor>pim calls=3 strong=1 sf=none
- evidence_facts: {"group": "G_auto_deep", "evidence_ids_cited_n": "1"}

## error_correction — `3ae5eba2c0a93ee2ef0d`

- dataset=Columbia content=products_food_indoor era=2000-2009 truth=Fake/Tampered mask=weak_boundary_edgemask_rgb
- note: F_fast 在验证反馈后修正了裁决
- groups:
  - A_probe: formal=Real/None raw=Real/None score_probe=0.00024397771630901843 score_trufor=None order= calls=1 strong=0 sf=None
  - B_trufor: formal=None/Tampered raw=None/Tampered score_probe=None score_trufor=0.9753749370574951 order= calls=1 strong=0 sf=None
  - C_pim: formal=None/None raw=None/None score_probe=None score_trufor=None order= calls=1 strong=0 sf=None
  - F_fast: formal=Fake/None raw=Fake/None score_probe=0.000244 score_trufor=0.975375 order=probe>trufor calls=2 strong=1 sf=none
  - G_auto_deep: formal=Fake/Tampered raw=Fake/Tampered score_probe=None score_trufor=0.975375 order=trufor calls=1 strong=1 sf=none
  - D_fixed_dual: formal=Fake/Tampered raw=Fake/Tampered score_probe=0.000244 score_trufor=0.975375 order=probe>trufor calls=2 strong=1 sf=none
  - E_fixed_triple: formal=Fake/Tampered raw=Fake/Tampered score_probe=0.000244 score_trufor=0.975375 order=probe>trufor>pim calls=3 strong=2 sf=none
- evidence_facts: {"group": "F_fast"}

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

## localization_success — `60c23ef47ac6a10d4e33`

- dataset=OpenForensics content=person_face era=2017-2021 truth=Fake/Tampered mask=polygon_rasterized
- note: G 最终 suspicious_regions 与GT掩码有重叠（bbox IoU>0）
- groups:
  - A_probe: formal=Real/None raw=Real/None score_probe=0.016784513369202614 score_trufor=None order= calls=1 strong=0 sf=None
  - B_trufor: formal=None/Tampered raw=None/Tampered score_probe=None score_trufor=0.9914085268974304 order= calls=1 strong=0 sf=None
  - C_pim: formal=None/None raw=None/None score_probe=None score_trufor=None order= calls=1 strong=0 sf=None
  - F_fast: formal=Real/None raw=Real/None score_probe=0.016785 score_trufor=0.991409 order=probe>trufor calls=2 strong=1 sf=none
  - G_auto_deep: formal=Fake/Tampered raw=Fake/Tampered score_probe=0.016785 score_trufor=0.991409 order=probe>trufor calls=2 strong=1 sf=none
  - D_fixed_dual: formal=Fake/Tampered raw=Fake/Tampered score_probe=0.016785 score_trufor=0.991409 order=probe>trufor calls=2 strong=1 sf=none
  - E_fixed_triple: formal=Fake/Tampered raw=Fake/Tampered score_probe=0.016785 score_trufor=0.991409 order=probe>trufor>pim calls=3 strong=2 sf=none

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

## paired_rescued_or_introduced:F_fast_vs_A_probe — `3ae5eba2c0a93ee2ef0d`

- dataset=Columbia content=products_food_indoor era=2000-2009 truth=Fake/Tampered mask=weak_boundary_edgemask_rgb
- note: F_fast_vs_A_probe: F_fast正确(Fake)而A_probe=Real
- groups:
  - A_probe: formal=Real/None raw=Real/None score_probe=0.00024397771630901843 score_trufor=None order= calls=1 strong=0 sf=None
  - B_trufor: formal=None/Tampered raw=None/Tampered score_probe=None score_trufor=0.9753749370574951 order= calls=1 strong=0 sf=None
  - C_pim: formal=None/None raw=None/None score_probe=None score_trufor=None order= calls=1 strong=0 sf=None
  - F_fast: formal=Fake/None raw=Fake/None score_probe=0.000244 score_trufor=0.975375 order=probe>trufor calls=2 strong=1 sf=none
  - G_auto_deep: formal=Fake/Tampered raw=Fake/Tampered score_probe=None score_trufor=0.975375 order=trufor calls=1 strong=1 sf=none
  - D_fixed_dual: formal=Fake/Tampered raw=Fake/Tampered score_probe=0.000244 score_trufor=0.975375 order=probe>trufor calls=2 strong=1 sf=none
  - E_fixed_triple: formal=Fake/Tampered raw=Fake/Tampered score_probe=0.000244 score_trufor=0.975375 order=probe>trufor>pim calls=3 strong=2 sf=none

## paired_rescued_or_introduced:G_auto_deep_vs_D_fixed_dual — `f044f6e801fca298dc61`

- dataset=AIGI-Bench content=activity_sports_news_complex era=2024-2026 truth=Fake/Not tampered mask=none
- note: G_auto_deep_vs_D_fixed_dual: G_auto_deep正确(Fake)而D_fixed_dual=SYSTEM_FAILURE
- groups:
  - A_probe: formal=Fake/None raw=Fake/None score_probe=0.9997549653053284 score_trufor=None order= calls=1 strong=0 sf=None
  - B_trufor: formal=None/Not tampered raw=None/Not tampered score_probe=None score_trufor=0.12510035932064056 order= calls=1 strong=0 sf=None
  - C_pim: formal=None/None raw=None/None score_probe=None score_trufor=None order= calls=1 strong=0 sf=None
  - F_fast: formal=Fake/None raw=Fake/None score_probe=0.999755 score_trufor=None order=probe calls=1 strong=0 sf=none
  - G_auto_deep: formal=Fake/Tampered raw=Fake/Tampered score_probe=0.999755 score_trufor=0.1251 order=probe>trufor calls=2 strong=0 sf=none
  - D_fixed_dual: formal=SYSTEM_FAILURE/SYSTEM_FAILURE raw=Fake/Not tampered score_probe=0.999755 score_trufor=0.1251 order=probe>trufor calls=2 strong=0 sf=correction_failed
  - E_fixed_triple: formal=Fake/Not tampered raw=Fake/Not tampered score_probe=0.999755 score_trufor=0.1251 order=probe>trufor>pim calls=3 strong=0 sf=none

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

