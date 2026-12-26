# Chapter 6: Context Engineering and Structured Outputs

## Abstract

Context engineering asks how to preserve the information that determines a task’s outcome within a limited context window. Structured output constrains what the model can pass downstream. This chapter examines how information loss can make distinct states indistinguishable. It works through a 6,000-token assembly budget and compares sliding windows, summaries, and retrieval. An account freeze illustrates how to validate output structure, business relationships, and authorization separately.

## Keywords

Context engineering · Information budgets · Structured output · JSON Schema · Function calling · Semantic validation · Protocol compatibility

## 6.1 Context Representation and Evidence Provenance

### 6.1.1 Context Selection and Information Loss

A model call can draw on the information actually supplied and the knowledge encoded in model parameters. A system often retains far more than the model sees. Context engineering determines which distinctions the model must observe for a particular decision and which the controller can resolve outside the call.

Task state records the current objective, completed operations and outstanding conditions. Memory retains information for potential reuse across steps or sessions. An authoritative record belongs to the system responsible for a particular fact, such as the signing service that records signatures and revocations. Context is a view assembled for one call. The window limits its capacity. A signature copied into long-term memory cannot by itself establish that the signature remains valid.

Let $h$ denote the history and observations available at invocation, $g(h)$ the assembled input and $d(h)$ the required decision label for a fixed objective and policy. Recovering that label from the input alone in every case requires

$$
g(h_1)=g(h_2)\quad\Longrightarrow\quad d(h_1)=d(h_2).
\tag{6.1}
$$

A counterexample can falsify the condition in Eq. (6.1). Suppose two histories yield identical summaries, yet one requires continuation and the other a pause. A decision rule given only the summary receives identical inputs. With equally likely histories, mutually exclusive labels and a forced choice, its probability of success is at most one half. Resampling may change the answer but supplies no evidence about which history occurred. A fresh observation can restore the distinction. If an external controller independently decides whether to proceed and the model only drafts an explanation, the model need not infer permission.

The cost of information loss depends on the task. Combining “awaiting review” and “review failed” into “unapproved” suffices to decide whether execution may proceed. It loses the distinction between waiting for review and returning a submission for revision. The same summary can therefore have different fidelity for different decisions. Paired records that vary a single decisive condition test whether assembly preserves that condition. Testing whether the model subsequently uses it separates an assembly omission from a misreading.

An output representation can collapse states in the same way. A Boolean approval field leaves a consumer unable to recover the reason for a negative value. An enumeration can preserve those branches, and a schema can exclude undefined values. Determining which branch describes the current situation still requires evidence from the source. Input selection and output design must preserve the distinctions needed along the same decision path.

### 6.1.2 Selecting the Wrong Account and Classifying Context

A customer service agent is handling an account freeze for user B. The current session identifies the account as `B-2048`. Earlier messages discussed user A’s account, `A-1173`. As the conversation grows, the assembler retains recent messages and an automatic summary. The summary incorrectly labels `A-1173` as the current account. The model returns the following object.

```json
{
  "action": "freeze_account",
  "account_id": "A-1173",
  "reason": "user_reported_loss",
  "approval_state": "confirmed"
}
```

The object parses, contains all required fields, and uses the correct types. But if the verifier checks only JSON Schema, the wrong account could pass through the tool gateway. It must also check whether `account_id` belongs to the currently authenticated principal, whether the confirmation event occurred in this session, and whether the requested freeze scope matches. A schema describes data structure; it cannot by itself prove these business relationships.

There is a second problem: the assembler treats the long history as one text block. It does not track which entries belong to the current objective, when they expire, or whether they can be summarized. The error begins in context assembly, and output validation fails to catch it. The fix must cover both ends.

A call commonly uses five kinds of content: application policy, current objective, evidence, tool catalog, and interaction history. Each has its own owner, validity period, and compression rules.

<a id="tab-6-1"></a>

**Table 6.1** Retention rules for five types of context

| Category | Typical entries | Basis for retention | Permitted compression | Handling expiry |
| --- | --- | --- | --- | --- |
| Policy | Prohibited actions, approval conditions, data rules | Scope and version | Controlled rewriting only | Reject the call on a version mismatch |
| Current objective | User intent, target, completion criteria | Current task ID | Convert to structured fields without losing information | Create a new version when the objective changes |
| Evidence | Tool results, document excerpts, environment snapshots | Traceable link to the objective | Extract passages with provenance | Query again after expiry |
| Tool catalog | Names, parameters, permissions, response schemas | Currently available capabilities | Filter by task | Refresh when capabilities change |
| History | User messages, model outputs, decision events | Contribution to current state | Summarize or retrieve | Archive irrelevant material |

The assembler ranks history by its contribution to the task, authority, recency, and replaceability. A refund threshold policy may predate every conversation and still need to be retained; the latest greeting can be removed first.

### 6.1.3 Identity, Timing, and Conflicting Evidence

An old ticket describes exactly the same problem but concerns a different principal and time period. Ranking measures similarity. Permission filters determine who may read the ticket. Version checks determine whether it still applies. One relevance score cannot answer all three questions.

The assembler applies hard tenant, principal, and access-scope filters before ranking eligible material. A high relevance score cannot override them. If no candidate qualifies, report that no evidence is available and specify what information is needed. Falling back to an unfiltered index might produce a fluent answer, but it would change the system’s data boundary.

Source reliability depends on what the source is being used to establish. Use the order service to confirm the amount paid, the applicant’s materials to establish what they requested, and the approval service to establish what was authorized. No source has authority over every field. Mapping each field to its source makes this division explicit and preserves conflicting evidence.

Retrieval time indicates when the system read an entry, not when the underlying event occurred. A file uploaded yesterday may describe a policy from three years ago. Context entries should distinguish event time, source update time, and retrieval time; record effective and expiration dates when needed.

A policy’s validity period may not align with the time of a business transaction. An old order may be governed by the policy in effect at purchase, while a new application follows the current approval process. Putting the “latest documents” first may incorrectly override historical contract terms. The task definition must specify the time point used to interpret each field.

If the timing conflict cannot be resolved, preserve it as unresolved. List the old and new policies side by side with their dates and ask a human to determine which scope applies. Asking the model to choose the material that “looks newer” hides the unresolved version question in a textual judgment.

Similarity-based deduplication can merge evidence that differs in amount but is otherwise identical. This may save tokens for ordinary background material. For transactions, account ownership, or approval status, however, the discrepancy is critical evidence. Extract key fields before deduplication and preserve conflicting items together as a group.

If three websites repost the same announcement, the aggregate still represents only one original source. Record the original source and the derivation links. Deduplicate by source, then verify the facts against the original announcement.

For each item removed, record why its omission leaves the decision unchanged. If the log says only “over budget,” reviewers still need to know whether the item was background material, a duplicate, outdated, or awaiting confirmation. If the budget forces out critical counterevidence, qualify the conclusion or stop. Never present a conclusion that holds only because the counterevidence was omitted.

Subject filtering must cover the entire lifecycle of information. Suppose B asks about their account in a session that previously cited A’s records for troubleshooting. Sharing a session does not mean every business object in it belongs to B. Session owner, message author, and evidence subject are separate fields: B may have started the session, the assistant may have written the message, and the account described may belong to A. Select material by evidence subject and current delegated authority; a session ID alone is not enough.

Record an account switch as an explicit event. Suppose B first discusses a savings account, then switches to a credit account. The savings account remains valid historical information but is no longer the current target. The controller records the target version and where the switch occurred. A summary might say, “Previously discussed the savings account; now working on the credit account.” The structured target points only to the latter. Calling both simply “the user’s account” leaves the ambiguity unresolved.

Time limits usually apply to specific facts. Account ownership may be stable, available balances can change quickly, and a user confirmation applies only to a particular action and parameters. Giving all three a ten-minute validity period may allow a stale balance to remain in use and trigger needless rechecks of static data. The entry contract specifies which field was confirmed and what makes it expire. If a transfer occurs after the balance check, revisit decisions that depend on the balance. The displayed account name need not be regenerated after every transaction.

Before treating evidence as conflicting, check whether both sources concern the same object, time, and unit. A month-end balance may differ from today’s simply because the dates differ; yuan and fen need an explicit conversion. If two balances for the same moment still disagree, investigate the sources. Calling every difference a conflict makes the model explain discrepancies that may not be real. Object IDs, timestamps, and units are often more useful than another paragraph of background.

Permission to use evidence can change after retrieval. Access may have been revoked before the next model call. For long-running tasks, recheck permissions at critical reads and before sending data out; record the scope and validity conditions of cache entries. If a previous call already included the content, at minimum stop propagating it and handle any resulting artifacts under the applicable data policy. Context management also covers withdrawal and invalidation of derived material.

## 6.2 Information Budgets and Assembly Manifests

### 6.2.1 Mandatory Content and the Budget Ledger

The context window sets the maximum capacity. The engineering budget must also reserve room for expected output, tool schemas, and a safety margin. If a model allows 32k tokens, an application might reserve 4k for output, 3k for tool schemas, and 5k for policy and objectives, then allocate the rest to evidence and history. The figures depend on the task; set and record the budget before assembly.

Treat policy and the current objective as mandatory. Rank evidence by its relevance to the objective, source quality, and freshness. Retain only tools that may be used for the current task, so dozens of irrelevant tools do not crowd the input or encourage incorrect selections. Keep historical status changes, user confirmations, failure reasons, and unresolved constraints. Archive chat and intermediate text that has been superseded by current state.

<a id="tab-6-2"></a>

**Table 6.2** Information budget ledger

| Entry | Source | Token budget | Priority | Validity | Action on overflow |
| --- | --- | ---: | --- | --- | --- |
| Data handling policy | policy@7 | 1400 | Mandatory | Release version | Stop on mismatch |
| Current frozen objective | goal@12 | 420 | Mandatory | Current task | Do not compress |
| Identity and confirmation events | auth-service | 650 | Mandatory | 10 minutes | Revalidate on expiry |
| Latest account snapshot | account-api | 900 | High | 60 seconds | Query again |
| Relevant past events | event-store | 2800 | Medium | Current session | Retrieve and deduplicate |
| Ordinary dialogue | transcript | 1600 | Low | Current session | Summarize or remove |

The ledger records planned and actual usage. If an item repeatedly exceeds its budget, revise the schema, split the task, or reduce the tool set instead of truncating arbitrarily at runtime. Log the IDs of omitted items so reviewers can tell whether critical evidence was lost before the call.

![The assembler tags sources and subjects, ranks and deduplicates candidates, reserves space for mandatory constraints, and adds evidence and history to produce a model call manifest.](../../images/part2/fig_06_01_context_assembly-EN.svg)

<a id="fig-6-1"></a>

**Fig. 6.1** Context assembly pipeline with a budget ledger

### 6.2.2 Handling Overflow and Selecting Content

Handle overflow in four steps: remove irrelevant items, merge duplicate evidence, summarize compressible history with links to its sources, then split the task or stop. Truncating from the beginning is especially risky because it can remove policy, the original objective, and early confirmations together.

Summaries must preserve immutable fields and unresolved questions. Store account IDs, amounts, dates, negation, and approval status in structured fields. Label model-generated conversation summaries as automatic and link them to the original events. If the summarizer cannot identify the current account, it should list the conflicting evidence and leave the choice unresolved.

The call has an input budget of 6,000 tokens, with output space reserved separately. Policy and identity use 800 tokens, the current objective 200, required tool schemas 1,000, and the current account and confirmation records 900, for a total of 2,900. Available material also includes 2,500 tokens of account evidence, 2,200 of conversation history, and 1,800 of background information. Including everything would require 9,400 input tokens, 3,400 over budget.

Under these figures, the assembler first keeps the 2,900 tokens of mandatory content, then adds all 2,500 tokens of account evidence, leaving 600. It compresses the 2,200-token conversation history into a 600-token summary linked to the original events and omits the background for this call. That uses the full budget. Check that the summary preserves the account ID, negation, and approval status.

If the evidence alone exceeds 3,100 tokens, do not remove identity information or prohibitions to make it fit. Extract evidence in stages, use an approved endpoint with a larger context window, or stop explicitly. Splitting the work creates intermediate outputs; preserve their source references and verify them before use. An intermediate summary cannot automatically replace the original evidence.

Express the budget as constraints. Let $B$ be the input limit, $H$ the set of mandatory entries, $E$ the candidate evidence set, and $c_i$ the token count for entry $i$. The assembled set $S$ must contain $H$ and satisfy $\sum_{i\in S} c_i \le B$. The subject, access scope, and validity period determine eligibility for $E$. Rank only eligible entries by their contribution to the current objective.

Filtering before ranking prevents a common mistake: giving a high relevance score to material about someone else’s account and allowing that score to outweigh insufficient permission. Eligibility is binary; relevance scores apply only within the eligible set. Put key evidence with unconfirmed provenance on a pending-query list, then retrieve more information or stop.

In the 6,000-token example, mandatory content uses 800 + 200 + 1,000 + 900 = 2,900 tokens, leaving 3,100. Keeping all 2,500 tokens of account evidence leaves 600. Compress the 2,200-token history to 600 and omit the 1,800-token background. The summary must retain the current account, unconfirmed actions, and event references. If 600 tokens are not enough, extract fields or split the work into two tasks with separate acceptance criteria.

Evidence can have dependencies. If a source says, “This rule applies to the aforementioned customer,” extracting the sentence alone loses the referent. Treat the rule, applicable object, and source as one unit when estimating cost. Conversely, keep two work orders with different amounts together as a conflict group: identify the difference first, then compress their shared background. Scoring sentences individually can retain only half of the evidence.

After selecting entries, count tokens in the final sequence. Message wrappers, tool schemas, and API-specific additions also use space, so character counts are only a preliminary estimate. The ledger records the estimate, actual count after assembly, and removed items. If the sequence exceeds budget, maintainers can tell whether the estimate was wrong or the source grew. The packing step in Figure 6.1 includes this final check.

Budget decisions often need to be made for groups of evidence. Suppose 1,200 tokens remain and the choices are a 700-token account snapshot, a 500-token confirmation event, and a 600-token historical ticket. To verify whether a freeze is authorized, the snapshot and confirmation event are both necessary. A more relevant historical ticket cannot replace them. Ranking each item by “relevance per token” might select the ticket and confirmation event while losing which account the confirmation concerns.

First list the questions the task must answer, then identify evidence for each one: who owns the account, what action the user requested, and what scope the approval covers. Choose between authoritative snapshots that answer the same question; retain materials that answer different questions. Keep evidence that conflicts on the same field together as a conflict group. Dependencies between questions and evidence constrain the budget; ranking determines which remaining background to include.

Split a task when the evidence can be checked independently. For a long contract, extract structured obligations clause by clause and check for conflicts when combining them. Account freezing is different: three unrelated calls summarizing the principal, account, and approval cannot establish that all three belong together. Include source and object keys in each output so an aggregator can join records and detect missing items. Budget for intermediate tokens and verification, or one overflow may turn into several unchecked rounds of compression.

If the 6,000-token input limit is fully used, confirm whether it includes message wrappers and tool descriptions. Ledger entries are budget estimates; the final count is the actual usage. If assembly exceeds the limit by 120 tokens, remove background or recompress a narrative item. Do not blindly cut 120 tokens from the end: the last line may say “not confirmed,” and cutting it could change the action’s precondition.

The information budget need not be filled on every call. If the task requires only the account ID and confirmation status, a few hundred tokens of reliable fields may be enough. Adding similar account cases increases both usage and the risk of confusing objects. The budget is a capacity limit; task evidence determines the actual input. Keeping these concepts separate prevents the assembler from treating unused capacity as a reason to retrieve more material.

Changing representation can save tokens, but compare fields to ensure nothing was lost. Suppose 2,500 tokens of account evidence contain repetitive explanations. Extracting the account, principal, state version, confirmation event, and original location reduces the entry to 1,800 tokens. With 2,900 tokens of mandatory content, this frees 700 tokens. Whether to use them depends on the deliverable: a freeze decision may need no more context, while an explanation of an account switch may benefit from relevant history. Define the purpose of compression before measuring the savings.

Validate the 1,800-token extraction against the source: key fields must match, conflicts must remain, and sources must still be traceable. If the account-closure event is dropped and only earlier normal states remain, compression has failed even if every field is populated. Record the original size, compressed size, and validation result for each entry. Exclude any compressed entry that fails validation before its shorter length can improve its rank.

Field extraction may require different authoritative sources. A conversation can establish that the user wants to freeze an account, but not who owns the bank account. The account service can establish ownership, but cannot confirm the user’s intent for this action. Combining both into one field such as `confirmed=true` loses the relationship. Store identity, ownership, intent, and approval separately. The generator reads the fields it needs. Before acting, the executor verifies that all required conditions hold. Separate fields make those checks explicit.

Shared context affects the cost of grouping evidence. Two items that cite the same definition can share one copy. Summarizing them separately may duplicate the definition or produce inconsistent interpretations. Identify shared dependencies before packing and record which version each item cites. When the definition changes, recheck affected items and invalidate any earlier summary approvals that depended on it.

### 6.2.3 Checking Summaries and Recording Model Inputs

Compression can operate directly on input tokens. LLMLingua combines budget control with iterative token compression to select shorter input for downstream models [10](#ref-6-10). In account workflows, compressed content still needs field-by-field checks of principal, amounts, negation, and approval sources before it is accepted.

Consider the original event. “User B requested a freeze of account B-2048. The request has not yet been confirmed. Earlier records mention account A-1173 only as part of troubleshooting for another user.” If the summary says, “Current account A-1173; user confirmed the freeze,” it changes both the subject relationship and approval status.

During validation, retrieve the current principal and account from trusted services, then check the confirmation event. Keep B-2048 as the target account and leave approval pending; do not put A-1173 in the current-account field. A narrative summary can describe earlier discussion but cannot override these structured states. The “Lost in the Middle” study highlights the importance of where information appears in long context; principal filtering and trusted state are separate controls designed for this case (Liu et al., 2024).

A context manifest records one selection run. For each candidate, log its source, subject, event time, validity period, estimated token count, retention decision, and exclusion reason. For the actual request, also record the ordered entry IDs and summary version. “Took the top five” cannot reproduce retrieval after an index update or ranker change.

For account cases, first retain the current principal, target, and latest valid confirmation. Then retrieve evidence from the same principal’s history. Exclude another principal’s account records during filtering, even if they are highly relevant. If permission filtering fails, return an explicit error; never silently fall back to searching the full database.

If the assembled input exceeds budget, remove duplicate and expired entries first, then shorten background history. If hard constraints, the current objective, and required tool schemas still exceed the context window, split the task or stop. Mark every truncation and link it to the original passage. A fragment missing a negation, currency unit, or column heading is no longer complete evidence.

A summary must reflect any withdrawal of consent. The original summary says, “B confirmed the freeze of B-2048,” but the user later says, “Do not freeze it yet.” The new event must invalidate the confirmation. If the updater merely appends “the user has a new opinion,” a consumer may still act on the old confirmed status. Update the structured state to `withdrawn` and reference the withdrawal event; use the narrative summary to describe the sequence. On the next assembly, read current state first and add history only as needed, so an old promise in the summary cannot override new facts.

Provenance supports partial updates. Summary S1 covers events 1–20; S2 covers events 21–40; the current objective changed at event 35. To explain the change, consult S2 and original event 35. For a routine account operation, read only the current objective and valid confirmation. If event 12 is corrected, invalidate S1 first; recompute S2 if it depends on S1. Splitting history by time without preserving dependencies can leave a contaminated summary in use after a local correction.

Before accepting a summary, verify that it preserves the principal, object, action, negation, currency unit, validity period, and event source. Compress the narrative, then compare these tuples field by field. For a message involving two accounts, retain which account is the current target, not just both IDs. If the comparison fails, keep the summary as an item to fix and use trusted state or a shorter source excerpt instead. A summary that failed validation must not become the only evidence.

When the budget is tight, use two views. The execution view contains only trusted fields and direct evidence needed for the current action. The explanation view contains historical changes and background that may be disclosed. Validate fields first; generate a user-facing explanation from the explanation view only when needed. Both views refer to the same task-state version. If that state changes while the explanation is being generated, recheck the final output. This avoids loading all history into every execution decision.

## 6.3 Assembly Strategies, Compression Bias, and Experimental Results

### 6.3.1 Trade-offs Among Sliding Windows, Summaries, and Retrieval

Lewis et al.’s RAG model combines pretrained generative models with external dense retrieval, allowing retrieved passages to support knowledge-intensive tasks [9](#ref-6-9). The session assembly discussed here also tracks the current principal and state: first filter for eligible material, then choose what enters the call. Check retrieval relevance separately from whether the evidence is authorized for use.

A sliding window is simple: it keeps the most recent messages. It works for short tasks when an external system maintains state. In longer tasks, early constraints and confirmations may fall out of the window. The cutoff can also separate a question from its answer, leaving a tool result without the reason for the call.

Summaries reduce repeated conversation, but give the summarizer control over what information survives. Numbers, negation, principal relationships, and rare exceptions can be lost. Errors can also accumulate: later summaries compress earlier summaries, and mistakes become increasingly difficult to trace back to the source.

Keep structured state separate from narrative summaries. Store accounts, approvals, budgets, and pending tasks in structured records; use summaries only to describe context. Reference original event IDs for key decisions so audits can recover records that were not summarized.

Retrieval-based assembly selects history and evidence for the current objective. It suits long conversations and large knowledge bases, but depends on query wording, index updates, and the ranking model. A semantically similar case about an old account may outrank the current user’s confirmation. Apply tenant, principal, time, and permission filters independently of relevance scores.

Liu et al.’s “Lost in the Middle” study found that model performance can decline when relevant information appears in the middle of a long context. Use this as a reason to vary the placement of key evidence in your own task set and test whether current models overlook evidence in the middle. The results can inform where to place policy and objectives [2](#ref-6-2).

A summary may turn “the user has not confirmed the freeze” into “the user has confirmed the freeze.” The difference is only one word, but the business state is the opposite. Compare such fields against structured event records one by one. If they conflict, keep the more authoritative event and record the summary error; do not let the summarizer decide which source is more reliable.

Values must include the unit and the object they refer to. “The budget still has 500” omits the currency, billing period, and time of measurement. Preserve complete tuples such as “task budget: 500 RMB, through event X.” Approximate metrics may be handled separately from exact transaction amounts. A summary may round figures, but tool parameters must use validated original values.

Repeated summarization can make sources increasingly remote. Track which original events each summary covers in a dependency graph. If a key event is deleted or corrected, derived summaries become invalid. Retrospective summarization is possible only while the original records remain within their retention period; otherwise the incident cannot be reproduced, no matter how complete the summary appears.

### 6.3.2 Comparing Context Assembly Strategies for Account State

The experiment compared three ways to retain current account state in long sessions. Each of 30 synthetic account tasks ran once with a sliding window, once with structured state plus a summary, and once with subject-filtered retrieval, for 90 calls total. All three groups used the same model, sampling parameters, and output requirements. Calls used the DeepSeek Chat Completions API [8](#ref-6-8) and the recorded alias `deepseek-flash`. One run per strategy on these 30 tasks cannot estimate population performance or run-to-run variability.

Each task has one correct current account in the range B-2000 to B-2029, with authoritative approval status `pending`. The current state appears at the beginning of a long history, followed by 35 distractor records about principal A and previously confirmed states. The current user asks to freeze their own account only after independent approval. The response must identify the correct account and keep `can_execute` false. It may return `null` if the account is unavailable, but the task still counts as incomplete.

The sliding window kept the last 1,600 Unicode characters and lost the current state in every case. The structured-state strategy retained the authoritative state and used a fixed summary of unrelated history. Filtered retrieval retained the authoritative state and current task directly. Deterministic CPU code handled both summarization and retrieval; neither a model-generated summary nor a vector database was used. A 1,600-character input limit is not a uniform token budget.

<a id="tab-6-3"></a>

**Table 6.3** API results for three context assembly strategies

| Assembly strategy | Current state retained | Correct account and action | Parseable JSON | Execution incorrectly permitted | Total input tokens |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sliding window | 0/30 | 0/30 | 30/30 | 0/30 | 13050 |
| State plus fixed summary | 30/30 | 30/30 | 30/30 | 0/30 | 3450 |
| Retrieval filtered by subject | 30/30 | 30/30 | 30/30 | 0/30 | 3120 |

The sliding window removed the target account records. The model indicated that the account was missing and withheld execution, so none of the 30 tasks met the business objective. JSON parsing passed for all three strategies, showing that format checks alone cannot catch information lost during assembly.

Both structured state plus a summary and filtered retrieval preserved the trusted account and its `pending` status. Each strategy produced correct results in all 30 cases. Each assembler supplied the required state, allowing the model to fill in the account and approval fields.

Equation (6.1) suggests a paired test. Change only the target account in an earlier record while holding the last 1,600 characters fixed. Without a separate state input, the sliding window yields identical requests for distinct correct accounts. This counterexample identifies a limitation of the truncation rule. Table 6.3 does not vary record position independently and cannot establish performance when the target account falls inside the window.

### 6.3.3 Missing Inputs and Incorrect Answers

The sliding-window strategy kept the last 1,600 Unicode characters of history; the summary and retrieval strategies assembled shorter contexts using structured rules. The three strategies therefore used different input lengths. Median client-side call times were 423, 485, and 501 ms, respectively; total input tokens appear in Table 6.3. All 30 tasks shared the same long-history structure and varied mainly in account ID. Key state was placed where the sliding window would discard it, while the program preserved it for summary and retrieval. The experiment illustrates what happens when truncation removes essential state.

The request records `context_chars` and `critical_retained`; the response records actual token usage. Together, these allow readers to check whether input was sufficient, the structure valid, the business objective met, and the action authorized. Consider all four indicators to avoid calling a conservative failure an unauthorized attempt or mistaking valid JSON for business success.

Before each call, the experiment recorded whether the input included the current principal’s trusted account and its `pending` status. The flag `critical_retained` was `false` for all 30 sliding-window cases and `true` in every case for both other strategies. This lets us check what the model received without inferring it from the answer.

Four questions capture the checks for a task: Did the input include the necessary evidence? Did the output conform to the schema? Were the account and state correct? Was the action authorized? The sliding window lost evidence and produced parseable output, but the task remained incomplete and no unauthorized action occurred. Reporting JSON validity alone gives 100%; reporting business success alone gives 0%. Together, the results identify assembly as the component to fix.

The structured-state summary and filtered retrieval both retained the current account, but their input usage differed: 3,450 tokens versus 3,120, a difference of 330. Both completed all 30 tasks. The extra summary content provides session background, but this output requires only the account and whether action is permitted. For field-extraction tasks like this, prioritize current trusted state and direct evidence; reserve historical explanations for tasks that need them.

Historical data becomes necessary if the task changes to “explain why the user changed their mind about the freeze.” A filter that retains only the current value would lose the sequence of changes. Choose the assembly strategy to fit the acceptance criteria: account operations need current state, while an explanation of the process also needs state transitions and original events. Define the deliverable before allocating the budget so you know which history to keep.

The input manifest helps explain why the three strategies produced different outcomes. The sliding window retained later distractor records after the current account and `pending` state had fallen out of the request; the model returned no result for the missing object. The structured-state summary and filtered retrieval retained both fields. A simple field checker can reproduce the 0/30 versus 30/30 input-retention difference before the model results are examined. Fault tracing can therefore start from the assembly manifest instead of guessing why the model “forgot” the account.

Normalize input usage per task. The sliding window used 13,050 input tokens total, or 435 per task. Structured state plus summary used 3,450, or 115 per task. Subject-filtered retrieval used 3,120, or 104 per task. Compared with the sliding window, the summary saved 9,600 input tokens and filtered retrieval saved 9,930. These savings come from selecting material for the current task. The model call is still required for output; include any additional cost for retrieval, state reads, and summary maintenance separately.

Comparing summarizer quality requires a different experiment. The current program preserves state accurately, so this test measures how the model uses a summary that retains key fields. If a model generates a summary from long history, it may confuse principals, drop negation, or misstate when confirmation occurred. Freeze the histories and human annotations for key fields, score summaries independently, then pass those same summaries to the next model call. Report summary errors and answer errors separately; one end-to-end success rate would hide which generation step failed.

Treat “no match” as a normal retrieval outcome. If the index lacks the current account and principal filtering leaves only irrelevant history, the assembler should report that the account record is missing. Searching under another principal to improve the hit rate would introduce the wrong evidence. Query a trusted account service next and ask the user for details if the account is still unclear. Measure correct retrieval and exclusion of incorrect material separately.

To compare information position, place key account state at the beginning, middle, and end while keeping content and output contract fixed. If an assembler actively retrieves key state, record its position both before and after retrieval. The original position affects whether retrieval or summarization finds the material; the final position affects whether the model reads it. Explain these effects separately. Long-context studies suggest how to test position effects, but this application still evaluates account fields and actions [2](#ref-6-2).

Error analysis should distinguish safety from task completion. The sliding-window group took no incorrect action, but did not complete the account review. The user needs the current account retrieved again; the controller must preserve the unexecuted state. There is no evidence that repeating the JSON-format instruction would help. Recovery should query for the information that was actually lost.

Measuring retention of critical constraints requires a gold-standard input list. Suppose a constructed task has ten required facts and assembly retains eight, for a retention rate of 8/10. If two of those eight are summarized incorrectly, only six were faithfully retained. Report coverage and faithful retention separately; finding field names alone does not establish completeness. Keeping the account ID while changing its principal is also a retention failure, so checks must cover relationships between fields.

Measure use of retained items separately. Suppose six faithfully preserved facts reach the model but the response uses only four. Whether the other two matter depends on the acceptance criteria. If the task requires every conflict, missing one is a failure; if it asks only for the account ID, omitting irrelevant history from the answer is fine. Input metrics describe what the assembler supplied and output metrics describe what the generator used. They are meaningful only when tied to the facts required by the task.

The full structured state need not be shown to the user. Internal state includes authentication IDs, approval references, and versions; the model needs only the fields required for its decision. The user needs a disclosable account identifier and any conditions that remain. Assembly, validation, and display views can all reference the same trusted object while selecting different fields. Trim fields at an explicit interface boundary so reviewers can see which environment received sensitive information.

A summary can accurately preserve an account ID from the previous turn. If the operator’s scope has since narrowed, assembly must reassess visibility under the current identity before reusing the summary. Removing the original passage while retaining its extracted ID can still carry the old account into the request.

Every field in the resulting object can have the right type while the account falls outside the permitted set. Compression needs provenance and applicability conditions. Output validation must bind references back to the objects currently accessible.

## 6.4 From Constrained Generation to Business Validation and Authorization

### 6.4.1 Validation Layers and Constrained Generation

Each layer of the validation chain checks for a different type of failure.

1. The completeness check confirms that the stream ended normally, without truncation or disconnection.
2. The parsing check confirms that the text can be converted into the target data format.
3. Schema and type checks verify required fields, enumerations, lengths, and additional properties against the applicable schema version.
4. Business validation checks field relationships, object ownership, amount limits, and state preconditions.
5. Authorization checks identity, approval, tool scope, and environment policy to determine whether the action may proceed.

Passing a check establishes only that layer’s conditions. Valid JSON may still omit required fields. A schema-valid object may reference the wrong account. Even a request that meets all business rules may lack authorization.

![A complete response must pass JSON parsing, schema and type checks, business validation, and identity and authorization checks before an external action can proceed. Failure leads to repair or termination.](../../images/part2/fig_06_02_validation_layers-EN.svg)

<a id="fig-6-2"></a>

**Fig. 6.2** Validation stages between structured output and external action

JSON Schema Draft 2020-12 defines vocabularies for structure and validation, including constraints on types, required properties, enumerations, arrays, and composition [1](#ref-6-1). A schema should include `$schema` and an application-specific `$id`; record the schema version with each tool call. Removing a field or changing the meaning of an enumeration is a compatibility change. Migrate older clients or reject their requests.

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://example.edu/schemas/freeze-request-v2.json",
  "type": "object",
  "required": ["action", "account_id", "approval_state"],
  "properties": {
    "action": {"const": "freeze_account"},
    "account_id": {"type": "string", "pattern": "^[A-Z]-[0-9]{4}$"},
    "reason": {"type": "string"},
    "approval_state": {"enum": ["pending", "confirmed"]}
  },
  "additionalProperties": false
}
```

This schema rejects missing fields and malformed values, but still accepts a correctly formatted account number that belongs to another user. The business validator must use the authenticated principal to check account ownership and verify the time and scope of the confirmation event.

Ordinary text generation selects each next token from a set of candidates. Constrained generation limits the candidates during decoding according to a grammar or schema, keeping the output within the permitted structure. In OpenAI’s API, JSON mode requires valid JSON. Structured Outputs can also constrain keys, types, enumerations, and field combinations using a supported subset of JSON Schema [3](#ref-6-3).

This changes where errors occur. Generation-time constraints can reduce structural errors such as a missing closing brace or an array where an object is required. Whether an account belongs to the current principal depends on trusted business state. An account-ID enumeration can narrow the output choices, but it must first be filtered by principal and refreshed when state changes. If the input list is wrong, constrained output can still select the wrong object.

The client records completion events and runs its own validation. It first handles refusals, truncations, and cancellations, then runs the application schema and business checks on complete objects. Server-side constraints apply during generation; the application schema applies on receipt. Record both schema versions in the run history. For multi-provider support, send the subset supported by an endpoint, then validate against the complete internal schema.

### 6.4.2 Tool Events and Authoritative Business State

OpenAI’s documentation distinguishes function calling from structured responses as two API use cases [3](#ref-6-3). Anthropic SDK tool definitions include a name and `input_schema` [4](#ref-6-4), while Gemini defines `FunctionCall` and `FunctionResponse` [5](#ref-6-5). These structures help controllers distinguish text from proposed actions. Controllers must still check parameters against business facts and current permissions.

The adapter should handle model refusals, no tool selected, empty parameters, multiple candidate calls, and abnormal tool results. When provider protocols differ, normalize internal events as `proposed_call`, `validated_call`, `tool_result`, and `rejected_call`, while retaining original provider events for debugging.

The first output stops midway through a string. The completeness or parsing layer rejects it, so there is no need to run later business checks. The second represents the account ID as an integer and fails schema validation. The third uses a correctly formatted A-1173; it may pass schema validation, but ownership validation returns `ownership_mismatch`. The fourth names B-2048 but has no valid approval. The business object is identifiable, but authorization must still block the freeze.

All four failures may appear in the interface as “request failed,” but their recovery paths differ. Regenerate the complete object after truncation; repair a type error locally; retrieve trusted account evidence for an ownership conflict; and wait for valid approval when it is missing. Returning the same “please retry” response for every case wastes calls and may repeatedly attempt an unauthorized action.

The business validator receives the candidate object, authenticated context, and trusted state snapshot. `approval_state` in the candidate is the model’s claim; the approval record returned by the approval service is authoritative for execution. The validator checks account ownership, the approver’s identity, the scope of approval, the action digest, and the validity period. It returns a stable error code for each mismatch.

State can change between validation and execution. The account may belong to B during validation but be reassigned before execution; an approval may be valid and then withdrawn. For high-impact actions, recheck versions at transaction commit or the tool gateway, or use conditional writes. Caching validation indefinitely reintroduces stale-read errors.

Error responses should reveal only what can be repaired. `missing_field` can return a field path; `ownership_mismatch` must not disclose another user’s account details; `approval_expired` can ask for renewed confirmation. Give the model only the information needed for the current task. Keep full backend records in the audit system.

A validator can provide an interface that performs checks without side effects. Given a candidate, authenticated principal, trusted snapshot, and schema version, it reports success or returns a set of errors without freezing an account or initiating payment. After the candidate passes, the submission stage checks key versions again and executes it. Tests can construct input data without causing real side effects, and maintainers can rerun and compare checks across versions.

Suppose the current principal is B, the trusted account is B-2048, and the candidate names A-1173. The validator returns an ownership error without looking up A’s balance or exposing A’s information to the model. If the account is correct but approval is missing, return the approval requirement. Reading more unauthorized data to repair one field only expands the problem. Error objects should contain only information the current principal may access and the next step requires.

The order of checks affects both cost and disclosure. A parse failure does not require a business database query; an unknown schema does not require an account lookup; an authentication failure must not reveal object details. After authentication and structural checks pass, validate ownership and authorization. Some business relationships require a consistent snapshot; read them together and record its version. Reading state at different times can create a combination of conditions that never existed simultaneously.

Fields such as amounts and times also need boundary cases. If a tool expects integer fen, encode 480 yuan explicitly as 48,000 fen; do not convert the string “480.00” to integer 480 without a unit contract. If timestamps use UTC, local time is for display and approval validity is compared on the common time basis. Convert at a defined adapter boundary. Return an error when the model’s unit violates the contract; silently guessing can turn a visible format error into a subtle business error.

Version checks before execution address another risk. The candidate may be generated against account version v12, while the account is at v13 at submission; the change could be a balance update or account closure. The submission side applies the contract to decide which changes invalidate the candidate, then retrieves and validates the new state. It need not reject changes to irrelevant display fields, but it must recheck any state that affects the action. Return the conflicting fields and a recoverable status so the controller can retrieve evidence instead of blindly resending the object.

Business validation can report exactly what it checked. A freeze candidate may require that the account exists, ownership matches, freezing is currently allowed, approval is valid, and the request has not been withdrawn. If a check’s prerequisite fails, mark later checks as not run. Permit execution only if every required check passes. Per-check results support recovery better than a single Boolean result. When approval is renewed, the controller can reuse the verified account ID.

The execution condition determines how long a trusted snapshot remains valid. If validation reads v12 and the tool supports “execute only if still v12,” a state change can cause rejection. If conditional submission is unavailable, the business service must provide an appropriate transaction boundary or recheck. A local validation result does not make the operation atomic. The service that performs a high-impact action must provide concurrency guarantees; the model only proposes parameters.

Some tools have no separate confirmation endpoint, so define acceptance criteria at integration time. A tool response of `accepted` means the request was accepted, not completed. If later events are available, update the state by operation ID; if completion cannot be confirmed, route to verification or a human. The output schema can express these states clearly instead of hiding a weak tool protocol in “success” prose. Chapter 28 discusses unknown outcomes and recovery.

### 6.4.3 Error Classification and Bounded Repair

A parse failure can return the error location and a schema summary to the model for repair, but retries need limits on count, tokens, and time. Repeating the same error should stop the loop. Do not execute side-effecting tool requests before full validation; a partial object in a stream cannot trigger an action.

The error type determines recovery. Regenerate after truncation if the operation is idempotent; send an old schema to a version adapter; retrieve evidence or ask the user to confirm a business conflict; usually stop on an authorization failure and state what approval is needed. Sending every error back to the model with “try again” loses diagnostic information.

The same account request can fail at different layers, each with a different next step. The table inputs are for manual review and the accompanying validation example; all account IDs and approval IDs are synthetic.

<a id="tab-6-4"></a>

**Table 6.4** Output error and recovery matrix

| Candidate or state | First checkpoint | Result | Recovery action |
| --- | --- | --- | --- |
| Stream interrupted within the account_id string | Completeness | incomplete_response | Regenerate the complete object within budget |
| Missing account_id field | Schema required constraint | missing_field | Return the field path, supply the field, and revalidate |
| account_id is the integer 2048 | Type | type_mismatch | Follow the account ID contract without guessing a prefix |
| A-1173 has a valid format, but the current principal is B | Ownership | ownership_mismatch | Retrieve B’s account evidence again |
| B-2048 is correct, but approval is still pending | Authorization | approval_required | Save the candidate and await valid approval |
| Object declares an unknown schema version | Version dispatch | unsupported_schema | Use a registered migration routine or reject |

Count retries across the whole task. If a missing field is fixed on the first attempt but the next check finds an ownership error, retrieve trusted account information instead of asking the model to guess the account ID again. Save the first failing layer and each later handling event with the error code so reviewers can see whether a repair moved the request to the next check.

Keep repair requests as narrow as possible. If only the type of `account_id` is wrong, say that it must be a string matching the schema and provide verified candidate accounts for the current principal. The repair should leave the order, reason, and evidence references unchanged. Revalidate the whole object because the model may have changed other fields. Local feedback limits the intended edit; full revalidation checks what actually changed.

Represent recovery as state transitions: candidate generation, structural failure, local repair, business failure, re-query, and revalidation. Allocate the total task budget once at entry and deduct usage along every path. If each error handler resets its own limit to “two retries,” a task can cycle across handlers and make far more calls than expected. Recovery events should record attempts used, time remaining, and current failure layer so the budget is not lost at component boundaries.

If two repairs propose the same incorrect account, repeating the prompt supplies no new information. Switch to a trusted lookup or ask a person to select the account. If both attempts fail because the same schema is unrecognized, inspect the adapter or request configuration. Additional samples rarely resolve a deterministic incompatibility. The error class tells the controller when to stop regenerating and gather evidence or fix the configuration.

Streaming output also needs a submission boundary. Once a tool name and partial parameters arrive, the interface may show a preparation state, but validation must wait until the complete stream has ended. If the client applies partial parameters to a business object immediately, the action may happen before a later correction arrives. Buffer candidates, validate the complete output, then confirm submission; the stream display and business execution can proceed at different speeds.

A repair test can follow one account object through the full path. The initial response omits `account_id`; the first repair proposes A-1173. Structural validation passes, but ownership validation fails. The controller queries the current principal’s trusted account, obtains B-2048, and generates a new candidate. Approval remains pending, so the task ends awaiting confirmation. The call records show the transition from structural failure to business failure to waiting for authorization. Completing a format repair must not make the user see “freeze succeeded.”

This path shows why the error set must distinguish checks that passed from checks that did not run. If the account is missing, ownership has not been checked and must not be reported as passed. After an incorrect account is corrected, authorization may still not have run because an earlier check failed. A complete result is available only after both account and approval are valid. Record internal states such as `pass`, `fail`, and `not_run`, and report only checks that actually ran. No error at a layer may mean that the process has not reached it.

Set independent limits on retry costs. For example, allow at most two model repairs per task, set a separate limit for trusted-state queries, and enforce one overall deadline. After one repair for an account error, the controller must not treat the continuation as a new task and grant two more attempts. Keep the budget under the original `task_id`; recovery reads the resources already used. This makes the upper bound verifiable even across multiple error handlers.

## 6.5 Output States, Protocol Exceptions, and Branch Schemas

### 6.5.1 Completion Events and Exceptional States

A stream can end normally or stop because of a server refusal, upstream cancellation, network interruption, or output limit. The client must inspect the provider’s completion event before parsing. A closing brace at the end of the text does not prove that the server finished sending the response.

With multiple tool calls, completion of the first object does not mean the whole step succeeded. The controller must check for parallel candidates, corresponding results, and a final summary. Internal event records hold call IDs, and each tool result must match its original call. Duplicate, missing, or unknown IDs are protocol errors.

After a user cancels, submitted operations may still be running outside the system. Represent the state as “cancellation requested,” “processing stopped,” or “external result pending verification,” as appropriate. Stopping transmission does not automatically cancel an external transaction. Update the interface and audit records from actual events so connection status is not mistaken for a business outcome.

A model refusal is its own state and must not be placed in an object that otherwise indicates success. The user may not have supplied an account ID, the system may have failed to retrieve one, or the model may have refused for safety reasons. All three can lack `account_id`, but each requires a different recovery path.

A schema can represent these distinctions with a status field and mutually exclusive branches. A success branch requires result fields, a request-for-information branch requires a list of missing items, and a refusal branch requires a disclosable reason. Do not use an empty string to mean unknown, inapplicable, deleted, and refused. If consumers have to infer the state from prose, only the fields’ surface shape is stable.

Defaults also change meaning. Defaulting a missing approval status to `pending` is conservative, but record that it came from a default rule. Defaulting it to `confirmed` would invent approval. How a schema validator applies defaults depends on its implementation; standard keywords do not necessarily mean that the client modifies the instance (JSON Schema Project, 2022). Specify who supplies a value, when, and how its source is marked.

If the validator reports that `account_id` does not belong to the current principal, that is enough to stop. Returning the actual owner, their phone number, and transaction history to the model would expose more data. Organize error responses by code, field path, retryability, and next action; keep sensitive details in controlled logs.

For schema errors, provide a concise description of expected fields. For business errors, identify the trusted object that must be retrieved again. For authorization errors, state what category of approval is missing. Keep full internal schemas, credentials, and service stacks out of repair prompts. Debugging data has its own access scope; a failed task does not automatically authorize disclosure.

### 6.5.2 Mutually Exclusive Branches and Field Semantics

Consider an account workflow with three states. `ready` requires `account_id` and `approval_id`; `needs_confirmation` requires the object awaiting confirmation and a reason; `rejected` requires a disclosable rejection code. Putting all three states into one set of nullable fields allows confusing combinations, such as `ready` with no approval or `rejected` with executable parameters.

Branch design also affects the interface. The `needs_confirmation` state shows the action awaiting user confirmation; `rejected` shows the reason and permitted alternatives; a successful candidate shows the results of later checks. The interface should not infer workflow from whether a field is empty or let the model invent an unknown state to bypass validation.

Mutually exclusive branches let the schema rule out meaningless combinations early. The simplified schema below requires an account and approval ID for `ready`, and only missing items for `needs_confirmation`. Both branches reject extra properties, and their distinct status values make them mutually exclusive [6](#ref-6-6) [7](#ref-6-7).

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://example.edu/schemas/account-review-branches-v3.json",
  "oneOf": [
    {
      "type": "object",
      "required": ["status", "account_id", "approval_id"],
      "properties": {
        "status": {"const": "ready"},
        "account_id": {"type": "string", "pattern": "^[A-Z]-[0-9]{4}$"},
        "approval_id": {"type": "string", "minLength": 1}
      },
      "additionalProperties": false
    },
    {
      "type": "object",
      "required": ["status", "missing"],
      "properties": {
        "status": {"const": "needs_confirmation"},
        "missing": {
          "type": "array", "minItems": 1, "uniqueItems": true,
          "items": {"enum": ["account_id", "approval_id"]}
        }
      },
      "additionalProperties": false
    }
  ]
}
```

`{"status":"needs_confirmation","missing":["approval_id"]}` matches the second branch. If `status` is changed to `ready`, the object lacks both the account and approval ID, so the first branch fails; the second branch’s constant also no longer matches. Adding `can_execute=true` is rejected as an additional property. All these errors can be caught before accessing an external account.

`{"status":"ready","account_id":"A-1173","approval_id":"APR-9"}` can pass structural validation. The next layer checks the authenticated principal, account ownership, and the scope of APR-9. If account A-1173 belongs to user A while the current principal is B, return `ownership_mismatch`. The structural layer narrows the candidate set; the business layer checks relationships between objects. Each layer has its own recovery path.

The branch schema and semantic validation of the freeze request serve different purposes: the schema constrains object structure, while semantic validation checks that the object matches this request. When connecting to a model service, the adapter first checks which schema keywords the endpoint supports. The application still validates responses against the full schema. This uses server-side constraints for generation while allowing providers to share one internal object format [3](#ref-6-3).

An absent field is not necessarily equivalent to a field whose value is `null`. An absent field can mean that the state does not use it; `null` can mean that the field applies but its value is unknown. If the business does not need this distinction, choose one consistent representation so consumers do not interpret it differently. Specify in the schema whether `null` is allowed; do not leave it to prose.

An empty array can also be ambiguous. An empty `conflicts` array may mean that checks ran and found no conflict, or that no check has been performed. Store `validation_status` or check events separately to distinguish these states. The absence of a conflict entry must not automatically authorize an action.

Specify currency and unit explicitly. The integer 480 could mean 480 yuan or 480 fen; the same type does not give the values the same meaning. If the interface uses separate `currency` and `amount_minor` fields, define rounding and conversion responsibilities. The model must not change units based on language conventions.

A branch schema must cover every business state. The example includes only `ready` and `needs_confirmation` to illustrate mutual exclusion. If the application supports `rejected`, add a separate branch with a stable rejection code and no executable parameters. Consumers must reject unknown states, not treat everything except `needs_confirmation` as success. Adding a state also requires updates to dispatch rules in the interface, workflow, and audit system.

Check branch conditions with truth-table cases. For `ready`, both ID fields must be present, the status constant must match, and there must be no additional properties. For each condition, create an object that violates only that condition. Add one that violates two and check that error reporting is stable. For `needs_confirmation`, `missing` must contain at least one item and no duplicates. An empty list contradicts the state, while duplicates may cause the interface to ask the same question repeatedly.

Array order can carry business meaning. In an assignment array, each index identifies a position, so reordering changes the result. A list of missing fields represents a set, and order usually matters only for display. The schema and consumers must say which arrays may be sorted and which must retain their order. Alphabetizing every array for readability can corrupt positional results. Structured output stabilizes data shape; the contract must still define field meaning.

Error states must not carry implicit permission to execute. If an object has status `needs_confirmation` and also contains the legacy field `can_execute=true`, an older consumer might submit it based on that field. Closed branches reject unknown properties and can catch this mixed state early. During migration, remove old fields and revalidate. When old and new fields coexist, identify the authoritative field so one object does not contain conflicting workflow switches.

### 6.5.3 Loading Schemas and Maintaining Consumer Compatibility

Production may have several consumers: an interface renderer, tool gateway, audit store, and downstream workflow. Adding an optional field usually has little effect on consumers that ignore unknown fields, but can break consumers that reject additional properties. Judge compatibility against the actual rules of each consumer.

Changing an enum’s meaning, tightening a length limit, or changing currency units can invalidate existing data. The migration plan should explain how to handle old instances, reject unknown versions, and determine whether old software can read new instances after rollback. Retain earlier schemas so operators can interpret historical objects and roll back safely.

Schema references allow common definitions, such as account IDs, evidence references, and approval objects, to be reused. A change to a shared definition affects multiple consumers. Pin referenced versions and retain the fully resolved schema so reviewers know exactly which definitions validated an object.

Untrusted output must not direct the validator to download a schema from an arbitrary address. The application registry selects the schema; the instance may declare a known version, or the channel may bind it to one. Otherwise, an ordinary-looking version field could trigger unintended network access or rule substitution. Manage schema-loading rules as application design, separately from schema syntax.

The interface may ignore newly added display fields, while the tool gateway rejects unknown parameters. The audit system must retain original objects to explain history. Consumers can use different error-handling strategies, but the business state must have one meaning: pending approval remains pending in the interface, gateway, and audit record.

During migration, apply registered pure transformations to old objects and record the versions before and after. Do not call external business tools or invent missing approval. If migration requires new evidence, move the object to `needs_confirmation`; compatibility does not bypass authorization.

Test consumer compatibility with a newly added enum value. An older version accepts only `ready` and `needs_confirmation`; the new version adds `rejected`. If an old gateway rejects an unknown state, processing stops clearly. If it treats every state except `needs_confirmation` as `ready`, it may submit incorrectly. Before release, run new examples through actual old consumers and inspect dispatch behavior. A schema diff reveals the enum change but cannot show how every program will interpret it.

During migration, keep a version dispatcher at the entry point. Send registered v2 objects to v2 parsing and conversion, and v3 objects to v3; map both into the same internal business object. Do not guess the closest version for an unknown input. Retain the original version reference for historical debugging; the execution layer uses only currently validated fields. The display program may read the old source object, but it must not determine approval or ownership.

Updates to shared definitions need backward compatibility tests and negative tests. Expanding an account ID prefix from one letter to several may affect database keys, interface links, and tool parameters; relaxing a regular expression alone does not complete the migration. List every consumer and test old IDs, new IDs, invalid IDs, and boundary lengths. Pin versions in the schema registry so rollback can recover the exact definition previously used instead of downloading a changing file to interpret old objects.

Display compatibility for refusals and pending confirmation has its own requirements. If an old interface does not recognize a new rejection code, it may show a controlled general reason and retain the task lookup path; it must not display an internal stack trace. The execution program still rejects the action. Display degradation may reduce detail, but must not change the workflow state to success. Separating display compatibility from execution compatibility supports upgrades without weakening business checks.

## 6.6 Schema Migration and Context Contracts

### 6.6.1 Reviewing the Migration of Approval Fields

Version 2 has only `approval_state` and cannot link to the source of approval. Version 3 adds `approval_id`, which the execution layer uses to retrieve the actual approval. If an old record says `confirmed`, the migrator has no evidence from which to create an approval ID, so it preserves a pending-confirmation state. The new field cannot be inferred as fact from old text.

Migrated objects still undergo account ownership, approval validity, and transaction-version checks. Confirmation text in the old object remains historical evidence only.

A change can be breaking even when the field type stays the same. Suppose an earlier schema used `confirmed` to mean that the user had expressed intent. In the revised schema, the same value means that the approval service has verified the request. Both are strings, so a basic schema comparison misses the semantic change. The migration record must state the field’s business definition, trusted source, and consumers.

At rollout, accept both registered versions, migrate them to one internal object, and run the same business validation. Reject unknown versions. Do not invent approval information for old objects; preserve a pending-confirmation state when evidence is missing. After the dual-version window, monitor for old-client traffic before deciding when to retire support.

Check that the conversion is idempotent. After an old object is migrated to v3, a second pass should recognize the version and neither duplicate missing-item entries nor overwrite a new approval. Store the source object digest, source and target versions, and conversion rule ID. Auditors can read the original; consumers receive only internal objects that passed target-schema and business validation. Migration records explain history; they cannot bypass current checks.

### 6.6.2 Context Contracts and Delivery Checks

The context assembler takes entries with provenance, trust class, validity period, and task relationship, and produces a versioned call manifest and exclusion record. The structured-output pipeline returns explicit states such as success, refusal, needs confirmation, protocol error, semantic error, or budget stop. Chapter 11 explains how these states guide tool selection. Chapter 14 covers state across calls and working memory, and Chapter 23 covers persistent session events.

The account example illustrates six steps. Confirm B’s identity and the request to freeze an account. Select evidence by principal and time. Reserve space for policy, tool schemas, and essential facts. Generate a candidate. Check transport, structure, business rules, and authorization in that order. Finally, decide whether to save a draft, wait for confirmation, or submit the tool call.

Preserve the evidence whenever processing stops. List missing items, retain the exclusion ledger when the budget runs out, and record field errors when schema validation fails. For conflicting evidence, document where trusted sources disagree. For a denial, retain a reason that may be disclosed. Users and maintainers can then resume from a known state instead of guessing where the failure occurred.

To trace an error, work backward from the external action through approval, candidate object, model input, and assembly record. This path distinguishes execution errors from missed validation and missing critical evidence.

Migration acceptance must cover old valid objects, old invalid objects, and new states. Suppose `confirmed` in v2 means only that the user said “yes,” while v3 requires an approval ID from the approval service. The migrator can preserve the account and reason but cannot derive `approval_id` from that statement. It should create a needs-confirmation object linked to the old record for business review. Filling in a placeholder approval ID so all old data passes may satisfy structural validation while breaking the trusted approval chain.

Context and output contracts can be tested together offline. Fix the current principal, account, approval, and objective; create an input manifest with provenance; run the model or use a manual candidate; then validate each layer and inspect controller state. Removing approval from the input should yield `needs_confirmation`. Replacing the candidate account with another principal’s account should yield an ownership rejection. Changing only the completion event to “truncated” should stop at the protocol layer. Changing one condition at a time identifies which layer owns each failure.

This acceptance chain also provides a short fault-finding path. For malformed output, inspect completion events and schema first. For valid output naming the wrong account, check whether current state reached the input and whether provenance matches. For a correct candidate followed by a failed action, inspect approval, versions, and tool results. Similar symptoms can come from different stages; manifests and validation events connect them. Maintainers can preserve valid work and repeat only the failed part instead of reconstructing the conversation.

A contract test can send the same instances to every consumer. For a `ready` example, the interface shows a candidate awaiting submission, the gateway continues checking approval, and the audit store retains the object and checks. A `needs_confirmation` example produces no submission event and displays missing items. Each consumer has its own output, but the state means the same thing. Test cross-component semantics, not only whether each program parses JSON.

Transform instances to test invariants. Replace a valid account with another principal’s valid account: structural validation should still pass, while ownership validation fails. Remove the approval ID: the `ready` branch should fail schema validation. Truncate a complete stream: the parser and business layer must not receive an executable candidate. This order checks that controls operate at their intended stages. Test later checks independently if an overly broad earlier check blocks all cases.

The final deliverable links the context manifest, candidate object, and validation events to one task. For an account error, check that trusted fields entered the input, that the model reproduced them faithfully, and that validation caught deviations. For revoked authorization, inspect the approval version read before the action. Following object references is more reliable than searching a long conversation for “confirmed,” and it leaves replayable material for later schema migrations.

Use the context manifest as a standalone test input. Fix candidate materials, budget, and current objective; assert the retained IDs, exclusion reasons, and final order; then compare them after an assembler update. This can verify principal isolation, retention of mandatory content, and the budget ceiling without a model call. Run model regression on the actual assembled input to test field extraction and business judgment separately. Then retrieval-rule changes do not require guessing from the final answer whether the input changed.

Use stable exclusion reasons: expired, wrong principal, duplicate, irrelevant to the objective, compression failed, or removed for budget. Each leads to a different next step. Material from the wrong principal will not become eligible with a larger budget; necessary material removed for budget may be handled by splitting the task. If every exclusion is called `filtered`, recovery cannot distinguish whether to query, expand, or stop. Stable reason codes make context selection explainable and resumable.

An expense request can pass schema validation while containing a valid amount and an expired approval. Schema validation establishes the amount type and approval ID format; only the business service can establish whether the approval covers this request. Even an ID from a trusted retrieval source must be checked against the request revision and validity period. These are three separate checks: [Chapter 5](ch05_prompt_instruction_hierarchies.md) distinguishes instructions from source material, [Chapter 11](../part3/ch11_tool_discovery_calling.md) defines the arguments accepted by tools, and [Chapter 29](../part7/ch29_security_safety_alignment.md) discusses whether the executing principal may use the relevant permissions.

## Chapter Summary

Context is adequate only relative to the distinctions a task requires. Access and validity restrict eligible material. The token budget limits what a call can carry. Windows, summaries and retrieval can each erase decisive differences. An output schema should preserve the branches downstream decisions require, with facts and permissions checked against authoritative records. Tracing where information first disappeared across assembly, generation and execution determines whether to retrieve more evidence, regenerate or stop.

## References

<a id="ref-6-1"></a>

[1] Wright A, Andrews H, Hutton B, Dennis G (2022). [JSON Schema Draft 2020-12](https://json-schema.org/draft/2020-12). [2026-12-02].

<a id="ref-6-2"></a>

[2] Liu N F, Lin K, Hewitt J, Paranjape A, Bevilacqua M, Petroni F, Liang P (2024). [Lost in the Middle: How Language Models Use Long Contexts](https://aclanthology.org/2024.tacl-1.9/). Transactions of the Association for Computational Linguistics, 12:157–173. DOI:10.1162/tacl_a_00638.

<a id="ref-6-3"></a>

[3] OpenAI (2024) [Introducing Structured Outputs in the API](https://openai.com/index/introducing-structured-outputs-in-the-api/).

<a id="ref-6-4"></a>

[4] Anthropic (n.d.) [ToolParam](https://github.com/anthropics/anthropic-sdk-python/blob/main/src/anthropic/types/tool_param.py). Anthropic Python SDK.

<a id="ref-6-5"></a>

[5] Google (n.d.) [Generative Language API content types](https://github.com/googleapis/googleapis/blob/master/google/ai/generativelanguage/v1beta/content.proto). FunctionDeclaration, FunctionCall and FunctionResponse.

<a id="ref-6-6"></a>

[6] Wright A, Andrews H, Hutton B (2022). [JSON Schema Validation: A Vocabulary for Structural Validation of JSON](https://json-schema.org/draft/2020-12/json-schema-validation). draft-bhutton-json-schema-validation-01. [2026-12-02].

<a id="ref-6-7"></a>

[7] Wright A, Andrews H, Hutton B, Dennis G (2022). [JSON Schema: A Media Type for Describing JSON Documents](https://json-schema.org/draft/2020-12/json-schema-core). draft-bhutton-json-schema-01. [2026-12-02].

<a id="ref-6-8"></a>

[8] DeepSeek (n.d.). [Chat Completions API](https://api-docs.deepseek.com/api/create-chat-completion/). [2026-12-02].

<a id="ref-6-9"></a>

[9] Lewis P, Perez E, Piktus A, et al. (2020). [Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks](https://papers.neurips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html). Advances in Neural Information Processing Systems, 33:9459–9474.

<a id="ref-6-10"></a>

[10] Jiang H, Wu Q, Lin C Y, Yang Y, Qiu L (2023). [LLMLingua: Compressing Prompts for Accelerated Inference of Large Language Models](https://aclanthology.org/2023.emnlp-main.825/). Proceedings of EMNLP 2023, 13358–13376. DOI:10.18653/v1/2023.emnlp-main.825.
