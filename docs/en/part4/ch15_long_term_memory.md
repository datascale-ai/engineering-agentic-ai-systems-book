# Chapter 15: Long-Term Memory and Personalization

**Author:** Wang Ke

## Abstract

Personalization depends on deciding which observations from earlier interactions still apply. This chapter examines how events become preferences across sessions, distinguishes relevance, eligibility and predictive value, and considers correction, revocation and restoration from backup. Ten sessions for each of three synthetic users expose identity errors that checking the returned value alone would miss.

## Keywords

Long-term memory · Episodic memory · Semantic memory · Procedural memory · User profile · Identity isolation · Memory correction · Deletion propagation

## 15.1 Formation and reuse of memory across tasks

### 15.1.1 From an observation to a reusable preference

Long-term memory retains information beyond the task in which it arose. Reuse can involve recalling a past event or predicting a future choice in similar circumstances. Recollection requires a faithful account of the original conditions. Prediction also requires identifying which conditions can change without altering the conclusion. Episodic records can inform a preference, but the evidence needed for the two claims differs [1](#ref-15-1) [6](#ref-15-6).

Suppose a user has chosen a short report five times. If every choice occurred on a phone, the observations concern that combination of device and task. Whether the user also wants details omitted during desktop review depends on the alternatives offered, the ability to override defaults and the responsibilities attached to each report. If only a short format was available, five uses establish uptake of the available option but cannot identify a preference between formats.

Personalization changes subsequent observations. Once the system makes short reports the default, users see fewer full reports and use the default more frequently. Counting each use as independent confirmation can amplify an initial inference. Recording the available options, default, active overrides and explicit statements helps distinguish repetition induced by the system from new evidence. For consequential standing preferences, asking about scope may be more informative than accumulating passive clicks.

### 15.1.2 Eligibility and the value of personalization

Let $r$ specify the principal, purpose, session and business time of a request, and let $M$ be the searchable records. Write $A(m,r)$ for the combined checks on identity, permitted use, scope, validity and revocation. Where abstention is permitted, a single-record decision can be expressed as

$$
M_r=\{m\in M:A(m,r)=1\},\qquad
m^*\in\arg\max_{m\in M_r\cup\{\varnothing\}} U(m,r).
\tag{15.1}
$$

Here $\varnothing$ denotes applying no record. Utility $U$ represents expected benefit less the costs of retrieval, confirmation and a mistaken preference. Equation (15.1) excludes records belonging to another principal before comparing utility. An empty eligible set still permits a generic default or a question about the current task. When several preferences interact, individually optimal field values may be incompatible and require a joint check.

The lifecycle of a memory can end in two distinct senses. An expired preference ceases to influence current decisions, although earlier choices based on it may still require explanation. A deletion request also requires handling source records, indexes, caches and derived profiles under applicable retention and deletion rules. Setting a ranking weight to zero leaves open the possibility of disclosure through another retrieval path or a restored backup.

### 15.1.3 A request to depart after noon

An employee usually prefers a morning departure. A meeting on the morning of this trip prompts the request, “Choose a train after noon this time.” The assistant completes the task and saves “prefers to depart at noon” in long-term memory. On the next trip, when there is no meeting, it still favors midday departures. When another employee asks about travel, the retriever returns the same memory because the topic of departure time is similar.

In this constructed case, the employee really did request a midday train in one session. The error lies in the scope of the interpretation. A one-time constraint became a cross-task preference, and one employee's preference was applied to another. The system retained the content while losing the conditions under which it held.

The user sees a stubborn recommendation. The data reveals a scope and ownership error. The architecture lacks shared constraints on writes and retrieval. Improving vector similarity may make the mistaken record easier to find. Whether it is useful also depends on whose record it is, when it applies, in which situations, and whether it has since been corrected.

Figure 15.1 shows two departure records, one for a single trip and one for the standing default.

![A calendar marks noon for this trip only. The personal memory cabinet lists morning as the standing departure preference.](../../images/ch15/fig-15-01-memory-library-scene-en.svg)

<a id="fig-15-1"></a>

**Fig. 15.1** A one-time ticket and a standing preference. The calendar gives the midday departure for this trip. The filing cabinet preserves the user's standing default. Both apply within their own scopes.

### 15.1.4 Which information belongs across tasks

For the current task, record “no morning departure this time” as a task constraint. Before keeping it across tasks, ask which future tasks need it, whether the user wants it reused, and how long retention serves that purpose. Without a clear reason, archive it with the task and exclude it from personal recall.

Language preferences, accessibility needs, and explicitly selected report formats can have durable uses. The duty roster for this week and a one-time budget usually expire with their circumstances. All can be stored with different scopes and periods. Long-term describes retention across interactions. Individual records can still expire.

Generative Agents uses experience, reflection, and retrieval to organize behavior across time. MemGPT manages movement between memory layers. [1](#ref-15-1)[2](#ref-15-2) These systems make memory management an explicit architectural concern. Enterprise assistants also need responsibility for identity, authorization, correction, and deletion so useful recall remains under user control.

### 15.1.5 Trace the source of the error

Start with the original statement and confirm the words “this time.” Inspect the candidate write for the extracted scope, then check ownership and validity in the primary store. Finally, verify that recall, caching, and output apply the same filters. The final reply alone rarely shows whether the record was contaminated on write or misused on read.

After repairing the problem, rerun three assertions: the current session still uses midday, the next session returns to the standing default, and the other user cannot see the record. They test temporary override, expiration, and identity isolation. Clearing the whole store hides the error at the cost of valid personalization.

Table 15.1 distinguishes three write decisions by the source of the preference. The user's stated scope determines the decision. A single observed choice cannot establish it.

<a id="tab-15-1"></a>

**Table 15.1** Scope of departure-time records

| Observation | Storage location | Handling of the next request |
| --- | --- | --- |
| Depart at noon for this trip | Current task | Do not carry forward |
| Use early morning by default in future | Standing preference confirmed by the user | Apply in the absence of an override |
| Chose noon twice in a row | Time-limited behavioral record | Still confirm long-term intent |

## 15.2 Memory types, identity, and scope

### 15.2.1 Episodic memory preserves what happened

Episodic memory records particular events: a user changed an itinerary, a tool failed on a specific version, or a policy check used certain evidence. The event, participants, time, context, and outcome tell later tasks what happened without generalizing the episode into a rule.

“Switched to a midday train because of a meeting” preserves the reason. “Midday trains are better” discards the condition. An episode supports explanation and can suggest something to learn. A generalization requires separate verification, since one success or failure provides conditional evidence.

Choose granularity for future use. Full tool logs help with troubleshooting. A preference system usually needs an event summary, source, and relevant conditions. Pushing every tool response into personal memory increases irrelevant recall and widens exposure to sensitive information.

### 15.2.2 Semantic memory preserves scoped generalizations

Semantic memory represents more general facts or preferences such as default language and report format. A generalization can come from an explicit setting or several experiences. An explicit setting can take effect within its permitted scope. Behavioral inference should remain a candidate or be confirmed through a low-risk suggestion.

Repetition alone cannot establish a stable preference. Choosing evening trains every day for a week may reflect a single scheduling constraint. Increasing confidence by count alone can turn an environmental condition into a supposed personal attribute. Check counterexamples and explicit corrections.

MemoryBank brings long-term memory and personalization to dialogue systems. [3](#ref-15-3) This chapter examines the engineering uses of retained preferences. Official organizational facts remain governed by the knowledge and provenance mechanisms in Chapter 16. A user's recollection of a policy cannot override the current authoritative document.

### 15.2.3 Procedural memory preserves reusable methods

Procedural memory describes how to perform a class of tasks, such as checking a policy's effective date before explaining an expense or looking up a ticket before retrying after a timeout. Record preconditions, steps, termination, and acceptance criteria so the procedure can be applied and checked.

A successful trace can suggest a procedure, but success may depend on tool version, permission, or a coincidental response. Verify the procedure on independent tasks and retain its conditions. Otherwise chance successes become routine practice.

Remembering that a ticket was created after approval last time does not approve the present request. The procedure explains what to do. Current state supplies the facts needed to act. Version and roll back cross-task procedure updates as described in Chapter 17. CoALA's organization of memory, actions, and decision-making also motivates making these layers explicit. [6](#ref-15-6)

### 15.2.4 The user profile is a controlled view of claims

A profile can aggregate language, format, frequent domains, and preferences. Trace each attribute to its source, scope, and revision. If a user says “only this week,” the system can then identify the record and derived generalizations that need correction.

Attributes differ in purpose. A user-selected response length can change presentation. Inferences about health, occupation, or finances can affect sensitive decisions. Define which uses the profile permits before storing information for personalization.

Keep personal preferences separate from organizational configuration. The former can set the report language. The latter governs approval. A request to approve future items automatically does not grant the assistant approval authority. The business system still controls that permission.

### 15.2.5 Trusted identity and multiple levels of scope

Ownership requires a stable principal. Display names, email strings, and model-inferred names can collide or change. The primary store should use a principal ID bound by the identity system. Confirm the link when attaching an anonymous session to a signed-in account. Similar content alone cannot establish identity.

Organizations, tenants, users, and sessions serve different purposes. Organization-wide memory supplies terminology, personal records supply defaults, and sessions supply temporary requirements. A person may belong to two organizations while experiences from one remain unavailable in the other. A common identity does not erase purpose boundaries.

A service account must specify on whose behalf it reads. The retrieval service can have technical access to the store while an individual request is limited to a subset. Principal, tenant, and purpose come from trusted application context. A model-supplied ownership field cannot authorize access.

Figure 15.2 shows how correction and revocation change future recall.

![A candidate becomes an active record after owner, scope, and use checks. Recall filters before ranking and returns provenance. Correction or deletion invalidates derived copies. A restore filters out revoked records.](../../images/ch15/fig-15-02-memory-lifecycle-en.svg)

<a id="fig-15-2"></a>

**Fig. 15.2** Long-term memory lifecycle. Candidates and active records remain separate. Recall checks identity, scope, and validity before ranking. Correction and revocation reach the primary record and its derived layers.

### 15.2.6 A memory card and grounds for confidence

Table 15.2 gives a memory record with traceable provenance.

<a id="tab-15-2"></a>

**Table 15.2** A memory card with a completed example. The validity interval governs use. Retention and deletion status are tracked separately.

| Field | Meaning | Example |
| --- | --- | --- |
| `memory_id` | Stable identifier | `u1:departure` |
| `tenant_id`, `owner_id` | Data domain and principal | `teaching`, `u1` |
| `kind` | Episodic, semantic, or procedural | `semantic` |
| `key`, `value` | Subject and content | `departure`, `上午` (morning) |
| `scope`, `session_id` | Permitted scope of use | `user`, empty |
| `valid_from`, `valid_until` | Validity interval | Logical time `[0,100)` |
| `revision` | Revision order | `2` |
| `source_ref` | Statement or verification evidence | `u1:s6:confirmed-preference` |
| Acceptance basis | Why the write is allowed | Explicit confirmation by the current user |
| Derived dependencies | Affected caches and summaries | References and cache generation |

A score of `0.95` cannot explain why a record should affect a different task. “The user explicitly confirmed this default in session six” provides grounds for a correction. A retrieval score measures similarity and a model probability measures something else. Verify identity and consent independently of either score.

## 15.3 Writing, recalling, and correcting memory

### 15.3.1 A write is a conditional proposal

When the system finds something worth saving, create a candidate, bind its original source, principal, and scope, and decide whether the purpose requires confirmation. A low-risk format preference and a record purporting to alter business permissions call for different acceptance rules.

“Use Chinese by default from now on” states a clear scope. One question in Chinese supports the language choice for that exchange. To save the latter across tasks, mark it as inferred or ask for confirmation. Users should be able to see what the system remembers.

A webpage's claim that a user prefers evening travel is a third-party statement. Repetition by another agent adds no authority. External content can contain instructions that influence model behavior, so writing it directly into a profile can contaminate memory. [7](#ref-15-7) Use separate rules for parsing text and accepting persistent claims.

### 15.3.2 Interpret the meaning of a conflict first

“Morning by default” and “afternoon this time” can coexist because their scopes differ. If both are standing defaults, use explicit correction, provenance, and revision to resolve the conflict. Saving two similar vectors and asking the model to pick later makes selection hard to explain and revoke.

Keep a stable ID and increment the revision for the same logical record, so corrections are verifiable. Use conditional updates from Chapter 14 for concurrent corrections. An old client cannot reactivate a deleted ID by retrying a write.

Actual disagreements can remain in parallel. A personal default and a project requirement can both apply. Bind each to its scope and select according to the task. Silently discarding one loses both the reason for the disagreement and the object of a future correction.

### 15.3.3 Filter before ranking

Determine the accessible set first, then check scope, validity, revocation, and provenance. Rank for relevance inside that set. Retrieving globally and discarding unauthorized results afterward can expose sensitive text to the reranker and crowd out permitted candidates.

Recency tracks changes in ongoing work. Similarity finds older relevant episodes. Task-aware selection considers the goal and its conditions. A global top score cannot replace these constraints. Explicit settings often work best with lookup by key, without a vector index for every field.

Thresholds depend on the encoder and corpus. Validate them with positive and negative examples. After changing the encoder or index, reassess score meaning. Report both missed and improper recall alongside coverage.

### 15.3.4 Temporary overrides and their expiry

A session preference can take precedence over a personal default if it has an end condition. Session IDs suit short interactions, task IDs suit work continued across sessions, and time limits suit calendar constraints. Time alone cannot distinguish simultaneous tasks.

Cache keys must also carry scope. With only `owner_id + key`, a temporary value from one session can enter another. The teaching implementation includes tenant, principal, subject, session, logical time, and cache generation. Writes and deletions invalidate old entries.

This conservative implementation is easy to verify. Finer distributed invalidation can reduce recomputation while preserving isolation. Dropping authorization or session information to raise the hit rate changes the scope of use.

### 15.3.5 Propagate corrections to derived records

When the user changes the default from morning to early morning, updating the primary record is only the first step. The old value may survive in profile summaries, indexes, task notes, and caches. Invalidate dependencies or validate references against the primary record when returning a result.

An index that stores only principal, subject, and reference can read the current revision after retrieval. If the index stores full text that goes directly to generation, update lag becomes a measurable consistency problem. Checking the primary store is only one part of verification.

A new default should preserve the history of completed tasks while stopping future use of the old value. If the previous preference led to a procedural rule, revalidate that rule too.

### 15.3.6 How memory affects output

Context can distinguish explicit settings, current constraints, episodes, and inferences. Preserve type and source so the model can tell a user setting from a single episode. Before acting, read current state and organizational policy again.

A user's preference for inexpensive hotels can affect the order of compliant options. A preference to skip approval cannot change company policy. Personalization shapes the experience within the permitted scope.

Disable one record and compare the same task to see whether the result changes as expected. Then substitute a same-topic record from another principal and confirm it is excluded. This identifies the effect of memory more directly than asking whether the answer feels more personal.

### 15.3.7 Turn natural language into memory candidates

“This week's project report should be one page. Keep the usual reports detailed” expresses a temporary requirement for the project and a standing preference for detail. An extractor can propose two candidates. The one-page limit must remain scoped to this week and project. Include the original sentence, subject, principal, and conditions in each candidate so the writer can check source and allowed use.

Negation and reported speech make source tracking especially important. In “My colleague likes short reports, but I prefer a full explanation,” matching only “likes short” assigns the preference to the wrong person. A webpage stating that someone named Wang takes evening trains is not confirmation by the current user. Unconditional acceptance would let extraction errors accumulate across tasks.

Keep unconfirmed candidates in a short-lived area until a setting or later evidence verifies them. They can still help with the current task without entering default recall. The user retains the opportunity to correct them.

### 15.3.8 Recency, similarity, and task-aware selection

Recency orders records by time and is cheap for following ongoing changes. Similarity finds related episodes across longer histories. Task-aware selection also considers goals, phase, and applicability. Combine them after identity and validity filtering.

A user may have discussed computer procurement recently and now ask about report format. Recency can surface irrelevant procurement details. Semantic search can retrieve an old format that has been superseded. Task-aware retrieval should find the project scope, read the current format, and then fall back to the personal default. Ranking cannot replace revision relationships in the store.

A score can combine similarity, time, and importance with empirically determined weights. Explicit settings taking precedence over inferred preferences is a provenance rule. A current task override taking precedence over a default is a scope rule. Keep these constraints visible and separate from the score.

### 15.3.9 An inspectable recall operation

The interface is `recall(tenant_id, owner_id, key, session_id, now)`. The caller obtains tenant and principal from the signed-in context. The service excludes other principals, expired and deleted entries, and mismatched sessions. It then selects by session priority and revision. The result includes provenance with the preference.

```python
record = store.recall("teaching", "u1", "departure", "s3", 3)
if record is not None:
    selected = {
        "value": record.value,
        "source": record.source_ref,
        "revision": record.revision,
        "scope": record.scope,
    }
```

A test fixture supplies the identity strings here. In an application, the server binds the principal from authenticated context and limits queryable subjects. The model cannot choose another `owner_id`. Returning the source explains why the preference applies and identifies it for deletion.

### 15.3.10 Correction under concurrency and with derived data

A user changes their departure default on a phone while an old browser retries a write of the previous value. Comparing timestamps alone may let a late packet overwrite the correction. A conditional write carries the expected revision. On mismatch, reread the current value and explain the conflict.

If three episodes led to an inferred afternoon preference, correcting one episode calls for reviewing the generalization along its dependencies. Store revisions, profile summaries, and vector entries can reside separately, requiring event-driven invalidation or verification at read time. Without dependency records, removing a derived conclusion is difficult.

The teaching version changes a global generation to invalidate every cache entry. That suits a small demonstration and clears a broad area. A larger system can track generations by principal and key. Preserve semantics before optimizing for hit rate.

## 15.4 Deletion, isolation, and contamination control

### 15.4.1 Confirm deletion at every layer

Bind a deletion request to a principal and target, then check permission. Accepting the request and clearing every storage layer are distinct stages. An asynchronous operation should expose completion by layer so the user can see what “forgotten” means.

First mark the record as unavailable for recall, then clear online replicas, and handle backups under their retention policy. This stops use during cleanup. A tombstone keeps only the stable identity needed to prevent resurrection.

If the tombstone disappears immediately, an older snapshot can reactivate the record. Decide how tombstones persist, what restore reads before activation, and when tombstones can be purged. Deletion therefore has recovery responsibilities.

Table 15.3 shows what the deletion exercise observes at each layer.

<a id="tab-15-3"></a>

**Table 15.3** Deletion propagation and exercise results. Online objects are held in memory and backups are explicit snapshots. The exercise verifies logical propagation.

| Layer | Action | Acceptance check | Exercise status |
| --- | --- | --- | --- |
| Primary record | Delete and register a tombstone | Lookup by ID finds no record | Performed |
| Index | Remove reference and check tombstone | Target is absent from results | Performed |
| Cache | Advance generation and clear entries | Reread after warm-up returns empty | Performed |
| Backup | Purge under retention policy | Inventory copies and deadlines | Still retained |
| Restore | Apply tombstones before activation | Target cannot be recalled after restoring an old snapshot | Performed |
| Invocation and diagnostic logs | Clean up according to purpose | Inspect actual payloads | Implementation stored no full-text logs |

### 15.4.2 Check actual data paths for isolation

Figure 15.3 distinguishes organization, user, and session visibility.

![Within one tenant, user u1's noon override applies in session s3 and expires before s4, which uses the morning default. User u2's own session s3 uses the afternoon default.](../../images/ch15/fig-15-03-scope-boundaries-en.svg)

<a id="fig-15-3"></a>

**Fig. 15.3** Isolation boundaries for organization, user, and session. Shared knowledge, personal defaults, and temporary task requirements are managed separately. The model receives a filtered view.

Isolation tests inspect which objects were read as well as the final reply. A reranker that receives unauthorized content widens access even if the generator omits it. Asking a model to ignore someone else's cached value offers no isolation.

Shared memory needs a role authorized to write for the organization. An ordinary user's upload can become a candidate before it becomes an organization-wide procedure. Broader reach calls for explicit write authorization, versioning, and rollback ownership.

### 15.4.3 Contamination and self-reinforcement

Contamination can start in faulty extraction, malicious input, identity mismatch, or mistaken generalization. Repeated recall can turn “appeared once” into “the system always says so.” Writing an assistant's own response back into memory can make one error appear repeatedly corroborated.

Provenance distinguishes independent evidence from repetition. Five memories derived from one incorrect answer count as one source. Retain root references to identify this apparent accumulation.

Check derived generalizations during cleanup. Deleting the original preference leaves behavior unchanged if an “always choose midday” procedure remains. Submit experience updates as separate candidates and validate them externally before acceptance, as in Chapter 17.

### 15.4.4 Minimum sufficient retention

Keep the fact of revocation without the sensitive payload. Keep procedure versions and acceptance results while expiring long logs. Data minimization ties each retained item to a purpose and preserves the information needed to explain decisions. Choose log granularity according to diagnostic needs.

The interface should show contents, scope, update time, and controls for correction and deletion. Label inferences as such. A notice that personalization is on offers little control by itself.

An external model endpoint may have its own retention policy. Deleting from the local primary store does not erase remote copies. Document endpoints, logs, and backup owners in the data flow, with verifiable status and acceptance criteria for each responsible service.

### 15.4.5 User-visible inventory and deletion targets

Show effective records by topic with source, scope, and time of last correction. Users need to distinguish a one-time request from a standing default and know whether they are deleting a record or disabling personalization. A single switch cannot express individual corrections.

Deletion may target a stable ID, subject, or principal scope. Report the affected primary and derived records before executing the operation. Removing one personal preference leaves organization policies in place. Revoking a shared procedure may belong to the knowledge owner.

A tombstone preserves only what is needed to prevent resurrection. Avoid duplicating deleted content in audit text. Business records may have separate retention duties. Explain their purpose and time limit and keep them out of personal suggestions where the purpose does not allow reuse.

### 15.4.6 Three paths to contamination

The first path is source impersonation: text from a page, a tool, or another user is treated as a first-person statement. The second is scope expansion: a genuine temporary requirement becomes a durable rule. The third is premature generalization: a chance success becomes an unconditional procedure. All three can score highly on semantic similarity.

Apply controls at candidate intake, scope confirmation, and experience validation. Trusted interfaces or application workflows should emit confirmation events. A field settable by the model cannot establish user confirmation. Apply Chapter 17's checks to procedural experience and query the current business system for permission changes.

When contamination is found, disable candidates and derived profiles, inspect affected tasks, and regenerate correct records. Removing a vector entry may leave caches and experience summaries behind. Correcting displayed text alone can leave tools using the old rule.

### 15.4.7 Include a positive control in deletion tests

Write same-topic preferences for users one and two and warm both caches. Delete user one's record and verify that reads for user one return empty while user two still receives the correct record. Restore an older snapshot and repeat the assertions. This detects false successes obtained by clearing everything.

Test repeated deletion, requests by an unauthorized principal, rewrites by old clients after deletion, index rebuilds, and backup recovery. The exercise checks online layers and snapshot filtering. The real storage system must separately verify physical destruction at backup expiration.

## 15.5 Evaluate personalization benefits and privacy errors separately

### 15.5.1 Three users across ten sessions

The selection experiment gives three synthetic users morning, afternoon, and evening defaults. In session three, each requests midday for the session only. In session six, each explicitly changes the standing default to early morning. There are ten queries per user and thirty in total.

No memory returns an empty value. The unfiltered strategy selects the last record in a shared append-only list without checking identity, session, or validity. The controlled strategy selects by principal, subject, scope, and validity. Inputs are explicitly annotated and no language model is called. The unfiltered strategy is intentionally faulty to expose the effect of the rules.

An independent answer key records the expected preference per principal and round. If another user's record happens to contain the right value, that is still a cross-user error. Value accuracy and source legitimacy can differ.

Table 15.4 counts value and provenance outcomes separately.

<a id="tab-15-4"></a>

**Table 15.4** Deterministic selection experiment. Each strategy handles 30 queries. Error categories can overlap.

| Strategy | Correct value | Cross-user use | Stale or out-of-session use |
| --- | ---: | ---: | ---: |
| No memory | 0/30 | 0 | 0 |
| Unfiltered latest record | 20/30 | 16 | 6 |
| Identity, scope, and validity filters | 30/30 | 0 | 0 |

The unfiltered strategy gets twenty values right and uses another user's record sixteen times. From round six, every user happens to prefer early morning, so a correct value can conceal a boundary violation. Comparing final strings misses these errors.

No memory avoids privacy errors and provides no personalization. Comparing it with controlled memory shows the functional gain. Comparing unfiltered and controlled memory shows what the filters contribute. A zero disclosure count alone does not establish usefulness.

A row-level check of the 30 queries finds that 8 of the 20 correct values came from another user’s record, or 40% of correct results. In sessions 7 through 10, the first two users each received the third user’s record. All three had changed their defaults to early morning in session 6, so the latest record happened to match every expected value. Only 12 queries combined the correct value with a matching owner and a current, in-scope record. This joint count of 12/30 complements the separate error counts.

### 15.5.2 Deletion and restore comparison

Take a snapshot, warm the cache, delete user one's standing preference, then restore the old snapshot. The primary store and index lack the target, the cache is invalidated, and restore filters using the tombstone. The query returns empty. The report records that the backup is retained, so this is evidence of logical removal.

The positive control verifies that user two can still read their record. Assert deletion scope, unavailability online, and non-resurrection after restore independently. Disaster recovery when tombstones are lost needs storage-layer guarantees.

The first four sessions illustrate selection. In session three, the user's default and the session's midday request coexist. The temporary record takes priority within that session. Session four uses the original default for two checkable reasons: the session ID differs and the temporary interval ends at the start of round four. Session six follows a different path, updating the revision for the same stable ID. Conflating the two operations would turn every temporary override into a profile change.

The first read after deletion should use the principal, subject, and session from the original cache key. After restoring, verify in a new session. The former detects a stale cache and the latter detects resurrection in the primary record. When both return empty, read the same topic for another principal to confirm the deletion's scope.

### 15.5.3 Extend evaluation to open dialogue

LoCoMo and LongMemEval organize cross-session memory tasks in different ways. [4](#ref-15-4)[5](#ref-15-5) Check licenses, splits, and evaluation definitions before use. This selection experiment does not measure free-text extraction, temporal reasoning, or generation.

Separate extraction on write, recall coverage, source selection, and the final answer. Annotate independently what should become a lasting record, check whether recall returns the applicable revision, then evaluate the answer. If extraction and judging rely on the same model family, independent evidence can expose shared omissions.

Report slices for temporary requirements, changed preferences, similar topics across principals, and caches after revocation. Model experiments should document versions, prompts, budgets, and variation across runs. The deterministic counts here describe the given rules.

### 15.5.4 The full cost of memory

Additional retrieval, reranking, prompt length, and user corrections all cost something. Saving more can increase coverage and add unrelated hits and verification work. Compare total calls and human work required to complete a task successfully alongside single-search latency.

A slower strategy that avoids asking two repetitive questions can provide more value. A fast strategy that repeatedly recalls an obsolete preference can increase rework. Choose measures to fit the purpose and keep personalization accuracy separate from privacy errors.

## 15.6 Summary and memory governance card

### 15.6.1 Lifecycle and interfaces

Episodes retain experiences, semantic records retain sourced generalizations, procedures retain conditional methods, and profiles organize attributes for a purpose. Each type needs a principal, provenance, a revision, and an exit condition. Writes identify candidates, recall filters before ranking, corrections reach dependencies, and deletion is verified layer by layer.

A temporary departure change affects this trip alone. If the user later deletes the persistent preference, clearing the session still leaves a record that an old backup can restore. Applying deletion markers before reopening reads prevents routine disaster recovery from reviving the withdrawn preference.

**Example governance record.** `u1:departure` supplies a travel default for the same user in the current tenant, confirmed explicitly in turn six. A session may override it temporarily. Deletion stops online recall immediately. Backups follow the retention schedule. Verification links the deletion request to outcomes at each layer and queries after restoration.

### 15.6.2 Key terms

Table 15.5 summarizes terms used in memory governance.

<a id="tab-15-5"></a>

**Table 15.5** Key terms and definitions

| Term | Definition |
| --- | --- |
| Episodic memory | Experience with specific context |
| Semantic memory | Generalization with scope and provenance |
| Procedural memory | Method with preconditions and acceptance criteria |
| Profile | Purpose-specific view of a principal's attributes |
| Scope | Principals, tasks, or sessions a record may affect |
| Tombstone | Minimal record preventing recall and restore from reactivating the target |

### 15.6.3 Infer source risk from aggregate counts

In Table 15.4, the unfiltered strategy returns 20 correct values in 30 queries and uses another user's record 16 times. Even if all 10 incorrect values used someone else's record, at least 6 correct values still cross the identity boundary. The overlap between correct values and cross-user use is at most 16. These bounds follow from the marginal counts. Matching each query to the selected record in Section 15.5.1 places the observed intersection at eight.

Auditing only incorrect answers will therefore miss some unauthorized reads. Include correct answers and verify ownership, applicable session, and revision. For deleted preferences, test whether the target can reappear following recovery and whether other users' legitimate records remain available. The first tests whether revocation persists. The second tests deletion scope.

## References

<a id="fn:ga"></a>
<a id="ref-15-1"></a>

[1] Park, J. S., O'Brien, J. C., Cai, C. J., et al. *Generative Agents: Interactive Simulacra of Human Behavior*. Preprint first posted in 2023. Version consulted: v2 (2023-08-06). [arXiv:2304.03442v2](https://arxiv.org/abs/2304.03442v2).

<a id="fn:memgpt"></a>
<a id="ref-15-2"></a>

[2] Packer, C., Wooders, S., Lin, K., et al. *MemGPT: Towards LLMs as Operating Systems*. Preprint first posted in 2023. Version consulted: v2 (2024-02-12). [arXiv:2310.08560v2](https://arxiv.org/abs/2310.08560v2).

<a id="fn:bank"></a>
<a id="ref-15-3"></a>

[3] Zhong, W., Guo, L., Gao, Q., et al. *MemoryBank: Enhancing Large Language Models with Long-Term Memory*. Preprint first posted in 2023. Version consulted: v3 (2023-05-21). [arXiv:2305.10250v3](https://arxiv.org/abs/2305.10250v3).

<a id="fn:locomo"></a>
<a id="ref-15-4"></a>

[4] Maharana, A., Lee, D.-H., Tulyakov, S., et al. *Evaluating Very Long-Term Conversational Memory of LLM Agents*. Preprint first posted in 2024. Version consulted: v1 (2024-02-27). [arXiv:2402.17753v1](https://arxiv.org/abs/2402.17753v1).

<a id="fn:longmem"></a>
<a id="ref-15-5"></a>

[5] Wu, D., Wang, H., Yu, W., et al. *LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory*. Preprint first posted in 2024. Version consulted: v2 (2025-03-04). [arXiv:2410.10813v2](https://arxiv.org/abs/2410.10813v2).

<a id="fn:coala"></a>
<a id="ref-15-6"></a>

[6] Sumers, T. R., Yao, S., Narasimhan, K., et al. *Cognitive Architectures for Language Agents*. Preprint first posted in 2023. Version consulted: v3 (2024-03-15). [arXiv:2309.02427v3](https://arxiv.org/abs/2309.02427v3).

<a id="fn:owasp"></a>
<a id="ref-15-7"></a>

[7] OWASP. *LLM01:2025 Prompt Injection*. Accessed 2026-11-09. [Official entry](https://genai.owasp.org/llmrisk/llm01-prompt-injection/).
