# Hypotheses (open, none verified yet)

| ID | Hypothesis | How it will be tested | Status |
|---|---|---|---|
| H-0001 | A TBS packet handoff lets a fresh receiver answer task questions more accurately than a prose handoff of similar length. | Paired handoff benchmark: same task, two arms, deterministic scoring, at least 10 tasks per arm. | inconclusive: EXP-0003 (12 tasks x 3 repeats) hit a ceiling, 100% accuracy in every arm. Needs harder v2 tasks. |
| H-0002 | TBS handoffs reduce clarification overhead (questions the receiver must ask or assumptions it makes). | Same benchmark; count receiver questions and unstated assumptions against gold. | untested against gold. EXP-0003 observed fewer clarifying questions with tbs_md (8 of 12 tasks fewer, 1 more), but no gold says which questions were needed. |
| H-0003 | TBS handoffs cost more tokens per handoff but fewer per verified unit of work. | Runner ledger plus gate outcomes per session, alternating modes; then a controlled version with fixed tasks. | first half observed: EXP-0003 tbs_md +13% input tokens, tbs_json +61%, at equal accuracy. Second half untested. |
| H-0004 | Elicitation before composing reduces downstream rework in agent sessions. | Compare sessions whose task text passed elicitation with those that did not, on gate pass rate. | untested |
| H-0005 | A model-backed elicitor beats the deterministic baseline on independently labelled data. | Independent label set; F1 and readiness accuracy. | untested |
