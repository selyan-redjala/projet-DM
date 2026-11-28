# Project File Inventory

> Read-only inventory of project-owned files after the pre-submission cleanup. Virtual environments, `node_modules`, Git internals, Python caches, and the generated documentation output directory are excluded.

## Cleanup note

The zero-byte test placeholders, three zero-cell notebooks, empty legacy `website/` scaffold, and stale untracked `frontend.zip` were removed. Meaningful notebooks, datasets, model artifacts, provenance copies, package markers, and directory markers are preserved.

## Conventions

- **tracked** = present in `git ls-files`.
- **untracked** = reported by `git status --short` as `??`.
- **ignored/local** = present on disk but not tracked and not reported as untracked; these are typically large data/model/build artifacts excluded by `.gitignore`.
- Sizes are bytes from the current filesystem. Large raw datasets and backup Parquet files are included because they affect reproducibility and deployment memory/storage.

## Counts by category

| Category | Files | Bytes |
|---|---:|---:|
| Application agent | 4 | 12,404 |
| Backend | 15 | 108,301 |
| Configuration and root | 6 | 4,802 |
| Coordinator and policy | 6 | 30,972 |
| Datasets | 10 | 1,636,114,681 |
| Decision agent | 11 | 157,020 |
| Documentation and handoff | 19 | 203,626 |
| Frontend source and build | 61 | 1,392,156 |
| Model artifacts | 161 | 58,398,399 |
| Notebooks | 5 | 1,640,616 |
| Profile agent | 7 | 29,717 |
| Reports | 2 | 0 |
| Scripts | 1 | 3,508 |
| Shared source | 6 | 18,881 |
| Tests | 8 | 48,880 |
| Transaction agent | 8 | 41,824 |

---

## Application agent

| Path | Bytes | Git state | Purpose / evidence role |
|---|---:|---|---|
| `agents/application_agent/__init__.py` | 172 | tracked | Agent/coordinator implementation, README, or associated test |
| `agents/application_agent/agent.py` | 9,617 | tracked | Agent/coordinator implementation, README, or associated test |
| `agents/application_agent/tests/__init__.py` | 40 | tracked | Automated test module |
| `agents/application_agent/tests/test_application_agent.py` | 2,575 | tracked | Automated test module |

## Backend

| Path | Bytes | Git state | Purpose / evidence role |
|---|---:|---|---|
| `backend/__init__.py` | 65 | tracked | FastAPI backend module or backend test |
| `backend/app.py` | 16,202 | tracked | FastAPI backend module or backend test |
| `backend/catalog.py` | 30,896 | tracked | FastAPI backend module or backend test |
| `backend/config.py` | 1,402 | tracked | FastAPI backend module or backend test |
| `backend/demo.py` | 6,269 | tracked | FastAPI backend module or backend test |
| `backend/diagnostics.py` | 10,702 | tracked | FastAPI backend module or backend test |
| `backend/docs.py` | 1,762 | tracked | FastAPI backend module or backend test |
| `backend/metrics.py` | 6,691 | tracked | FastAPI backend module or backend test |
| `backend/schemas.py` | 6,256 | tracked | FastAPI backend module or backend test |
| `backend/security.py` | 6,687 | tracked | FastAPI backend module or backend test |
| `backend/synthetic.py` | 13,029 | tracked | FastAPI backend module or backend test |
| `backend/tests/__init__.py` | 38 | tracked | Automated test module |
| `backend/tests/test_api.py` | 4,612 | tracked | Automated test module |
| `backend/tests/test_demo.py` | 1,936 | tracked | Automated test module |
| `backend/tests/test_synthetic.py` | 1,754 | tracked | Automated test module |

## Configuration and root

| Path | Bytes | Git state | Purpose / evidence role |
|---|---:|---|---|
| `.env.example` | 2,255 | tracked | Example environment variables for backend, artifacts, and optional LLM |
| `.github/workflows/deploy-pages.yml` | 1,544 | tracked | GitHub Pages static frontend build workflow |
| `.gitignore` | 745 | tracked | Git exclusion rules for data, models, build outputs, and environments |
| `agents/__init__.py` | 91 | tracked | Agent/coordinator implementation, README, or associated test |
| `docs/diagrams/.gitkeep` | 0 | tracked | Placeholder that preserves an otherwise empty tracked directory |
| `requirements.txt` | 167 | tracked | Python dependency declaration |

## Coordinator and policy

| Path | Bytes | Git state | Purpose / evidence role |
|---|---:|---|---|
| `agents/coordinator/__init__.py` | 283 | tracked | Agent/coordinator implementation, README, or associated test |
| `agents/coordinator/coordinator.py` | 10,748 | tracked | Agent/coordinator implementation, README, or associated test |
| `agents/coordinator/policy.py` | 7,006 | tracked | Agent/coordinator implementation, README, or associated test |
| `agents/coordinator/tests/__init__.py` | 54 | tracked | Automated test module |
| `agents/coordinator/tests/test_coordinator.py` | 9,236 | tracked | Automated test module |
| `agents/coordinator/tests/test_policy.py` | 3,645 | tracked | Automated test module |

## Datasets

| Path | Bytes | Git state | Purpose / evidence role |
|---|---:|---|---|
| `data/processed/.gitkeep` | 0 | tracked | Placeholder that preserves an otherwise empty tracked directory |
| `data/processed/credit_card_monthly.parquet` | 48,166,981 | ignored/local | Processed monthly transaction dataset or backup; large local file, normally Git-ignored |
| `data/processed/credit_card_monthly_corrupted_backup.parquet` | 75,080,260 | ignored/local | Processed monthly transaction dataset or backup; large local file, normally Git-ignored |
| `data/processed/credit_card_monthly_rebuilt.parquet` | 48,166,981 | ignored/local | Processed monthly transaction dataset or backup; large local file, normally Git-ignored |
| `data/raw/.gitkeep` | 0 | tracked | Placeholder that preserves an otherwise empty tracked directory |
| `data/raw/application_train.csv` | 166,133,370 | ignored/local | Raw Home Credit / auxiliary data resource; large local file, normally Git-ignored |
| `data/raw/credit_card_balance.csv` | 424,582,605 | ignored/local | Raw Home Credit / auxiliary data resource; large local file, normally Git-ignored |
| `data/raw/creditcard.csv` | 150,828,752 | ignored/local | Raw Home Credit / auxiliary data resource; large local file, normally Git-ignored |
| `data/raw/HomeCredit_columns_description.csv` | 37,383 | ignored/local | Raw Home Credit / auxiliary data resource; large local file, normally Git-ignored |
| `data/raw/installments_payments.csv` | 723,118,349 | ignored/local | Raw Home Credit / auxiliary data resource; large local file, normally Git-ignored |

## Decision agent

| Path | Bytes | Git state | Purpose / evidence role |
|---|---:|---|---|
| `agents/decision_agent/__init__.py` | 1,780 | tracked | Agent/coordinator implementation, README, or associated test |
| `agents/decision_agent/agent.py` | 20,429 | tracked | Agent/coordinator implementation, README, or associated test |
| `agents/decision_agent/config.py` | 6,959 | tracked | Agent/coordinator implementation, README, or associated test |
| `agents/decision_agent/model.py` | 7,593 | tracked | Agent/coordinator implementation, README, or associated test |
| `agents/decision_agent/oof_pipeline.py` | 47,668 | tracked | Agent/coordinator implementation, README, or associated test |
| `agents/decision_agent/preprocessing.py` | 8,580 | tracked | Agent/coordinator implementation, README, or associated test |
| `agents/decision_agent/tests/__init__.py` | 60 | tracked | Automated test module |
| `agents/decision_agent/tests/test_decision_agent_inference.py` | 15,031 | tracked | Automated test module |
| `agents/decision_agent/tests/test_decision_artifact_paths.py` | 8,320 | tracked | Automated test module |
| `agents/decision_agent/tests/test_lr_and_fingerprints.py` | 10,579 | tracked | Automated test module |
| `agents/decision_agent/tests/test_oof_pipeline.py` | 30,021 | tracked | Automated test module |

## Documentation and handoff

| Path | Bytes | Git state | Purpose / evidence role |
|---|---:|---|---|
| `agents/application_agent/README.md` | 1,618 | tracked | Agent/coordinator implementation, README, or associated test |
| `agents/coordinator/README.md` | 2,353 | tracked | Agent/coordinator implementation, README, or associated test |
| `agents/decision_agent/README.md` | 11,284 | tracked | Agent/coordinator implementation, README, or associated test |
| `agents/profile_agent/README.md` | 8,064 | tracked | Agent/coordinator implementation, README, or associated test |
| `agents/transaction_agent/README.md` | 4,610 | tracked | Agent/coordinator implementation, README, or associated test |
| `DEPLOYMENT_READINESS_REPORT.md` | 17,001 | tracked | Deployment feasibility, memory measurements, and remaining gates |
| `docs/api.md` | 13,039 | tracked | Project documentation |
| `docs/architecture.md` | 5,694 | tracked | Project documentation |
| `docs/business_policy.md` | 3,362 | tracked | Project documentation |
| `docs/data_and_leakage_rules.md` | 4,207 | tracked | Project documentation |
| `docs/demo_scenarios.md` | 2,612 | tracked | Project documentation |
| `docs/llm_architecture.md` | 4,532 | tracked | Project documentation |
| `docs/ollama_setup.md` | 2,903 | tracked | Project documentation |
| `docs/orchestration_decision.md` | 2,663 | tracked | Project documentation |
| `docs/project_structure.md` | 5,381 | tracked | Project documentation |
| `docs/repository_cleanup.md` | 5,432 | untracked | Project documentation |
| `HANDOFF.md` | 94,334 | tracked | Master handoff: history, methodology, metrics, platform status, and rules |
| `QA_REMEDIATION_REPORT.md` | 8,158 | tracked | Recorded API/security QA and remediation scope |
| `README.md` | 6,379 | tracked | Top-level setup, architecture, and verification overview |

## Frontend source and build

| Path | Bytes | Git state | Purpose / evidence role |
|---|---:|---|---|
| `frontend/dist/assets/arrow-right-CuYlbb6z.js` | 161 | ignored/local | Generated static frontend build output (rebuild from source; Git-ignored) |
| `frontend/dist/assets/AssessPage-COnogpi_.js` | 35,894 | ignored/local | Generated static frontend build output (rebuild from source; Git-ignored) |
| `frontend/dist/assets/AssistantPage-Bz1_yLRk.js` | 9,596 | ignored/local | Generated static frontend build output (rebuild from source; Git-ignored) |
| `frontend/dist/assets/BarChart-RszTfGlw.js` | 40,350 | ignored/local | Generated static frontend build output (rebuild from source; Git-ignored) |
| `frontend/dist/assets/DiscoverPage-C9XfF4G4.js` | 17,603 | ignored/local | Generated static frontend build output (rebuild from source; Git-ignored) |
| `frontend/dist/assets/ExperimentPage--TX4JXP-.js` | 19,655 | ignored/local | Generated static frontend build output (rebuild from source; Git-ignored) |
| `frontend/dist/assets/ExplorePage-QZGCaZI2.js` | 13,453 | ignored/local | Generated static frontend build output (rebuild from source; Git-ignored) |
| `frontend/dist/assets/index-BPfjJEgV.js` | 369,488 | ignored/local | Generated static frontend build output (rebuild from source; Git-ignored) |
| `frontend/dist/assets/index-hOjaC0b6.css` | 41,229 | ignored/local | Generated static frontend build output (rebuild from source; Git-ignored) |
| `frontend/dist/assets/labels-D4DJG6qK.js` | 208 | ignored/local | Generated static frontend build output (rebuild from source; Git-ignored) |
| `frontend/dist/assets/LineChart-B3Lnz3-L.js` | 428,052 | ignored/local | Generated static frontend build output (rebuild from source; Git-ignored) |
| `frontend/dist/assets/play-DYbQPUkO.js` | 131 | ignored/local | Generated static frontend build output (rebuild from source; Git-ignored) |
| `frontend/dist/assets/ReferenceLine-Ca4U7bYp.js` | 4,587 | ignored/local | Generated static frontend build output (rebuild from source; Git-ignored) |
| `frontend/dist/assets/refresh-cw-DgxJ_xUs.js` | 499 | ignored/local | Generated static frontend build output (rebuild from source; Git-ignored) |
| `frontend/dist/assets/SystemPage-B81UAl3k.js` | 10,266 | ignored/local | Generated static frontend build output (rebuild from source; Git-ignored) |
| `frontend/dist/assets/ui-BEHDP1BQ.js` | 5,341 | ignored/local | Generated static frontend build output (rebuild from source; Git-ignored) |
| `frontend/dist/index.html` | 583 | ignored/local | Generated static frontend build output (rebuild from source; Git-ignored) |
| `frontend/index.html` | 485 | tracked | Project file |
| `frontend/package-lock.json` | 122,140 | tracked | Project file |
| `frontend/package.json` | 778 | tracked | Project file |
| `frontend/src/a11y.test.ts` | 807 | tracked | Frontend source, state, API client, types, styles, or associated test |
| `frontend/src/a11y.ts` | 439 | tracked | Frontend source, state, API client, types, styles, or associated test |
| `frontend/src/api.test.ts` | 6,147 | tracked | Frontend source, state, API client, types, styles, or associated test |
| `frontend/src/api.ts` | 4,748 | tracked | Frontend source, state, API client, types, styles, or associated test |
| `frontend/src/App.tsx` | 7,938 | tracked | Frontend source, state, API client, types, styles, or associated test |
| `frontend/src/components/ExplanationCard.tsx` | 3,096 | tracked | Reusable React component |
| `frontend/src/components/Layout.tsx` | 7,589 | tracked | Reusable React component |
| `frontend/src/components/MetricsPanel.tsx` | 4,683 | tracked | Reusable React component |
| `frontend/src/components/PipelineTimeline.tsx` | 2,897 | tracked | Reusable React component |
| `frontend/src/components/ProbabilityMeter.tsx` | 2,459 | tracked | Reusable React component |
| `frontend/src/components/StatusBadge.tsx` | 970 | tracked | Reusable React component |
| `frontend/src/components/ui.tsx` | 7,847 | tracked | Reusable React component |
| `frontend/src/experimentHelpers.test.ts` | 3,689 | tracked | Frontend source, state, API client, types, styles, or associated test |
| `frontend/src/experimentHelpers.ts` | 4,037 | tracked | Frontend source, state, API client, types, styles, or associated test |
| `frontend/src/explanationContract.test.ts` | 2,914 | tracked | Frontend source, state, API client, types, styles, or associated test |
| `frontend/src/explanationContract.ts` | 3,264 | tracked | Frontend source, state, API client, types, styles, or associated test |
| `frontend/src/explanationState.test.ts` | 2,076 | tracked | Frontend source, state, API client, types, styles, or associated test |
| `frontend/src/explanationState.ts` | 2,094 | tracked | Frontend source, state, API client, types, styles, or associated test |
| `frontend/src/index.css` | 14,595 | tracked | Frontend source, state, API client, types, styles, or associated test |
| `frontend/src/labels.test.ts` | 966 | tracked | Frontend source, state, API client, types, styles, or associated test |
| `frontend/src/labels.ts` | 730 | tracked | Frontend source, state, API client, types, styles, or associated test |
| `frontend/src/main.tsx` | 241 | tracked | Frontend source, state, API client, types, styles, or associated test |
| `frontend/src/pages/AssessPage.tsx` | 61,925 | tracked | React page/workspace |
| `frontend/src/pages/AssistantPage.tsx` | 13,421 | tracked | React page/workspace |
| `frontend/src/pages/DiscoverPage.tsx` | 25,199 | tracked | React page/workspace |
| `frontend/src/pages/ExperimentPage.tsx` | 32,991 | tracked | React page/workspace |
| `frontend/src/pages/ExplorePage.tsx` | 19,774 | tracked | React page/workspace |
| `frontend/src/pages/SystemPage.tsx` | 14,665 | tracked | React page/workspace |
| `frontend/src/preferences.test.ts` | 1,306 | tracked | Frontend source, state, API client, types, styles, or associated test |
| `frontend/src/preferences.ts` | 1,889 | tracked | Frontend source, state, API client, types, styles, or associated test |
| `frontend/src/previewState.test.ts` | 731 | tracked | Frontend source, state, API client, types, styles, or associated test |
| `frontend/src/previewState.ts` | 447 | tracked | Frontend source, state, API client, types, styles, or associated test |
| `frontend/src/types.ts` | 9,341 | tracked | Frontend source, state, API client, types, styles, or associated test |
| `frontend/src/utils.test.ts` | 1,325 | tracked | Frontend source, state, API client, types, styles, or associated test |
| `frontend/src/utils.ts` | 1,792 | tracked | Frontend source, state, API client, types, styles, or associated test |
| `frontend/tsconfig.app.json` | 592 | tracked | Project file |
| `frontend/tsconfig.app.tsbuildinfo` | 955 | ignored/local | Project file |
| `frontend/tsconfig.json` | 126 | tracked | Project file |
| `frontend/tsconfig.node.json` | 437 | tracked | Project file |
| `frontend/tsconfig.node.tsbuildinfo` | 47 | ignored/local | Project file |
| `frontend/vite.config.ts` | 468 | tracked | Project file |

## Model artifacts

| Path | Bytes | Git state | Purpose / evidence role |
|---|---:|---|---|
| `models/decision_agent/.gitkeep` | 0 | tracked | Placeholder that preserves an otherwise empty tracked directory |
| `models/decision_agent/decision_agent_config.json` | 4,837 | ignored/local | Decision Agent trained pipeline, configuration, metrics, selection results, and threshold curve |
| `models/decision_agent/decision_agent_manifest.json` | 1,942 | ignored/local | Decision Agent trained pipeline, configuration, metrics, selection results, and threshold curve |
| `models/decision_agent/decision_agent_pipeline.joblib` | 1,038 | ignored/local | Decision Agent trained pipeline, configuration, metrics, selection results, and threshold curve |
| `models/decision_agent/decision_evaluation_report.json` | 18,273 | ignored/local | Decision Agent trained pipeline, configuration, metrics, selection results, and threshold curve |
| `models/decision_agent/decision_model_selection_results.json` | 6,461 | ignored/local | Decision Agent trained pipeline, configuration, metrics, selection results, and threshold curve |
| `models/decision_agent/decision_preprocessing_summary.json` | 1,087 | ignored/local | Decision Agent trained pipeline, configuration, metrics, selection results, and threshold curve |
| `models/decision_agent/decision_split_summary.json` | 839 | ignored/local | Decision Agent trained pipeline, configuration, metrics, selection results, and threshold curve |
| `models/decision_agent/decision_test_metrics.json` | 11,018 | ignored/local | Decision Agent trained pipeline, configuration, metrics, selection results, and threshold curve |
| `models/decision_agent/decision_validation_metrics.json` | 2,303 | ignored/local | Decision Agent trained pipeline, configuration, metrics, selection results, and threshold curve |
| `models/decision_agent/decision_validation_threshold_curve.csv` | 3,610,316 | ignored/local | Decision Agent trained pipeline, configuration, metrics, selection results, and threshold curve |
| `models/decision_agent/oof_cache/meta_datasets_manifest.json` | 666 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/meta_test.parquet` | 852,316 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/meta_train_oof.parquet` | 3,671,017 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/meta_val.parquet` | 852,139 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/oof_fold_assignments.parquet` | 1,332,156 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/oof_fold_manifest.json` | 537 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/oof_fold_summary.json` | 921 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/oof_integrity_report.json` | 2,310 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/profile_folds/fold_0/manifest.json` | 876 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/profile_folds/fold_0/profile_fold_0_metrics.json` | 154 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/profile_folds/fold_0/profile_fold_0_oof.parquet` | 688,467 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/profile_folds/fold_0/profile_fold_0_preprocessor.joblib` | 17,149 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/profile_folds/fold_0/profile_fold_0_rf.joblib` | 3,240,584 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/profile_folds/fold_1/manifest.json` | 876 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/profile_folds/fold_1/profile_fold_1_metrics.json` | 154 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/profile_folds/fold_1/profile_fold_1_oof.parquet` | 688,464 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/profile_folds/fold_1/profile_fold_1_preprocessor.joblib` | 17,149 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/profile_folds/fold_1/profile_fold_1_rf.joblib` | 3,190,617 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/profile_folds/fold_2/manifest.json` | 876 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/profile_folds/fold_2/profile_fold_2_metrics.json` | 153 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/profile_folds/fold_2/profile_fold_2_oof.parquet` | 688,450 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/profile_folds/fold_2/profile_fold_2_preprocessor.joblib` | 17,149 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/profile_folds/fold_2/profile_fold_2_rf.joblib` | 3,233,868 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/profile_folds/fold_3/manifest.json` | 876 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/profile_folds/fold_3/profile_fold_3_metrics.json` | 154 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/profile_folds/fold_3/profile_fold_3_oof.parquet` | 688,455 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/profile_folds/fold_3/profile_fold_3_preprocessor.joblib` | 17,149 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/profile_folds/fold_3/profile_fold_3_rf.joblib` | 3,229,547 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/profile_folds/fold_4/manifest.json` | 876 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/profile_folds/fold_4/profile_fold_4_metrics.json` | 154 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/profile_folds/fold_4/profile_fold_4_oof.parquet` | 688,456 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/profile_folds/fold_4/profile_fold_4_preprocessor.joblib` | 17,149 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/profile_folds/fold_4/profile_fold_4_rf.joblib` | 3,204,587 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/test_upstream_manifest.json` | 351 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/test_upstream_predictions.parquet` | 852,316 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_0/manifest.json` | 1,438 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_0/transaction_fold_0_gru.keras` | 271,282 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_0/transaction_fold_0_medians.json` | 74 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_0/transaction_fold_0_metrics.json` | 414 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_0/transaction_fold_0_oof.parquet` | 361,224 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_0/transaction_fold_0_scaler.joblib` | 1,423 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_0/transaction_fold_0_stage_a_history.csv` | 1,345 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_0/transaction_fold_0_stage_b_history.csv` | 349 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_1/manifest.json` | 1,441 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_1/transaction_fold_1_gru.keras` | 271,282 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_1/transaction_fold_1_medians.json` | 74 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_1/transaction_fold_1_metrics.json` | 1,330 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_1/transaction_fold_1_oof.parquet` | 361,464 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_1/transaction_fold_1_scaler.joblib` | 1,423 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_1/transaction_fold_1_stage_a_history.csv` | 3,242 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_1/transaction_fold_1_stage_b_history.csv` | 2,074 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_2/manifest.json` | 1,438 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_2/transaction_fold_2_gru.keras` | 271,282 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_2/transaction_fold_2_medians.json` | 74 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_2/transaction_fold_2_metrics.json` | 631 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_2/transaction_fold_2_oof.parquet` | 361,047 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_2/transaction_fold_2_scaler.joblib` | 1,423 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_2/transaction_fold_2_stage_a_history.csv` | 1,982 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_2/transaction_fold_2_stage_b_history.csv` | 756 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_3/manifest.json` | 1,440 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_3/transaction_fold_3_gru.keras` | 271,282 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_3/transaction_fold_3_medians.json` | 74 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_3/transaction_fold_3_metrics.json` | 794 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_3/transaction_fold_3_oof.parquet` | 361,378 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_3/transaction_fold_3_scaler.joblib` | 1,423 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_3/transaction_fold_3_stage_a_history.csv` | 2,464 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_3/transaction_fold_3_stage_b_history.csv` | 1,060 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_4/manifest.json` | 1,441 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_4/transaction_fold_4_gru.keras` | 271,282 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_4/transaction_fold_4_medians.json` | 74 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_4/transaction_fold_4_metrics.json` | 1,225 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_4/transaction_fold_4_oof.parquet` | 362,476 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_4/transaction_fold_4_scaler.joblib` | 1,423 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_4/transaction_fold_4_stage_a_history.csv` | 3,255 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/transaction_folds/fold_4/transaction_fold_4_stage_b_history.csv` | 1,873 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/val_upstream_manifest.json` | 349 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/decision_agent/oof_cache/val_upstream_predictions.parquet` | 852,139 | ignored/local | OOF/meta-model cache: folds, upstream predictions, manifests, fingerprints, and integrity report |
| `models/profile_agent/.gitkeep` | 0 | tracked | Placeholder that preserves an otherwise empty tracked directory |
| `models/profile_agent/plots/roc_pr_curves_test.png` | 94,167 | ignored/local | Saved Profile Agent evaluation/importance plot |
| `models/profile_agent/plots/top20_feature_importance.png` | 121,605 | ignored/local | Saved Profile Agent evaluation/importance plot |
| `models/profile_agent/profile_feature_importance.csv` | 26,669 | ignored/local | Profile Agent model, preprocessor, splits, metrics, and bundled artifacts |
| `models/profile_agent/profile_model_artifacts.zip` | 3,836,196 | ignored/local | Profile Agent model, preprocessor, splits, metrics, and bundled artifacts |
| `models/profile_agent/profile_model_config.json` | 871 | ignored/local | Profile Agent model, preprocessor, splits, metrics, and bundled artifacts |
| `models/profile_agent/profile_preprocessing_summary.json` | 4,034 | ignored/local | Profile Agent model, preprocessor, splits, metrics, and bundled artifacts |
| `models/profile_agent/profile_preprocessor.joblib` | 17,149 | ignored/local | Profile Agent model, preprocessor, splits, metrics, and bundled artifacts |
| `models/profile_agent/profile_random_forest.joblib` | 3,657,211 | ignored/local | Profile Agent model, preprocessor, splits, metrics, and bundled artifacts |
| `models/profile_agent/profile_split_artifacts.zip` | 472,135 | ignored/local | Profile Agent model, preprocessor, splits, metrics, and bundled artifacts |
| `models/profile_agent/profile_split_ids.npz` | 2,460,854 | ignored/local | Profile Agent model, preprocessor, splits, metrics, and bundled artifacts |
| `models/profile_agent/profile_split_summary.json` | 1,465 | ignored/local | Profile Agent model, preprocessor, splits, metrics, and bundled artifacts |
| `models/profile_agent/profile_test_metrics.json` | 647 | ignored/local | Profile Agent model, preprocessor, splits, metrics, and bundled artifacts |
| `models/profile_agent/profile_validation_metrics.json` | 1,469 | ignored/local | Profile Agent model, preprocessor, splits, metrics, and bundled artifacts |
| `models/transaction_agent/.gitkeep` | 0 | tracked | Placeholder that preserves an otherwise empty tracked directory |
| `models/transaction_agent/final/transaction_agent/transaction_agent_final_evaluation.json` | 2,137 | ignored/local | Final Transaction Agent artifact copy under the final/ layout |
| `models/transaction_agent/final/transaction_agent/transaction_gru_best.keras` | 271,652 | ignored/local | Final Transaction Agent artifact copy under the final/ layout |
| `models/transaction_agent/final/transaction_agent/transaction_preprocessing_config.json` | 2,578 | ignored/local | Final Transaction Agent artifact copy under the final/ layout |
| `models/transaction_agent/final/transaction_agent/transaction_robust_scaler.joblib` | 1,423 | ignored/local | Final Transaction Agent artifact copy under the final/ layout |
| `models/transaction_agent/final/transaction_agent/transaction_split_ids.npz` | 274,787 | ignored/local | Final Transaction Agent artifact copy under the final/ layout |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_agent_final_evaluation.json` | 2,137 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_evaluation.json` | 1,761 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_best.keras` | 271,652 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_epoch_01.keras` | 271,652 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_epoch_02.keras` | 271,652 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_epoch_03.keras` | 271,652 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_epoch_04.keras` | 271,652 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_epoch_05.keras` | 271,652 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_epoch_06.keras` | 271,652 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_epoch_07.keras` | 271,652 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_epoch_08.keras` | 271,652 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_epoch_09.keras` | 271,652 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_epoch_10.keras` | 271,652 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_epoch_11.keras` | 271,652 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_epoch_12.keras` | 271,652 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_epoch_13.keras` | 271,652 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_epoch_14.keras` | 271,652 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_epoch_15.keras` | 271,652 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_epoch_16.keras` | 271,652 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_epoch_17.keras` | 271,652 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_epoch_18.keras` | 271,652 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_epoch_19.keras` | 271,652 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_epoch_20.keras` | 271,652 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_retrained_checkpoints/continued_training/transaction_gru_best.keras` | 271,478 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_retrained_checkpoints/continued_training/transaction_gru_epoch_06.keras` | 271,477 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_retrained_checkpoints/continued_training/transaction_gru_epoch_07.keras` | 271,477 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_retrained_checkpoints/continued_training/transaction_gru_epoch_08.keras` | 271,477 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_retrained_checkpoints/continued_training/transaction_gru_epoch_09.keras` | 271,477 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_retrained_checkpoints/continued_training/transaction_gru_epoch_10.keras` | 271,477 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_retrained_checkpoints/continued_training/transaction_gru_epoch_11.keras` | 271,477 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_retrained_checkpoints/continued_training/transaction_gru_epoch_12.keras` | 271,477 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_retrained_checkpoints/continued_training/transaction_gru_epoch_13.keras` | 271,477 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_retrained_checkpoints/continued_training/transaction_gru_epoch_14.keras` | 271,477 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_retrained_checkpoints/continued_training/transaction_gru_epoch_15.keras` | 271,476 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_retrained_checkpoints/continued_training/transaction_gru_epoch_16.keras` | 271,476 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_retrained_checkpoints/continued_training/transaction_gru_epoch_17.keras` | 271,477 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_retrained_checkpoints/continued_training/transaction_gru_epoch_18.keras` | 271,477 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_retrained_checkpoints/continued_training/transaction_gru_epoch_19.keras` | 271,478 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_retrained_checkpoints/continued_training/transaction_gru_epoch_20.keras` | 271,478 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_retrained_checkpoints/continued_training/transaction_training_history.csv` | 3,045 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_retrained_checkpoints/transaction_gru_best.keras` | 271,662 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_retrained_checkpoints/transaction_gru_epoch_01.keras` | 271,662 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_retrained_checkpoints/transaction_gru_epoch_02.keras` | 271,662 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_retrained_checkpoints/transaction_gru_epoch_03.keras` | 271,662 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_retrained_checkpoints/transaction_gru_epoch_04.keras` | 271,662 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_retrained_checkpoints/transaction_gru_epoch_05.keras` | 271,662 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_gru_retrained_checkpoints/transaction_training_history.csv` | 1,079 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/trained/transaction_gru_checkpoints/transaction_training_history.csv` | 3,258 | ignored/local | Training checkpoints, histories, and retraining experiments (not the final inference artifact) |
| `models/transaction_agent/transaction_agent_final_evaluation.json` | 2,137 | ignored/local | Active Transaction Agent model, preprocessing, split IDs, and evaluation artifact |
| `models/transaction_agent/transaction_gru_best.keras` | 271,652 | ignored/local | Active Transaction Agent model, preprocessing, split IDs, and evaluation artifact |
| `models/transaction_agent/transaction_preprocessing_config.json` | 2,578 | tracked | Active Transaction Agent model, preprocessing, split IDs, and evaluation artifact |
| `models/transaction_agent/transaction_robust_scaler.joblib` | 1,423 | ignored/local | Active Transaction Agent model, preprocessing, split IDs, and evaluation artifact |
| `models/transaction_agent/transaction_split_ids.npz` | 274,787 | ignored/local | Active Transaction Agent model, preprocessing, split IDs, and evaluation artifact |

## Notebooks

| Path | Bytes | Git state | Purpose / evidence role |
|---|---:|---|---|
| `agents/decision_agent/notebooks/05_logistic_regression.ipynb` | 237,803 | tracked | Notebook source and saved execution evidence (see notebook_cell_index.md) |
| `agents/profile_agent/notebooks/04_random_forest_profile.ipynb` | 477,581 | tracked | Notebook source and saved execution evidence (see notebook_cell_index.md) |
| `agents/transaction_agent/notebooks/03_rnn_transactions.ipynb` | 176,652 | tracked | Notebook source and saved execution evidence (see notebook_cell_index.md) |
| `notebooks/01_home_credit_exploration.ipynb` | 700,122 | tracked | Notebook source and saved execution evidence (see notebook_cell_index.md) |
| `notebooks/02_data_cleaning.ipynb` | 48,458 | tracked | Notebook source and saved execution evidence (see notebook_cell_index.md) |

## Profile agent

| Path | Bytes | Git state | Purpose / evidence role |
|---|---:|---|---|
| `agents/profile_agent/__init__.py` | 377 | tracked | Agent/coordinator implementation, README, or associated test |
| `agents/profile_agent/agent.py` | 6,269 | tracked | Agent/coordinator implementation, README, or associated test |
| `agents/profile_agent/config.py` | 2,659 | tracked | Agent/coordinator implementation, README, or associated test |
| `agents/profile_agent/model.py` | 3,119 | tracked | Agent/coordinator implementation, README, or associated test |
| `agents/profile_agent/preprocessing.py` | 8,747 | tracked | Agent/coordinator implementation, README, or associated test |
| `agents/profile_agent/tests/__init__.py` | 36 | tracked | Automated test module |
| `agents/profile_agent/tests/test_profile_agent.py` | 8,510 | tracked | Automated test module |

## Reports

| Path | Bytes | Git state | Purpose / evidence role |
|---|---:|---|---|
| `reports/figures/.gitkeep` | 0 | tracked | Placeholder that preserves an otherwise empty tracked directory |
| `reports/metrics/.gitkeep` | 0 | tracked | Placeholder that preserves an otherwise empty tracked directory |

## Scripts

| Path | Bytes | Git state | Purpose / evidence role |
|---|---:|---|---|
| `scripts/rebuild_monthly_dataset.py` | 3,508 | tracked | Utility script |

## Shared source

| Path | Bytes | Git state | Purpose / evidence role |
|---|---:|---|---|
| `src/__init__.py` | 0 | tracked | Project file |
| `src/common/__init__.py` | 96 | tracked | Shared explanation/provider/config module |
| `src/common/config.py` | 686 | tracked | Shared explanation/provider/config module |
| `src/common/explanation.py` | 10,688 | tracked | Shared explanation/provider/config module |
| `src/common/llm_base.py` | 2,806 | tracked | Shared explanation/provider/config module |
| `src/common/ollama.py` | 4,605 | tracked | Shared explanation/provider/config module |

## Tests

| Path | Bytes | Git state | Purpose / evidence role |
|---|---:|---|---|
| `tests/__init__.py` | 0 | tracked | Automated test module |
| `tests/test_api_security.py` | 11,753 | tracked | Automated test module |
| `tests/test_assistant_redaction.py` | 7,547 | tracked | Automated test module |
| `tests/test_explanation.py` | 4,152 | tracked | Automated test module |
| `tests/test_metric_provenance.py` | 1,472 | tracked | Automated test module |
| `tests/test_ollama.py` | 2,702 | tracked | Automated test module |
| `tests/test_platform_api.py` | 10,379 | tracked | Automated test module |
| `tests/test_security_hardening.py` | 10,875 | tracked | Automated test module |

## Transaction agent

| Path | Bytes | Git state | Purpose / evidence role |
|---|---:|---|---|
| `agents/transaction_agent/__init__.py` | 449 | tracked | Agent/coordinator implementation, README, or associated test |
| `agents/transaction_agent/agent.py` | 5,805 | tracked | Agent/coordinator implementation, README, or associated test |
| `agents/transaction_agent/config.py` | 5,709 | tracked | Agent/coordinator implementation, README, or associated test |
| `agents/transaction_agent/model.py` | 3,756 | tracked | Agent/coordinator implementation, README, or associated test |
| `agents/transaction_agent/preprocessing.py` | 12,148 | tracked | Agent/coordinator implementation, README, or associated test |
| `agents/transaction_agent/prompts/transaction_analysis.txt` | 1,384 | tracked | Agent/coordinator implementation, README, or associated test |
| `agents/transaction_agent/tests/__init__.py` | 39 | tracked | Automated test module |
| `agents/transaction_agent/tests/test_transaction_agent.py` | 12,534 | tracked | Automated test module |

---

## Excluded environments and caches

The following directories were intentionally excluded from the inventory because they are environment or tool caches rather than project source or evidence: `.git/`, `.venv/`, `.venv313/`, `node_modules/`, `__pycache__/`, `.pytest_cache/`, `.vite/`.

## External location

The handoff refers to `/content/drive/MyDrive/credit_risk_project/` for Colab and some trained artifacts. No Google Drive mount was available in this Windows workspace (`C:\content\drive` absent; `G:\` absent; only `C:` filesystem drive exposed). Drive-only files are therefore **NOT VERIFIED** locally and are not listed in this inventory.
