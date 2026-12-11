# Files larger than one Antigravity read_file call

`read_file` returns at most about 800 lines / 46,080 bytes per call. Read these files in the consecutive line ranges below (each range is at most 700 lines and about 40 KB) until the end. Never act on a partial read of an ARS protocol file.

| File | Bytes | Lines | Read ranges |
|---|---|---|---|
| `CHANGELOG.md` | 945293 | 2836 | 1-100 101-142 143-223 224-319 320-391 392-443 444-508 509-547 548-603 604-648 649-662 663-682 683-683 684-712 713-760 761-841 842-867 868-910 911-974 975-1160 1161-1408 1409-1734 1735-2268 2269-2623 2624-2836 |
| `README.es-ES.md` | 60838 | 400 | 1-306 307-400 |
| `README.ja-JP.md` | 52376 | 372 | 1-362 363-372 |
| `README.ko-KR.md` | 50588 | 384 | 1-374 375-384 |
| `README.md` | 55376 | 408 | 1-340 341-408 |
| `README.pt-BR.md` | 61137 | 404 | 1-299 300-404 |
| `academic-paper-reviewer/SKILL.md` | 58894 | 573 | 1-351 352-573 |
| `academic-paper-reviewer/agents/methodology_reviewer_agent.md` | 46185 | 459 | 1-323 324-459 |
| `academic-paper-reviewer/references/re_review_mode_protocol.md` | 53314 | 344 | 1-235 236-344 |
| `academic-paper-reviewer/references/reviewer_sprint_prompt_source.md` | 51177 | 344 | 1-265 266-344 |
| `academic-paper/SKILL.md` | 71403 | 690 | 1-358 359-690 |
| `academic-paper/agents/draft_writer_agent.md` | 58986 | 687 | 1-489 490-687 |
| `academic-paper/agents/formatter_agent.md` | 83064 | 1073 | 1-454 455-1043 1044-1073 |
| `academic-paper/agents/literature_strategist_agent.md` | 47660 | 663 | 1-552 553-663 |
| `academic-paper/references/disclosure_mode_protocol.md` | 55175 | 478 | 1-308 309-478 |
| `academic-pipeline/SKILL.md` | 60053 | 777 | 1-501 502-777 |
| `academic-pipeline/agents/integrity_verification_agent.md` | 76309 | 939 | 1-539 540-939 |
| `academic-pipeline/agents/pipeline_orchestrator_agent.md` | 179105 | 1502 | 1-523 524-759 760-1142 1143-1365 1366-1502 |
| `deep-research/SKILL.md` | 52540 | 729 | 1-570 571-729 |
| `deep-research/agents/socratic_mentor_agent.md` | 53592 | 764 | 1-563 564-764 |
| `docs/ARCHITECTURE.md` | 53180 | 450 | 1-291 292-450 |
| `docs/SETUP.md` | 48705 | 553 | 1-483 484-553 |
| `docs/SETUP.zh-TW.md` | 46857 | 547 | 1-485 486-547 |
| `docs/design/2026-04-23-ars-v3.6.2-sprint-contract-design.md` | 79856 | 829 | 1-447 448-829 |
| `docs/design/2026-04-23-ars-v3.6.4-literature-corpus-adapters-plan.md` | 132571 | 3818 | 1-700 701-1400 1401-2100 2101-2800 2801-3500 3501-3818 |
| `docs/design/2026-04-26-ars-v3.6.5-consumer-integration-design.md` | 58942 | 682 | 1-475 476-682 |
| `docs/design/2026-04-27-ars-v3.6.6-generator-evaluator-contract-design.md` | 184395 | 1377 | 1-567 568-810 811-1051 1052-1222 1223-1377 |
| `docs/design/2026-04-30-ars-v3.6.7-step-6-orchestrator-hooks-spec.md` | 271051 | 2481 | 1-304 305-568 569-1091 1092-1443 1444-1805 1806-2224 2225-2481 |
| `docs/design/2026-04-30-ars-v3.6.8-trust-provenance-and-drift-transparency-spec.md` | 86394 | 694 | 1-338 339-631 632-694 |
| `docs/design/2026-05-10-ars-v3.7.2-trust-provenance-hardening-spec.md` | 71272 | 502 | 1-295 296-502 |
| `docs/design/2026-05-13-ai-disclosure-schema-discovery.md` | 81315 | 594 | 1-260 261-577 578-594 |
| `docs/design/2026-05-14-ai-disclosure-schema-decision.md` | 62866 | 345 | 1-234 235-345 |
| `docs/design/2026-05-15-issue-103-claim-alignment-audit-spec.md` | 84517 | 826 | 1-487 488-764 765-826 |
| `docs/design/2026-05-17-ars-v3.9.0-cross-index-triangulation-measurement-spec.md` | 61433 | 588 | 1-352 353-588 |
| `docs/design/2026-05-18-ars-v3.9.4-temporal-verification-spec.md` | 66002 | 798 | 1-536 537-798 |
| `docs/design/2026-05-21-v3.10-182-promote-citation-gate-spec.md` | 53856 | 242 | 1-186 187-242 |
| `docs/design/2026-05-21-v3.10-183-epistemic-status-spec.md` | 128910 | 1097 | 1-372 373-694 695-1041 1042-1097 |
| `docs/design/2026-05-29-kong-259-domain-evidence-profiles-spec.md` | 61310 | 308 | 1-223 224-308 |
| `docs/design/2026-05-30-kong-259-domain-evidence-profiles-plan.md` | 84124 | 1199 | 1-422 423-1122 1123-1199 |
| `docs/design/2026-06-10-390-diff-patch-revision-mode-spec.md` | 50044 | 319 | 1-270 271-319 |
| `docs/design/2026-06-13-431-title-match-hardening-spec.md` | 64130 | 953 | 1-562 563-953 |
| `docs/design/2026-07-25-574-spec-a-role-scoped-scoring-decision-contract-spec.md` | 69231 | 1013 | 1-615 616-1013 |
| `docs/design/2026-07-27-576-spec-b-re-review-precommitment-contract-spec.md` | 98975 | 450 | 1-224 225-351 352-450 |
| `docs/design/2026-08-10-658-outcome-level-evaluation-design.md` | 63900 | 1049 | 1-657 658-1049 |
| `docs/design/2026-08-10-672-cross-document-consistency-advisory-spec.md` | 41372 | 862 | 1-700 701-862 |
| `docs/design/2026-08-10-673-cross-run-adjudication-activity-spec.md` | 51703 | 1068 | 1-700 701-1068 |
| `docs/design/2026-08-24-744-alternative-explanation-register-design.md` | 76427 | 1167 | 1-562 563-1167 |
| `shared/contracts/README.md` | 55955 | 950 | 1-646 647-950 |
| `shared/contracts/audit/tortured_phrase_advisory.schema.json` | 31628 | 1362 | 1-700 701-1362 |
| `shared/contracts/human_subjects/submission_packet_manifest.schema.json` | 32947 | 999 | 1-700 701-999 |
| `shared/contracts/passport/bibliographic_integrity_signal.schema.json` | 50113 | 1676 | 1-700 701-1400 1401-1676 |
| `shared/contracts/re_review/legacy/v1_0/traceability.schema.json` | 35049 | 841 | 1-700 701-841 |
| `shared/contracts/re_review/traceability.schema.json` | 38611 | 916 | 1-700 701-916 |
| `shared/cross_model_verification.md` | 93854 | 808 | 1-362 363-748 749-808 |
| `shared/handoff_schemas.md` | 99293 | 1228 | 1-601 602-1086 1087-1228 |
| `shared/human_subjects_authority_registry.json` | 50676 | 1278 | 1-700 701-1278 |
