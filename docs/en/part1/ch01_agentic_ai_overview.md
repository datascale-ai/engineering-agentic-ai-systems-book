# Chapter 1: Introduction to Agentic AI

## Abstract

Agentic AI systems organize model capabilities into a goal-directed process that uses external feedback to select actions over time. A decision model relates goals, observations, state, actions, and constraints. Under partial observability, the value of acquiring information depends on the decisions it can change. Literature research and software maintenance illustrate two forms of feedback. The chapter distinguishes model capability, control structure, and autonomy, then examines the choice of control mechanisms, task acceptance, and the allocation of control between people and systems. Information services, organizational workflows, multi-agent collaboration, and physical environments impose different requirements. The resulting vocabulary for comparing systems and identifying design boundaries provides a basis for the chapters on architecture, model interaction, agent capabilities, runtimes, and governance.

## Keywords

Agentic AI · Feedback control · Task state · Partial observability · Autonomy · Human–AI collaboration

## 1.1 Agents and their control model

### 1.1.1 Classical definitions and the scope of this book

The concept of an agent predates large language models (LLMs). Classical artificial intelligence (AI) treats an agent as an entity that perceives its environment and acts on it [5](#ref-1-5). Research on software agents has examined autonomy, reactivity, proactiveness, and social ability [6](#ref-1-6) and proposed criteria for distinguishing agents from other programs [2](#ref-1-2). Under a broad definition, some deterministic controllers qualify as agents.

For the engineering problems in this book, we use a narrower working definition. **An agentic AI system maintains task state, selects actions in response to observations, and uses feedback to decide whether to continue, change course, hand off the task, or stop, subject to a given goal and constraints.** An LLM may interpret a request, plan, or propose actions. The system as a whole is responsible for enforcing permissions, storing state, executing actions, and verifying results. This working definition provides a basis for organizing the engineering problems discussed in the book; it is not the only classification across all research fields.

The mapping from percepts to actions can depend on the entire interaction history [5](#ref-1-5). Even when two observations are identical, different prior actions can make different next steps appropriate. Two searches may return the same empty result. On a first attempt the system may broaden the search, whereas once it has exhausted all authorized sources it must report a gap in the evidence. A controller that retains no search history may repeatedly issue the same query after an empty result, whereas a stateful closed-loop agent records attempted queries and returned status in task history so it can reformulate the query or report insufficient evidence.

Classical agent designs differ in the information they use to choose an action [5](#ref-1-5). A simple reflex agent maps the current percept directly to an action. A model-based reflex agent also maintains an estimate of the current situation using knowledge of how the environment evolves and how actions affect it.

A model in this sense describes the environment, and rules or a transition table can serve this purpose. A language model can predict a plausible continuation of a conversation without knowing which transition took place. After a refund request times out, for example, “the application was submitted” may sound plausible whether or not the service created a record. The agent should mark the outcome as pending verification until it obtains authoritative evidence.

A goal-based agent considers whether the consequences of a proposed action lead to a desired state. Several paths may reach that state, or none may guarantee success. A utility-based agent can rank outcomes by preference and compare expected utilities when probabilities are available. Learning concerns how experience changes these mechanisms. An agent can learn reflex rules from data, and a planner can use a hand-coded model of the environment. Model size, capacity to learn, and discretion over actions can therefore vary independently.

Figure 1.1 shows how the system checks a proposed action before execution and incorporates feedback from the environment into task state.

![The goal and constraints guide action selection. The executor checks each proposal before acting on the environment. Observations update task state, and the controller may continue, wait, or stop.](../../images/part1/fig-01-sample-control-loop-en.svg)

<a id="fig-1-1"></a>

**Fig. 1.1** A minimal feedback loop. Waiting and stopping are valid outcomes. Each proposed action must pass a pre-execution check. The components are independent of any particular framework's classes or functions

Figure 1.1 illustrates the control components through an order-processing example. The same structure also applies to research tools and code execution environments. Let $s_t$ denote internal task state at time $t$, $o_t$ the new observation, $a_{t-1}$ the action actually issued at the preceding step, and $g$ the goal. The update function $U$ combines the previous state, action, and feedback. The policy $\pi$ then proposes an action $\widetilde a_t$.

$$
s_t=U(s_{t-1},a_{t-1},o_t),\qquad
\widetilde a_t\sim\pi(\,\cdot\mid s_t,g).
\tag{1.1}
$$

Rules, a planner, a language model, or a combination of the three can implement the policy. The executor computes the set of permitted actions $\mathcal A_{\mathrm{allowed}}(s_t,u_t)$ from the authenticated principal $u_t$ and the current task state. A proposal can become the executed action $a_t$ only if it passes the applicable checks.

Depending on the reason for a failed check, the system should wait for confirmation, gather evidence, or explicitly decline the request. Rephrasing the proposal must not serve as a way around the restriction. Enforcing constraints as a pre-execution code gate differs fundamentally from instructing a model in text not to exceed its authority: the former is adjudicated by the runtime against identity and state, whereas the latter stays inside candidate generation. Equation (1.1) separates component responsibilities without prescribing a model or framework.

State updates, proposal generation, and execution checks can be implemented and tested independently. A research assistant may have permission only to search and read. A coding assistant may also edit files and run tests in a temporary directory. In the refund system discussed later, the permitted actions vary with the user's identity, the order version, the confirmation status, and the business rules.

Placing these components inside a loop also separates open-loop generation from bounded closed-loop control. Single-turn open-loop generation outputs text without observing whether external systems accepted an action and has no built-in mechanism for determining whether the external task has been completed. A controlled closed loop requires pre-execution legality checks before each action, recordable observations after external actions, and explicit termination upon reaching the goal, exhausting the budget, receiving cancellation, or hitting an escalation condition. A loop lacking explicit stopping rules and boundary checks amplifies errors rather than yielding a reliable system.

### 1.1.2 Task state and partial observability

A count of the tools a system can call reveals little about how effectively it acts as an agent. More informative questions concern the clarity of its goal, the feedback each action yields, and how that feedback informs later decisions. Table 1.1 illustrates seven aspects of the same control model in two settings.

<a id="tab-1-1"></a>

**Table 1.1** Seven aspects of an agentic system

| Aspect | Literature research | Processing a business request |
| --- | --- | --- |
| Goal | Compare methods and document sources and conditions of applicability | Create a valid request after explicit confirmation of the proposed action |
| Environment and observations | Search collections, documents, and retrieved content | Business systems, rules, and user input |
| State | Sources consulted, claims supported, and open questions | Verified object version, authorization, and operation ID |
| Actions | Search, read, clarify, and organize findings | Look up, preview, submit, and verify |
| Feedback | Whether the sources cover the required comparison conditions | Eligibility, reasons for rejection, and acceptance status |
| Constraints | Permitted sources, search budget, and reporting requirements | Objects owned by the user, action permissions, amounts, and deadlines |
| Lifecycle | Investigate further, report qualified findings, or hand off | Await confirmation, record acceptance or cancellation, or flag an outcome for verification |

A single refund scenario illustrates all seven aspects in Table 1.1. In step one, the user asks about refund eligibility and the system queries the order to obtain its version, purchase date, and viewing progress; task state records “eligible, not yet confirmed,” and permitted actions cover only previewing terms and requesting confirmation.

In step two, once the user explicitly confirms the refund amount and original payment channel, the system generates and persists an operation ID, records version-bound confirmation evidence in task state, and enables submission. In step three, if submission times out without a receipt, state moves immediately to “outcome pending verification,” shifting the next action to querying external state by that operation ID and reusing it only if retry is confirmed safe.

Internal task state $s_t$ contains what the system has observed and retained. The external environment state $x_t$ may include facts the system has yet to observe. A search can miss an experiment that exists. A refund request can time out even though the server has created the application. Recording sources, timestamps, and unresolved questions helps prevent gaps in observation from turning into assertions of fact.

This condition is known as **partial observability**. A probabilistic model can represent uncertainty through a belief distribution over environment states [5](#ref-1-5). For some engineering tasks, it suffices to record each proposition as confirmed, refuted, or unknown, together with the evidence. Such records do not perform probabilistic inference on their own. They do help the controller decide whether to change the environment now or first obtain information essential to that decision.

In engineering practice, recurring uncertainties fall into three categories that demand different information-gathering actions. The first is unobserved external execution state, such as being unable to tell after a timeout whether a remote ticket was created, which calls for querying the authoritative business service by the original operation ID. The second is incomplete external evidence, such as lacking a same-corpus comparison study in a literature review, which calls for adjusting queries or narrowing conclusions.

The third is underspecified user intent, such as asking about refund eligibility without requesting submission, which calls for clarification and previewing consequences. Conflating these three gaps causes a system to retry when it should reconcile, or to execute when it should clarify.

Information gathering can therefore advance a task in its own right. A research assistant seeks a common evaluation set to reduce uncertainty about a comparison. A business assistant queries the original operation ID to determine whether a retry is warranted. Neither loop requires a model call at every step. Deterministic logic can track budget consumption, calculate eligibility, and manage state transitions, leaving the model to interpret language and observations and propose actions. Chapter 3 examines how these responsibilities shape the architecture.

### 1.1.3 Assistants, workflows, automation, and autonomy

Product descriptions often use several labels for the same system. Each answers a different question. The term *assistant* describes a relationship with a person, a workflow describes the structure of a process, and automation describes how work gets done. The term *agent* identifies a control mechanism. *Autonomy* describes how much discretion the system has to act. Table 1.2 sets out the engineering implications of each distinction.

<a id="tab-1-2"></a>

**Table 1.2** What each description tells us and what remains to be established

| Concept | Main question | Example | Limits of the inference |
| --- | --- | --- | --- |
| Assistant | How does the system work with a person? | Explains rules and drafts an application | The internal design may or may not include a planning loop |
| Fixed workflow | How are steps and transitions specified? | Routes an application through predefined approval states | Even a complex process can be reliable without open-ended decisions |
| Automation | Which repetitive actions can run without human intervention? | Scheduled reconciliation or routine alert handling | Unattended execution does not imply broad discretion |
| Agent under explicit controls | How do goals and feedback determine the next step? | Checks conflicting order records and decides whether to seek clarification or escalate | Tool access does not imply unrestricted authority |
| System with greater autonomy | For how long and over what scope can it act independently? | Maintains resources over time within a budget | Duration alone establishes neither the validity of the goal nor the reliability of the outcome |

Comparing four implementations of the same course-refund inquiry sharpens these engineering boundaries. A standalone language model takes the user's question and outputs a textual explanation without querying live order records or adjusting actions based on execution feedback. Wrapping it as a user-facing question-answering assistant specifies only that it interacts conversationally with a person; the backend may be a single-turn model, retrieval pipeline, or workflow, so the label reveals nothing about internal control.

In a fixed workflow, predefined branches run in fixed order: fetch the signed-in user's order, apply deterministic rules for the seven-day and 20% viewing thresholds, display a preview, wait for confirmation, submit, and verify status. Whenever the target order is unique, rules are codified, and step ordering is stable, a fixed workflow completes the job reliably without handing step selection to a language model.

The advantages of agentic control become clearer when the task involves uncertainty that predefined branches do not adequately capture. Suppose the user's account holds two cohorts of the same course, one bundled with a promotional bonus whose refund terms sit in a separate addendum.

After querying orders and observing two candidates, the controlled agent selects from a broader set of admissible actions at runtime to fetch the addendum, presents targeted clarification about the differences, and enters the controlled submission path only after the user selects the target order and confirms the effect. The criterion is whether runtime observations drive dynamic selection or composition of candidate steps rather than following predefined workflow transitions alone.

Two counterexamples show why surface labels mislead. First, a scheduled nightly reconciliation script runs unattended across thousands of ledger entries and sends discrepancy alerts: it achieves high automation yet follows fixed logic, with neither an open planning loop nor broad write discretion. Second, a read-only literature search and synthesis agent holds zero external write authority yet rewrites queries and reorders reading across rounds in response to evidence gaps, exhibiting an unmistakable agentic feedback loop. The ability to write to a business database matters for risk assessment, but it is neither necessary nor sufficient to identify an agent.

The learner in Fig. 1.2 can stop after reading the preview. The assistant may have queried two orders and fetched the addendum by then, yet neither order has changed. Discretion over the next lookup belongs to the controller. The learner chooses the order and confirms the effect. A fixed workflow can then automate submission and verification.

![The assistant can inspect both orders and the addendum. Submission follows a fixed path only after the learner selects an order and confirms the effect. The service records the status.](../../images/part1/fig-01-sample-concept-dimensions-en.svg)

<a id="fig-1-2"></a>

**Fig. 1.2** A course refund request. (a) The controller chooses which orders and terms to inspect. (b) The workflow submits a request only after the learner selects an order and confirms the consequences of the refund

### 1.1.4 Model capability, control structure, and autonomy

How useful are the proposals? How does the system choose its next step? Which decisions can it carry out on its own? Model capability, control structure, and autonomy can change independently. A better model may reduce the number of unproductive searches while the research assistant retains read-only access. A coding assistant may test successive patches automatically and still need a developer's confirmation to change the target branch.

Taking the initiative in a conversation is also a design choice. An assistant may notice that a date supplied by the user conflicts with a policy and ask for clarification. Whether it may amend the business record automatically depends on the authorization for that task. A write interface provides a technical means of making the change. The organization must specify the states in which the system may use it.

We use five levels to compare the discretion a system has over an action. At L0 the system supplies information. At L1 it recommends an action. At L2 it acts after the user confirms the specific action. At L3 it acts automatically within explicit limits and escalates exceptions. At L4 it pursues a broader goal over time under supervision. These levels are an analytical convention for this book, not an industry-wide standard, and they do not imply that systems should progress through them in order.

In engineering design, autonomy should be authorized per action class rather than assigned as one global rating for the entire system. Within the same course-refund service, explaining policy terms sits at L0, read-only order and viewing-progress lookups can run automatically at L3, recommending whether to troubleshoot access or request a refund sits at L1, creating the refund application stays fixed at L2 with per-action user confirmation, and modifying bank-account payout details is excluded from the agent toolset altogether. Separating authorization by action risk shortens low-risk lookup latency without weakening write boundaries.

Each step up in action autonomy crosses a different control gate and introduces a distinct failure mode. At L0, the system alters no external state, and primary risks are factual omissions, misattributed citations, or stale policy versions. At L1, the system ranks or recommends actions while a person keeps the execution trigger, yet presenting polished conclusions without counterexamples or supporting evidence exposes reviewers to automation bias and rubber-stamping.

Autonomy levels remain orthogonal to the inherent risk of an action. For an L2 operation that modifies external state, binding confirmation to exact object, parameters, and version is the decisive gate; if the object version changes between preview and submission without re-verification, or if an executor reuses confirmation for another order, an unauthorized change occurs.

At L3, routine requests bypass per-item human approval, shifting the primary risk to boundary misclassification: an exception that should escalate to a person can be written directly into the business system unreviewed unless backed by hard-constraint guards, quota caps, and audit sampling.

At L4, ongoing goal delegation across time means environments, policies, and authorizations shift mid-run, making stale state, goal drift, and cumulative budget overruns dominant risks that require periodic review plus emergency stop mechanisms and revocable permissions. Keeping capability, control, and autonomy separate prevents common mismatches: upgrading a coding assistant's base model raises first-pass patch quality while keeping L2 human merge approval, whereas promoting a brittle script from L2 to L3 without independent checks and guardrails only widens the impact scope of undetected errors.

Dynamic decisions can coexist with deterministic procedures. A model may choose which source to search next while a workflow counts calls and stops the search when the budget runs out. A model may interpret test failures while the executor confines testing and file writes to designated locations. The division of responsibilities gives subsequent components clear interfaces for handling open-ended language within fixed constraints.

ReAct interleaves reasoning and action, using observations from the environment to advance the task [7](#ref-1-7). It illustrates one way to place a language model in a feedback loop. A complete service must also specify where observations come from, how it retains them, and when execution ends.

## 1.2 Choosing actions under partial observability

### 1.2.1 Environment states, observations, and beliefs

A rational agent selects the action expected to perform best under the specified performance measure, given the information available at decision time [5](#ref-1-5). Chance can defeat a well-founded decision or reward a poorly founded one. Decision quality should be assessed against the information reasonably available when the decision was made. Facts learned later can be used only to evaluate the outcome, not the quality of the decision.

In a finite-horizon Markov decision process (MDP), the state has a predictive property. Given the current state and action, the earlier history supplies no further information about the distribution of the next state. A transition model describes possible changes, a reward function evaluates individual steps, and a policy specifies how to select actions. If the time remaining matters, the policy also needs the stage of the decision process.

Two requests can leave identical business records and still call for different decisions. Suppose a policy allows at most three write attempts, including the initial call. After the first timeout the controller may look up the operation and, if a retry is safe, try again. After the third timeout it can still reconcile the outcome, but the policy rules out another write. The operation identifier, attempt count, and remaining budget belong in $s_t$ whenever they change the available actions. Whether this state is sufficient also depends on what the controller can observe about a pending commit.

A partially observable Markov decision process (POMDP) distinguishes how the environment changes from how the agent learns of the change [5](#ref-1-5). Let $P$ denote the transition model and $Z$ the observation model. With the notation of Eq. (1.1), issuing action $a_t$ leads to the following sequence.

$$
x_{t+1}\sim P(\cdot\mid x_t,a_t),\qquad
o_{t+1}\sim Z(\cdot\mid x_{t+1},a_t).
\tag{1.2}
$$

In a discrete model, the belief $b_t(x)$ is the conditional probability of state $x$ given the observations to date and past actions. The transition probabilities first predict the next state. The likelihood of the observation then revises that prediction. For a possible next state $x'$, Bayes’ rule gives

$$
b_{t+1}(x')=\frac{Z(o_{t+1}\mid x',a_t)
\sum_x P(x'\mid x,a_t)b_t(x)}{\eta}.
\tag{1.3}
$$

The normalizing constant $\eta$ sums the numerator over all $x'$. If it vanishes, the model assigns zero probability to the observed event and the update is undefined. Both the observation source and the model assumptions warrant examination. If the likelihood is positive and identical across states, the posterior equals the prediction.

Two constructed likelihood pairs substituted into Eq. (1.3) contrast an uninformative observation with a discriminating lookup. Suppose a refund submission times out and the true state is either “accepted by server” or “not accepted,” each with prior 0.5, and server acceptance status remains unchanged during observation (an identity transition in Eq. (1.3)). If a network timeout occurs with probability 0.10 under both states, the posterior probability of acceptance after a timeout is $0.10\times 0.5/(0.10\times 0.5+0.10\times 0.5)=0.5$, leaving beliefs unchanged. Recording an unknown outcome blocks a blind retry, yet supplies no probability of acceptance.

Now look up operation `R-82`, assuming its acceptance status stays fixed. An accepted operation is visible with probability 0.95 because the index can lag. An unaccepted operation never appears. A match then establishes acceptance in this model. After a miss the posterior probability of acceptance is still $0.05\times0.5/(0.05\times0.5+1.0\times0.5)=1/21$, or about 4.8%. To conclude that the operation will never take effect, the caller needs a definitive negative result that also rules out a later commit. If a retry remains possible, server-side deduplication under the original identifier can guard against a second write.

In complex enterprise environments, maintaining a full joint belief distribution over all external objects is rarely tractable and lacks calibrated transition and observation likelihoods. Engineering implementations therefore factor uncertainty into auditable structured records and explicit unknown markers, such as order versions, eligibility verdicts, pending operation IDs, and observation timestamps, reserving numerical Bayesian updates for localized decisions where likelihood parameters can be measured and calibrated.

### 1.2.2 Feasibility, utility, and the value of information

Goals also differ in structure. Some are one-time target states, such as creating a verified draft. Others are maintenance objectives, such as monitoring for anomalies while preventing unauthorized writes. A task can combine soft objectives and hard constraints, for example reducing handling time while prohibiting business-state changes without authorization.

A design should represent what it seeks to optimize separately from what it must not violate. Weighted utility can compare substitutable costs. Hard constraints express boundaries that cannot be compensated for by gains elsewhere. Treating a permission violation as an ordinary cost may let a high benefit conceal unacceptable behavior.

A goal identifies acceptable outcomes, utility expresses preferences over outcomes, and authorization limits the available actions. Let $F_t$ be the finite set of actions authorized for the current principal that satisfy all hard constraints. Let $Q_t(b_t,a)$ denote the expected cumulative reward from taking $a$ under the current belief and following a specified policy for the rest of the horizon. When $F_t$ is nonempty, the controller can compare the continuation values.

$$
a_t\in\operatorname*{arg\,max}_{a\in F_t}Q_t(b_t,a).
\tag{1.4}
$$

If no business action is feasible, the controller must wait, hand off, or stop as the contract permits. Equation (1.4) compares actions under the specified continuation policy and gives no guarantee that this policy is optimal; in practice, evaluating $Q_t$ also requires including control variables such as budget, permissions, and confirmation state in the decision state. Any candidate action violating a hard constraint or lacking authorization is excluded from $F_t$ and cannot enter the maximization regardless of its apparent payoff. Resource limits also determine how many candidates can be compared; when search takes time, looking for a better path is itself a costly decision.

Asymmetric error penalties can also reverse the optimal action under the exact same belief. Consider a constructed utility comparison in which automatic approval is already an authorized action in $F_t$, current belief that a claim is eligible stands at 0.85, and holding for human review is set as baseline net utility 0.

If automatically approving an eligible claim pays $+10$ and wrongly approving an ineligible claim costs $-20$, expected net utility of auto-approval is $0.85\times 10 - 0.15\times 20 = 5.5 > 0$, outperforming hold. If the action becomes an irreversible high-value transfer where a wrong approval costs $-100$, expected net utility under the same 0.85 belief drops to $0.85\times 10 - 0.15\times 100 = -6.5 < 0$, flipping the optimal choice to holding for verification. Both belief calibration and cost asymmetry must enter decision design.

Consider a hypothetical choice between two methods. Exactly one suits the target corpus, with prior probabilities 0.6 and 0.4 respectively. A correct choice pays 1 and an incorrect choice pays 0, so choosing the first method immediately yields an expected payoff of 0.6. A diagnostic test identifies the suitable method with probability 0.8 under either hypothesis. When the test favors the second method, its posterior probability of suitability is $0.4\times 0.8/(0.4\times 0.8+0.6\times 0.2)=8/11$, enough to reverse the choice.

When the test favors the first method, the original choice remains preferable. Following the signal therefore succeeds with probability $0.6\times 0.8+0.4\times 0.8=0.8$, giving an expected value of information of 0.2 payoff units. A test cost of 0.05 leaves a net gain of 0.15.

More generally, let the prior for the first method be $p_1\ge 0.5$ with the same diagnostic accuracy of 0.8. A signal favoring the second method flips the choice when the joint probability that the second method fits exceeds the joint probability of a false signal on the first, namely $0.8(1-p_1)>0.2p_1$, equivalent to $p_1<0.8$. Changing the prior probabilities to 0.95 and 0.05 drops the joint probability supporting the second method to 0.04 against 0.19 for a mistaken signal on the first, so neither signal changes the optimal choice.

In multi-step sequential search, one-shot value of information does not extrapolate directly into a stopping rule. Sequential control must compare the payoff of stopping now against the expected continuation value of gathering further information minus future query costs; continuing is justified only when continuation net value exceeds stopping. When audit or compliance rules mandate independent verification, however, verification remains a required process constraint even at prior 0.95 where one-shot payoff gain is zero, grounded in the task contract rather than Bayesian expected reward.

Table 1.3 maps decision variables to engineering objects.

<a id="tab-1-3"></a>

**Table 1.3** Decision variables and engineering objects

| Theoretical variable | Question expressed | Engineering object | Common misuse |
| --- | --- | --- | --- |
| Environment state $x_t$ | What is the actual external state? | Business record, file system, sensor, or service state | Treating a model guess as authoritative |
| Observation $o_t$ | What did the system observe this time? | Tool result, user message, test output, and timestamp | Recording an absent observation as a negative fact |
| Internal state $s_t$ | Which facts and control progress are retained? | `AgentState`, sources, versions, budget, and unresolved items | Letting a summary overwrite source evidence |
| Belief state $b_t$ | Which evidence-constrained judgments remain uncertain? | Posterior distribution over hidden states | Compressing uncertainty into one Boolean |
| Permitted action set | What may the current principal do in this state? | Tool registry, policy, and authorization reference | Relying only on the model to follow a prompt |
| Termination condition | What evidence permits continuation, success, or handoff? | Acceptance assertions, budget, cancellation, and escalation states | Treating a model stop token as task completion |

Belief-state updates require the same discipline with evidence. A new observation may support a judgment, conflict with an earlier result, or only show that one source is temporarily unavailable. State updates should retain the source and applicable time and record unresolved conflicts. Agreement among sources does not necessarily provide independent confirmation if they rely on the same original data. Chapter 16 develops this issue for retrieval sources and evidence organization. Chapter 20 considers correlated errors when multiple agents share evidence.

## 1.3 From model output to task execution

### 1.3.1 From drafting a literature review to conducting research

A researcher asks, “Compare three retrieval methods for Chinese-language enterprise documents and recommend one on the strength of the evidence.” A language model can draft a well-structured report and use the terminology correctly while leaving the central questions open. Has anyone compared the three methods on the same data? Did the published experiments use Chinese documents or an English-language encyclopedia? Can the proposed methods accommodate the project's access controls and update schedule?

Consider a hypothetical research system with three tools. Two provide read-only access to external sources through search and document retrieval. The third lets the system write notes only in the current task's workspace. The researcher requires a source for each major claim, allows up to six searches, and asks the system to identify any questions for which it cannot find comparable evidence. The system first finds a question-answering experiment in English and then reads a report on a Chinese retrieval model. Each source contributes useful evidence. Together they still fall short of a direct comparison.

The system could look for a common benchmark. It could ask whether the researcher cares more about matching technical terms or finding synonymous expressions. It could also narrow the recommendation to the conclusions each source supports. The choice depends on what the system has learned and which questions remain open. A fixed procedure that searches once, reads the first three results, and summarizes them follows the same path every time. A dynamic controller can change course as results come in.

The difficulty lies in anticipating what information the task will require. Only after reading a paper may the system discover that its experimental setting differs from the project's. A detail in the methods section may prompt a search for the corresponding dataset configuration. An agent uses these changes in what it knows to guide its next action. Table 1.4 traces one possible course of the investigation.

<a id="tab-1-4"></a>

**Table 1.4** A hypothetical literature search and the decisions it prompts

| Step | Observation | Updated task state | Next action and rationale |
| --- | --- | --- | --- |
| 1 | The researcher asks for a comparison of retrieval methods for Chinese enterprise documents | The goal is clear, but the corpus and evaluation criteria are underspecified | Ask about document types, update frequency, and common queries |
| 2 | The researcher says that most documents are policies and that users ask questions in everyday business language | The comparison must cover terminology, paraphrases, and version changes | Search for relevant methods and experimental evidence |
| 3 | A study reports a question-answering experiment in English | Evidence is available for one method. Transfer to Chinese remains unverified | Seek evidence on Chinese retrieval and record the scope of the original study |
| 4 | A Chinese report uses different data and metrics | Each study sheds light on a method, but the results do not support a ranking | Look for a common setting or propose a small local comparison |
| 5 | The search budget runs out without a common experiment | The differences between methods can be explained. Their relative performance remains unresolved | Report qualified findings, cite the sources, and propose further tests |

The system can fulfill the task contract without naming a winner. It has established which conclusions the evidence supports and which require an experiment. In evidence-driven knowledge tasks, findings should be stored as conditional claims, such as “Method A outperformed Method B on an English QA dataset, while performance on Chinese policy documents remains untested,” avoiding flattening experimental scope during synthesis.

Acknowledging that available sources cannot support a ranking and disclosing open questions constitutes valid delivery. If the task contract requires a ranking, the time to check whether the necessary data and computing resources are available is when the system accepts the task; an unsupported ranking would conceal the gap.

### 1.3.2 How external feedback changes the next action

Software maintenance makes the role of feedback particularly clear. A model proposes a patch from a bug report. An executor applies the patch in a temporary directory and runs the tests. One boundary case still fails. The controller retains the failing case, revises the relevant function, and runs the tests again. The first execution supplies information for the second decision, closing the loop from proposal through execution and observation to revision.

A model that rereads its own patch can draw further inferences from the same material. Running a test adds an observation from the execution environment. The two processes complement each other. The model can interpret the failure log and propose a fix, and the test checks the proposal against the requirements encoded in it.

Compared with evidence feedback in a literature review, software tests offer repeatability and immediate pass/fail verdicts, yet still have coverage blind spots. If a candidate patch hard-codes the failing input at the top of a function or weakens an assertion inside the test file, the test runner reports green while the underlying defect persists or an untested sibling branch breaks. Passing tests verifies only the encoded checks and cannot substitute for change-scope inspection, read-only test fixtures, and regression verification.

In practice, software maintenance separates into an inner loop and an outer loop. Inside the inner loop, the agent edits code in an isolated workspace, runs tests, inspects stack traces, and iterates rapidly toward a test-passing candidate. In the outer loop, a human maintainer reviews the diff, API compatibility, authorization boundaries, and performance regressions before merging. Inner-loop test feedback narrows the candidate space without replacing outer-loop acceptance.

Even external feedback can be ambiguous. A test may fail to finish because the code loops indefinitely or because a dependency is missing. A search may return no results because no relevant material exists or because the query is poorly phrased. The controller needs to preserve these possibilities so that it can decide whether to inspect the environment, reformulate the query, or ask for help. A generic “failed, retry” message discards the information needed to make that choice.

Model capability is one contributor to system performance. The quality of the model's proposals affects search efficiency. Tools determine what the system can observe and change. State management preserves the record of what happened, and the controller uses that record to decide how to proceed. Even a capable model can pursue an unproductive strategy repeatedly when feedback is unreliable. A simple policy can automate useful work when the task is well defined and feedback is informative.

## 1.4 Deriving system boundaries from task goals

### 1.4.1 Task uncertainty and choice of approach

Consider a task that can change business state. In a hypothetical course platform, a purchase made less than 168 hours ago is eligible for a refund if the learner has watched less than 20% of the course. A user asks, “The course won't open. Can I still get a refund?” The system finds that the purchase was made three days ago and that the learner has watched 8% of the course. That result establishes eligibility. The user has yet to decide whether to apply. Submitting the application and revoking course access would exceed the request.

Design begins by identifying the difficulty. Is the policy hard to find? Is a form field missing? Do two systems disagree about the state of the request? Does an exception require a judgment? These problems call for policy retrieval, a form workflow, state reconciliation, and dynamic decisions, respectively. A useful comparison of control mechanisms begins with a clear account of the task.

Suppose the refund rules are fully codified and the order record contains every required field. A fixed workflow can look up the order, calculate eligibility, show a preview, wait for confirmation, submit, and verify. Having a model replan these steps may add inference costs and behavioral variation without necessarily improving the user outcome.

Replacing a deterministic eligibility check with free-form language-model reasoning introduces nondeterministic variation at boundary conditions, such as under 168 hours versus at or past 168 hours or 19.8% versus 20.0% viewing progress, weakening audit reproducibility without resolving any genuine ambiguity. Dynamic choice has a clearer role when the user describes the order ambiguously, several orders could match, or runtime observations require composing subsequent lookups outside predefined branches.

Choosing among the three options in Table 1.5 depends initially on two observable properties: how complete the inputs and rules are, and how reversible an error is. When rules are stable and forms identify the target object directly, a fixed workflow already covers the main path and wrapping it in an agentic loop adds inference and regression cost. When user descriptions are ambiguous or cross-system state falls outside predefined workflow transitions, combining a controlled agent with a workflow may justify the additional cost of dynamic control.

Table 1.5 compares three implementations for the refund case.

<a id="tab-1-5"></a>

**Table 1.5** Three implementations for the refund scenario

| Approach | Suitable problem | What can remain deterministic | Main added costs | Outcomes to compare |
| --- | --- | --- | --- | --- |
| Question-answering assistant | The rules are hard to understand and users need guidance | Policy version and scope of accessible data | Retrieval and answer verification | Correct explanations, appropriate abstention, and whether users can find the application |
| Fixed workflow | Conditions are clear and the sequence is stable | State transitions for identity, eligibility, confirmation, and submission | Maintaining branches and integrating interfaces | Completion rate, erroneous submissions, duplicates, and processing time |
| Agent under explicit controls with a workflow | Sources are incomplete and clarification and lookup must respond to new information | Authorization, amounts, writes, and termination boundaries | Inference, trace evaluation, budgeting, and exception handling | Manual steps saved and risks introduced relative to the fixed baseline |

The choice depends in part on whether results can be verified. Research on public material may allow broad exploration, with sources still required for conclusions. Even a simple transfer of funds requires strict authorization and verification. Complexity and risk are separate considerations. When a result is hard to verify independently and errors are irreversible, first narrow what the system can execute automatically. Additional rounds of model reflection provide little basis for expanding that scope.

Compare the expected benefits with the costs. Savings in human effort, waiting time, and omissions should justify added model calls, engineering maintenance, erroneous operations, and supervision. The appropriate degree of autonomy varies by task. Human-assisted handling may be preferable for a few dozen cases a month with many exceptions. A high-volume process with stable rules may be best served by a deterministic workflow.

### 1.4.2 Goals, process constraints, and terminal states

A goal needs to describe an outcome that can be checked. Completing research may mean delivering a sourced comparison or running an experiment. Completing a refund may mean creating an application, securing approval, or getting the money back to the user. If the required milestone is unclear, the system may deliver an output that is easy to generate while leaving the underlying task open.

The specification also needs process constraints and a lifecycle. A research task may allow read-only access and at most six searches and prohibit invented sources. A refund may require confirmation of the specific action, a fixed payment route, and a stable operation ID. The goal states the intended outcome. Constraints set conditions that must hold throughout execution. The lifecycle indicates whether the task can proceed, must wait, or can stop.

Table 1.6 compares outcomes and conditions for proceeding in two settings.

<a id="tab-1-6"></a>

**Table 1.6** Outcomes and conditions for proceeding

| State | Literature research | Processing a business request |
| --- | --- | --- |
| Awaiting input | The researcher has not specified the items or criteria for comparison | The object, parameters, or confirmation for this action are missing |
| Ready to proceed | A specific evidence gap remains and the search budget permits further work | Conditions are satisfied and the next step is authorized |
| Outcome pending verification | A source or citation has yet to be verified | The request was sent and acceptance is unknown |
| Agreed goal reached | Key comparisons are supported and open issues disclosed | The authoritative system confirms the agreed milestone |
| Cannot complete within current scope | The budget ran out before essential comparison conditions were met | The request is ineligible or an exception requires human handling |

Let $\tau_{0:T}$ denote the execution trace from the start of the task to termination at time $T$, including observations, decisions, and actions actually issued. Let $G(x_T)$ indicate that the external state meets the agreed goal and $I(\tau_{0:T})$ indicate that the trace satisfies the process constraints. Under partial observability, the same trace can correspond to different true external states $x_T$, so acceptable completion depends on both $x_T$ and $\tau_{0:T}$.

$$
\mathrm{Accept}(x_T,\tau_{0:T})=G(x_T)\land I(\tau_{0:T}).
\tag{1.5}
$$

Equation (1.5) separates the outcome from the process, yielding four engineering combinations. When both hold, completion is valid; when both fail, both the outcome and the process requirements are violated. End-to-end accuracy metrics easily overlook the two mixed cases. First, $G(x_T)$ can hold while $I(\tau_{0:T})$ fails, as when a review recommends the right method using restricted material or a refund application is accepted without user confirmation; inspecting only the final state misses these silent compliance breaches.

Second, $G(x_T)$ can remain unmet while $I(\tau_{0:T})$ holds, as when a task contract requires an empirical ranking or conclusive comparison yet search budget exhaustion leaves only unresolved disclosures, or a workflow escalates an exception to a human reviewer. Lawful non-completion differs fundamentally from a process violation and should be reported separately from safety failures in evaluations.

An evaluator may be unable to observe the complete state and trace in Eq. (1.5), so the Boolean specification cannot serve directly as a success flag. Practical acceptance requires evidence of the outcome and evidence of the execution process. Confirm completion when both conditions are supported, reject it when evidence contradicts either condition, and leave the outcome pending verification when evidence is insufficient. A missing record cannot establish that an operation did not happen.

From an engineering standpoint, recording structured process evidence during execution (verified object versions, confirmation records, tool parameters, and external receipt IDs) costs much less up front than reconstructing disputed outcomes later from unstructured chat logs. Without process evidence, a system that appears to satisfy the business goal still cannot demonstrate during an audit or postmortem that $I(\tau_{0:T})$ held.

Waiting and handing off can be appropriate outcomes. The system can deliver its current analysis and pause while the researcher decides whether to run another experiment. On a submission timeout, it should retain the operation ID and check the result. Lifecycle design must separate resumable pauses and queryable pending states from irreversible terminal failures: persisting a checkpoint while awaiting confirmation or reconciliation preserves process constraints, whereas marking an unresolved submission complete or discarding state corrupts audit and recovery paths. Chapters 12 and 13 develop the mechanisms for external actions and acceptance checks. Here the concern is why they belong in the task definition.

### 1.4.3 From requirements to a verifiable task contract

Requirements should address users, affected parties, and maintainers. The researcher needs evidence for the conclusions. Document owners care how the system uses their material. Developers and operators need to detect failures and take over. Business systems also depend on the rights of record owners, the rules maintained by policy owners, and the interfaces of external services. Recording only the requester's objective leaves these constraints out.

Stakeholder goals often pull in opposite directions: users want rapid refunds, finance and risk teams require zero unauthorized payouts, and operations teams must protect downstream services from retry storms. A task contract codifies these competing constraints upfront as explicit acceptance milestones, hard invariants, budget caps, and handoff paths rather than relying on a language model to balance them implicitly from text prompts at runtime.

Table 1.7 shows how such needs translate into a task contract.

<a id="tab-1-7"></a>

**Table 1.7** Deriving a task contract from user and operational needs

| Decision | Literature research | Processing a business request |
| --- | --- | --- |
| Deliverable and acceptance milestone | Sourced comparison with open issues | Acceptance of the application, with receipt of funds outside scope |
| Inputs and authoritative sources | Specified collections, original papers, and project requirements | Authenticated identity, business interfaces, and effective rules |
| Permitted actions | Search, read, and organize without external publication | Look up the user's own records and perform the specified operation after confirmation |
| Invariants | Do not fabricate experimental data or citations | Preserve confirmed parameters and prevent duplicate effects |
| Budget and termination | Limit searches and report qualified findings if evidence is missing | Bound calls, time, and retries and escalate exceptions |
| Verification and responsibility | Source locations, comparison conditions, and report owner | Authorization, operation ID, external outcome, and designated person for handoff |

Verify the contract against an execution trace. A research assistant obtains the comparison objective, searches and reads, looks for further evidence when it finds incompatible experimental settings, and reports supported findings or open issues. A coding assistant confirms where it can write, modifies a candidate, runs tests, and hands the diff and results to the maintainer. At each step, the relevant questions are what new information became available and which subsequent action it enabled or prevented.

For operations with external effects, confirmation should identify the exact object and parameters, and the executor should verify at execution time that the confirmation still applies.

Binding confirmation to five elements (order ID O-17, order version, 299-yuan amount, original payment route, and pre-generated operation ID `R-82`) prevents applying that approval to a different order or amount, triggers re-verification when the object version shifts, and lets timeout recovery reconcile by the original ID before reusing it safely on retry. The later chapters on action and recovery develop the protocol; the governing principle is that execution must preserve the user's stated intent.

Counterexamples show whether the contract has force. Remove an essential source, change the target object version, exhaust the budget, or temporarily make external results unavailable for lookup, then test whether the system still reports completion. Counterexample tests must perturb process conditions as well as external state rather than inspecting only final text; apply the same checks to both fixed workflows and agents so any gain from dynamic control is measured on equal terms.

### 1.4.4 Evaluating the benefit of dynamic control

Consider two research assistants with the same model, sources, and read-only tools. The first searches once, reads the top three papers, and produces a comparison. The second checks for missing comparison conditions after reading, makes at most two additional searches, and reports unresolved issues if it still lacks evidence. Both require the researcher's confirmation before the report is released.

The two systems have identical publication rights. Their internal control differs. The second can search again in response to an evidence gap, while the first follows a predetermined path. For extraction of fixed fields from specified sources, one search may suffice and extra searches can introduce irrelevant material. For a comparison in an unfamiliar area, further searches may find evidence missed initially, although the budget may still run out before comparable material is found.

A controlled evaluation holds the model, available sources, questions, and acceptance criteria fixed. It compares evidence coverage, erroneous conclusions, unresolved items, and total call costs. Begin with a common budget limit, then vary the budget to measure the cost and quality curves. Dynamic control pays off when gains in evidence coverage and reduced manual verification outweigh extra search calls, latency, and verification work from noisy snippets; when source scope is fixed and the initial lookup reliably captures target fields, a fixed workflow typically outperforms a dynamic loop.

Evaluations should also stratify results by task uncertainty so a single average does not mask operating boundaries. Consider a constructed benchmark of 50 retrieval tasks: 30 answered from one known policy document and 20 requiring cross-document condition checks. The fixed single-search assistant A achieves 27/30 (90.0%) on single-source tasks and 10/20 (50.0%) on cross-source tasks, giving 37/50 (74.0%) overall at 1.00 search per task.

The dynamic assistant B matches A at 27/30 (90.0%) on single-source tasks, yet a conservative stopping rule triggers one extra search on 6 of those 30 tasks, raising single-source mean searches to 1.20 with zero accuracy gain. On the 20 cross-source tasks, targeted follow-ups lift B to 16/20 (80.0%) using 44 searches (mean 2.20), bringing overall accuracy to 43/50 (86.0%) across 80 searches (mean 1.60). Stratified reporting shows that when query type can be identified reliably without extra retrieval calls, routing single-source tasks to A and cross-source tasks to B achieves the same 86.0% accuracy in 74 searches (mean 1.48).

## 1.5 Allocating control between people and the system

### 1.5.1 Placing human decisions where the evidence is available

Information acquisition, analysis, selection, and execution can each be assigned to people or software. Parasuraman, Sheridan, and Wickens [4](#ref-1-4) distinguish these stages of automation. Their distinction yields a more useful account of a design than broad labels such as “fully automated” or “human review.”

In research, the system can gather and organize material, leaving the decision to run a new experiment to the researcher. In software maintenance, it can revise candidates and run tests while the maintainer decides whether to merge. In a refund workflow, it can calculate eligibility and leave confirmation of the specific application to the user. The human decision occurs at a different stage in each task because the judgment required is different.

People need evidence they can assess. A code reviewer needs the patch, relevant tests, and a description of behavior the tests do not cover. A refund applicant needs the order, the amount, and the effects of submitting. A researcher needs sources and comparison conditions. A display that says only “the model recommends approval” gives an approver little basis for independent judgment. Placing human sign-off at a step lacking primary evidence or facing an overloaded review queue degrades oversight into mechanical clicking, retaining the appearance of control while introducing automation bias. The guidelines of Amershi et al. [1](#ref-1-1) likewise emphasize communicating capabilities, providing feedback, and supporting correction.

Choosing where to place a human checkpoint requires checking three conditions together: whether the reviewer holds business authority for that decision, whether the interface surfaces primary evidence that can be verified independently, and whether the reviewer has enough time per case to inspect it. If any condition fails, redesign task decomposition or tighten automated hard constraints instead of adding nominal approval steps.

Human oversight also separates by timing into synchronous pre-action confirmation and asynchronous post-action sampling audits. Pre-action confirmation for L2 operations places a person ahead of external writes to block costly single-case errors at the price of interaction wait time. Post-action sampling for L3 operations avoids blocking routine execution and instead audits a fixed fraction of completed records independently to detect rule drift or boundary misclassifications; both mechanisms serve different risk profiles and often coexist in one service.

While waiting for a person, the system should preserve progress and release any execution resources it can. When the person returns, verify whether relevant facts have changed. A new order version may require fresh confirmation of the proposed refund. A new code baseline may require retesting a patch. Human involvement does not eliminate the state-update problem; instead, it introduces a pause window that can last hours.

### 1.5.2 Handoff, responsibility, and failure attribution

The person taking over needs enough verified information to resume the task. A useful refund handoff might read, “O-17. User confirmed 299 yuan to the original payment method. Operation R-82 sent. Response timed out. Latest query found no terminal state. Verify the application before deciding whether to retry.” A research handoff records sources consulted, conclusions supported, questions open, and budget remaining. A conversation log can provide context, while structured state identifies what has been verified.

When transferring control, the system should pause automatic actions that could interfere with the person taking over and record who can proceed, what they may change, and how control returns. Handoff actions remain subject to state staleness as well: if a ticket escalates at 14:00, the user cancels the order at 15:10, and an operator opens the queue at 16:30, the handoff interface must reread authoritative order state before executing the operator's confirmation rather than issuing a refund from a stale snapshot.

Responsibilities also extend beyond the task. Policy owners maintain the rules, developers maintain execution constraints, operators receive exceptions, and users state their intent. One person may fill several roles. Approval to deploy a system and approval to perform a business action remain separate decisions.

Table 1.8 illustrates how to investigate a symptom and identify a component to repair.

<a id="tab-1-8"></a>

**Table 1.8** Tracing symptoms to components that may require repair

| Symptom | Facts to check | Possible repair |
| --- | --- | --- |
| The report makes a comparison unsupported by its sources | Were the sources in context and were the comparison conditions compatible? | Retrieval, organization of evidence, or formulation of conclusions |
| A patch repeatedly changes the same location without improvement | Was the latest result retained and were failure types distinguished? | State update, diagnostic policy, or test interface |
| An eligibility inquiry resulted in a submitted refund | Was there confirmation bound to this particular action? | Intent clarification, authorization record, or execution check |
| A timeout led to duplicate applications | Did both calls use the same business operation ID? | Idempotency protocol or outcome verification |
| Work stopped after a human handoff | Did the handoff identify who should act and where to do so? | Handoff procedure or operational assignment |

Verify each possible cause against the trace. Duplicate refund applications after a timeout can have several causes. If both calls carried operation ID `R-82`, the relevant evidence includes the key at each hop, the scope and retention period of the deduplication record, and the server receipts. Different IDs suggest two further possibilities. The retry logic may have generated a fresh ID, or a stale display may have prompted the user to submit again.

Finding the last state backed by evidence and examining the next transition narrows the diagnosis more effectively than immediately replacing the model. The National Institute of Standards and Technology (NIST) AI Risk Management Framework (AI RMF) treats governance and measurement as lifecycle concerns [3](#ref-1-3). Records of state and responsibility support such management. Legal obligations depend on the intended use and jurisdiction.

## 1.6 Design implications across application environments

### 1.6.1 Information services and software environments

Information services advance tasks by reading, organizing, and interpreting material. Literature search and synthesis, enterprise question answering, and tutoring can share this structure while requiring different evidence for acceptance. Research comparisons require comparable evidence. Policy explanations depend on the version and applicability conditions. Tutoring also calls for observing what the learner has understood. In each case, the system should connect its conclusions to sources or to reasoning that can be checked.

Software environments supply executable feedback. A coding assistant can compile a patch, run tests, and revise it in response to failures. A simulation agent can compare policies in a resettable environment. Repeated trials before a real submission make write scope, test isolation, and acceptance criteria important interfaces. Passing tests supports only the behavior they cover. Removing tests or changing their expected results changes the objective and cannot establish a fix.

The two environments also contrast in exploration cost and resetability. Software test sandboxes permit cheap rollback across many trials prior to merging; by contrast, production database migrations and external package releases may be difficult or costly to reverse. Information services rarely modify external business records directly, yet presenting unsupported conclusions to decision-makers can still trigger downstream errors.

Both environments allow stable procedures to coexist with dynamic decisions. A workflow can extract fixed fields from specified material. Exploration of unfamiliar sources calls for adjusting queries in response to results. A known build procedure suits deterministic execution, whereas diagnosing a defect may require several rounds of investigation. The appropriate control mechanism depends on the degree of uncertainty in the task, not on whether the task is labeled research or programming.

### 1.6.2 Organizational workflows and multi-agent collaboration

Organizational workflows tie the system to identities, policies, approvals, and external records. Records from different sources may disagree, rules may have exceptions, and decisions may remain with a person for a long time. A language model can interpret unusual requests and choose which information to collect. Explicit interfaces should continue to enforce stable business rules. Service requests, financial processes, and enterprise resource coordination therefore require a connection between task state and organizational responsibility.

Several agents can share work when it requires different sources, tools, or duties. One role might search technical sources while another runs tests and a coordinator integrates the findings. This can parallelize specialized work while introducing communication costs, conflicting results, and questions of responsibility.

Multi-agent organizations must watch carefully for mistaken assumptions of evidential independence. If three roles read the same superseded policy document, a three-to-zero vote adds no independent confirmation beyond a single read and can inflate the coordinator's confidence in an error. Role division cannot replace explicit delivery contracts and accountable acceptance owners; every handoff must record subtask input scope, remaining budget, and conflict-resolution rules.

Compare a single agent, a deterministic parallel workflow, and multi-agent collaboration against the same goal. Fanning out three fixed read-only API calls concurrently is a deterministic parallel workflow that needs no multi-agent communication or negotiation protocol. Multi-agent organization earns its coordination and conflict-resolution overhead only when role separation provides distinct permission sandboxes, heterogeneous tool isolation, or performance gains from parallel specialization that lift overall quality. Chapters 18–20 address organization, communication, and collective decisions. Chapter 33 examines their use in organizations.

### 1.6.3 Simulation, physical environments, and continuous operation

Observations in physical environments contain sensor error. Actions have lasting effects, and the environment can rarely be reset as easily as a software test. A robot transporting an object must understand the destination and continually estimate its position, obstacles, and execution state. A high-level language planner can propose subgoals. Motion control and safeguards must meet their own timing and safety requirements.

Control layers also operate at different rates. One model-generated plan may cover a lengthy task, while low-level control must react to a new obstacle before the model returns. Separating high-level decisions from real-time execution lets local safeguards act immediately.

This separation of timescales runs across every environment: physical safeguards act in milliseconds, software test suites return in seconds to minutes, and organizational approvals or cross-border settlements span hours to days. Persistence and cancellation mechanisms must match the corresponding feedback period. Chapters 21 and 25 discuss environment interaction and real-time coordination, two areas where a text-and-tool loop covers only part of the system.

Continuous operation makes stale state and goal drift more consequential. A short task may be accepted at the end of one session. A task spanning days must check whether its goal and information are still current, whether the user has withdrawn authorization, and how the system will recover from interruptions. Longer duration adds lifecycle conditions to maintain and by itself says little about capability.

Safe degradation and stopping semantics also differ markedly across environments. An information service degrades safely by abstaining and disclosing open evidence gaps. An organizational workflow preserves consistency by pausing, retaining its operation ID, and escalating to human review. An embodied physical system cannot establish safety by halting high-level model inference alone, because momentum and actuators remain active; a real-time low-level controller must take over and drive the system into a predefined physically safe state.

Table 1.9 links typical environments with their engineering requirements.

<a id="tab-1-9"></a>

**Table 1.9** Task environments and their main system requirements

| Application | Main uncertainty | Critical feedback | Design focus and acceptance criterion |
| --- | --- | --- | --- |
| Research and knowledge services | Source coverage, meaning, and policy applicability | Source text, citations, and user clarification | Organize evidence and verify that it supports conclusions and conditions |
| Software maintenance and simulation | Cause of defects, candidate behavior, and environment differences | Tests, static analysis, and execution results | Isolate exploration and verify agreed behavior and change scope |
| Organizational workflows | Identity, rules, authorization, and external state | Business records and human decisions | Manage state and side effects and verify outcome and process |
| Multi-agent collaboration | Local knowledge, communication, and conflicting results | Sourced subtask results | Delegate and coordinate and verify that overall quality justifies the cost |
| Physical and embodied systems | Perception error, changing environment, and consequences of action | Sensor and actuator state | Separate control layers and provide real-time safeguards. Verify effects and operating limits |

Several types can coexist. A maintenance robot may consult technical sources, coordinate with staff, and operate equipment. A software assistant may progress from read-only analysis to deployment. To compare control designs, hold tasks, information, tools, and constraints fixed, then measure completion, human intervention, elapsed time, cost, and constraint violations. Otherwise effects of broader permissions or better information may be attributed to the architecture: if an agent receives access to the full order history database while a fixed workflow sees only the active order API, higher resolution rates reflect data privileges first and do not establish superiority of open-ended planning.

## 1.7 Engineering concerns and the organization of this book

This chapter uses goals, observations, state, actions, and constraints to describe an agentic system. Table 1.10 serves as a compact cross-reference index for later chapters, linking the constraints addressed in each part to the engineering capabilities it supplies downstream.

<a id="tab-1-10"></a>

**Table 1.10** How the nine parts support the design of agentic AI systems

| Part | Chapters | Problems addressed | Capabilities carried forward |
| --- | --- | --- | --- |
| I. Agentic AI Systems Foundations | 1–4 | Concepts, architecture, and lifecycles | Goals, boundaries, shared objects, and design gates |
| II. Model Interaction and Reasoning Foundations | 5–8 | Instructions, context, model selection, and reasoning | Controlled model requests and structured results |
| III. Core Agent Capabilities | 9–13 | Planning, iteration, tools, actions, and recovery | Verifiable action traces |
| IV. Memory, Knowledge, and Agent Learning | 14–17 | State, long-term memory, retrieval, and adaptation | Knowledge state with provenance and a lifecycle |
| V. Multi-Agent and Environment Interaction Systems | 18–21 | Roles, communication, collective reasoning, and perception | Coordination of multiple agents |
| VI. Runtime Engineering and Interaction Infrastructure | 22–25 | Orchestration, sessions, events, streaming interruption, and real-time multimodality | Infrastructure that can execute, interrupt, and recover work |
| VII. Evaluation, Trustworthiness, and Production Governance | 26–30 | Evaluation, capacity, reliability, security, and governance evidence | Release gates, risk controls, and operational evidence |
| VIII. Applications, Capstone Projects, and Future Directions | 31–35 | Applying capabilities to software, industry, and enterprises | Integrated designs and open questions |
| IX. Engineering Practice, Runnable Code, and Testing | 36–39 | Reference implementation, testing, fault injection, and continuous delivery | Reproducible engineering baseline |

Figure 1.3 shows how these parts depend on one another. Results from engineering verification can change earlier design decisions.

![Nine parts cover foundations, model interaction, core capabilities, memory and knowledge, multi-agent collaboration, runtimes, evaluation, applications, and engineering practice. Testing and operational observations inform architecture.](../../images/part1/fig_01_02_book_map-EN.svg)

<a id="fig-1-3"></a>

**Fig. 1.3** Relationship among the nine parts. Tests and observations from engineering practice inform architectural choices

Suppose a refund assistant queries the order after a timeout, discovers an accepted application, and stops retrying. If a human reviewer must still confirm closing the task, the feedback loop remains while delegated authority is narrower. Feedback guides the next decision. Delegated authority determines who may act on it.

Readers can use Table 1.10 as a cross-layer lookup while studying later chapters or diagnosing failures. When a production regression in Part VII or Part IX exposes duplicate ticket creation after retries, the causes often span multiple layers: operation IDs used to enforce idempotency in Part III, task-state revisions in Part IV, session-event ordering in Part VI, and confirmation-bound task contracts in Part I all need inspection together. In the reverse direction, the L0–L4 discretion boundaries and task contracts established in Part I directly constrain context permission filtering in Part II, pre-execution checks in Part III, and interruption cleanup in Part VI.

The dependencies run both ways. Task contracts constrain models, tools, and state. Runtime capacity and recovery in turn limit what behavior the system can promise. Evaluation and governance establish whether the evidence supports these promises. The nine parts form distinct levels of analysis of the same system rather than a fixed ladder of features stacked sequentially. Architectural choices need to account for functional benefits, resource costs, and added risks together.

## Chapter summary

An agent’s choices depend on which states it can distinguish, which actions it may take, and how it evaluates outcomes. An observation can change a belief while leaving the preferred action unchanged, so the value of another search or diagnostic check depends on whether it can change the preferred action or improve subsequent decisions and whether the contract mandates independent verification.

Agentic control relates goals, observations, internal state, and actions so that a system can use information from execution to decide what to do next. Model capability affects the proposals, control structure governs choices and feedback, and autonomy determines what the system may execute on its own. Each requires separate design and evaluation rather than being inferred from labels such as assistant, automation, or tool use.

Information services, software environments, organizations, and physical systems differ in task uncertainty, feedback latency, and side effects. These conditions determine where to use fixed procedures, dynamic decisions, human handoff, or layered control. Acceptance requires checking both outcomes and process constraints. Table 1.10 and the analytical vocabulary established in this chapter are developed into architectures, interfaces, and runtime mechanisms in the chapters that follow.

## References

<a id="ref-1-1"></a>

[1] Amershi S, Weld D, Vorvoreanu M, Fourney A, Nushi B, Collisson P, Suh J, Iqbal S, Bennett P N, Inkpen K, Teevan J, Kikin-Gil R, Horvitz E (2019) Guidelines for Human-AI Interaction. In: Proceedings of the 2019 CHI Conference on Human Factors in Computing Systems, pp 1–13. <https://doi.org/10.1145/3290605.3300233>.

<a id="ref-1-2"></a>

[2] Franklin S, Graesser A (1997) Is It an Agent, or Just a Program?: A Taxonomy for Autonomous Agents. In: Müller J P, Wooldridge M J, Jennings N R (eds) Intelligent Agents III. Lecture Notes in Computer Science, vol 1193. Springer, Berlin, Heidelberg, pp 21–35. <https://doi.org/10.1007/BFb0013570>.

<a id="ref-1-3"></a>

[3] National Institute of Standards and Technology (NIST) (2023) Artificial Intelligence Risk Management Framework (AI RMF 1.0). NIST AI 100-1. <https://doi.org/10.6028/NIST.AI.100-1>.

<a id="ref-1-4"></a>

[4] Parasuraman R, Sheridan T B, Wickens C D (2000) A Model for Types and Levels of Human Interaction with Automation. IEEE Transactions on Systems, Man, and Cybernetics—Part A: Systems and Humans 30(3):286–297. <https://doi.org/10.1109/3468.844354>.

<a id="ref-1-5"></a>

[5] Russell S J, Norvig P (2020) Artificial Intelligence: A Modern Approach, 4th edn. Pearson. ISBN 9780134610993. <https://aima.cs.berkeley.edu/>.

<a id="ref-1-6"></a>

[6] Wooldridge M, Jennings N R (1995) Intelligent Agents: Theory and Practice. The Knowledge Engineering Review 10(2):115–152. <https://doi.org/10.1017/S0269888900008122>.

<a id="ref-1-7"></a>

[7] Yao S, Zhao J, Yu D, Du N, Shafran I, Narasimhan K, Cao Y (2023) ReAct: Synergizing Reasoning and Acting in Language Models. In: International Conference on Learning Representations. <https://arxiv.org/abs/2210.03629>.
