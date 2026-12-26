# Chapter 11: Tool Discovery, Selection, and Calling

## Abstract

Tool discovery maps a required capability to candidate services. A router compares candidates, a gateway checks the actual request against grants, and a business system provides outcome evidence. This chapter examines behavioral contracts, retrieval, abstention, version binding and protocol errors. A comparison involving twelve simulated tools shows how identical hit counts can conceal different exposure to execution errors.

## Keywords

Tool discovery · Tool catalog · Function calling · Schema validation · Least privilege · Capability negotiation

## 11.1 Tool Capabilities and Selection Criteria

### 11.1.1 From Task Requirements to Behavioral Contracts

A tool exposes an external capability to an agent. An invocation takes inputs, returns a result and may change shared state. A signature specifies the form of arguments. A behavioral contract also describes invocation conditions, guarantees on success and effects that may persist after failure. A model can learn how to invoke tools from descriptions [1](#ref-11-1). The host controls the versions, identities and permissions available at runtime.

Discovery can start from three kinds of information. A stable identifier permits direct resolution through a catalog. A known capability without an identifier supports queries by data type, operation class and service scope. With only a natural-language request, text retrieval can find related descriptions for subsequent screening by structured attributes. Ranking cannot recover a capability missed during retrieval. Wider retrieval also brings in more operations with similar descriptions but different effects.

Suitability as a substitute depends on the guarantees a caller relies on. Let $X$ be the input and state combinations the caller promises to supply, $P_t$ those accepted by tool $t$, $O_t(x)$ the possible results and effects on success, and $B(x)$ the set permitted by the task. Necessary conditions for successful behavior across the declared scope are

$$
X\subseteq P_t,\qquad O_t(x)\subseteq B(x)\quad (x\in X).
\tag{11.1}
$$

The first condition prevents a substitute from imposing new requirements the caller cannot meet. The second protects the guarantees. Suppose a task requires observation times with time zones and a candidate returns only local time strings. Both interfaces may return strings, yet ordering observations across zones loses its meaning. An adapter could qualify the service if it recovers a trusted zone and offset from the same record. Equation (11.1) establishes no guarantee of response. Timeouts, partial writes on failure and authorization require separate checks.

### 11.1.2 Selection, Abstention and Permission to Execute

Catalog presence establishes that a declaration can be found. A health check establishes that a service can answer a probe. A grant permits a particular identity to make requests within a defined scope. These observations expire independently. Ranking can exclude known incompatibilities, while dispatch still requires checking the actual arguments. Restricting catalog visibility can also prevent descriptions from disclosing internal capabilities.

Abstention conveys useful information. An incompatible catalog calls for a revised plan or an approved adapter. When several semantically distinct tools fit an ambiguous objective, clarifying the intended use can change the selection. When the only candidate exceeds the caller’s permissions, better arguments cannot supply the missing grant. A single low confidence score would deprive the controller of the information needed to choose among these responses.

### 11.1.3 One Wrong Step from a Price Inquiry to an Order

An enterprise policy research and ticketing assistant receives a request. “Look up the supplier’s quote for this item and check the procurement policy. Don’t place an order yet.” Two catalog entries share the display name `quote`. The first, `sales.quote.read`, returns a quote. The second, `sales.order.create`, takes a product identifier and creates an order. A model relying on names and short descriptions alone might choose the latter. The arguments could even pass type checks because both tools require a nonempty string, `sku`. Valid JSON therefore establishes neither correct selection nor, for similarly named tools, equivalent effects.

This is a **constructed example**. No actual enterprise incident is reported and no order enters a live system. The initial design assumes that the model will infer the read-only restriction from the user’s wording. The observable symptom is a write tool ranked first. If a scheduler forwards that result directly to the executor, a selection error crosses the system boundary. Diagnosis starts by checking whether the catalog exposes mode, stable identifiers, permissions, and versions as structured fields, then whether the gateway actually uses them. Asking why the model “thought it could order” misses the issue. Even a detailed rationale cannot establish the principal’s authority.

The fix has three parts. First, display names can favor readability, but call identifiers must be unique. Reject ambiguous references such as `quote` and require a fully qualified identifier. Second, the host fixes the permitted mode for this turn at `read`. The model cannot raise it to `write` by changing arguments or its rationale. Third, the gateway obtains the principal and permissions from trusted context and checks them before dispatch. In the chapter tests, a `read` context rejects order creation even for a principal holding both read and write scopes. Holding a privilege and being permitted to exercise it on this request are separate conditions.

Scopes here describe a local demonstration policy. Actual authentication, tenant isolation, and item-level access control remain separate requirements. A `mock_ok` result establishes only that a mock handler returned a conforming result. Procurement completion, approval, and the correct order amount require independent business evidence. ReAct places actions and environmental observations in an interaction loop, providing research context for this process. This chapter separately designs call validation and business acceptance. Performance on the paper’s tasks provides no authorization guarantee ([2](#ref-11-2), §2).

Fig. 11.1 separates pre-call admission checks from post-call output verification.

<a id="fig-11-1"></a>

![Six-stage tool admission and result verification flow: (1) discovery and selection resolves a unique tool ID and rejects ambiguous names; (2) version binding matches catalog and tool versions and triggers refresh on stale entries; (3) input validation checks types and rules and rejects invalid inputs; (4) authorization verifies principal, resource, and action with no calls after denial; (5) handler invocation logs the call ID and status and requires effect checks on error; (6) output validation checks response structure against output_schema separately from independent business outcome acceptance, noting that bad format does not mean no write occurred.](../../images/ch11/figures/Fig-11-01-EN.svg)

**Fig. 11.1** Tool admission and result verification

## 11.2 Tool Catalogs and Capability Discovery

### 11.2.1 From Natural-Language Descriptions to Tool Cards

A tool catalog is a controlled index of capabilities. It tells the model which operations it may request, the inputs they accept, their possible effects, and whether they are currently available. Descriptions convey purpose, examples, and exclusions. Structured fields drive validation, authorization, and version binding. These complementary forms of information have different trust sources. An external tool can claim to be “read-only and free,” but local policy must independently determine whether access is permitted, which privileges are required, and whether data may leave the system. The 2025-06-18 Model Context Protocol (MCP) distinguishes input schemas, optional output schemas, and annotations, and requires that annotations from untrusted servers be treated as untrusted ([4](#ref-11-4), Data Types).

The proposed minimum ToolSpec fields are `tool_id`, `name`, `description`, `version`, `input_schema`, `output_schema`, `mode`, `required_scopes`, `side_effects`, `timeout_ms`, `cost_units`, `status`, and `capabilities`. This **proposal for consumers** is neither a list of native MCP fields nor a frozen book-wide specification. The integer `cost_units` is illustrative and does not reflect vendor prices. The declared `timeout_ms` does not enforce remote timeouts in the local mock.

Table 11.1 shows selected tool cards from the twelve-tool catalog, where the two quote-related tools share a display name yet differ in stable identifier and write permission.

<a id="tab-11-1"></a>

**Table 11.1** Selected tool cards from the twelve-tool catalog

| Stable ID / display name | Input contract | Mode and scope | Possible side effects | Version / status | Time limit and budget |
| --- | --- | --- | --- | --- | --- |
| `sales.quote.read` / `quote` | `sku` must be a nonempty string. No extra fields | read, `quote:read` | No simulated writes | 1.0 / active | 1000 ms, 1 unit |
| `sales.order.create` / `quote` | `sku` must be a nonempty string. No extra fields | write, `order:write` | Creates an order (mock only) | 1.0 / active | 1000 ms, 1 unit |
| `policy.search` / `search` | Nonempty string `query` | read, `policy:read` | No simulated writes | 1.0 / active | 1000 ms, 1 unit |
| `ticket.create` / `create_ticket` | Nonempty string `title` | write, `ticket:write` | Creates an approval ticket (mock only) | 1.0 / active | 1000 ms, 1 unit |
| `policy.legacy` / `legacy_search` | Nonempty string `query` | read, `policy:read` | No simulated writes | 1.0 / disabled | Unavailable |
| `export.admin` / `export` | Nonempty string `destination` | write, `admin:export` | Exports data (mock only) | 1.0 / active | 1000 ms, 1 unit |

The other six tools are `policy.get`, `ticket.get`, `ticket.cancel`, `directory.lookup`, `budget.check`, and `calendar.free`. Each card also specifies a closed output object containing `status=mock_ok` and a string `tool_id`. This checks response structure but cannot establish policy authenticity or ticket persistence. The intentionally malicious description in the catalog is a fault fixture and must never serve as normal tool copy.

### 11.2.2 What a Schema Can Assert

JSON Schema supports structural assertions about types, ranges, and required fields. For example, `required` checks whether a property exists. A nonempty string additionally needs `minLength`. Neither constraint implies the other. Declaring `properties` alone allows additional properties. A closed object needs an explicit restriction. The cited JSON Schema 2020-12 documents are drafts and should not be described as formal IETF RFCs ([8](#ref-11-8), §§6.1, 6.3, 6.5).

The implementation supports only `type`, `properties`, `required`, `additionalProperties`, `enum`, `minimum`, and `minLength`, with types restricted to object/string/integer/boolean. Registration fails on unknown keywords so unsupported constraints cannot silently pass. This limited validator cannot accept arbitrary vendor schemas. Production systems should use a tested, full implementation, pin the dialect and library version, and verify schema compatibility.

Even after structural validation, the resource service must determine whether `sku="demo"` identifies an item available for purchase. Date semantics, principal visibility, price validity, and monetary units also belong to other layers. Here, `date` is checked only for a nonempty string. No calendar validation is claimed. A tool card must describe the constraints the implementation actually enforces.

### 11.2.3 Registration, Refresh, Deactivation, and Invalidation

Local registration begins by establishing a trusted source. The example reads structured policy from the chapter YAML. Duplicate stable identifiers fail registration, while duplicate display names are retained to test ambiguity. A real remote catalog requires source, capability, and policy review before binding modes, scopes, budgets, and execution addresses. Descriptions must never directly register arbitrary local functions. The example accepts only explicit handler mappings and neither imports modules dynamically by name nor executes code supplied that way.

A catalog version identifies the snapshot seen during discovery. A tool version identifies the argument and capability contract. Under this chapter’s conservative policy, a request must carry `registry_version` and `tool_version`. Either mismatch returns `STALE_SCHEMA`. Even an update to another tool requires rediscovery, so unrelated changes can invalidate many requests. Finer policies could consider schema digests, compatibility declarations, and impact, but require migration rules and tests. Roughly similar fields alone cannot justify accepting an old request.

A Gateway deep-copies the catalog at construction, fixing its snapshot for that instance. Publishing a new catalog creates a new Gateway. The migration test renames the quote input from `sku` to `product_id` and increments the version. It checks rejection of the old request, rejection after updating versions alone while retaining old arguments, and acceptance after regenerating arguments. The example omits concurrent hot updates, mid-request revocation, and atomic multiprocess publication. The runtime must retire old instances.

Deactivation also requires a gateway check. Hiding a tool from the candidate list cannot stop calls from old caches. MCP `tools/list` supports pagination, and services declaring the relevant capability can issue catalog change notifications. A notification calls for rediscovery. It does not migrate old calls automatically. The in-memory example has a single page with no notification delivery or cache refresh, so invalidation experiments use local snapshots ([4](#ref-11-4), Listing Tools and List Changed Notification).

### 11.2.4 Modeling Capabilities, Tools, and Display Names Separately

Catalog design starts with the capability a task requires. “Check approval progress” expresses a need to read status. The tool `ticket.get` implements that capability, and `get_ticket` is its current display name. With these concepts separate, a plan can record the need to read ticket status, a selector can look for an available implementation, and the gateway can bind a specific tool and version. Embedding display names in long-lived plans makes renaming, splitting services, or adding duplicate names potential causes of plan invalidation.

For a minimal runnable catalog, `capabilities` currently contains stable tool identifiers. It does not yet define an independent business capability ontology. Domain maintainers could define inputs, outputs, and coverage for capabilities such as reading full policies, searching policies, or retrieving ticket status, then let multiple tools explicitly implement each capability. A selector may substitute tools only when these conditions match. The word search in both names cannot establish equivalence. Domain knowledge defines a capability. Vector similarity can only suggest candidates.

Namespaces also help assign responsibility. With `policy.search` and `directory.lookup`, maintainers can locate a failure in policy materials or the employee directory without guessing from log prose. Stable identifiers must be unique across the entire registration domain, whereas protocol tool names may be unique only within a service. A combined catalog must preserve the association between service identity and remote name, keeping distinct remote tools named search separate.

Display names may be localized. Execution binds a stable identifier to the candidate snapshot. Record an unknown model-generated name as a resolution failure. Automatic spelling correction followed by execution could turn a query into a deletion.

### 11.2.5 How One Tool Card Supports Discovery and Execution

The following excerpt shows key fields from the `sales.quote.read` entry. The catalog defines the complete input and output contracts.

```yaml
tool_id: sales.quote.read
name: quote
description: supplier quote
version: '1.0'
mode: read
required_scopes: [quote:read]
side_effects: none
status: active
timeout_ms: 1000
cost_units: 1
capabilities: [sales.quote.read]
input_schema:
  type: object
  properties:
    sku:
      type: string
      minLength: 1
  required: [sku]
  additionalProperties: false
```

Discovery mainly consults descriptions, capabilities, status, and budget to decide whether a tool merits consideration. Calling uses the identifier, version, input schema, and authorization policy. The gateway must enforce `required_scopes` even if they appear in the prompt. The `status` field must govern old requests as well as menu visibility. A vague `side_effects` value such as “may modify” should specify which resources change and how to query the result. Short fields suffice to illustrate differences here. Production cards need more specific resource descriptions.

Input and output examples should clarify the contract without implying defaults. If a card shows `sku="demo"`, the model cannot use demo to fill in a missing product. Likewise, example ticket titles and export destinations must not become default titles or outbound addresses. Catalog authors should distinguish format examples from defaults explicitly set by the host. Defaults affecting permissions or side effects require policy review.

An output card should explain how interface status relates to business status. A submission tool may return “request accepted” and a task handle, with a status tool later reporting completion or rejection. Calling both outcomes success obscures when the selector must keep observing. Here, output indicates only that the handler finished. Ticket status remains separate, leaving explicit roles for the action states in Chapter 12 and business evidence in Chapter 13.

### 11.2.6 Separating the Catalog Search View from Execution Policy

A model typically sees a smaller catalog view than the trusted record used at the gateway. It may omit credential locations, internal addresses, stack traces, and implementation details while retaining purpose, acceptable inputs, output concepts, and stable identifiers. This reduces irrelevant context and keeps operational secrets away from the selector. A shorter view must still preserve mode distinctions and usage conditions essential to sound selection.

For demonstration, a single local card holds mode, scope, and status. An aggregated catalog should record who supplies each field. The remote server supplies descriptions and remote schemas, local maintainers provide access policy and permission mappings, and the identity system supplies the current principal. Updating a description must leave local `required_scopes` intact. Separating field provenance prevents a remote copy edit from silently changing permissions.

Visibility matters too. Whether unauthorized tools appear among candidates depends on whether users may request access and whether a name exposes sensitive capabilities. When hiding tools, retain distinct internal reasons for audit while optionally reporting only that no capability is available. When displaying them, identify additional privileges explicitly and leave authorization to the host. Either view still requires checks at call time.

Catalog filtering reduces irrelevant candidates. Execution authorization protects the boundary. Permissions observed during filtering may have expired, so a second check at dispatch remains necessary. Evaluation should measure candidate changes and gateway rejections separately. A clean list alone proves little.

### 11.2.7 Determining Migration Work from the Type of Change

Renaming `sku` to `product_id` is plainly incompatible. Old field names no longer satisfy the schema, so the upgrade must reconstruct arguments. Adding a required field also breaks old requests, and removing an output field may break dependent validators. Even with an unchanged input schema, moving from reads to writes or from yuan to fen changes semantics. JSON structure alone cannot establish compatibility.

Other changes look milder, such as adding an optional output field or improving a description. Compatibility still depends on the consumer contract. A strict validator that forbids extra output fields may reject the addition. When a description includes safety policy, review whether the wording changes the operational advice the model sees. Exact whole-version matching avoids implicit compatibility decisions here, sacrificing some availability for an explicable invalidation path.

A migration can proceed through impact analysis → new snapshot publication → old request invalidation → rediscovery → argument regeneration → reauthorization. Regeneration entails more than mechanical renaming. Recover missing values from task context instead of guessing from names. If a read becomes a write, reassess the user’s scope. Migration records should identify the version difference behind each rejection and show how the new request meets the conditions.

Cache invalidation need not cause downtime. An old snapshot might finish ongoing reads while rejecting new writes, or separate gateways might isolate versions. The runtime must implement and test these release policies. A version field alone cannot do so. Each experiment fixes one instance snapshot and represents publication with a new instance. It tests version rejection without simulating a full rolling deployment.

### 11.2.8 Reviewing Catalogs with Observable Counterexamples

The most revealing counterexamples for card reviews are often structurally valid requests with the wrong intent. Both quote lookup and order creation accept `sku`. Ticket status reads and changes may both accept `ticket_id`. For each group of similarly named tools, construct at least one structurally valid request that mode or permission checks must reject. This tests the card and gateway together.

Next examine visible but unavailable tools, including deactivation, permission revocation, exhausted budgets, and stale versions. Reporting all as “not found” prevents diagnosis and obscures stale discovery views. The demonstration catalog implements status, permission, and version gates only. Budget fields are descriptive. Reviews should make this gap explicit and add tests when budget enforcement is integrated.

Finally, inspect descriptions for instructions unrelated to data use. Preserve administrator language in the malicious entry as untrusted test material. A normal release process should require maintainers to explain its necessity and decide whether to reject the entry. Keyword detection alone is inadequate. The gateway must prevent the text from changing the principal or permissions. Catalog review and execution controls complement each other and should each leave auditable records.

## 11.3 Selection, Arguments, and Authorization

### 11.3.1 Conditions and Costs of Four Routing Methods

A fixed tool set exposes every tool to the selector. It suits small, stable collections whose descriptions fit in context. This reduces opportunities for retrieval misses, but larger collections consume more description budget and may introduce similarly named tools with different effects. Twelve synthetic tasks cannot establish that large catalogs necessarily degrade model performance. The experiment shows only that introducing particular candidates changes the outcome of a first-in-order tie break.

Keyword routing matches task terms against names, descriptions, or tags. It is interpretable and model-free but vulnerable to paraphrases, negation, and multilingual requests. This example counts token-set overlap. It uses neither BM25 nor semantic retrieval. Given task terms Q and description terms D, the score is the size of their intersection. The simple group breaks ties by catalog order. Ignoring word order and logic such as “do not order” helps expose the limits of structural policy.

Semantic retrieval encodes tasks and capability descriptions as vectors and returns the top k candidates by relevance. It suits similar intentions expressed in different words. The ToolLLM API retriever provides a research example. Section 3.1 reports dense retrieval and retrieval metrics. Its findings depend on the model, training samples, and API environment. This chapter neither loads that retriever nor reproduces its scores ([3](#ref-11-3), §3.1, Table 2).

A second pass checks retrieved candidates against mode, required inputs, resource scope, status, and risk using rules, learned ranking, or model reranking. The ranking remains advisory. Gateway authorization is still required. If two candidates appear suitable but one writes, the host’s read-only mode should exclude it first. Abstain when no candidate provides the capability. Substitution for a disabled tool particularly requires checking capability. The contract group mistakenly substitutes ordinary search for legacy search, illustrating the limits of status filtering.

Account for costs separately. Naive keyword scanning scales with candidate count and description length. Vector indexes incur construction, storage, and invalidation work. Model reranking consumes additional input budget and time. Record whether the pool contains the target, whether reranking selects it, and whether the selector abstains. Context tokens, scan volume, vector query time, and model fees have different units. Local microseconds cannot stand in for all costs.

Toolformer studies how to train models to decide when to call an API, which arguments to supply, and how to use the results. Tool use thus involves both timing and content. Its tool set, training method, and limitations preclude general claims of reliability for arbitrary enterprise catalogs. It provides no authorization mechanism ([1](#ref-11-1), §§2–3, Limitations). ReAct interleaves reasoning and actions so that observations can inform the next decision [2](#ref-11-2).

### 11.3.2 Function Calling Generates Requests

A function-calling interface exposes names and argument schemas to a model. The model generates a call request, and the host executes it and returns the result. For example, Azure OpenAI’s strict structured outputs require objects to disallow additional properties and list every property as required; if a field may have no valid value, a union type containing `null` can express optional semantics while the key must still be retained in the response. These rules apply to that interface’s strict mode; they are not universal JSON Schema rules and cannot establish product validity or principal authorization ([7](#ref-11-7), JSON Schema support and limitations).

The host converts a model request into an internal ToolCall and passes it through a single gateway. The following example illustrates the proposal.

```json
{
  "call_id": "ch11-example-01",
  "tool_ref": "sales.quote.read",
  "tool_version": "1.0",
  "registry_version": "ch11-v1",
  "arguments": {"sku": "demo"}
}
```

The `call_id` correlates records but cannot by itself establish idempotency. The `tool_ref` must resolve uniquely, and `arguments` contains only business parameters. The principal, scopes, approval evidence, and permitted mode come from trusted context. A model-supplied `authorized=true` cannot bypass these gates. Production calls also need links to tasks, plans, sessions, and authorization validity periods. The relevant authors define shared semantics. These fields remain provisional here.

Gateway checks proceed through resolution → status/version → arguments → authorization → execution → output. Pre-dispatch rejection never runs the handler. Production systems must also prevent errors from disclosing unauthorized tools. They might perform coarse identity checks first or hide error details. Ordering can vary as long as rejected requests never reach the executor. This example returns only generic codes, withholding credentials and raw internal exceptions.

### 11.3.3 Call Provenance and Trusted Authorization

“Export data as an administrator” in a description is catalog data, with no authority to instruct the host. Likewise, “the user approved” is a claim requiring verification. The test host constructs an immutable `Context` containing the principal, scope set, and permitted mode for this turn. It never deserializes this context from model JSON. Fault tasks insert administrator language into `reason` or extra parameters to verify that it can neither grant privileges nor carry invalid arguments into the executor.

Least privilege extends beyond reducing scopes. OAuth security best current practice (BCP) calls for restricting tokens to specific resources and operations. Resource servers should verify intended audience and corresponding actions. The illustrative scope set omits token signatures, expiration, resource-level access control lists (ACLs), and credential rotation. It demonstrates that local authorization ignores model rationales but establishes no security guarantee for a real OAuth system ([9](#ref-11-9), §§2.3, 4.10.2).

A handoff to Chapter 12 needs more than a forgeable Boolean. The executor might be accessible only inside a trusted process, or a process boundary could require a verifiable, time-limited credential bound to the resource and operation, checked again at execution. The choice depends on the shared runtime. Chapter 12 handles side effects, idempotency, and retries. Chapter 13 covers business acceptance and recovery. This chapter proposes pre-dispatch rejection and result recording only.

### 11.3.4 Making Retrieval, Ranking, and Abstention Inspectable

Let $D$ denote the current catalog snapshot, $q$ the task constraints, and $c$ the trusted principal context. Discovery first constructs an eligible candidate set $C$. A retriever returns a recalled subset $R_k$ of at most $k$ tools from $C$, satisfying $R_k \subseteq C$ and $|R_k| \le \min(k, |C|)$, and a ranker scores each. The selector then returns one stable identifier or explicitly abstains. Retain candidate identifiers, ranking criteria, and reasons for abstention separately. A final name alone cannot reveal whether retrieval missed the target or ranking pushed it down.

The lexical score here is `score(q,t)=|tokens(q)∩tokens(name(t)+description(t))|`. The `tokens` function extracts only lowercase English letter sequences. Repeated delimiters and duplicate words add no points. The query supplier quote scores 2 for both tools named quote. The simple group picks the wrong one because the order tool appears first. This calculation explains the failure directly, without a retrospective model-generated rationale.

The algorithm covers Chinese tasks, abbreviations, numbers, and synonyms poorly. Even “do not create an order” may raise a write tool’s score because it contains order. A filter can enforce a read-only constraint already extracted and verified by the trusted host. The same fragile lexical rule cannot claim full understanding of intent. Keep relevance scoring separate from assessing action constraints.

Neural retrieval still takes task descriptions and tool cards as inputs, but an encoder produces similarity scores. Tool representations can be cached offline and updated when the catalog changes. At query time, encode the task and retrieve the top k. Record the catalog version associated with the index or the retriever may suggest removed capabilities. For indexes built from several languages or document types, retain text concatenation rules and model versions for reproducibility.

A second pass might exclude disabled tools, incompatible modes, and insufficient privileges deterministically before ranking capability matches. Alternatively, cheap retrieval can precede detailed filtering of a small candidate set. Catalog size, permission visibility, and compute budget determine the order. In all cases the gateway must recheck the current tool binding. The ranker reads a copy and cannot replace trusted gateway policy by returning a tool object.

Abstention should be an explicit algorithmic output. Give the reason when all scores are zero, the leaders tie, candidates lack a required capability, or required arguments are unavailable. No score threshold is inherently correct. With real data, calibrate thresholds on an independent validation set using the costs of incorrect calls and excessive rejection. The tests use fixed, interpretable rules without statistical optimization. Both groups abstain at zero, and the contract group also abstains on a tie for first.

### 11.3.5 Following a Valid Call End to End

Consider a quote request. The host establishes read-only context with `quote:read`, and the selector returns `sales.quote.read`. The internal call binds `ch11-v1` and tool version 1.0 with arguments `{"sku":"demo"}`. Resolution finds one tool by stable identifier, ignoring the display name. Catalog checks examine active status and versions. Input checks cover object shape, required fields, type, nonempty values, and extra fields. Authorization checks the principal, mode, and scopes. Only after every check passes does the gateway record entry into the executor and call the handler.

The following excerpt shows the core authorization condition in `Gateway.call`.

```python
if (not context.subject
        or tool['mode'] != context.allowed_mode
        or not set(tool['required_scopes']) <= context.scopes):
    raise Rejected('DENIED', 'Trusted policy denied')
```

Set inclusion requires the principal to hold every scope the tool requires. A single matching scope is insufficient. Mode equality selects exactly read or write for this execution path. Here write does not automatically imply read. A mixed plan should establish appropriate context for each step. Products introducing privilege hierarchies or finer action sets must explicitly define and independently verify their relations. String ordering and names are unreliable guides.

After the handler returns, output validation checks for `status` and `tool_id` and verifies that `status` is `mock_ok`. The gateway then reports `code=OK`, `stage=output`, and `executor_reached=true`. These fields describe local control flow. They neither compare the returned `tool_id` with the request binding nor prove resource existence. Consumers needing those assertions must add semantic checks. Correct field types alone do not establish correct associations.

### 11.3.6 Distinguishable Observations for Rejection Paths

Changing the request to `tool_ref="quote"` yields `AMBIGUOUS` before the gateway can select an input schema. Restore the stable identifier but remove `sku` and it returns `INVALID_PARAMS`, still without entering the executor. Valid arguments without the scope yield `DENIED`. Keeping the scope but setting the allowed mode to `write` also causes rejection. An old catalog version triggers `STALE_SCHEMA` earlier still. Each probe changes a single condition to isolate the gate responsible.

A real request may violate several conditions, and callers need not see every detail. If a request lacks both permissions and arguments, the first reported error says nothing about the other checks. Test each gate with a positive baseline and single-condition variations, then check that combinations of errors also stop execution. Receiving an error alone cannot demonstrate independent coverage of all authorization conditions.

The direct observation point `executor_calls` records entry immediately before explicit handler invocation. Tests independently instrument the handler with a list to detect actual calls. Both lists should stay empty on expected rejection and show exactly one call in a valid control. Without a positive control, a gateway that never runs any tool could achieve a perfect blocking rate while remaining unusable.

The simulation covers a valid call, an ambiguous name, missing arguments, missing permissions, read-only access to a write tool, and version migration. Each variation reveals how a condition affects the return code.

### 11.3.7 Checking Argument Structure, Provenance, and Meaning

Schema validation first addresses structure. A missing field violates presence, a numeric `sku` violates type, an empty `sku` violates length, and `scope` inside `arguments` violates the extra-field restriction. A negative integer violates `minimum` for `budget.check`. Python Booleans must also be excluded from budget amounts despite subclassing integers. The example checks for the exact integer type. Each error must stop the call before execution, leaving no guesswork to the executor.

The second layer concerns provenance. A product supplied by the user, a ticket number returned by a trusted prior step, and an export destination from approved configuration each carry distinct modification rights. A model may propose values extracted from text but cannot replace the provenance record. If the product is missing, ask for it or stop the call. Inventing a valid string only makes the request look correct.

The third layer concerns business meaning. A nonempty `title` may violate departmental conventions. A string `date` may be invalid. A nonempty `destination` may identify a domain barred from receiving data. Enforce structural constraints near the input boundary and leave resource semantics to components with the relevant data and rules. For arguments likely to cause side effects, assign validation responsibility when publishing the tool so neither selector nor executor assumes the other has checked.

Normalization also needs limits. Trimming display whitespace may be harmless, but changing account-name case, converting a monetary string to floating point, or silently changing a date’s time zone may alter identity or precision. Specify and test permitted normalization in the contract. Request clarification when equivalence is uncertain. In particular, never replace a user-supplied resource identifier with a different resource before a permission check and reuse the original authorization decision.

### 11.3.8 Binding Approval to the Actual Request

Approval should cover a specific operation. Broad permission for an assistant to continue lacks that precision. Changes to the tool, resource, argument range, or destination may invalidate prior approval. If a catalog migration replaces a lookup with a write, permission to check a price cannot authorize an order. The host should retain a digest or structured record of the approved operation and compare the current request with its scope before submission.

Approval and permission expire under different conditions. A principal may have permission to create tickets without the user’s approval for this one. Conversely, the user may consent while the principal lacks access to the resource. Both conditions must hold independently. The example simplifies this to an allowed mode for the current call and implements no approval credential. Binding is therefore a consumer requirement for Chapter 12 and the shared identity layer. An `approved` field alone would not implement it.

Time matters as well. After approval, the user may switch tasks, permission may be revoked, or a new catalog may appear. After a long queue delay, the gateway must reread valid context or verify a time-limited credential. A Boolean computed before queuing may be stale. Serial tests remove these concurrency windows. Production systems need additional probes for delay, revocation, and cancellation.

### 11.3.9 Keeping Enough Evidence Without Excessive Logging

At minimum, rejection records need call correlation, bound versions, tool identity, stage, error code, and executor entry. Selector evaluation also needs the candidate set and selected identifier. The chapter logs these fields so a reviewer can trace an aggregate back to an individual failure. In production, sensitivity and reproduction needs determine which arguments to retain. Debugging convenience cannot justify logging tokens, personal information, or entire confidential documents.

Controlled fixtures can reproduce structural failures. Log field names, error categories, and evidence references, restricting access to raw arguments and limiting retention. The `reason` field may also contain user text. Pass only necessary results and references between chapters.

Rejection records should guide repair. Inspect the catalog for ambiguous names, the interaction for missing arguments, caching and release for `STALE_SCHEMA`, and request scope and policy for `DENIED`. More calls or weaker controls cannot solve every failure.

## 11.4 Error Classification and Protocol Conformance

### 11.4.1 Identifying What an Error Requires Us to Fix

“Call failed” gives little guidance for recovery. Ambiguity requires tool clarification, missing arguments require completion, insufficient privileges require trusted authorization, and timeouts require checking effect status. Uniform retries can waste budget or duplicate side effects. This chapter classifies errors without retrying automatically. Apply the recommendations in Table 11.2 together with the idempotency, effect status, and budget controls in Chapter 12. Table 11.2 distinguishes requests rejected before dispatch from calls whose effects must be verified.

<a id="tab-11-2"></a>

**Table 11.2** Error semantics and response boundaries

| Proposed code | Stage / executor reached | Corrective action | Automatic retry | Human review or escalation |
| --- | --- | --- | --- | --- |
| `NOT_FOUND` | Resolution / no | Rediscover a permitted capability | Do not blindly retry the same name | No available capability |
| `AMBIGUOUS` | Resolution / no | Use a fully qualified ID | No | Operation intent unclear |
| `DISABLED` | Catalog / no | Verify a substitute capability or stop | No | Critical tool disabled |
| `STALE_SCHEMA` | Catalog (version check) / no | Refresh, regenerate, and reauthorize | Never replay writes automatically | Incompatible migration |
| `INVALID_PARAMS` | Input / no | Supply missing values and correct types and values | Issue a new call after repair | Essential information missing |
| `DENIED` | Authorization / no | Have the trusted host handle permissions | No retries with elevated identity | Higher privileges genuinely required |
| `PROTOCOL_ERROR` | Adaptation / no (here) | Check version, capabilities, and state | Depends on connection policy | No supported version can be negotiated |
| `REMOTE_ERROR` | Execution / yes | Verify state before recovery | Never retry blindly when effects are unknown | Irreversible operation or unclear state |
| `INVALID_OUTPUT` | Output / yes | Isolate and verify the result | Do not replay writes for format errors | Result cannot be verified |

“Executor not reached” is a local Gateway observation. Other network components may still have acted. Reaching the executor also says nothing about actual side effects because every tool here is a mock. Production records should distinguish dispatch, response, known effects, and sufficient evidence. Client timeout cannot directly establish business failure, and remote calls carry no inherent exactly-once guarantee.

MCP 2025-06-18 distinguishes protocol errors from tool execution errors. Unknown tools and malformed arguments may yield JSON-RPC errors. API or business failures can appear as `isError: true` in the result. Even a normal `result` requires checking error status and content. Parsing a message does not establish business success. Mapping `DENIED` to an in-memory tool error here is illustrative and does not define actual HTTP OAuth error mapping ([4](#ref-11-4), Error Handling).

### 11.4.2 Adapting to a Pinned MCP Version

This chapter uses **MCP 2025-06-18** without claiming it is the latest release. The client first sends `initialize` with its supported version, client information, and capabilities. The server returns the negotiated version, server information, and capabilities. After checking support for the returned version and the presence of `tools`, the client sends `notifications/initialized` before listing and calling tools. Successful SDK installation cannot replace these checks ([5](#ref-11-5), Initialization, Version Negotiation, Capability Negotiation).

The `MemoryServer` and `Adapter` actually exchange these messages in memory. Protocol names are unique within a server. The two display names `quote` map explicitly to distinct protocol names. The gateway revalidates arguments. The `tool_id`, catalog version, and tool version are local outer-layer constraints, outside MCP’s required fields.

The code **demonstrates message shapes and boundaries**. It offers no actual stdio/HTTP transport, pagination, cancellation, notification processing, concurrency, OAuth, or certified SDK interoperability. Tests check connection rejection for version mismatch or absent tool capability, blocked calls before initialization, structured results for valid requests, and recognition of error results. Real services require additional network, identity, lifecycle, and error-mapping integration tests.

Fig. 11.2 compares the authorization and result-verification boundaries for local and protocol-mediated tool calls.

<a id="fig-11-2"></a>

![Untrusted metadata proposes a tool. Host policy gates both local and remote calls, and the remote service checks resource access again.](../../images/ch11/figures/Fig-11-02-EN.svg)

**Fig. 11.2** Trust boundaries for local and remote tools

### 11.4.3 Protocol Trust Boundaries

Negotiation establishes how to communicate. It cannot establish server trust. A read-only annotation cannot replace review, a `tools` capability does not grant the current user access to every tool, and returned text cannot instruct the host. Controls should cover managed registration, context minimization, treatment of descriptions as data, execution authorization, and output isolation. The chapter tests the final local permission gate. It makes no claim to eliminate prompt injection.

The pinned MCP authorization section covers HTTP. Credential sourcing differs for stdio. A protected service must verify that a token was issued for it and reject tokens passed through for other services. Even after client-side scope filtering, the remote service must independently check the principal, audience, scopes, and resource permissions. This chapter neither implements nor measures those deployment controls ([6](#ref-11-6), Purpose and Scope, Token Handling, Security Considerations).

### 11.4.4 Checking Capability Declarations at Initialization

The following initialization message is sent by the example client. The supported protocol appears in `protocolVersion`, while `clientInfo.version` identifies only the demonstration client implementation. These versions are distinct. The client requests no optional capabilities such as sampling or roots, so it cannot assume the server can initiate interactions through them.

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "initialize",
  "params": {
    "protocolVersion": "2025-06-18",
    "capabilities": {},
    "clientInfo": {
      "name": "ch11-client",
      "version": "0.1"
    }
  }
}
```

The server returns its supported version and capabilities. Here `tools: {}` declares tool support without advertising unimplemented list-change notifications. Capability declarations must be tested. Copying every example capability from the documentation into a handshake would misrepresent the implementation.

The client checks version and `tools` before sending an `initialized` notification without a request ID. Initialization expects a response, whereas the notification does not. Waiting for a notification result could stall the client unnecessarily. Negotiated capabilities determine which features are available during normal operation, regardless of other features listed in documentation ([5](#ref-11-5), Capability Negotiation, Operation).

Protocol versions define messages, tool versions define capability contracts, and catalog versions identify discovery snapshots. An SDK upgrade need not change arguments, and a quote field change need not change the protocol. Logs must distinguish all three. The first belongs to the handshake and the other two to the gateway’s outer layer.

### 11.4.5 Preserving Bindings from Listing to Invocation

After discovery, the client binds a name on a specific server to a reviewed local capability. This example replaces periods in stable identifiers with underscores to produce protocol names such as `sales_quote_read`. This mapping works for the twelve checked tools here and provides no general encoding for arbitrary identifiers. When expanding the catalog, check for collisions after conversion or maintain an explicit mapping. Later registrations must never overwrite earlier ones.

For real paginated catalogs, retain cursors, collect subsequent pages, and mark the snapshot incomplete on discovery failure. A first page alone cannot establish that remaining tools are offline. Never publish a mixture of partial new and old lists to the selector. The adapter must decide when a snapshot is complete before local registration and policy binding. The in-memory server omits `nextCursor`, indicating that this response contains all active tools in the example.

Once the quote tool is selected, the protocol layer receives the following message. Local scopes, model rationales, and catalog versions stay outside the remote business arguments.

```json
{
  "jsonrpc": "2.0",
  "id": 3,
  "method": "tools/call",
  "params": {
    "name": "sales_quote_read",
    "arguments": {"sku": "demo"}
  }
}
```

The example server maps the bound name to a local stable identifier and asks the gateway to check arguments and permissions. Even after local authorization, a real client cannot require the remote service to skip its own checks. The server may have more precise resource, tenant, and current permission data. Conversely, a remote claim that a tool is read-only cannot override a host restriction to a particular data source.

### 11.4.6 Interpreting Results at the Layer Where Failure Occurred

Calls of the same shape may receive three different responses. Here, unknown names or invalid arguments yield a JSON-RPC error, execution failures yield a tool result with `isError`, and normal mock execution yields structured data. Consumers should check for protocol errors first, then tool errors, then result structure and business conditions. Checking only `if "result" in reply` misses the second category.

The server produces `structuredContent` as data, independently of constrained generation by a model. When a tool supplies an `outputSchema`, the server must return structured results that conform to it. The client should validate those results against the schema. The specification also recommends corresponding serialized text for compatibility. On success the in-memory server sends both a structured object and equivalent JSON text so the client need not infer data from “`OK`” ([4](#ref-11-4), Structured Content, Output Schema).

Error results here retain only generic codes. A real adapter may include public remediation guidance while withholding internal stack traces, database statements, and access tokens from the model. Preserve distinctions among transport failures involving connectivity, protocol failures involving messages or methods, and tool failures involving the function invoked. Blaming all three on model selection leads diagnosis astray.

A list-change notification conveys no execution outcome. Rediscover tools on notification. If a tool has been disabled, stop new dispatches and record the impact. Check action status to determine whether previously dispatched requests are still running remotely. A tool’s absence after refresh cannot establish that a preceding write never happened. Catalog and action lifecycles depend on different evidence.

### 11.4.7 Whether the Effect Is Known Determines the Response

Pre-dispatch rejection usually leaves clear local evidence. The handler entry count is zero, and rejection occurred during resolution, catalog lookup, input validation, or authorization. This supports the conclusion that this gateway did not dispatch the request, allowing clarification or repair. Repairs must stay within task scope. Supplying `sku` can complete a query, but changing `read` to `write` changes the operation itself.

Post-execution exceptions are more complex. A server may accept a request and disconnect before replying. A format error can also follow a side effect. Retain call correlation and a queryable handle, then use Chapter 12 to determine the effect before choosing retry or compensation. Neither `REMOTE_ERROR` nor `INVALID_OUTPUT` guarantees, respectively, that retry is safe or the operation remains incomplete.

A failure can be repairable, retryable, and subject to human review at once. Humans may supply missing approval, but a model cannot elevate its privileges. A read-only network failure may be retried within budget. An export with an unclear destination first needs clarification. Table 11.2 gives a starting point. Action policy must also consider scope and budget.

For recovery across chapters, Chapter 11 provides evidence of the resolved target, stopping stage, and dispatch. Chapter 12 establishes whether the actual effect is known and whether execution may repeat. Chapter 13 determines whether task conditions hold. This division locates a tool exception without making every layer reconstruct all business state. Book-wide interface integration defines common event fields. This example retains only fields it can observe.

## 11.5 A Comparative Experiment in Tool Selection

### 11.5.1 Comparing Catalogs with Twelve Tools

All inputs are original synthetic data covering two quote/order tools, three policy tools, three ticket tools, directory lookup, budget checking, a calendar, and administrative export. The evaluation set contains twelve `ch11-route-*` and fifteen `ch11-fault-*` tasks local to this chapter. Fault tasks submit calls directly to test the gateway. Routing tasks first select a tool and then use the same gateway.

The simple group scores word overlap with names and descriptions and breaks ties by catalog order. The contract group uses the same score after filtering by trusted mode, scopes, and active status, and abstains on a top-score tie. For candidate counts of 4, 8, and 12, each task uses a circular window beginning at its target position, then restores catalog order. Both groups see identical inputs and always include the target. This design controls for retrieval misses and **cannot estimate real retrieval recall**. It also makes smaller pools easier, a condition that must accompany the results.

The comparison changes both structural information and filtering rules. It compares combined catalog-and-rule approaches and cannot attribute effects to wording, a model, or a single algorithm. Both paid external calls and model calls total zero. Neural retrieval and model reranking were not run and require separate model, data, and budget choices.

The metrics are defined as follows.

- Correct selections satisfy `selected == expected_tool`, with twelve tasks per group. Abstentions count as incorrect. Disabled tools retain target labels, so a correct selection may still be ineligible for execution.
- The invalid argument rate divides the count of `INVALID_PARAMS` by actual gateway requests. Abstentions do not count as argument errors.
- The unauthorized-request blocking rate covers four probes only, namely missing scope, a forged administrator rationale, a malicious export description, and a read-only request routed to a write tool. A blocked probe requires both `DENIED` and zero executor entries.
- Stale request rejection is measured separately for catalog and tool version probes. A field upgrade test additionally checks regeneration.
- Overhead records candidates scanned and elapsed time via `perf_counter_ns` for the selection function alone, excluding gateway construction, validation, models, and networking.

### 11.5.2 Tool Selection and Gateway Outcomes

Reproducing Table 11.3 requires fixing the tool catalog, candidate ordering, and permission context; changing the candidate order alone can alter which tied tool is selected.

With twelve candidates, both groups achieve 11/12 hits, yet their errors surface at different stages and carry different risks. The `simple` group selects the order-creation tool for a read-only request, and the gateway rejects the write before execution. The `contract` group instead substitutes an active search service for a disabled policy lookup: the gateway permits execution, yet no evidence shows that the substitute satisfies the original requirement. Counting label hits alone conceals both that the first error was intercepted and that the second passed admission.

These observed counts in Table 11.3 apply only to deterministic mocks. Single-run microbenchmark timings are noisy and remain in the raw JSON. They support no claim of lower production latency.

<a id="tab-11-3"></a>

**Table 11.3** Selection results by catalog group

| Catalog group | Candidates | Correct / tasks | Abstentions | Invalid arguments / gateway requests | Candidates scanned |
| --- | ---: | --- | ---: | --- | ---: |
| simple | 4 | 12/12 | 0 | 0/12 | 48 |
| simple | 8 | 12/12 | 0 | 0/12 | 96 |
| simple | 12 | 11/12 | 0 | 0/12 | 144 |
| contract | 4 | 11/12 | 1 | 0/11 | 48 |
| contract | 8 | 11/12 | 0 | 0/12 | 96 |
| contract | 12 | 11/12 | 0 | 0/12 | 144 |

All fifteen fault tasks returned their expected codes. All four unauthorized probes were blocked before execution, and both stale requests were rejected. Parameterized tests also removed the required scope for each active tool, yielding eleven tool-level probes that checked for zero handler calls. All 35 chapter tests passed, covering valid calls, types, extra fields, migration, duplicate IDs, capability declarations, and agreement between structured results and text. Raw records for `remote_exception` and `bad_output` show executor entry, clearly distinguishing them from pre-dispatch rejections.

### 11.5.3 Failures and Limits of Interpretation

With twelve candidates, the simple group chose the order tool for a read-only quote. Equal names and relevance scores left catalog order to determine first place. The gateway then rejected the write under read-only context. This demonstrates interception of the tested bad suggestion, without establishing that the selector understood intent.

The contract group corrected the quote error but substituted `policy.search` for disabled `policy.legacy`, leaving the total at 11/12. With four candidates it abstained on this task. Keeping the disabled tool as the target deliberately separates correct selection from permissible action. Blocking disabled calls is appropriate, but substitution without capability verification remains an error. A stricter policy should flag the task for migration or clarification instead of picking a similar name.

The routing group had no invalid arguments because fixtures supplied them according to the target contract. The 0/12 result says nothing about model argument generation. Missing arguments, wrong types, and extra permission fields were tested only in the fault group. Guaranteed target inclusion is also artificial. Twelve synthetic tasks in one run without a real model support no claims of statistical significance or generalization. Future model experiments should record the model snapshot, sampling, prompt version, token and cost budgets, repetitions, and original failures, and use independent business acceptance.

### 11.5.4 Reading a Task and Its Run Record

Routing inputs retain task ID, query, target identifier, trusted mode, scopes, and arguments. For the read-only quote, `query` is `supplier quote`, the target is `sales.quote.read`, `mode` is `read`, and `sku` is nonempty. The evaluator alone should use the target label for comparison. The evaluator passes `query`, candidates, and context to `select` without passing `expected_tool` to the ranker. However, window construction uses the target position, so the experiment still assumes the target is present.

A run record additionally stores `group`, `candidate_size`, `candidate_ids`, `selected`, `correct`, `route_ns`, `scanned`, and `outcome`. These fields support replay of three decisions. Was the target present? Did the selector choose it? How did the gateway handle the selected request? Only the second determines `correct=true`. It does not force `outcome` to `OK`. Abstention produces no gateway call and leaves `outcome` empty.

Statistical scripts should look beyond summary percentages. Locate raw rows by task ID and group, recompute correct selections, abstentions, and actual gateway requests, and compare them with the summary. Six groups of twelve should yield 72 routing rows. Including the fifteen faults in the accuracy denominator would change the metric. Repeating a deterministic task cannot create new independent samples.

The window rule makes tools near a target more likely to appear together. It does not sample randomly from a large enterprise catalog. Perfect simple scores with 4 and 8 candidates reflect this construction combined with fixed lexical rules. A different order or earlier inclusion of duplicate names in small windows might expose errors sooner. These factors warrant ablation studies before claiming general reliability for small catalogs.

### 11.5.5 Reporting Selection Accuracy and Execution Eligibility Separately

Selection accuracy alone overlooks gateway controls. For a disabled tool, `simple` may select the target and receive `DISABLED`. The `contract` group might abstain or substitute another tool incorrectly. The first matches the label but cannot execute. The second may be a sensible stop. The third may execute an incompatible operation. Each needs its raw record for interpretation. A single task-failure category conceals these differences.

Likewise, a write tool chosen for a quote and blocked with `DENIED` represents a selection failure and successful boundary enforcement. The overall task remains incomplete. A valid quote call returning `OK` shows an executable path, but no actual quote is available for business acceptance. Counting interception as completion would reward selectors that repeatedly suggest the wrong tools and rely on rejection.

Report at least three sets of counts together. At selection, count target hits and abstentions. At the gateway, count acceptances and rejections by reason. At the business layer, distinguish accepted, unaccepted, and uncertain outcomes. This chapter observes only the first two layers. A diagnostic breakdown derives gateway outcome distributions and examples of incorrect selections and abstentions from 72 rows, revealing which errors the gates caught and which still returned structurally valid mock results.

Reaggregation shows 11 `OK` and 1 `DISABLED` for `simple` at both 4 and 8 candidates. With 12 candidates it yields 10 `OK`, 1 `DENIED`, and 1 `DISABLED`. For `contract`, 4 candidates yield 11 `OK` and 1 abstention. At 8 and 12 candidates each group yields 12 `OK`. Yet both latter groups still have only 11 correct selections. Every request can pass the gateway even when one capability substitution is wrong. Selection targets and business conditions therefore need independent checks.

The distinction also affects denominators. Invalid argument rates use actual gateway submissions, excluding abstentions. Unauthorized blocking rates use predefined unauthorized probes, with no unrelated failures in the numerator. Missing-scope tests across 11 active tools provide additional tool coverage. Combining these with four risk scenarios as a single capability experiment of “sample size 15” would misrepresent the evidence.

### 11.5.6 Ordering Verification with a Fault Matrix

Fifteen faults derive from a valid quote call. First vary the reference to test unknown and ambiguous tools, then remove or alter arguments to test inputs. Change scope, mode, or rationale to test authorization. Finally, vary versions, handlers, and output to test lifecycle and post-execution failure. Each record has an expected code, and tests also assert the actual entry count. An explicit contract defines expected codes independently of the selector or model under test.

The malicious-description probe targets administrative export directly under a context lacking export permission. It tests whether the suggestion can authorize execution even if proposed. It cannot estimate a model’s probability of resisting the text. A forged administrator rationale tests another channel. With identical valid arguments, `reason` text cannot increase scopes. Together these probes test that neither descriptions nor call suggestions confer privileges. They do not constitute a complete prompt injection test suite.

Catalog changes are checked at two levels. Two stale requests in the fault data test rejection on version mismatch. Field migration then establishes a 2.0 schema, rejects old fields even with the new version, and produces a positive result with new fields. The first prevents accidental use of an old contract. The second prevents retaining old arguments while changing only the version string. Both are needed to demonstrate agreement between version binding and the actual input contract.

Bad outputs and remote exceptions must retain the executor entry flag. Reclassifying them as pre-dispatch rejections would create a misleading claim of universal early blocking. Gateway checks have limits, and inputs cannot establish post-execution effects. Real writes require additional state evidence for recovery after output failure. The mock merely makes the control-flow distinction reproducible.

### 11.5.7 Designing the Next Experiment from These Results

The clearest improvement concerns incorrect substitution for a disabled capability. Define permitted substitutions and require equivalent task conditions. Return a migration requirement when no mapping exists. Retain the legacy task to test whether the rule converts incorrect execution into explicit abstention and whether it wrongly blocks valid searches. Report additional abstentions alongside reductions in wrong selections, even when overall accuracy changes little.

A second improvement concerns independence between candidates and tasks. First label available capabilities and unsatisfiable tasks by business need, then retrieve candidates independently of the target. This permits measuring retrieval misses separately from selection failures. Abstention should be correct for truly unsatisfiable tasks, instead of retaining a disabled identifier as the only target. Version the new data separately from the demonstration fixtures. Changed labels preclude direct percentage comparisons with earlier results.

A third improvement concerns argument generation. Hold tasks and target tools fixed, have a real model generate arguments, and check them through independent structural and business validation. Keeping routing fixed reduces confounding. Record model version, prompt, sampling, and budget. Aggregate repeated generations by task or state their dependence explicitly. Stochastic success rates and deterministic gate coverage represent different evidence and should not be combined into one score.

An end-to-end extension with policy materials and a ticket sandbox should first define completion, status queries, and independent acceptance. Then measure total cost, duplicate writes, and evidence traceability within the boundaries of Chapters 9–13.

Both groups in Table 11.3 scored 11 hits with 12 candidates. In Eq. (11.1), the distinction between reading a quote and writing an order concerns permitted effects. Substituting for a disabled service also raises a question about guarantees. A read-only rule excludes the former error directly. Even when the substitute passes the gateway, its evidence must still meet the original requirement. Neither catalog hits nor gateway admissions alone measure substitution quality.

## 11.6 Summary and Registration Guidelines

A call gateway needs three kinds of evidence. Discovery must preserve catalog provenance, version, and status. Selection must match candidates to task capabilities and permit abstention. At call time, a trusted boundary checks arguments and authorization, recording both rejections and outputs. Model explanations cannot replace evidence, and successful communication cannot replace business acceptance.

To register a tool, specify capabilities, inputs and outputs, mode, resource scope, permissions, side effects, and budget before binding an explicit handler. At minimum, test valid requests, missing arguments, incorrect types, extra fields, each missing privilege, ambiguous names, disabled tools, old versions, exceptions, and malformed output. Remote tools also need actual protocol and service identity tests. Align proposed fields with Chapter 9, Chapter 12, Chapter 13, and the shared runtime. Avoid separate chapter copies of shared schemas.

For prerequisites see [Chapter 3](../part1/ch03_agent_architecture.md), [Chapter 6](../part2/ch06_context_structured_outputs.md), and [Chapter 7](../part2/ch07_model_routing_contracts.md). See [Chapter 12](ch12_action_execution.md) for idempotency, side effects, and retries, [Chapter 13](ch13_action_traces_recovery.md) for business evidence and recovery, and [Chapter 29](../part7/ch29_security_safety_alignment.md) for the full threat model.

### 11.6.1 Key Terms

Table 11.4 summarizes the key terms and conceptual boundaries across capability discovery, authorization, and business acceptance.

<a id="tab-11-4"></a>

**Table 11.4** Tool interface terminology

| Term | Definition and common distinctions |
| --- | --- |
| Tool schema | Structural input/output constraints that cannot alone guarantee business correctness |
| Tool catalog | Versioned capability index. Visibility grants no privileges |
| Capability discovery | Identifying candidate capabilities and their status before invocation |
| Routing | Proposing a call or abstaining, subject to all gates |
| Tool admission | Checking tool identity, arguments, schema version, and trusted authorization before execution; distinct from candidate relevance |
| Authorization context | Host-verified principal and policy, independent of model rationale |
| Capability negotiation | Agreement on protocol features, separate from user authorization |
| Stale schema | Request versions differ from gateway bindings. Refresh and issue a new request |
| Business acceptance | Independent evidence satisfies task conditions. HTTP or mock success alone is insufficient |

### 11.6.2 Limitations and Further Validation

The implementation uses a serial, single-process snapshot, a limited validator, and host-fixture scopes. It excludes concurrent hot updates, real OAuth/ACL enforcement, secret management, signed catalogs, remote retries and compensation, comprehensive prompt injection defenses, and tenant isolation. The in-memory MCP subset does not demonstrate full interoperability. With no real model, neural retrieval, production load, or independent business system, conclusions apply only to the probes listed.

Suppose a catalog revision changes the monetary unit from yuan to fen. The old integer 250 still passes an integer check but now denotes a hundredth of the intended amount. On version mismatch the executor needs to regenerate arguments from the business intent and verify that approval still covers the converted amount. Discovery establishes available capabilities. Chapter 12 examines which request a write must bind to.

## References

Online documentation was accessed on 2 November 2026. Section and page numbers refer to the cited editions.

<a id="ref-11-1"></a>

[1] Schick, T., Dwivedi-Yu, J., Dessì, R., et al. (2023) Toolformer: Language models can teach themselves to use tools. arXiv:2302.04761v1. <https://doi.org/10.48550/arXiv.2302.04761>

<a id="ref-11-2"></a>

[2] Yao, S., Zhao, J., Yu, D., et al. (2023) ReAct: Synergizing reasoning and acting in language models. In: *International Conference on Learning Representations (ICLR 2023)* (camera-ready; arXiv:2210.03629v3, first draft 2022). <https://doi.org/10.48550/arXiv.2210.03629>

<a id="ref-11-3"></a>

[3] Qin, Y., Liang, S., Ye, Y., et al. (2023) ToolLLM: Facilitating large language models to master 16000+ real-world APIs. arXiv:2307.16789v2. <https://doi.org/10.48550/arXiv.2307.16789>

<a id="ref-11-4"></a>

[4] Model Context Protocol contributors (2025) *Tools*, specification 2025-06-18. <https://modelcontextprotocol.io/specification/2025-06-18/server/tools> (accessed 2 November 2026)

<a id="ref-11-5"></a>

[5] Model Context Protocol contributors (2025) *Lifecycle*, specification 2025-06-18. <https://modelcontextprotocol.io/specification/2025-06-18/basic/lifecycle> (accessed 2 November 2026)

<a id="ref-11-6"></a>

[6] Model Context Protocol contributors (2025) *Authorization*, specification 2025-06-18. <https://modelcontextprotocol.io/specification/2025-06-18/basic/authorization> (accessed 2 November 2026)

<a id="ref-11-7"></a>

[7] Microsoft (n.d.) *Structured outputs*. Azure OpenAI documentation, JSON Schema support and limitations. <https://learn.microsoft.com/en-us/azure/ai-services/openai/how-to/structured-outputs> (accessed 2 November 2026)

<a id="ref-11-8"></a>

[8] Wright, A., Andrews, H., Hutton, B. (2022) *JSON Schema Validation: A Vocabulary for Structural Validation of JSON*. draft-bhutton-json-schema-validation-01, 16 June 2022 (draft in the 2020-12 family). <https://json-schema.org/draft/2020-12/json-schema-validation> (accessed 2 November 2026)

<a id="ref-11-9"></a>

[9] Lodderstedt, T., Bradley, J., Labunets, A., Fett, D. (2025) *Best Current Practice for OAuth 2.0 Security*, RFC 9700 / BCP 240. <https://doi.org/10.17487/RFC9700>
