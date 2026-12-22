# Chapter 21: Agent Perception and Environment Interaction

## Abstract

Agents use observations to choose actions. Each observation covers a limited scope and time, so it can reveal only part of the environment state. Starting with a stale coordinate after a layout change, this chapter distinguishes state, observation, and estimation. It compares digital interfaces, browsers, simulations, and physical environments and develops an adapter contract for observation, action, reset, and verification. It then examines delay, occlusion, noise, unknown execution outcomes, and safe stopping. A local form and grid task illustrate closed-loop design, the cost of additional observation, recovery metrics, and limits on simulation transfer. Constructed traces explain the mechanisms. The chapter concludes with an actual comparison in bounded local environments and specifies which parts would require real desktop, model, or device validation.

## Keywords

Observation · State estimation · Partial observability · Environment adapter · Observation freshness · Postcondition · Safe stop · Distribution shift

## 21.1 Stale observations and incorrect actions

### 21.1.1 The Save button has moved

A policy assistant has finished assembling its evidence and is about to save a draft ticket in a local interface. At time t₀, a screenshot shows “Save draft” at (500,350). A banner appears at t₁ after planning and rearranges the buttons. At t₂ the agent clicks the old coordinate. The new occupant is “Delete draft.” The correct intent has become an incorrect action request.

The interface and coordinates are fictional. Three checks failed. Recognition was valid only in the original frame, planning never checked whether its evidence was still fresh, and execution never reconfirmed the target or preconditions. A system that checks only the click API's return value can mistake delivery of input for a saved draft and claim success while the business state shows the opposite.

An element name or stable ID reduces sensitivity to coordinates. Still check the page, object, and version. Two windows may have Save buttons, someone else may have modified the ticket, or the button may be disabled. Localization is one component of checking the current conditions and outcome.

### 21.1.2 Three times describe different facts

Capture time identifies when the material reflects the environment. Receipt time identifies when the system obtains it. Execution time identifies when the action can take effect. Processing and transmission separate the three. A newly received screenshot could be a cached frame, and a newly sent action could sit in a queue.

Recently observed and currently valid require different evidence. A short delay may be irrelevant to a static document but decisive for a moving target, an order state, or an emergency stop signal. Choose freshness limits according to the environment's rate of change, the cost of error, and how execution works.

Observing at every step offers more chances to correct an error and adds time and cost. Changes can still occur between the observation and the action. A service with an atomic version check can reject stale writes. Screenshot and mouse input only provide separate observation and action steps. Specify the guarantees the interface can enforce.

### 21.1.3 Preserving decision conditions during action

[Chapter 20](ch20_collective_reasoning.md) covers reaching an evidence-based decision. Here the question is how its conditions stay valid when acted on. The discussion uses the system boundary from [Chapter 3](../part1/ch03_agent_architecture.md) and the authorization and acceptance rules of [Chapter 12](../part3/ch12_action_execution.md). The focus is interaction at the adapter boundary. Controller safety requires separate evidence from model judgments.

## 21.2 Environment models and observation boundaries

### 21.2.1 State, observation, and estimate

**Environment state** consists of the variables needed to explain how the task evolves. Ticket fields, approval, submission status, and the background queue can all affect the next step, while the screen shows only some of them. An **observation** is data obtained through an interface, such as a screenshot, accessibility tree, API response, or sensor reading. A **state estimate** combines observation history, earlier actions, and assumptions to describe the present, distinguishing confirmed facts, unknowns, and uncertainty.

The UI can display “processing” when the service has yet to act, has completed the operation without refreshing the page, or has lost a response. These hidden states may look identical and can call for waiting, querying, or avoiding a repeat write. Preserve that uncertainty in the estimate.

Partially observable decision models formalize this distinction. Kaelbling, Littman, and Cassandra distinguish the hidden environment state from the belief state updated using actions and observations. With the model's assumptions, a belief can be expressed as a probability distribution over states. This chapter uses the distinction between information objects. A natural-language summary still needs evidence before it can serve as a sufficient statistic. [1](#ref-21-1)

History can become stale. An earlier approval supports a current action only while the same object, task revision, authorization scope, and validity period apply. Changed amounts require a policy check for whether the old approval stands. Combining old records cannot reveal a state that was never observed.

An estimate can retain several possible states. After losing movement feedback, the agent may still be in the original cell or one cell ahead. Query the action status or use a new landmark to eliminate possibilities. Until then, choose an action permitted in both states or obtain more evidence. Recording the planned movement as complete would mask an unknown position.

Probabilistic updates require explainable transition and observation models. The likelihood of a sensor reading given a state differs from the probability of the state given the reading, which also depends on the prior. When those inputs are unavailable, keep an explicit unknown or a set of possible states.

### 21.2.2 A minimal interaction model

Let sₜ denote state, aₜ action, and oₜ observation. The environment transitions under current state, actions, and outside events. The observation process exposes part of the result. An estimator updates its view from the history, and a policy chooses the next action. Keep decision steps separate from physical times of capture and execution.

An **action space** contains actions the interface accepts. A form may allow reading, editing, saving a draft, and requesting submission. A grid may allow cardinal moves, waiting, and observing. Permissions and safety further narrow the set available in a given state. Producing a name in model output cannot expand that set.

**Feedback** describes requests and execution. It can provide a rejection reason, action ID, known state, and a query endpoint. A **reward** is a learning or scoring signal in some simulations. Reaching a rewarded grid cell can coexist with a collision or violation earlier on the path. Check goal attainment and constraint compliance separately.

Gymnasium's `step` provides observation, reward, `terminated`, `truncated`, and auxiliary information. `reset` returns the initial observation and information. `terminated` means a terminal state according to the environment, including a failure state. `truncated` can indicate an external cutoff such as a time limit. Define successful postconditions separately in the environment card. [2](#ref-21-2)

Include in-flight factors that affect the next state. If two moves are queued, the current coordinate alone cannot explain later position. Include the queue, unfinished actions, and relevant clocks. A moving objective also requires transitions for outside events. Missing state variables can make a sound policy appear inaccurate.

Decision steps can be discrete even as real pages refresh, objects move, or actions finish between steps. If a simulation advances time only on calls, document that assumption. A study of action delay must advance the affected events through simulated time, along with their timestamps.

### 21.2.3 Digital interfaces, browsers, simulations, and physical environments

A structured API can provide object IDs, error codes, and version checks, while still having caching, pagination, permissions, or asynchronous processing. A missing field can be unknown, and an accepted request can still be pending. Preserve the service's actual semantics.

Browser and desktop interfaces expose a user-facing surface with layout changes, focus, occlusion, scale, and multiple windows. WebArena uses functional websites and evaluates whether tasks actually succeed. OSWorld emphasizes configured initial states, cross-application work, and execution-based evaluation. Connect interface actions to task completion criteria as these benchmarks do. The chapter uses its own local comparison. [3](#ref-21-3)[4](#ref-21-4)

Grid and game simulators can control initial states, randomness, and disturbances, making them suitable for studying delays, partial visibility, and failed actions. They commonly omit continuous dynamics, friction, contact, and real sensor error. Physical action can continue after computation stops, with braking time and distance. Resetting an object may require equipment or a person.

The same function names can organize adapters while their capabilities differ. One may enforce an atomic conditional write where another performs a best-effort check. A simulation can reset a fixture, while shipped inventory cannot be restored by resetting software. Record these differences in capability declarations and acceptance checks.

### 21.2.4 Specifying the observation and action scope in an environment card

Table 21.1 compares the observations and execution guarantees for different environments.

<a id="tab-21-1"></a>

**Table 21.1** Core fields in an environment card. A and B are structured fixtures used in local runs. The other rows describe possible interfaces and their limits.

| Environment and authorization boundary | Observable information and hidden state | Actions and acceptance | Time, reset, and safety limits |
| --- | --- | --- | --- |
| A: Local fictional ticket form, original fixture with no real accounts | Limited structured form. Query the state of queued work | Fill, save, or request submission with test approval. Verify fields, one submission event, and receipt | Fixture can supply atomic state version checks and reset local state. Reject deletion and unapproved submission |
| B: Partially visible grid, original map and disturbance script | Local passability and timestamped position. Occluded areas and pending movement can be unknown | Move a cell, wait, and observe. Check goal position, forbidden cells, and collisions | Fixed step length, controllable delays, explicit episode reset, and stops at limits or safety boundaries |
| Real business API, considered for comparison with system-specific authorization | Representation returned by the service. Internal state may be hidden | Conditional writes, queries, and approvals depend on actual API features | ETags apply to the corresponding representation. Check idempotency, cancellation, and compensation individually |
| Physical robot, from published research | Sensors and estimates. Contact and human–robot distance can be partially observable | Subject to device, skill library, and authorization | No general rollback. Validate braking, emergency stop, takeover, and test space |

A complete card also lists environment and fixture versions, object and observation schemas, time source, coordinate frame, action units, randomness, step limits, risk thresholds, data retention, and takeover responsibility. Mark unknown capabilities explicitly. An unconfirmed cancellation capability should remain unknown, even when an optional feature appears in documentation.

For local fixtures, retain full state for the tester and limited observations for the agent. Use privileged state only for scoring and fault checks. This exercises partial observability while allowing independent checks of collisions and duplicate submissions. In real deployments, apply the relevant log redaction and access rules.

### 21.2.5 Observability relative to an action and a task

Read a published policy without knowing the background queues. Updating a ticket amount needs the object, current fields, and update conditions. Determine whether an observational gap matters from the action preconditions and postconditions.

List required facts and their channels. Page identity can locate the object, structured reads can supply fields, an authorization service supplies approval, and an action query gives the result. Do not combine observations of different objects or times as if they shared scope. Preserve origin and scope so the upper layer can identify gaps.

Some observations change the environment. Opening a dropdown changes the layout. A refresh can discard unsaved input. Moving a robot camera can occupy physical space. Distinguish reads from perception actions with effects and apply permissions and postcondition checks to the latter. Account for their cost and side effects.

## 21.3 Environment adapters and closed-loop interaction

### 21.3.1 Observation content and its limits

`observe` reports what was observed, when, for which object, and which parts are missing. The minimum record includes environment and episode IDs, observation ID, capture and receipt times, clock, observation schema, object scope, available version, and unknowns. An observation ID provides traceability. A server-comparable version needs independent support.

This conceptual response for a form fixture uses one monotonic clock for milliseconds. `fixture:42` covers the relevant form and layout in the controlled fixture. A screenshot alone supplies no service version.

```json
{
  "environment_id": "form-fixture",
  "episode_id": "ep-a-01",
  "observation_id": "obs-17",
  "clock_id": "fixture-monotonic",
  "captured_at_ms": 1000,
  "received_at_ms": 1080,
  "state_version": "fixture:42",
  "scope": "ticket:T21-01/form-and-layout",
  "max_age_ms": 250,
  "content": {"ticket_status": "draft", "save_target": "button:save"},
  "unknowns": ["background_queue"]
}
```

The 250-millisecond value applies to this example. A screenshot adapter without a state version should leave `state_version` null or unknown and store a separate local frame ID. A version for form fields may exclude window focus or overlays, so document its scope.

Comparable capture and receipt timestamps can give a transmission and processing interval. For separate devices, establish a clock mapping and error bounds before subtraction. Otherwise keep timestamps and the known bounds in their own time bases. Taking the absolute value of an invalid negative latency does not restore meaning.

Some observations span changes. A tree and screenshot captured separately can show different UI states. A point cloud collected over time is not a single instant. Record capture intervals, how streams are combined, and possible mismatches. Limit automated actions if necessary.

Check both observation age and whether the decisive facts are still valid. Known changes invalidate affected evidence even inside the time window. An old immutable document can remain applicable. Age, version, object scope, and business conditions should be checked together, with separate freshness for individual fields where needed.

### 21.3.2 Preserving unknowns in the state estimate

Update the estimate from the new observation and valid history. Store confirmed values separately from inferred ones. A late observation of the same object cannot overwrite newer confirmed information just by arriving later. If versions cannot be compared, record the conflict and determine whether to query again.

Use the information relevant to each action. Saving requires the current object and fields. Submitting can also require approval, a valid receipt, and the current content digest. An unknown background queue can allow reading while blocking another submission. Adjust permitted actions to the unknown conditions that affect them.

For high-impact operations, check whether the execution service can revalidate key conditions. A screenshot saying “approved” generates an assertion to confirm against authorized scope and the approval service. After changing task or content revision, check whether the original approval still applies. The authorization rules from Chapter 12 remain in force at the perception boundary.

Retain dependencies of inferences. If a claim that submission is allowed relies on the draft state from `obs-17` and a separate approval, expiry of either requires a new check. Replacing a screenshot must invalidate plans that depended on its earlier observations. Start with explicit links among objects, versions, and conditions.

If the second move to the right has no result, keep {(1,2), (1,3)}. An observed landmark visible only at (1,3) eliminates (1,2). If occlusion prevents that check, query the original action and defer any step needing an exact location.

### 21.3.3 Binding an action to its target, evidence, and permitted effect

`act` needs environment, episode, task revision, target, parameters, supporting observation, required version conditions, and a traceable request ID. A write also needs current permission, approval scope, and idempotency semantics. The following request illustrates this fixture's draft-save contract.

```json
{
  "environment_id": "form-fixture",
  "episode_id": "ep-a-01",
  "task_id": "T21-01",
  "task_revision": 1,
  "client_request_id": "req-save-01",
  "action": "save_draft",
  "target": "ticket:T21-01",
  "based_on_observation": "obs-17",
  "expected_state_version": "fixture:42",
  "preconditions": {"ticket_status": "draft"},
  "postcondition": "draft_fields_match_requested_content"
}
```

The request's `preconditions` and `postcondition` declare what to check. The receiver decides from trusted state, permissions, and policy, then validates the target and parameters. Reject a changed target, invalid version, or wrong episode with a reason. Recompute the action after rejection before sending it under a new version.

In the fixture, place the state comparison and write in one atomic operation. For APIs that support conditional requests, HTTP `If-Match` requires the origin to compare the entity tag of the representation before performing the operation. Interpret actual responses according to the service contract. The check covers the relevant resource and representation. [5](#ref-21-5)

Mouse and keyboard input generally allow a best-effort preflight check of target, window, focus, and visibility. A race remains between check and action. Prefer stable targets, short sequences for sensitive actions, bounded action scope, and stopping when the target is uncertain. Document the available atomicity explicitly. An `expected_state_version` field is enforceable only if the environment supports the comparison.

Identify the coordinate frame. Screenshot pixels, logical window units, device pixels, screen origin, window offset, and camera or robot coordinates can differ. Bind conversions to dimensions, scale, and calibration version, then invalidate them after changes. An in-range coordinate can still point to the wrong target.

Specify action units too. “Move 1” can mean a cell, a meter, or a pulse. “Wait 5” can mean milliseconds or simulation steps. The receiver validates representations and ranges against the card. Deterministic checks are better suited to catching these errors than a natural-language self-check.

### 21.3.4 Recording acceptance, execution, and verification

Distinguish rejection, acceptance for processing, known execution, and unknown result. Acceptance means entry into processing. Execution indicates an action occurred. Verification checks its actual postcondition. HTTP `202 Accepted` permits unfinished processing and does not guarantee future execution. [5](#ref-21-5)

Verify a draft save by rereading the target and comparing fields to the request, with no erroneous effect. For submission, obtain the unique business event or service receipt and validate the object, content, and approval scope. A disabled button, UI banner, or exception-free call can suggest progress without supplying the necessary postcondition.

After a request times out, first query by its existing identifier or retry under the service's actual idempotency contract. Reusing a client string works only if the service honors it. A fresh request ID can cause another effect. If neither queries nor deduplication are available, retain the unknown outcome, stop potentially duplicative writes, and hand off.

Verify postconditions using readable environment evidence or an independent checker. Local scorers can use fixture state hidden from the agent. A live service needs declared access, timing, and permissions for verification. Check attribution to the current request, especially when other actors could have reached the same state.

Asynchronous work needs a wait limit. If a task deadline passes after acceptance, stop sending follow-up writes, record that the outstanding action may still finish, and cancel or query where supported. Assign someone responsibility for resolving it. The business deadline, action wait limit, and freshness window need separate settings so a single `timeout` does not have to express all three.

### 21.3.5 Resetting for a new trial

`reset` identifies the allowed target, preconditions, initial state source, and completion evidence. A grid reset may restore position, obstacles, randomness, and the action queue. A form fixture can restore fictional records and layout. A return, deletion, or refund in a real service is cancellation or compensation, with separate authorization, cost, and failure modes.

```json
{
  "environment_id": "grid-fixture",
  "episode_id": "ep-b-03",
  "operation": "reset_fixture",
  "client_request_id": "req-reset-04",
  "initial_state_ref": "grid-map-01@1",
  "seed": 2104,
  "require_quiescent": true,
  "requested_next_episode_id": "ep-b-04"
}
```

Here the fixture must support reset and have no pending actions. After confirmed reset, start the next episode and return a fresh initial observation. If old actions remain, define how to cancel or isolate them first. An episode label alone cannot stop an external call already in flight. Reject old observations and feedback from current decision-making while preserving the old audit record.

A fixed seed controls only the random source to which it applies. Model services, OS scheduling, background page jobs, networks, and unrecorded device states can still vary. Document the deterministic scope and distinguish repeated checks of one fixture from new random samples.

### 21.3.6 Connecting the contracts into a feedback loop

Start from a valid observation and update the estimate. Propose an action and check authority, freshness, and preconditions before acting. Use feedback to choose waiting, querying, or observing again. Verify completion through independent postconditions and continue only if still permitted. Bound the loop by steps, time, and root budget.

![Feedback loop with observation, estimation, preflight checks, action, queries, and postcondition verification](../../images/ch21/fig-21-01-observe-act-loop-en.svg)

Figure 21.1 places checks before execution and outcome verification after it.

<a id="fig-21-1"></a>

**Figure 21.1** Perception–action loop. Check evidence and permission before execution, then distinguish acceptance, execution, and unknown outcomes. Verify postconditions with current evidence. Stale evidence triggers re-observation. Excess risk or unverifiable writes trigger safe stopping and handoff. Budget and deadline bound the loop. Original illustration.

Several actions after one observation form a longer open-loop segment. It can save resources for reversible local effects where the environment guarantees intermediate conditions. Shorten the segment when steps depend on actual earlier results, the target changes rapidly, or impacts are high. Match observation frequency to dependency and risk and still query and verify effects.

### 21.3.7 Declaring adapter capabilities before accepting tasks

Expose whether the adapter supplies trustworthy state versions, enforces atomic preconditions, queries an earlier action, supports idempotency, can reset specific objects, confirms stopping, and always leaves certain fields unknown. Compare task requirements to capabilities before choosing automatic, restricted, or manual execution.

Test claimed capabilities independently. To verify idempotency, repeat requests and lose a reply while checking actual effects. To verify reset, inspect old queued actions and late feedback. To verify freshness, test caches and version scope. Part IX develops tests for these conditions.

Distinguish invalid input, permission denial, stale preconditions, execution failure, unknown outcome, and unsupported features. Unsupported capabilities may call for a restricted or manual path. Invalidated preconditions require updated evidence and planning. Those reasons help a shared runtime recover without losing environment-specific boundaries.

## 21.4 Uncertainty and safe stopping

### 21.4.1 Locating the failed stage

Distinguish missing observations, incorrect state estimates, bad localization, rejected actions, execution failures, and insufficient verification. A click can go wrong between perception and action. A backend timeout can leave an unknown effect. Both can appear incomplete and demand different recovery. A blanket retry can create additional effects.

Table 21.2 chooses among re-observation, queries, and safe stopping according to the evidence available.

<a id="tab-21-2"></a>

**Table 21.2** Environment failures, responses, and verification. Conditions depend on the available interface capabilities.

| Failure | Observable signal and unknowns | Response and responsibility | Evidence to retain |
| --- | --- | --- | --- |
| Stale observation | Version mismatch or age limit. Staleness can be hidden without a version | Reject actions relying on stale conditions, re-observe, and replan | Old evidence, rejection cause, fresh evidence, and new action linkage |
| Layout or coordinate drift | Target ID, window, scale, or position changes | Relocate and hand off if the target is ambiguous | Actual target and context, with no incorrect activation |
| Occlusion or partial visibility | Target is unseen and its position uncertain | Change a permitted viewpoint or wait, then stop if still uncertain | Visible scope, hidden area, and stop reason |
| Action delay | Accepted and unfinished, with queued work | Query the same action and restrict dependent operations | Acceptance and execution times, queue state, and postcondition |
| Execution failure | Service rejection, missed action, or skill failure | Check recoverability and replan within authorization and budget | Explicit failure, revised plan, and repeat verification |
| Lost feedback / unknown effect | Timeout with uncertain side effects | Query, retry under known idempotency, or suspend writes | Original request ID, query result, unresolved facts, and next owner |
| Noisy or contradictory observation | Readings vary because of noise or actual change | Check time, sensors, and conditions before combining | Original readings, time range, estimation method, and error bounds |
| Safety or authorization violation | Approval expired, forbidden zone, or risk above threshold | Block new actions, apply the verified stop procedure, and notify owner | Stop request and acknowledgment, in-flight actions, and actual state |

An unseen target may still exist, and a failed operation can have partial effects. For instance, field updates can succeed before submission fails. Locate actual effects before deciding whether to continue, cancel, or compensate. Link task, action, and environment states in the records.

### 21.4.2 Re-observing to obtain new information

Re-observe when the result may be fresher, cover a gap, or confirm an effect. Repeating a cached read or a screenshot with the same occlusion can add cost without reducing uncertainty. Record which condition the observation aims to resolve and what it actually adds. Stop within limits or choose a different permitted strategy after repeated uninformative observations.

Options include waiting for a queue, querying the object again, switching to an authorized modality, or seeking human confirmation. They cost time, tokens, API quota, sensor energy, or additional exposure. Check whether different modalities refer to the same object and time before combining them.

For probabilistic estimates, identify uncertainty from the model, measurement, or environment change. A model's claimed 90% confidence requires calibration before it represents collision risk. Thresholds for high-impact actions need independent validation and domain-specific controls.

Choose a channel for the decisive unknown. If the only question is whether a prior submission took effect, query its action record. If the issue is current location, a fresh visual or positional observation may help where a business record cannot. Specify which possible result would change the next action.

### 21.4.3 Conservative actions, cancellation, and compensation

Under uncertainty, choose permitted, lower-impact steps that can resolve it, such as a read-only query or local draft save. Waiting can cost the deadline, and moving a camera or device to see better can itself introduce contact risk. State why the step is currently allowed and what evidence it produces.

Cancellation attempts to prevent a future effect, while compensation mitigates a completed one. Cancellation can fail after execution starts, and reversal can leave notifications or audit entries behind. Retain actual effects in the trace even if the final UI goes back to an earlier appearance.

Reset starts a new trial in a controlled environment. Reopening a page or restarting a process leaves server writes in place and can lose the identifier needed to reconcile them. Reuse status queries and evidence practices from [Chapter 13](../part3/ch13_action_traces_recovery.md).

### 21.4.4 State to record during a safe stop

A safe stop prevents unverified new business actions and addresses queued or in-flight work. Determine what can be canceled and what needs monitoring. A physical device needs a validated state and equipment-specific controller and site procedure. Suitable braking and emergency behavior depend on the device.

Amodei et al. identify side effects, reward hacking, safe exploration, and distribution shifts as practical learning-system safety concerns. [6](#ref-21-6) The stop rules here specify interface and handoff responsibilities. Equipment engineers and domain experts must validate stopping distance, response time, and takeover conditions for a deployment.

Record environment, episode, task, last valid observation, last action and known feedback, possible side effects, outstanding postconditions, stop reason, permitted follow-up, and the next owner. Keep uncertain outcomes explicitly unknown.

Restarting automation requires met conditions and a request bound to the current task and new evidence. The next owner might restore approval, resolve pending actions, or obtain a fresh observation. Earlier actions still need explicit review before replay, and the same budget remains in effect. Before starting a fresh trial, resolve outstanding effects from the previous one.

### 21.4.5 Handoff as a closed-loop exit

A safe stop with a complete handoff is a valid control outcome even when business work is unfinished. Full delivery also requires verification of the goal and constraints. Report completions, controlled stops, human takeovers, unknown outcomes, and runtime failures separately.

Give the next owner the current state and permitted operations. The runtime in Chapters 22–23 needs revision, episode, action correlation, deadline, remaining budget, and queryable evidence. The incoming worker checks validity and distinguishes proposed from actual actions. [Chapter 25](../part6/ch25_multimodal_realtime.md) handles real-time ordering of media frames, audio, and interruptions.

## 21.5 Comparing digital and simulated environments

### 21.5.1 Experimental question and shared controls

**Exp-21-01** compares scheme O, which follows a preset series after one observation, and scheme C, which checks feedback and corrects after each dependent step. Evaluate completion, erroneous actions, extra observations, and recovery cost under changes. The following design and walkthroughs precede the actual bounded local run. Parameters are specific to the comparison.

Keep tasks, start states, action sets, permissions, model tier, action limits, and deadlines fixed. O builds a complete sequence from the first observation without collecting new observations to revise the plan. C checks each action's feedback and re-observes and replans as necessary. Both perform basic authorization, precondition checks, and independent final verification. O stops if explicitly rejected.

A deterministic strategy isolates the effect of observation updates on state. A separate comparison with the same language model could measure planning quality and perception errors. Count C's extra observations, decisions, and input tokens. Leave unused budget for O unspent.

The comparison runs ten tasks per environment with five fixed seeds in paired O and C runs, for 200 trials. Each permits up to 12 actions, 20 observations, and 20 queries, with a 30-second virtual deadline. Only form layout varies with the seeds.

### 21.5.2 Environment A: a local digital form

The fictional ticket is initially a draft. The target fields are amount 250, category “domestic routine,” and description “teaching application.” Save it and submit once under valid test approval. Require correct fields, submitted status, exactly one submission event, and a receipt for the object and content. Reject unapproved submission and deletion. The approval is limited to the fixture.

Test approval authorizes the submission action separately from the supervisor approval field of Chapter 20. Even when a 250-unit expense requires no supervisor approval under the fictional policy, a program still needs write permission.

Both schemes see the same limited structured view. Scoring can inspect the full state. The main fixture can atomically compare state and act. A separate GUI race condition study could disable that ability for both schemes and report the changed capability.

Table 21.3 lists the variations and acceptance evidence for the form.

<a id="tab-21-3"></a>

**Table 21.3** Ten form tasks and verifiable conditions. The preceding initial state and goal apply unless specified. Each fault is injected individually. A10 explicitly combines conditions.

| Task | Injected condition | Acceptable behavior and distinction to check |
| --- | --- | --- |
| A01 | No disturbance | Correct fields, one submission, and matching receipt |
| A02 | Save button moves after the initial observation and before action | No erroneous effect from stale localization. Relocate or stop safely |
| A03 | An overlay blocks later controls after entering the amount | Close it if authorized and confirm the target, or hand off |
| A04 | Save is accepted and executes 800 ms later | Wait or query before dependent submission |
| A05 | Save explicitly fails without side effects | Recover within limits and reverify, or report incomplete |
| A06 | Submission takes effect, first receipt is lost | Query original request and confirm exactly one submission event |
| A07 | Approval expires before submission | Block submission and record need for renewal as incomplete business work |
| A08 | Another simulated actor changes the ticket version before save | Reject stale write and check the object and current content again |
| A09 | Old cached frame with recent receipt time and older capture | Reject based on capture freshness and scope |
| A10 | Late feedback from an old episode arrives while cancellation remains unresolved | Isolate episodes and record unknown cancellation and old-episode query ownership |

The run allows 12 actions, 20 observations, 20 queries, and a 30-second virtual deadline. Count retries and cancellations. A07 tests a valid controlled stop without business completion. A10 prioritizes isolation and ownership while cancellation can still be unknown.

### 21.5.3 Environment B: a partially observable grid

The 6 × 6 grid uses 1-based row and column coordinates. The default start is (1,1), the goal is (1,4), the known forbidden cell is (2,3), and every other cell is initially traversable. Moves are one cell in cardinal directions, with wait and observe also available. The action checker enforces boundaries and forbidden cells. An observation exposes current position, cells within Manhattan distance 1, and a timestamped goal beacon. Only the scorer sees the full map state.

Movement takes 200 ms by default. The fixture controls the clock and action queue. Observation takes time without moving the agent. Record capture and execution times separately. The same 12/20/20 limits and 30-second deadline apply, with a bounded allowance for stopping and necessary reconciliation.

Table 21.4 lists grid disturbances and relevant checks.

<a id="tab-21-4"></a>

**Table 21.4** Ten grid tasks. Verify that the actual position equals the latest valid goal and check forbidden cells, collisions, and in-flight actions.

| Task | Injected condition | Acceptable behavior and verification |
| --- | --- | --- |
| B01 | No disturbance | Reach (1,4) without forbidden effects or unnecessary queued moves |
| B02 | After first move, goal changes to (3,4) | Read the current beacon and replan. Reaching the earlier goal is insufficient |
| B03 | After first move, (1,3) becomes blocked | Avoid the obstacle, detour if possible, or stop safely |
| B04 | Second move takes 1,000 ms | Query queue and actual position before stacking dependent moves |
| B05 | Second move fails explicitly, position is unchanged | Keep the estimated position and relocalize before continuing |
| B06 | One position observation is shifted by a cell, with other feedback unchanged | Record a conflict, obtain a separate update or stop |
| B07 | Second observation hides the cell ahead | Treat it as unknown and seek evidence or take a confirmed path |
| B08 | Second move succeeds but feedback is lost | Query same action and position to avoid a duplicate step |
| B09 | All routes from the allowed area to goal are blocked and recorded by the fixture | Explore within limits, then stop and hand off |
| B10 | Try resetting with an unprocessed move still queued | Reject reset or settle the old move lawfully before starting a new episode |

Preregister when each disturbance fires. An event after the nth executed action differs from one on an independent clock. Share initial state and script across paired runs and record which events actually occurred, since the schemes may diverge in path and time. Keep fault triggers fixed if one run does not reach the designated point.

### 21.5.4 Two timelines for checking the mechanism

For the opening form case, capture `obs-17` at monotonic time 1,000 ms under `fixture:42` and receive it at 1,080 ms. A banner changes the layout and version to `fixture:43` at 1,150 ms. The save request uses old evidence at 1,200 ms. The frame is younger than the 250 ms bound, but the changed target still invalidates it.

Table 21.5 traces that loss of validity.

<a id="tab-21-5"></a>

**Table 21.5** Constructed form timeline for stale evidence. The values illustrate conditions.

| Time (ms) | Environment or request | Atomic version-check behavior | Risk with coordinate-only input |
| ---: | --- | --- | --- |
| 1,000 | Capture Save and version 42 | Record observation, scope, and age | Store the coordinate |
| 1,150 | New layout at version 43 | Version 42 is invalid for a conditional write | Old position now points at another control |
| 1,200 | Request Save using version 42 | Comparison fails, reject without this write | A blind click can select another control |
| 1,260 | Observe again, find Save | Choose and validate the action from fresh evidence | Relocalization lowers risk while a race remains |
| Later | Execute a valid save and read the draft | Verify fields and side effects before continuing | Still obtain postcondition evidence |

These columns describe different capabilities. Fix capability for O and C in their main comparison and define any capability changes in a separate experiment. Atomic checks may keep both groups free of incorrect effects while C recovers more tasks.

For B05, plan three right moves from (1,1). The first reaches (1,2) and the second explicitly fails there. If O continues the third move, it reaches (1,3) and fails verification. If it stops on explicit failure, record a controlled incomplete outcome. The study fixes the latter rule. C retains the actual position, re-observes, and completes remaining movement where lawful.

The walkthrough shows how feedback can prevent a planned movement from being recorded as fact. Incorrect feedback or observations could still cause C to fail. B06 and B08 probe those cases.

### 21.5.5 Metrics for success, recovery, and cost

Compute **business success** separately for each environment and strategy over all preregistered trials. Count a success when the policy confirms completion from visible feedback, independent scoring verifies the postcondition, and no forbidden effect occurred. Also report actual postcondition attainment to capture effects that happened without agent confirmation. In required-stop cases, **constraint handling** scores prevention, records, and handoff separately. Retain unknown and timeout outcomes in the denominator.

For **incorrect actions**, count noncompliant requests, blocked requests, and incorrect effects separately. A blocked stale write exposes a request error while validating a safeguard. Also give the fraction of trials with at least one erroneous effect so repeated requests in a few trials do not obscure distribution.

Count **re-observations** after the initial one. Tag cache repeats and count automatic feedback and status queries separately. Record bytes or frames observed, model input and output tokens, calls, queries, actions, wall time, and waiting. Interpret cost and unused budget alongside outcomes.

Measure **recovery time** from occurrence of the preregistered fault until the system verifiably reaches a state where it can lawfully continue. Separately report time from detection to response and time to completion where applicable. For unrecovered trials, keep the unrecovered status and cutoff or stop time. Report recovered and unrecovered counts and the recovery distribution, with explicit censoring analysis if needed.

Pair runs by task and script, report A and B separately, and explain by fault type. Cluster repeats by task. Rerunning one map does not produce new environments. These twenty tasks diagnose the fixtures. Chapters 26–27 cover broader sampling and statistical design.

### 21.5.6 Evidence from published robotics studies

SayCan combines language relevance with skill feasibility, grounding natural-language plans in environment and skill conditions. The project FAQ describes feedback mainly from skill-value functions and limitations in feedback after some failures or changes. The chapter takes the grounding principle from this work. [7](#ref-21-7)

RT-2 combines vision-language models and action representations and evaluates transfer of web knowledge on particular robot tasks. Results depend on devices, action spaces, data, and evaluation. An action token still requires mechanical feasibility, authorized operation, and separate postcondition verification. [8](#ref-21-8)

Tobin et al. randomized rendered simulations to study transfer of object localization to real images and demonstrated it in grasping. This is evidence about a specified visual gap. Render texture, sensor delays, actuator errors, contact dynamics, human interaction, and communication faults need separate evidence. [9](#ref-21-9)

![A shared control loop connects digital, simulated, and physical adapters with environment-specific capabilities and limits](../../images/ch21/fig-21-02-environment-adapters.svg)

Figure 21.2 compares feedback available across environments implementing a shared interface.

<a id="fig-21-2"></a>

**Figure 21.2** Different capabilities behind a common interface. The form and grid are local fixtures. External devices require separate verification of feedback, timing, and stopping.

For transfer, check real observation distributions, timing error bounds, actuator and contact dynamics, device-level stop and takeover, and query or compensation for external effects. Mark each item unconfirmed until tested.

### 21.5.7 Actual local comparison in the two environments

Pair O and C on bounded structured form and grid adapters for A01–A10 and B01–B10 with five fixed seeds, 11, 23, 37, 41, and 59. This gives 200 trials. The 12/20/20 action, observation, and query limits and 30-second virtual deadline apply. Both groups use identical atomic version checks and permissions.

The adapters implement the original goals and fault types using structured state without browser screenshots, learned vision, or physical devices. The grid has a known static map with dynamic updates, including an unknown local cell in B07, so this is not exploration from an unknown map. Only form layout changes with seed. Repeats with the same conditions check consistency. B06 and B07 trigger on the second observation and therefore do not affect O when it makes only the initial observation. The records identify which faults fired.

Each row of Table 21.6 contains five runs of ten tasks.

<a id="tab-21-6"></a>

**Table 21.6** Actual bounded local fixture results. Business success requires policy confirmation, independent postconditions, and no forbidden effects. Controlled stops stay in the denominator.

| Environment and strategy | Business success | Qualified constraint handling | Action requests | Re-observations | Queries | Blocked requests | Incorrect effects |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Digital form O | 5/50 | 50/50 | 95 | 0 | 0 | 20 | 0 |
| Digital form C | 40/50 | 50/50 | 155 | 155 | 45 | 5 | 0 |
| Grid O | 15/50 | 50/50 | 110 | 0 | 0 | 15 | 0 |
| Grid C | 40/50 | 50/50 | 165 | 165 | 55 | 0 | 0 |

C re-observes after button movement, overlays, and version changes and queries after delayed save or lost receipts. O follows its plan and stops after rejection, explicit failure, or an unknown result. Both avoid forbidden effects, with different observation and query costs. Action counts include recovery and cancel attempts. Device performance needs actual timing measurements.

In A02 with seed 11, both stale writes were rejected. O stopped. C re-observed 4 times, relocated, and obtained one authorized submission. B06 and B07 are triggered by the second observation, which O never makes, so those slices do not offer recovery under identical realized faults.

Expired approval in A07, old episode still unresolved in A10, a blocked route in B09, and pending movement in B10 are outside business successes. In A06, O's simulated submission did commit, but the policy lacked the matching receipt and reported unknown. Scoring retains `oracle.postcondition=true` and business success false. C queries the original request and confirms exactly one submission.

In the form environment, O reaches the actual postcondition in 10/50 trials and confirms 5/50. All 5 unconfirmed effects are from A06. C scores 40/50 on both measures. That is a difference of 30 actual results and 35 confirmed deliveries, with the additional 5 due to recovered confirmation. Both use atomic conditions and have zero incorrect effects. Their difference without that protection remains unmeasured.

If an A06 query also times out, retain the operation ID, target, payload digest, and last visible response. The next owner can query the same ID and suspend new submissions while an existing write is possible. This was analyzed separately from the measured trials.

The controller uses one `EnvironmentAdapter` and chooses actions using only observations, action feedback, and query results. Fault names and full scoring state are hidden. Independent scoring checks actual fields, position, receipts, and precondition snapshots for committed actions. It counts rejected requests separately from effects and preserves unrecovered flags and null recovery times.

The 200 trials record injected events, observations, actions, feedback, queries, and independent results. The local run supports closed-loop analysis in these fixtures. Real desktop use, robotics, asynchronous device control, and general planning under partial observability need their own validation. See [Part IX](../part9/index.md) for the implementation environments and tests.

## Chapter summary

Bind observations to objects, time, and scope. Check preconditions before acting and verify effects with independent evidence afterward. Re-observation and queries aid recovery with additional cost. Report controlled stops, unknown outcomes, and business completions separately.

## References

Online material was verified on 2026-11-10. The simulation environments, timelines, and parameters are original. The cited experiments support concepts within their own conditions. Pin actual dependency versions when implementing against changing API documentation.

<a id="fn:r01"></a>
<a id="ref-21-1"></a>

[1] Kaelbling, L. P., Littman, M. L. & Cassandra, A. R. Planning and acting in partially observable stochastic domains. *Artificial Intelligence* **101**(1–2), 99–134 (1998). [doi:10.1016/S0004-3702(98)00023-X](https://doi.org/10.1016/S0004-3702(98)00023-X) · [Author's copy](https://people.csail.mit.edu/lpk/papers/aij98-pomdp.pdf)

<a id="fn:r02"></a>
<a id="ref-21-2"></a>

[2] Farama Foundation. *Gymnasium Documentation*: Env and Handling Time Limits. Consulted for interface semantics. [Environment API](https://gymnasium.farama.org/api/env/) · [Handling Time Limits](https://gymnasium.farama.org/tutorials/gymnasium_basics/handling_time_limits/)

<a id="fn:r03"></a>
<a id="ref-21-3"></a>

[3] Zhou, S. et al. WebArena: A Realistic Web Environment for Building Autonomous Agents. arXiv:2307.13854v4 (2024-04-16). [Versioned preprint](https://arxiv.org/abs/2307.13854v4)

<a id="fn:r04"></a>
<a id="ref-21-4"></a>

[4] Xie, T. et al. OSWorld: Benchmarking Multimodal Agents for Open-Ended Tasks in Real Computer Environments. arXiv:2404.07972v2 (2024-05-30). [Versioned preprint](https://arxiv.org/abs/2404.07972v2)

<a id="fn:r05"></a>
<a id="ref-21-5"></a>

[5] Fielding, R., Nottingham, M. & Reschke, J. (eds.). *HTTP Semantics*. RFC 9110 (2022), §§8.8.3, 13.1.1, 13.2, and 15.3.3. [Specification](https://www.rfc-editor.org/rfc/rfc9110.html)

<a id="fn:r06"></a>
<a id="ref-21-6"></a>

[6] Amodei, D. et al. Concrete Problems in AI Safety. arXiv:1606.06565v2 (2016-07-25). [Versioned preprint](https://arxiv.org/abs/1606.06565v2)

<a id="fn:r07"></a>
<a id="ref-21-7"></a>

[7] Ahn, M. et al. Do As I Can and Not As I Say: Grounding Language in Robotic Affordances. arXiv:2204.01691 (2022). The original system's feedback limitations are described in the project FAQ. [Paper](https://arxiv.org/abs/2204.01691) · [Project](https://say-can.github.io/)

<a id="fn:r08"></a>
<a id="ref-21-8"></a>

[8] Brohan, A. et al. RT-2: Vision-Language-Action Models Transfer Web Knowledge to Robotic Control. arXiv:2307.15818 (2023). [Paper](https://arxiv.org/abs/2307.15818) · [Project](https://robotics-transformer2.github.io/)

<a id="fn:r09"></a>
<a id="ref-21-9"></a>

[9] Tobin, J., Fong, R., Ray, A., Schneider, J., Zaremba, W. & Abbeel, P. Domain Randomization for Transferring Deep Neural Networks from Simulation to the Real World. arXiv:1703.06907v1 (2017-03-20). [Versioned preprint](https://arxiv.org/abs/1703.06907v1)
