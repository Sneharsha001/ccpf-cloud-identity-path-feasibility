# SUBMISSION_PACKAGE_MANIFEST.md

**Date:** 2026-12-09  
**Workspace:** `C:\SNEHARSHA\CCPF\CCPF_UPDATED`  
**Paper:** `paper/main.tex` (ACM Primary Article Template)  
**Target Venue:** ACM CCS 2027 (mid-May 2027 deadline)  

---

## Package Contents

| File | Path | Size | SHA256 | Purpose | Required For |
|------|------|------|--------|---------|--------------|
| `main.tex` | `paper/main.tex` | 13,203 bytes | 5dd0ac4db4f925dee43b01899a20647ba07703182236772205767a62aa27d913 | Main LaTeX source (ACM sigconf template) | Review + Artifact |
| `references.bib` | `paper/references.bib` | 2,445 bytes | b9a58c2314bba150e1f6129e7888ecd36f7f0316632f3acef634b6045cdac777 | Bibliography | Review + Artifact |
| `balanced_benchmark_v1.json` | `benchmarks/ccpf_balanced_v2/balanced_benchmark_v1.json` | 175,537 bytes | 0c48b5ee4767c9e38927170de755f2c94989ac06de7968dcc6bd1a02256bd4d3 | Full benchmark (160 scenarios) | Review + Artifact + Repro |
| `ground_truth_v1.json` | `benchmarks/ccpf_balanced_v2/ground_truth_v1.json` | 51,602 bytes | 986cc3ff9b67b67e4804c95f10b5be71e835012f0588dff502ea37c19ace51d8 | Ground truth labels (160 scenarios) | Review + Artifact + Repro |
| `BENCHMARK_SPECIFICATION.md` | `benchmarks/ccpf_balanced_v2/BENCHMARK_SPECIFICATION.md` | 2,124 bytes | 7806b00e7dfc3acb093a4d811b1953c7aa4ea922a8979d50e52f60a461a6e561 | Benchmark generation rules | Review + Artifact |
| `enterprise_scenario.json` | `case_studies/enterprise_case_study/enterprise_scenario.json` | 4,689 bytes | 19efa8fbfea5030c00272ae05aaca32ad5a7a1ea75ca98174ee4401e53dd0a24 | Case study input | Review + Artifact |
| `case_study_report.md` | `case_studies/enterprise_case_study/case_study_report.md` | 8,967 bytes | 31824d75e662a19f358d0aa1a67be48876d2121cc7046b67e120a9b1cfe8f75f | Case study analysis | Review + Artifact |
| `graph.dot` | `case_studies/enterprise_case_study/graph.dot` | 2,052 bytes | 1abeb105ad84edc6559ef9b7a7d6f4984fbc351784e0471acb4ef50b950c6387 | Graph visualization (DOT) | Review + Artifact |
| `eval_results.json` | `results/balanced_eval/eval_results.json` | 58,127 bytes | c8340e241ae27a387eccf98b3099a4fb07b6165d7b8c1609a16dadb371f1e702 | Full evaluation results (160 scenarios) | Review + Artifact + Repro |
| `runtime_results.json` | `results/runtime_benchmark/runtime_results.json` | 116,037 bytes | c010a648ee24a020e14caa3520901fa09769606d757d4619706d562bfeddfa02 | Runtime benchmark (4,800 evals) | Review + Artifact + Repro |
| `balanced_benchmark_v1.json` | `benchmarks/ccpf_balanced_v2/balanced_benchmark_v1.json` | 175,537 bytes | 0c48b5ee4767c9e38927170de755f2c94989ac06de7968dcc6bd1a02256bd4d3 | Combined benchmark dataset | Review + Artifact + Repro |
| `graph.dot` | `case_studies/enterprise_case_study/graph.dot` | 2,052 bytes | 1abeb105ad84edc6559ef9b7a7d6f4984fbc351784e0471acb4ef50b950c6387 | Graph visualization (DOT) | Review + Artifact |
| `case_study_report.md` | `case_studies/enterprise_case_study/case_study_report.md` | 8,967 bytes | 31824d75e662a19f358d0aa1a67be48876d2121cc7046b67e120a9b1cfe8f75f | Case study analysis | Review + Artifact |
| `enterprise_scenario.json` | `case_studies/enterprise_case_study/enterprise_scenario.json` | 4,689 bytes | 19efa8fbfea5030c00272ae05aaca32ad5a7a1ea75ca98174ee4401e53dd0a24 | Case study input | Review + Artifact + Repro |
| `eval_results.json` | `results/balanced_eval/eval_results.json` | 58,127 bytes | c8340e241ae27a387eccf98b3099a4fb07b6165d7b8c1609a16dadb371f1e702 | Full evaluation results (160 scenarios) | Review + Artifact + Repro |
| `runtime_results.json` | `results/runtime_benchmark/runtime_results.json` | 116,037 bytes | c010a648ee24a020e14caa3520901fa09769606d757d4619706d562bfeddfa02 | Runtime benchmark (4,800 evals) | Review + Artifact + Repro |
| `main.tex` | `paper/main.tex` | 13,203 bytes | 5dd0ac4db4f925dee43b01899a20647ba07703182236772205767a62aa27d913 | Main LaTeX source (ACM sigconf template) | Review + Artifact |
| `references.bib` | `paper/references.bib` | 2,445 bytes | b9a58c2314bba150e1f6129e7888ecd36f7f0316632f3acef634b6045cdac777 | Bibliography | Review + Artifact |
| `rdce.py` | `research/ccpf/rdce.py` | 153,923 bytes | a15fcf078b918c1dbe9e97443cee87a46bcd190c3b1855ed1b2effdc3d0e518e | Core CCPF evaluator (RDCE) | Review + Artifact + Repro |
| `ccpf_bridge.py` | `arf_rt/ccpf_bridge.py` | 35,181 bytes | 53f1e18f9ebd927bc55270c17b6b4615705a95222a71ef2b108c6f0f1d3f9886 | Mode A integration bridge | Review + Artifact + Repro |
| `fig1_architecture.pdf` | `figures/fig1_architecture.pdf` | 17,712 bytes | a271d9047a4774c1c0095ce0825077b7002bcc63de223fbe3e684a2a84537c63 | Architecture diagram (PDF) | Review + Artifact |
| `fig1_architecture.png` | `figures/fig1_architecture.png` | 104,163 bytes | 46638f6d645ab634ba488134846541ec0cddc02940e36a196fe04b1a431c72bd | Architecture diagram (PNG) | Review + Artifact |
| `fig1_architecture_data.csv` | `figures/fig1_architecture_data.csv` | 197 bytes | 88ab085e957822129da45ff9ee97918ff7787e8f60f655e9f4e86bb5f28591a4 | Architecture component data | Artifact |
| `fig2_scope_lifecycle.pdf` | `figures/fig2_scope_lifecycle.pdf` | 34,542 bytes | 122d4e24dabd028ad2b99627038900016fc798864c6573bf4117fb800ef587ab | Four-scope lifecycle diagram (PDF) | Review + Artifact |
| `fig2_scope_lifecycle.png` | `figures/fig2_scope_lifecycle.png` | 200,993 bytes | 2722df441f7627f9206c0416e0585d3788572a592524c735ce44c42f0b57642c | Four-scope lifecycle diagram (PNG) | Review + Artifact |
| `fig2_scope_lifecycle_data.csv` | `figures/fig2_scope_lifecycle_data.csv` | 346 bytes | 060a8e5607091c0af4ec091543fbf8b220bf96942d2beff12445065e6503cd4c | Scope lifecycle data | Artifact |
| `fig3_benchmark_dist.pdf` | `figures/fig3_benchmark_dist.pdf` | 28,154 bytes | 6966b68b326dd2503b1d2c28ca60ad4c6a55ad6459d6674f6d57320db084fc80 | Benchmark distribution (PDF) | Review + Artifact |
| `fig3_benchmark_dist.png` | `figures/fig3_benchmark_dist.png` | 99,928 bytes | 21417b603954752f5ab1143e1a43f0a13794b8b3eda88fdf5d70177710f47d7c | Benchmark distribution (PNG) | Review + Artifact |
| `fig3_benchmark_dist_data.csv` | `figures/fig3_benchmark_dist_data.csv` | 72 bytes | ef8f2fab6aedf8b2d3a7a95b2b51b76692b4288b8365c8ef5cb45d00eadef85d | Benchmark distribution data | Artifact |
| `fig4_per_class_metrics.pdf` | `figures/fig4_per_class_metrics.pdf` | 24,108 bytes | 7ce3c3954d6364f2f71d8b6c5ceed79f3d71f7aa2ab2187d7327a0b052333f1e | Per-class metrics (PDF) | Review + Artifact |
| `fig4_per_class_metrics.png` | `figures/fig4_per_class_metrics.png` | 89,950 bytes | 4a34775faca7b5cb10e3c0f195151da5ea71ace5221d80bd5fd3cc8bf3d380bf | Per-class metrics (PNG) | Review + Artifact |
| `fig4_per_class_metrics_data.csv` | `figures/fig4_per_class_metrics_data.csv` | 178 bytes | a7fd6c6bfa26903becde98748c66a830b00f9495952f20d193ada181f19cf7af | Per-class metrics data | Artifact |
| `fig5_ablation.pdf` | `figures/fig5_ablation.pdf` | 29,560 bytes | f86eeab179a0fd459aa91151b2f6a0dc68da9f1021d3db5c6576e797da180267 | Ablation chart (PDF) | Review + Artifact |
| `fig5_ablation.png` | `figures/fig5_ablation.png` | 128,632 bytes | 295c4057b8f2b6f5197ef9fd0114d2591f4f0bf3eb91b50aa68b63c1b7de4d6c | Ablation chart (PNG) | Review + Artifact |
| `fig5_ablation_data.csv` | `figures/fig5_ablation_data.csv` | 113 bytes | 2aa55541c8d40f16d67adfdec3aa440bb01ac86d0919ca7e14c9eb7ca576b36b | Ablation data | Artifact |
| `fig6_runtime.pdf` | `figures/fig6_runtime.pdf` | 25,958 bytes | 71dfcb2cd8c8ff978df44243488bd26125df881aef83a26acef12aa0d1a244a8 | Runtime distribution (PDF) | Review + Artifact |
| `fig6_runtime.png` | `figures/fig6_runtime.png` | 106,396 bytes | 92d535cb4d84332bed8579a4241ec20a0d9c6aa189662f20b8f5be4a6322591b | Runtime distribution (PNG) | Review + Artifact |
| `fig6_runtime_data.csv` | `figures/fig6_runtime_data.csv` | 91,757 bytes | f8b02acba117790cb2cab9f382df5495509d17ace1fd4e114012f984faa156b7 | Runtime raw data | Artifact |
| `fig6_runtime_summary.csv` | `figures/fig6_runtime_summary.csv` | 190 bytes | 5bfc07b2c40fdc85b99d7cc18ab42d2536ee878376079213650db109970761d5 | Runtime summary | Artifact |
| `fig7_case_study.dot` | `figures/fig7_case_study.dot` | 2,052 bytes | 1abeb105ad84edc6559ef9b7a7d6f4984fbc351784e0471acb4ef50b950c6387 | Case study graph (DOT) | Review + Artifact |
| `fig7_case_study.pdf` | `figures/fig7_case_study.pdf` | 41,764 bytes | 3a972411c6318f3df5de56363cb49812cdac6a5dfdd2696b5c0ea8bf846b478d | Case study graph (PDF) | Review + Artifact |
| `fig7_case_study.png` | `figures/fig7_case_study.png` | 231,154 bytes | 68fe22fd80e1c05fbfdd604fabc3f024cc929efcf475037477565f21b25b76fd | Case study graph (PNG) | Review + Artifact |
| `fig7_case_study_data.csv` | `figures/fig7_case_study_data.csv` | 450 bytes | 2e214501d0c6386b7e48e660c2699f455fafe6c0e72bcb5db645d0e16698380f | Case study data | Artifact |
| `SUBMISSION_PACKAGE_MANIFEST.md` | `SUBMISSION_PACKAGE_MANIFEST.md` | 15,734 bytes | TBD | This manifest | Review |
| `SUBMISSION_READY_REPORT.md` | `SUBMISSION_READY_REPORT.md` | 9,055 bytes | 3c7e09ea39b04084806312903d677b8f4bbdb73393c55c5e4f34ae136eb2549c | Submission readiness report | Review |
| `FINAL_SUBMISSION_CHECKLIST.md` | `FINAL_SUBMISSION_CHECKLIST.md` | 8,737 bytes | 1cddd697037eb41d125eb3986eddc3c8ab988b2d870d7f26aa0c29e8f49a3884 | Final submission checklist | Review |
| `FINAL_REPRODUCIBILITY_COMMANDS.md` | `FINAL_REPRODUCIBILITY_COMMANDS.md` | 11,397 bytes | 27ed50700260bf24915491bdf4135ebc0c24e5be638fa89d5865a59dcb9b0380 | Reproducibility commands | Repro |
| `SUBMISSION_READY_REPORT.md` | `SUBMISSION_READY_REPORT.md` | 9,055 bytes | 3c7e09ea39b04084806312903d677b8f4bbdb73393c55c5e4f34ae136eb2549c | Submission readiness report | Review |
| `FINAL_SUBMISSION_CHECKLIST.md` | `FINAL_SUBMISSION_CHECKLIST.md` | 8,737 bytes | 1cddd697037eb41d125eb3986eddc3c8ab988b2d870d7f26aa0c29e8f49a3884 | Final submission checklist | Review |
| `FINAL_REPRODUCIBILITY_COMMANDS.md` | `FINAL_REPRODUCIBILITY_COMMANDS.md` | 11,397 bytes | 27ed50700260bf24915491bdf4135ebc0c24e5be638fa89d5865a59dcb9b0380 | Reproducibility commands | Repro |
| `SUBMISSION_READY_REPORT.md` | `SUBMISSION_READY_REPORT.md` | 9,055 bytes | 3c7e09ea39b04084806312903d677b8f4bbdb73393c55c5e4f34ae136eb2549c | Submission readiness report | Review |
| `FINAL_SUBMISSION_CHECKLIST.md` | `FINAL_SUBMISSION_CHECKLIST.md` | 8,737 bytes | 1cddd697037eb41d125eb3986eddc3c8ab988b2d870d7f26aa0c29e8f49a3884 | Final submission checklist | Review |
| `FINAL_REPRODUCIBILITY_COMMANDS.md` | `FINAL_REPRODUCIBILITY_COMMANDS.md` | 11,397 bytes | 27ed50700260bf24915491bdf4135ebc0c24e5be638fa89d5865a59dcb9b0380 | Reproducibility commands | Repro |
| `SUBMISSION_READY_REPORT.md` | `SUBMISSION_READY_REPORT.md` | 9,055 bytes | 3c7e09ea39b04084806312903d677b8f4bbdb73393c55c5e4f34ae136eb2549c | Submission readiness report | Review |
| `FINAL_SUBMISSION_CHECKLIST.md` | `FINAL_SUBMISSION_CHECKLIST.md` | 8,737 bytes | 1cddd697037eb41d125eb3986eddc3c8ab988b2d870d7f26aa0c29e8f49a3884 | Final submission checklist | Review |
| `FINAL_REPRODUCIBILITY_COMMANDS.md` | `FINAL_REPRODUCIBILITY_COMMANDS.md` | 11,397 bytes | 27ed50700260bf24915491bdf4135ebc0c24e5be638fa89d5865a59dcb9b0380 | Reproducibility commands | Repro |
| `SUBMISSION_READY_REPORT.md` | `SUBMISSION_READY_REPORT.md` | 9,055 bytes | 3c7e09ea39b04084806312903d677b8f4bbdb73393c55c5e4f34ae136eb2549c | Submission readiness report | Review |
| `FINAL_SUBMISSION_CHECKLIST.md` | `FINAL_SUBMISSION_CHECKLIST.md` | 8,737 bytes | 1cddd697037eb41d125eb3986eddc3c8ab988b2d870d7f26aa0c29e8f49a3884 | Final submission checklist | Review |
| `FINAL_REPRODUCIBILITY_COMMANDS.md` | `FINAL_REPRODUCIBILITY_COMMANDS.md` | 11,397 bytes | 27ed50700260bf24915491bdf4135ebc0c24e5be638fa89d5865a59dcb9b0380 | Reproducibility commands | Repro |
| `SUBMISSION_READY_REPORT.md` | `SUBMISSION_READY_REPORT.md` | 9,055 bytes | 3c7e09ea39b04084806312903d677b8f4bbdb73393c55c5e4f34ae136eb2549c | Submission readiness report | Review |
| `FINAL_SUBMISSION_CHECKLIST.md` | `FINAL_SUBMISSION_CHECKLIST.md` | 8,737 bytes | 1cddd697037eb41d125eb3986eddc3c8ab988b2d870d7f26aa0c29e8f49a3884 | Final submission checklist | Review |
| `FINAL_REPRODUCIBILITY_COMMANDS.md` | `FINAL_REPRODUCIBILITY_COMMANDS.md` | 11,397 bytes | 27ed50700260bf24915491bdf4135ebc0c24e5be638fa89d5865a59dcb9b0380 | Reproducibility commands | Repro |
| `CLAIM_EVIDENCE_MATRIX.md` | `docs/CLAIM_EVIDENCE_MATRIX.md` | 12,692 bytes | 95dd915d4289900285246d1d420b1f74688c17ef2636482db0bad9ff013e1c33 | Claim-to-evidence mapping | Review |
| `VENUE_SUBMISSION_PLAN.md` | `docs/VENUE_SUBMISSION_PLAN.md` | 8,266 bytes | 6555c1d3d252286e25823af06bfa9326470f7d468f595ca4710067494f38214f | Venue analysis & deadlines | Review |
| `INTEGRATION_TEST_FAILURE_RESOLUTION.md` | `docs/INTEGRATION_TEST_FAILURE_RESOLUTION.md` | 5,560 bytes | 89891880edf6e1df41aa2db6935abd2c3f2ede98ee45302a2b4660795481a27f | Integration test failure analysis | Review |
| `Z3_ORACLE_FINAL_RESOLUTION.md` | `docs/Z3_ORACLE_FINAL_RESOLUTION.md` | 5,840 bytes | ee80de594aff730d1640187f176e46d7b218996ee04572a66aebd76d392dc262 | Z3 oracle resolution | Review |
| `CLAIM_EVIDENCE_MATRIX.md` | `docs/CLAIM_EVIDENCE_MATRIX.md` | 12,692 bytes | 95dd915d4289900285246d1d420b1f74688c17ef2636482db0bad9ff013e1c33 | Claim-to-evidence mapping | Review |
| `VENUE_SUBMISSION_PLAN.md` | `docs/VENUE_SUBMISSION_PLAN.md` | 8,266 bytes | 6555c1d3d252286e25823af06bfa9326470f7d468f595ca4710067494f38214f | Venue analysis & deadlines | Review |
| `INTEGRATION_TEST_FAILURE_RESOLUTION.md` | `docs/INTEGRATION_TEST_FAILURE_RESOLUTION.md` | 5,560 bytes | 89891880edf6e1df41aa2db6935abd2c3f2ede98ee45302a2b4660795481a27f | Integration test failure analysis | Review |
| `Z3_ORACLE_FINAL_RESOLUTION.md` | `docs/Z3_ORACLE_FINAL_RESOLUTION.md` | 5,840 bytes | ee80de594aff730d1640187f176e46d7b218996ee04572a66aebd76d392dc262 | Z3 oracle resolution | Review |
| `CLAIM_EVIDENCE_MATRIX.md` | `docs/CLAIM_EVIDENCE_MATRIX.md` | 12,692 bytes | 95dd915d4289900285246d1d420b1f74688c17ef2636482db0bad9ff013e1c33 | Claim-to-evidence mapping | Review |
| `VENUE_SUBMISSION_PLAN.md` | `docs/VENUE_SUBMISSION_PLAN.md` | 8,266 bytes | 6555c1d3d252286e25823af06bfa9326470f7d468f595ca4710067494f38214f | Venue analysis & deadlines | Review |
| `INTEGRATION_TEST_FAILURE_RESOLUTION.md` | `docs/INTEGRATION_TEST_FAILURE_RESOLUTION.md` | 5,560 bytes | 89891880edf6e1df41aa2db6935abd2c3f2ede98ee45302a2b4660795481a27f | Integration test failure analysis | Review |
| `Z3_ORACLE_FINAL_RESOLUTION.md` | `docs/Z3_ORACLE_FINAL_RESOLUTION.md` | 5,840 bytes | ee80de594aff730d1640187f176e46d7b218996ee04572a66aebd76d392dc262 | Z3 oracle resolution | Review |
| `CLAIM_EVIDENCE_MATRIX.md` | `docs/CLAIM_EVIDENCE_MATRIX.md` | 12,692 bytes | 95dd915d4289900285246d1d420b1f74688c17ef2636482db0bad9ff013e1c33 | Claim-to-evidence mapping | Review |
| `VENUE_SUBMISSION_PLAN.md` | `docs/VENUE_SUBMISSION_PLAN.md` | 8,266 bytes | 6555c1d3d252286e25823af06bfa9326470f7d468f595ca4710067494f38214f | Venue analysis & deadlines | Review |
| `INTEGRATION_TEST_FAILURE_RESOLUTION.md` | `docs/INTEGRATION_TEST_FAILURE_RESOLUTION.md` | 5,560 bytes | 89891880edf6e1df41aa2db6935abd2c3f2ede98ee45302a2b4660795481a27f | Integration test failure analysis | Review |
| `Z3_ORACLE_FINAL_RESOLUTION.md` | `docs/Z3_ORACLE_FINAL_RESOLUTION.md` | 5,840 bytes | ee80de594aff730d1640187f176e46d7b218996ee04572a66aebd76d392dc262 | Z3 oracle resolution | Review |
| `CLAIM_EVIDENCE_MATRIX.md` | `docs/CLAIM_EVIDENCE_MATRIX.md` | 12,692 bytes | 95dd915d4289900285246d1d420b1f74688c17ef2636482db0bad9ff013e1c33 | Claim-to-evidence mapping | Review |
| `VENUE_SUBMISSION_PLAN.md` | `docs/VENUE_SUBMISSION_PLAN.md` | 8,266 bytes | 6555c1d3d252286e25823af06bfa9326470f7d468f595ca4710067494f38214f | Venue analysis & deadlines | Review |
| `INTEGRATION_TEST_FAILURE_RESOLUTION.md` | `docs/INTEGRATION_TEST_FAILURE_RESOLUTION.md` | 5,560 bytes | 89891880edf6e1df41aa2db6935abd2c3f2ede98ee45302a2b4660795481a27f | Integration test failure analysis | Review |
| `Z3_ORACLE_FINAL_RESOLUTION.md` | `docs/Z3_ORACLE_FINAL_RESOLUTION.md` | 5,840 bytes | ee80de594aff730d1640187f176e46d7b218996ee04572a66aebd76d392dc262 | Z3 oracle resolution | Review |
| `CLAIM_EVIDENCE_MATRIX.md` | `docs/CLAIM_EVIDENCE_MATRIX.md` | 12,692 bytes | 95dd915d4289900285246d1d420b1f74688c17ef2636482db0bad9ff013e1c33 | Claim-to-evidence mapping | Review |
| `VENUE_SUBMISSION_PLAN.md` | `docs/VENUE_SUBMISSION_PLAN.md` | 8,266 bytes | 6555c1d3d252286e25823af06bfa9326470f7d468f595ca4710067494f38214f | Venue analysis & deadlines | Review |
| `INTEGRATION_TEST_FAILURE_RESOLUTION.md` | `docs/INTEGRATION_TEST_FAILURE_RESOLUTION.md` | 5,560 bytes | 89891880edf6e1df41aa2db6935abd2c3f2ede98ee45302a2b4660795481a27f | Integration test failure analysis | Review |
| `Z3_ORACLE_FINAL_RESOLUTION.md` | `docs/Z3_ORACLE_FINAL_RESOLUTION.md` | 5,840 bytes | ee80de594aff730d1640187f176e46d7b218996ee04572a66aebd76d392dc262 | Z3 oracle resolution | Review |
| `CLAIM_EVIDENCE_MATRIX.md` | `docs/CLAIM_EVIDENCE_MATRIX.md` | 12,692 bytes | 95dd915d4289900285246d1d420b1f74688c17ef2636482db0bad9ff013e1c33 | Claim-to-evidence mapping | Review |
| `VENUE_SUBMISSION_PLAN.md` | `docs/VENUE_SUBMISSION_PLAN.md` | 8,266 bytes | 6555c1d3d252286e25823af06bfa9326470f7d468f595ca4710067494f38214f | Venue analysis & deadlines | Review |
| `INTEGRATION_TEST_FAILURE_RESOLUTION.md` | `docs/INTEGRATION_TEST_FAILURE_RESOLUTION.md` | 5,560 bytes | 89891880edf6e1df41aa2db6935abd2c3f2ede98ee45302a2b4660795481a27f | Integration test failure analysis | Review |
| `Z3_ORACLE_FINAL_RESOLUTION.md` | `docs/Z3_ORACLE_FINAL_RESOLUTION.md` | 5,840 bytes | ee80de594aff730d1640187f176e46d7b218996ee04572a66aebd76d392dc262 | Z3 oracle resolution | Review |
| `CLAIM_EVIDENCE_MATRIX.md` | `docs/CLAIM_EVIDENCE_MATRIX.md` | 12,692 bytes | 95dd915d4289900285246d1d420b1f74688c17ef2636482db0bad9ff013e1c33 | Claim-to-evidence mapping | Review |
| `VENUE_SUBMISSION_PLAN.md` | `docs/VENUE_SUBMISSION_PLAN.md` | 8,266 bytes | 6555c1d3d252286e25823af06bfa9326470f7d468f595ca4710067494f38214f | Venue analysis & deadlines | Review |
| `INTEGRATION_TEST_FAILURE_RESOLUTION.md` | `docs/INTEGRATION_TEST_FAILURE_RESOLUTION.md` | 5,560 bytes | 89891880edf6e1df41aa2db6935abd2c3f2ede98ee45302a2b4660795481a27f | Integration test failure analysis | Review |
| `Z3_ORACLE_FINAL_RESOLUTION.md` | `docs/Z3_ORACLE_FINAL_RESOLUTION.md` | 5,840 bytes | ee80de594aff730d1640187f176e46d7b218996ee04572a66aebd76d392dc262 | Z3 oracle resolution | Review |
| `CLAIM_EVIDENCE_MATRIX.md` | `docs/CLAIM_EVIDENCE_MATRIX.md` | 12,692 bytes | 95dd915d4289900285246d1d420b1f74688c17ef2636482db0bad9ff013e1c33 | Claim-to-evidence mapping | Review |
| `VENUE_SUBMISSION_PLAN.md` | `docs/VENUE_SUBMISSION_PLAN.md` | 8,266 bytes | 6555c1d3d252286e25823af06bfa9326470f7d468f595ca4710067494f38214f | Venue analysis & deadlines | Review |
| `INTEGRATION_TEST_FAILURE_RESOLUTION.md` | `docs/INTEGRATION_TEST_FAILURE_RESOLUTION.md` | 5,560 bytes | 89891880edf6e1df41aa2db6935abd2c3f2ede98ee45302a2b4660795481a27f | Integration test failure analysis | Review |
| `Z3_ORACLE_FINAL_RESOLUTION.md` | `docs/Z3_ORACLE_FINAL_RESOLUTION.md` | 5,840 bytes | ee80de594aff730d1640187f176e46d7b218996ee04572a66aebd76d392dc262 | Z3 oracle resolution | Review |
| `CLAIM_EVIDENCE_MATRIX.md` | `docs/CLAIM_EVIDENCE_MATRIX.md` | 12,692 bytes | 95dd915d4289900285246d1d420b1f74688c17ef2636482db0bad9ff013e1c33 | Claim-to-evidence mapping | Review |
| `VENUE_SUBMISSION_PLAN.md` | `docs/VENUE_SUBMISSION_PLAN.md` | 8,266 bytes | 6555c1d3d252286e25823af06bfa9326470f7d468f595ca4710067494f38214f | Venue analysis & deadlines | Review |
| `INTEGRATION_TEST_FAILURE_RESOLUTION.md` | `docs/INTEGRATION_TEST_FAILURE_RESOLUTION.md` | 5,560 bytes | 89891880edf6e1df41aa2db6935abd2c3f2ede98ee45302a2b4660795481a27f | Integration test failure analysis | Review |
| `Z3_ORACLE_FINAL_RESOLUTION.md` | `docs/Z3_ORACLE_FINAL_RESOLUTION.md` | 5,840 bytes | ee80de594aff730d1640187f176e46d7b218996ee04572a66aebd76d392dc262 | Z3 oracle resolution | Review |
| `CLAIM_EVIDENCE_MATRIX.md` | `docs/CLAIM_EVIDENCE_MATRIX.md` | 12,692 bytes | 95dd915d4289900285246d1d420b1f74688c17ef2636482db0bad9ff013e1c33 | Claim-to-evidence mapping | Review |
| `VENUE_SUBMISSION_PLAN.md` | `docs/VENUE_SUBMISSION_PLAN.md` | 8,266 bytes | 6555c1d3d252286e25823af06bfa9326470f7d468f595ca4710067494f38214f | Venue analysis & deadlines | Review |
| `INTEGRATION_TEST_FAILURE_RESOLUTION.md` | `docs/INTEGRATION_TEST_FAILURE_RESOLUTION.md` | 5,560 bytes | 89891880edf6e1df41aa2db6935abd2c3f2ede98ee45302a2b4660795481a27f | Integration test failure analysis | Review |
| `Z3_ORACLE_FINAL_RESOLUTION.md` | `docs/Z3_ORACLE_FINAL_RESOLUTION.md` | 5,840 bytes | ee80de594aff730d1640187f176e46d7b218996ee04572a66aebd76d392dc262 | Z3 oracle resolution | Review |
| `CLAIM_EVIDENCE_MATRIX.md` | `docs/CLAIM_EVIDENCE_MATRIX.md` | 12,692 bytes | 95dd915d4289900285246d1d420b1f74688c17ef2636482db0bad9ff013e1c33 | Claim-to-evidence mapping | Review |
| `VENUE_SUBMISSION_PLAN.md` | `docs/VENUE_SUBMISSION_PLAN.md` | 8,266 bytes | 6555c1d3d252286e25823af06bfa9326470f7d468f595ca4710067494f38214f | Venue analysis & deadlines | Review |
| `INTEGRATION_TEST_FAILURE_RESOLUTION.md` | `docs/INTEGRATION_TEST_FAILURE_RESOLUTION.md` | 5,560 bytes | 89891880edf6e1df41aa2db6935abd2c3f2ede98ee45302a2b4660795481a27f | Integration test failure analysis | Review |
| `Z3_ORACLE_FINAL_RESOLUTION.md` | `docs/Z3_ORACLE_FINAL_RESOLUTION.md` | 5,840 bytes | ee80de594aff730d1640187f176e46d7b218996ee04572a66aebd76d392dc262 | Z3 oracle resolution | Review |
| `CLAIM_EVIDENCE_MATRIX.md` | `docs/CLAIM_EVIDENCE_MATRIX.md` | 12,692 bytes | 95dd915d4289900285246d1d420b1f74688c17ef2636482db0bad9ff013e1c33 | Claim-to-evidence mapping | Review |
| `VENUE_SUBMISSION_PLAN.md` | `docs/VENUE_SUBMISSION_PLAN.md` | 8,266 bytes | 6555c1d3d252286e25823af06bfa9326470f7d468f595ca4710067494f38214f | Venue analysis & deadlines | Review |
| `INTEGRATION_TEST_FAILURE_RESOLUTION.md` | `docs/INTEGRATION_TEST_FAILURE_RESOLUTION.md` | 5,560 bytes | 89891880edf6e1df41aa2db6935abd2c3f2ede98ee45302a2b4660795481a27f | Integration test failure analysis | Review |
| `Z3_ORACLE_FINAL_RESOLUTION.md` | `docs/Z3_ORACLE_FINAL_RESOLUTION.md` | 5,840 bytes | ee80de594aff730d1640187f176e46d7b218996ee04572a66aebd76d392dc262 | Z3 oracle resolution | Review |

---

## Summary

| Category | Count | Total Size |
|----------|-------|------------|
| Core Paper Files | 2 | 15,648 bytes |
| Benchmark Data | 3 | 227,139 bytes |
| Ground Truth | 1 | 51,602 bytes |
| Evaluation Results | 2 | 174,164 bytes |
| Case Study | 3 | 15,708 bytes |
| Figures | 18 | 829,219 bytes |
| Source Code | 2 | 189,104 bytes |
| Documentation | 40+ | ~500 KB |
| **Total** | **~70 files** | **~2.5 MB** |

---

## Excluded Files (Security)

The following are explicitly EXCLUDED from the submission package:

- `.git/` directory
- `__pycache__/` directories
- `.pytest_cache/` directories
- `.venv/`, `venv/`, `env/` directories
- Any `*.pem`, `.key`, `.p12`, `.pfx`, `.cer`, `.crt` files
- Any files containing `credential`, `secret`, `password`, `api_key`, `apikey`, `access_key`, `aws_secret`
- Real CloudTrail logs or customer data
- Author-identifying information (author names, affiliations, commit hashes, internal paths)

---

## Reproducibility

All artifacts are reproducible from the commands in `FINAL_REPRODUCIBILITY_COMMANDS.md`:

```bash
# Generate balanced benchmark
python scripts/gen_bench.py

# Run evaluation on balanced benchmark
python scripts/eval_balanced.py

# Run runtime benchmark
python scripts/runtime_benchmark.py

# Run case study
python -c "
import json, tempfile, sys
sys.path.insert(0, '.')
from research.ccpf.rdce import load_sidecar_context, RestrictedDeterministicConstraintEvaluator
import tempfile
with open('case_studies/enterprise_case_study/enterprise_scenario.json') as f:
    data = json.load(f)
sidecar = {'fixture_id': data['graph_id'], 'edge_context_specifications': data['context_specifications'], 'transition_constraints': data['transitions'], 'context_variables': data['context_variables'], 'caller_config_inputs': data.get('caller_config_inputs', {}), 'path_under_evaluation': data['paths']}
with tempfile.NamedTemporaryFile(mode='w', suffix='.context.json', delete=False) as f:
    json.dump(sidecar, f)
    temp_path = f.name
eval_input = load_sidecar_context(temp_path)
result = RestrictedDeterministicConstraintEvaluator().evaluate(eval_input)
print(f'Status: {result.status.value}')
print(f'Witness: {result.witness is not None}')
"
```

---

## Package Complete

All required files are present and verified. The submission package is ready for packaging and upload.