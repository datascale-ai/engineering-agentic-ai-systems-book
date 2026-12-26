# Part IV: Memory, Knowledge, and Agent Learning

An agent can draw on experience only if it can tell which conditions have changed. An accurate record of a previous task may be irrelevant today. Conversely, the best current source can mislead someone reconstructing an earlier decision.

Chapter 14 examines the state of a task in progress. Chapter 15 considers what may persist across sessions. Chapter 16 traces judgments to external sources, and Chapter 17 asks when the evidence warrants changing future behavior. Reuse depends on knowing where information came from, when it applies and what invalidates it.

## Scope of the four kinds of information

| Chapter | Main question | Objects examined |
| --- | --- | --- |
| [Chapter 14: Agent State, Working Memory, and Context Management](ch14_state_working_memory_context.md) | How can current facts, summaries, and model inputs remain consistent? | State schemas, conditional updates, provenance, and context experiments |
| [Chapter 15: Long-Term Memory and Personalization](ch15_long_term_memory.md) | Which experience can be reused across tasks, and how can it be revoked? | Memory cards, scope, and deletion propagation reports |
| [Chapter 16: Retrieval-Augmented and Knowledge-Driven Agents](ch16_retrieval_knowledge_agents.md) | What material supports the current conclusion? | Document cards, evidence cards, permissions, and question answering evaluation |
| [Chapter 17: Reflection, Self-Correction, and Continuous Adaptation](ch17_reflection_adaptation.md) | How can a system accept a useful update while limiting regressions? | Candidate changes, independent verification, release, and rollback |

## Inputs and outputs

| Interface | Input | Output | Where it is used |
| --- | --- | --- | --- |
| Current task state | Trusted observation, principal, expected version | Current facts with provenance and generation | Chapters 9–13 and 23–24 |
| Memory recall | Tenant, principal, topic, session, time | Scoped records and reasons for selection | Context assembly and personalization |
| Evidence retrieval | Query, principal's scope, effective business time | Document version, passage, quotation, and support status | Chapters 17, 20, 31, and 34 |
| Acceptance of experience | Failure trace, candidate, repair set, and regression validation set | Acceptance or rejection, release scope, and rollback version | Chapters 26, 30, and 35 |
| Revocation and deletion | Object, principal's authorization, deletion scope | Status of online copies, backup retention, and restore constraints | Appendices C, E, and F |

Restrict retrieval to accessible sources and applicable versions before ranking by relevance. A model may propose a change. Updating permissions or authoritative records requires the appropriate controls. [Appendix C](../appendix_c_schemas.md) describes local schemas and their versions.

## Current use and historical reproduction

Suppose a library changes a default parameter value. To generate a call for a project today, an assistant needs the version installed in that project. To explain an experiment from a year ago, it needs the dependency record from that run and the corresponding documentation. Identical search terms can call for different sources.

An obsolete value might come from a restored environment snapshot, a temporary setting saved as a preference or documentation for the wrong release. Only the last points directly to document selection. A regression suite needs historical tasks too. Without them, always preferring the latest manual could appear to solve the problem.
