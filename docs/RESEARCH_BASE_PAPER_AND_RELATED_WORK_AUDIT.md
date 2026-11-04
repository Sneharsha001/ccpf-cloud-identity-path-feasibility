# Research Base Paper and Related-Work Audit

**Audit date:** 2026-11-01

## 1. ARF-RT academic base paper — metadata identified

The repository's shorthand citation “Conklin (SeRIM 2026)” can now be expanded to the following bibliographic record:

> Eric Conklin, “ARF-RT: Correlation-Aware Probe Planning for Cloud Identity Attack Paths,” in *Proceedings of the 11th IEEE European Symposium on Security and Privacy Workshops (EuroS&PW 2026)*, pp. 432–437, 2026. DOI: `10.1109/eurospw72509.2026.00059`. ISBN: `979-8-3195-2258-0`.

The official SeRIM 2026 programme lists the exact title and Eric Conklin under the “Short Papers II” session on 10 July 2026. A separate bibliographic catalogue supplies the page range, DOI and ISBN. The programme is the primary source for the session/title/author; the page range/DOI/ISBN are currently corroborated by a secondary catalogue rather than a directly retrieved IEEE record.

Source records:
- Official SeRIM programme: <https://st.fbk.eu/events/SeRIM2026/program/> — title, author, session and presentation date.
- Proceedings metadata catalogue: <https://eurekamag.com/research/109/671/109671698.php> — proceedings title, pages 432–437, ISBN and DOI. Treat this as secondary metadata pending direct IEEE Xplore confirmation.
- DOI resolver: <https://doi.org/10.1109/eurospw72509.2026.00059> — recorded identifier; direct retrieval was not successful in this audit.

The secondary catalogue also provides an abstract-level summary describing correlated constraint groups for SCPs/trust conditions, conservative worst-case path probabilities, representative-based belief propagation and Expected Information Gain probe selection. Because the full paper has not been read, treat this summary as discovery metadata only, not as a source for detailed claims or a substitute for the paper.

**Full-text status:** The complete paper PDF/body has not been retrieved and read in this audit. Consequently, the bibliographic metadata is identified, but the technical contents, formal assumptions, experimental methodology, and precise claims of the paper have not yet been independently compared line by line with the software artifact. Do not cite specific technical claims from the paper until the full text is obtained and reviewed.

## 2. Distinguish the four research objects

1. **Academic baseline paper:** Conklin's EuroS&PW 2026 paper identified above.
2. **Original ARF-RT software artifact:** the codebase that implements the Risk Topology Engine. The supplied archives omit the Python source for 15 `arf_rt/engine/` modules, including `paths.py`; only CPython 3.12 bytecode and package source-list metadata remain in the main archive.
3. **CCPF research extension:** the current research contribution, described as *Typed-Scope Constraint Feasibility Diagnostics for Multi-Hop Cloud Identity Attack Paths*. It adds a passive path-level CSP diagnostic layer with REQUEST, SESSION, PRINCIPAL and CONFIG scopes and SAT/UNSAT/UNKNOWN verdicts.
4. **Related academic/software work:** Zelkova and PMapper are comparison points, not substitutes for the missing/identified ARF-RT paper.

## 3. Related work recorded in the project

### Zelkova / SMT reasoning for AWS policies

The project records:

> Backes, Bolignano, Cook, Dodge, Gacek, Luckow, Rungta, Tkachuk, Varming, “Semantic-based Automated Reasoning for AWS Access Policies using SMT,” FMCAD 2018. DOI: `10.23919/FMCAD.2018.8602994`.

The primary publisher-affiliated Amazon Science page describes Zelkova as formalizing AWS policy semantics and encoding policy properties into SMT; the author-accepted manuscript is also available through UCL Discovery. Sources: <https://www.amazon.science/publications/semantic-based-automated-reasoning-for-aws-access-policies-using-smt> and <https://discovery.ucl.ac.uk/id/eprint/10081411/>. The research comparison should remain narrow: policy-level authorization reasoning is relevant, while CCPF studies typed context propagation and accumulated feasibility constraints across a path. Do not claim that Zelkova has no multi-hop or context-related capability without a source-backed feature comparison.

### PMapper

NCC Group's release page identifies v1.1.5 at commit `d5136ff`; its release notes include policy-simulator fixes. The project README describes Principal Mapper as a directed graph of IAM users/roles with local authorization simulation and queries for alternate privilege paths. Sources: <https://github.com/nccgroup/PMapper/releases> and <https://github.com/nccgroup/PMapper/blob/master/README.md>. This is a graph/IAM risk comparator. The CCPF comparison should identify the precise research question—path-level feasibility under cross-hop typed context—not claim that PMapper lacks all condition handling.

## 4. Publication-safe novelty framing

A defensible framing, subject to full related-work review, is:

> CCPF investigates a path-level, typed-scope constraint-feasibility diagnostic that complements graph reachability and Bayesian risk ranking by checking whether context requirements across a multi-hop cloud identity path are jointly satisfiable under explicit transition semantics.

Avoid unqualified claims that existing tools cannot reason about sequences, conditions, or multi-hop identity changes. Novelty should be evaluated through feature-level comparisons and a literature search covering cloud IAM analysis, policy solvers, identity attack graphs, CSP/SAT methods, and context propagation.

## 5. Remaining bibliographic actions

- Obtain the full Conklin paper from the IEEE proceedings or an author-authorized copy.
- Read and extract its exact system model, path objective, correlation treatment, assumptions, limitations and experiments.
- Confirm the final proceedings metadata and citation format directly against IEEE Xplore/IEEE proceedings metadata; the current page/DOI/ISBN cross-check uses a secondary catalogue.
- Build a comparison table for ARF-RT, Zelkova, PMapper and CCPF, with a citation for every capability claim.
- Expand the search to recent research through the intended conference submission date.

**Classification:** base-paper bibliographic identity **IDENTIFIED**; full-text technical audit **OPEN**; novelty claim **CONDITIONAL** pending related-work review.
