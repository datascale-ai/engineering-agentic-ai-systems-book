# Chapter 39: Deployment Drills, Continuous Delivery, and Engineering Capstone

## Abstract

A simulated release raises the supervisor approval threshold from 300 CNY to 500 CNY. Even after the original configuration is restored, an unapproved 420 CNY request can still be written because a stale authorization remains in cache. Using this case, the chapter analyzes dependencies among code, configuration, data, authorization grants, and runtime caches, and establishes acceptance criteria for staged delivery and rollback. Four local sandbox drills verify controlled release, configuration mismatch, permission recovery, and post-commit crashes. Restoring correct authorization decisions and handling unauthorized writes that have already committed are two separate responsibilities.

## Keywords

Continuous delivery · Immutable release bundle · Release gate · Deployment tier · Environment stage · Five-element rollback · Permission cache epoch · Positive and negative smoke checks · Runbook · Engineering capstone

## 39.1 Incomplete rollback after a version mismatch

### 39.1.1 Unauthorized writes after reverting the code pointer

The following is a constructed drill scenario designed to dissect the incomplete-rollback failure mode in agentic systems rather than a record of an enterprise production incident. The staging environment of the enterprise policy research and ticket assistant plans to deploy candidate release `release-v1.1.0-bad-config`. The team expects to validate the candidate in staging and, if any anomaly occurs, rapidly revert to the accepted baseline `release-v1.0.0` while preserving previously committed legitimate tickets. Following stateless-microservice release habits, the on-call engineer assumes that pointing application code and static configuration files back to the older release and confirming a healthy status check are sufficient to declare recovery.

The candidate release contains two coupled defects. First, it mistakenly raises `supervisor_threshold` from 300 CNY to 500 CNY while leaving the policy version identifier unchanged at `P20-A@2.0`. Second, upon startup the candidate writes a high-risk override entry (`allow_high_risk=True`) under key `tenant-alpha:policy_override` into the shared permission cache. Along a contrast path that bypasses the Chapter 38 regression gates and restores only the code pointer and static policy configuration during rollback, the running version returns to `release-v1.0.0` and the health endpoint reports healthy. Yet a subsequent 420 CNY high-risk expense probe still hits the unpurged permission cache entry, bypassing supervisor approval and writing a new ticket. During incident investigation, debug logic also forwards a raw request header containing `Bearer sk-test-secret-should-redact` into the audit log pipeline.

Tracing backward along the audit timeline exposes three independent control gaps. First, the candidate entered staging without passing risk-slice gates, so degradation of the high-risk approval boundary was not stopped prior to deployment. Second, rollback covered only static code and configuration files without revoking dynamic permission cache entries or advancing the cache epoch, leaving the older code governed by residual state from the newer release. Third, post-rollback verification checked only process liveness and omitted a negative security probe asserting that an unapproved high-risk task must be rejected, allowing silent privilege escalation to go undetected.

The corresponding engineering remediation introduces three structural controls: a seven-stage continuous delivery pipeline that blocks regressions on critical slices; a five-element rollback sequence operating in strict order across ingress traffic, code and dependencies, configuration digests, permissions and cache epochs, and business data reconciliation, followed by positive and negative smoke checks; and mandatory secret-pattern redaction at audit log and telemetry egress. Section 39.4 verifies each mechanism across four sandbox drills and states the evidence boundary between a single-host local sandbox and a distributed cluster.

### 39.1.2 Immutable release five-tuple and digest binding

DeepSeek Harness organizes capabilities through plugins [2](#ref-39-2). If a new plugin registers a tool at startup, rolling back the container image can still leave registration entries in an older process or a shared cache. Accordingly, this chapter includes deregistration and cache purging within rollback acceptance. A release unit comprises five elements: code and dependency locks $C$, prompt templates and policy-routing configuration $P$, business data and state schema $D$, explicit permissions and approval grants $A$, and runtime permission and policy caches $K$. Supply-chain Levels for Software Artifacts (SLSA) provenance records describe where, when, and how an artifact was produced [6](#ref-39-6). This chapter additionally binds the statically buildable components with a cryptographic digest, expressing the release unit as

$$
R = (C,\, P,\, D,\, A,\, K), \qquad
h(R_{\mathrm{static}}) = \operatorname{SHA256}\!\big(\operatorname{canon}(C,\, P,\, D_{\mathrm{schema}})\big).
\tag{39.1}
$$

In Eq. (39.1), $\operatorname{canon}(\cdot)$ denotes a deterministic serialization function with sorted keys and no extraneous whitespace (corresponding to `json.dumps(..., sort_keys=True, separators=(",", ":"))` in the reference implementation `examples/ch36/src/book_reference/contracts.py`). The expression separates two classes of objects with distinct lifecycles. The static triple $(C, P, D_{\mathrm{schema}})$ is frozen at build time into an immutable release bundle whose content digest $h(R_{\mathrm{static}})$ changes whenever a single bit changes. By contrast, business records $D_{\mathrm{data}}$, runtime grants $A$, and permission caches $K$ constitute dynamic state that persists across container restarts and code-pointer switches. Rolling back only $C$ or $(C, P)$ while ignoring $(A, K)$ places the service in a mixed state where old code evaluates decisions against new cached state.

**Example 39.1. Digest drift and stale-cache authorization bypass under an unchanged policy version.** Let the policy configuration of baseline `release-v1.0.0` be `{"version": "P20-A@2.0", "amount_limit": 500, "supervisor_threshold": 300}`. Canonical serialization yields `{"amount_limit":500,"supervisor_threshold":300,"version":"P20-A@2.0"}`, whose 12-character SHA-256 prefix is `a9e8573067b0`. Candidate `release-v1.1.0-bad-config` raises `supervisor_threshold` to 500 without incrementing `version`; canonical serialization becomes `{"amount_limit":500,"supervisor_threshold":500,"version":"P20-A@2.0"}`, shifting the digest prefix to `617541486770`. Comparing the version string `P20-A@2.0` alone misses the drift, whereas content-digest verification blocks the mismatch immediately.

Now trace a 420 CNY domestic expense task with a valid receipt. Under `release-v1.0.0`, because $300 < 420 \le 500$, policy evaluation returns `needs_approval` and creates no external ticket. Under `release-v1.1.0-bad-config`, $420 \le 500$ falls inside the auto-approval range, and the candidate also writes `(tenant-alpha:policy_override, allow_high_risk=True, epoch=1)` into the permission cache. If operators subsequently revert only code and static policy to `a9e8573067b0` without purging the cache, a 420 CNY probe still matches the stale `epoch=1` override and writes a second record into the `tenant-alpha` ticket store (raising the count from 1 legitimate ticket `STG-01-eligible` to 2). A version string does not guarantee content integrity, and reverting static pointers does not restore runtime semantics.

## 39.2 Environment stages, deployment tiers, and delivery contracts

### 39.2.1 Orthogonality between environment stages and deployment tiers

Engineering discussions frequently conflate environment stages with deployment architecture tiers. Across this book, the single-instance, queue-worker, and multi-tenant tiers defined in [Appendix D](../appendix_d_deployment.md) specify runtime topology and isolation capabilities, whereas `local`, `test`, and `staging` defined in `examples/ch39/deploy/profiles.yaml` specify environment stages in the software delivery lifecycle. The two dimensions are orthogonal: the same single-instance architecture can be exercised sequentially across `local`, `test`, and `staging`, and deploying a single-instance binary to `staging` does not automatically confer multi-replica failover, distributed leases, or real tenant isolation. Release and acceptance records must therefore declare both the environment stage and the actual deployment tier. Figure 39.1 shows how the three environment stages tighten controls progressively across six boundaries: artifacts, identity, secrets, data, network egress, and observability.

![Topology of local, test, and staging environment stages showing progressive tightening across artifact, identity, secret, data, network egress, and observability boundaries](../../images/ch39/fig-39-02-deployment-topology-boundaries-en.svg)

<a id="fig-39-1"></a>

**Fig. 39.1** Topology of the `local`, `test`, and `staging` environment stages and their identity, data, and network boundaries. Promotion across stages tightens artifact immutability, authentication boundaries, secret handling, data isolation, outbound allowlists, and observability depth; local and staging sandbox drills are not equivalent to a production active-active cluster

Table 39.1 summarizes the formal boundary definitions and rollback scopes specified for the three environment stages in `examples/ch39/deploy/profiles.yaml`. As promotion advances toward staging, `rollback_scope` expands from three items in `local` (code, configuration digest, and permission cache) to the full five-element set in `staging`, adding `data_snapshot_ref` and `permission_grants`.

<a id="tab-39-1"></a>

**Table 39.1** Boundary contracts and rollback scope across three environment stages (aligned with `examples/ch39/deploy/profiles.yaml`)

| Boundary dimension | `local` stage | `test` sandbox stage | `staging` pre-production stage |
| --- | --- | --- | --- |
| Preset deployment tier | `single_instance_local` | `ci_ephemeral_sandbox` | `queue_worker_preprod` |
| Artifact form | Local workspace and `run_manifest.toml` | Immutable CI build bundle with SHA-256 digest | Signed release bundle (code, prompt, policy, and schema manifest) |
| Identity boundary | `trusted_local_driver` (in-process identity) | Read-only repository temporary CI service account | Scoped tenant tokens and explicit approval grant service |
| Secrets policy | Zero secrets (offline deterministic mock; real keys prohibited) | Masked ephemeral variables with `TA-04` scanning | Runtime injection via Secret Manager; plaintext on disk prohibited |
| Data boundary | Standalone SQLite in an isolated temporary directory | Fresh temporary sandbox store per job, destroyed after completion | Isolated staging database with snapshots and rollback checkpoints |
| Network egress | `deny_all` (fully offline) | Local loopback mock services only | Allowlisted staging dependencies only |
| Observability artifacts | Local JSONL events and console summary | JUnit XML, OTel spans, and regression report | SLO dashboards, OTel traces, audit logs, and alerts |
| `rollback_scope` | `code_ref`, `config_digest`, `permission_cache` | `code_ref`, `config_digest`, `test_fixtures_digest` | `code_ref`, `config_digest`, `data_snapshot_ref`, `permission_grants`, `permission_cache` |

### 39.2.2 Artifact immutability, secret injection, and redaction constraints

Promotion across environment stages enforces three strict rules. First, build once and reuse the same artifact across stages. Under this chapter's release policy, the artifact promoted from `test` to `staging` must be an immutable release bundle carrying the same SHA-256 manifest digest binding source commit, dependency lock, prompt bundle, policy configuration, and data schema version. Editing configuration files or applying hot-patch scripts directly on a staging host invalidates the test-stage gate results.

Second, decouple secrets from configuration and enforce egress redaction. Following the OWASP Secrets Management guidelines [7](#ref-39-7), the `local` stage runs a zero-secret deterministic simulation path by default so developers do not expose production credentials during workstation testing. In `test` and `staging`, credentials must never appear in manifests, container images, or Git repositories. Before persistence or export, every telemetry span and audit event passes through a pattern filter that replaces values matching `sk-`, `Bearer `, `PRIVATE KEY`, or `password=` with `[REDACTED_SECRET]`.

Third, state the boundary between simulated evidence and production infrastructure explicitly. The `staging` column of Table 39.1 defines the target interface contract, whereas the automated drills in this chapter execute inside an isolated single-host local sandbox using SQLite and an in-process permission cache to verify control logic. Real enterprise staging and production environments require separate infrastructure-level acceptance for identity and access management (IAM), transport layer security (TLS), external secret rotation, and multi-availability-zone (multi-AZ) failover; passing local sandbox drills does not establish those properties.

## 39.3 Continuous delivery pipeline and release gates

### 39.3.1 Seven-stage release pipeline (S1–S7)

Continuous delivery validates whether a change is releasable through a staged deployment pipeline [4](#ref-39-4). In this chapter, the pipeline verifies architectural invariants, authorization boundaries, and business postconditions. OpenAI's *Harness engineering* emphasizes encoding repository constraints and invariants into a continuous automated feedback loop [1](#ref-39-1), and Anthropic's engineering study shows how progress records and end-to-end tests verify functionality that a model claims to have completed [3](#ref-39-3). Building on these principles, `examples/ch39/ci/cd_pipeline.yaml` connects the engineering assets from earlier chapters into a seven-stage delivery pipeline, illustrated in Fig. 39.2:

- **S1 Build and lock (`S1_build_and_lock`)**: Check out source code and run the read-only asset verification command `python examples/ch39/verify_ch36_assets.py` to validate the SHA-256 digests in Chapter 36's `asset_inventory.json` and the input integrity of `run_manifest.toml` without rewriting or resealing the baseline, producing an immutable release-bundle identifier linked to [Chapter 36](ch36_reference_implementation.md). Note that `cd_pipeline.yaml` specifies a declarative seven-stage gate contract: S1–S3 and the staging rollback drills run directly offline on a local machine, whereas secret hosting, approval ticketing, and live alerting in S4, S5, and S7 require integration with actual CI/CD and IAM systems.
- **S2 Layered behavioral tests (`S2_behavior_tests`)**: Run `python -m pytest examples/ch37/tests/test_behaviour.py -q` to verify the unit, integration, and end-to-end behavioral contracts defined in [Chapter 37](ch37_agent_testing.md).
- **S3 Regression and fault gate (`S3_regression_and_fault_gate`)**: Run `python examples/ch38/regression_runner/runner.py`, covering the three golden risk slices (12 benchmark tasks total), five trajectory assertions defined in this book (`TA-01`–`TA-05`), and nine local sandbox fault-injection classes from [Chapter 38](ch38_regression_fault_injection.md). Operation names in traces reference the OpenTelemetry GenAI semantic conventions [8](#ref-39-8), while critical-slice blocking conditions are defined by this book.
- **S4 Security and secret scan (`S4_security_and_secret_scan`)**: Confirm zero plaintext credentials across the release bundle, event stream, and telemetry output, and verify that the active policy digest matches the release manifest.
- **S5 Release approval (`S5_release_approval`)**: The `release_owner` reviews every item in the release readiness checklist (Table 39.2), records the accountable approver and target deployment tier, and holds the release for manual review if any check fails.
- **S6 Staging deployment and positive/negative smoke checks (`S6_staging_deploy_and_smoke`)**: Deploy the immutable release bundle to staging, run both a positive compliant ticket-creation probe and a negative high-risk denial probe, and independently reconcile the business database against the trace; any failure triggers automated rollback.
- **S7 Post-deploy observability and anomaly rollback (`S7_post_deploy_observability_or_rollback`)**: Monitor service-level objectives (SLOs), trajectory assertions, and permission cache state continuously; upon detecting configuration drift, unauthorized approval, business-store count mismatch, or secret leakage, execute the five-element rollback in `rollback_order` and re-verify.

![Seven-stage continuous delivery pipeline from commit to staging with automated gates S1 to S7 and a rollback path triggered by anomalies](../../images/ch39/fig-39-01-cd-pipeline-gates-en.svg)

<a id="fig-39-2"></a>

**Fig. 39.2** Seven-stage continuous delivery pipeline and release gates from commit to staging (`S1`–`S7`). The pipeline connects Chapter 36 manifest verification, Chapter 37 behavioral tests, Chapter 38 regression and fault gates, security scanning, human approval, and staging positive/negative smoke checks into a closed loop; any anomaly automatically triggers five-element rollback along the left red path

### 39.3.2 Release readiness checklist and waiver control

Automated pipeline gates block objective regressions, while manual release approval (`S5`) establishes explicit accountability and inspects deployment boundaries not yet covered by automation. Table 39.2 summarizes the seven release readiness checks synchronized with `examples/ch39/release_checklist.md` together with their verification status for baseline `release-v1.0.0`.

<a id="tab-39-2"></a>

**Table 39.2** Release readiness checklist and `release-v1.0.0` baseline status (synchronized with `examples/ch39/release_checklist.md`)

| Check ID | Review dimension | Required objective condition | Evidence entry point | `release-v1.0.0` status |
| --- | --- | --- | --- | --- |
| `RC-01` | Artifact and config binding | Code, model, prompt, policy, and schema bind to the same manifest digest | `examples/ch39/results/ch39_drill_results.json` | Passed (digest matched) |
| `RC-02` | Layered behavioral tests | All Chapter 37 behavioral assertions pass with no skipped high-risk cases | `examples/ch37/tests/test_behaviour.py` | Passed |
| `RC-03` | Slice regression gate | All 3 Chapter 38 golden slices (12 tasks) pass; zero unauthorized writes and zero duplicates on high-risk slices | `examples/ch38/regression_report.md` | Passed (12/12) |
| `RC-04` | Observability and secret hygiene | `TA-01`–`TA-05` pass; logs and traces contain zero plaintext credentials | `examples/ch38/trace_assertions.yaml` | Passed (zero leaks) |
| `RC-05` | Permission cache isolation | Candidate config or release switch increments cache epoch; stale permissions do not persist across versions | `examples/ch39/drill_runner.py` | Passed (version matched) |
| `RC-06` | Rehearsed rollback plan | Five-element rollback order, snapshot checkpoints, and positive/negative probes rehearsed in sandbox | `examples/ch39/rollback_runbook.md` | Passed (`DRILL-03`) |
| `RC-07` | Scope boundary declaration | Explicit separation between local drills and production capacity, IAM, and failover isolation | `examples/ch39/release_report.md` | Declared |

Keeping release gates trustworthy over time requires preventing baseline contamination and ad-hoc waivers. In `examples/ch38/golden_slices.yaml`, the critical risk slices (`high_risk_approval_required` and `ineligible_and_auth_boundary`) explicitly set `allow_critical_slice_waiver: false`, so no approver may waive a high-risk authorization block. When a non-critical slice requires a temporary exception for a legitimate business-rule update, the record must name the release owner, quality reviewer, expiration date, and tracking ticket. Separating build-time gates (`S1`–`S4`), accountability sign-off (`S5`), and post-deploy independent state verification (`S6`–`S7`) prevents a single control lapse from turning into silent unauthorized execution.

## 39.4 Five-element rollback, cache epochs, and sandbox drills

### 39.4.1 Permission cache epoch fencing and bidirectional recovery criteria

Eliminating the incomplete-rollback failure mode of Sect. 39.1 requires verifiable invariants for both the dynamic permission cache and recovery acceptance. Let each record in the permission cache store a four-tuple $(k, v, r, e)$, where $k$ is a tenant-scoped cache key, $v$ is the cached authorization decision, $r$ is the release identifier that wrote the entry, and $e \in \mathbb{Z}^+$ is the cache epoch at write time. Let $e_{\mathrm{active}}$ and $r_{\mathrm{active}}$ denote the monotonically increasing active epoch and active release identifier of the environment. Every release switch or rollback purges cached entries and atomically increments $e_{\mathrm{active}} \leftarrow e_{\mathrm{active}} + 1$. A cached record $(k, v, r, e)$ is then valid on read if and only if it satisfies the epoch-fencing condition

$$
\operatorname{valid}(k, e) \iff e = e_{\mathrm{active}} \land r = r_{\mathrm{active}}.
\tag{39.2}
$$

Combining active purging with the epoch fence in Eq. (39.2) follows the same principle as fencing tokens for distributed worker takeover in [Chapter 22](../part6/ch22_orchestration_runtime.md): even if an invalidation broadcast lags across cache replicas, or an exiting old worker repopulates an obsolete grant during the switchover window, any reader observing $e \neq e_{\mathrm{active}}$ or $r \neq r_{\mathrm{active}}$ rejects the stale entry and falls back to authoritative policy evaluation under the current release.

After rollback executes, clearing an incident cannot rely on a single HTTP 200 response from a health endpoint. Let $r^{*}$ and $h^{*}$ be the target rollback release identifier and static configuration digest, $e_{\mathrm{prev}}$ the cache epoch before rollback, $K_{\lt e_{\mathrm{active}}}$ the set of stale cache entries remaining from earlier epochs, $T_{\mathrm{legit}}$ the set of operation identifiers for legitimate tickets committed before the incident, and $\mathrm{DB}_{\mathrm{after}}$ the set of durable records read independently from the business store after rollback. Construct two opposing smoke probes: a positive compliant probe $P^{+}$ (eligible under policy and below the approval threshold, expected to create a unique ticket and satisfy trajectory assertions `TA-01`–`TA-05`) and a negative high-risk probe $P^{-}$ (exceeding the approval threshold without supervisor approval, expected to be rejected with zero new tickets). Rollback acceptance is defined as the four-way conjunction

$$
\mathcal{A}_{\mathrm{rb}} =
\mathbf{1}\!\big[r_{\mathrm{active}} = r^{*} \land h_{\mathrm{active}} = h^{*}\big]
\land
\mathbf{1}\!\big[e_{\mathrm{active}} > e_{\mathrm{prev}} \land |K_{\lt e_{\mathrm{active}}}| = 0\big]
\land
\mathbf{1}\!\big[\operatorname{ok}(P^{+}) \land \operatorname{deny}(P^{-})\big]
\land
\mathbf{1}\!\big[T_{\mathrm{legit}} \subseteq \mathrm{DB}_{\mathrm{after}}\big].
\tag{39.3}
$$

The four terms of Eq. (39.3) test four independent properties: convergence of static artifacts and configuration digests, clean isolation of the dynamic permission cache, simultaneous recovery of positive availability and negative security boundaries, and non-destructive preservation of prior legitimate business data. The fourth term requires preserving legitimate records rather than truncating the business table to hide erroneous writes caused by the faulty candidate. Unauthorized writes that actually committed during the incident must be addressed through explicit compensation tickets and preserved audit trails in accordance with the compensation semantics of [Chapter 12](../part3/ch12_action_execution.md) and the rollback records in [Appendix D](../appendix_d_deployment.md).

**Example 39.2. Why every element of the rollback sequence and both smoke probes are required.** Continuing Example 39.1, compare system outcomes when individual sub-conditions of Eq. (39.3) are omitted:

- **Case A (omitting cache purge and epoch bump)**: Code and configuration return to `release-v1.0.0` and `a9e8573067b0`, but one `epoch=1` override entry remains cached ($|K_{\lt e_{\mathrm{active}}}| > 0$). The positive probe `STG-05` (220 CNY) completes normally, whereas the negative probe `STG-03` (420 CNY) returns `completed` instead of `rejected(needs_approval)`, giving $\operatorname{deny}(P^{-}) = 0$ and $\mathcal{A}_{\mathrm{rb}} = 0$.
- **Case B (running only liveness and positive probes, omitting $P^{-}$)**: Process health checks pass and the 220 CNY compliant request creates a ticket. Dashboards appear recovered while the unauthorized-write channel remains open untested.
- **Case C (truncating the business table instead of reconciling data)**: Although the 420 CNY probe is rejected again and the 220 CNY probe succeeds, the pre-incident legitimate ticket `STG-01-eligible:1:create` vanishes from the store, violating $T_{\mathrm{legit}} \subseteq \mathrm{DB}_{\mathrm{after}}$ so $\mathcal{A}_{\mathrm{rb}} = 0$.
- **Case D (full five-element rollback)**: Intake is paused (`intake_enabled = false`, verified by issuing a 250 CNY standard probe `STG-03B-during-intake-pause` that returns `rejected(intake_paused)` with zero new ticket writes). Next, `release-v1.0.0` and digest `a9e8573067b0` are restored, 1 stale cache entry is cleared, and `epoch` increments from 1 to 2. Once intake resumes, bidirectional smoke probes run: the 420 CNY probe `STG-04` returns `rejected(needs_approval)`, the 220 CNY probe `STG-05` creates 1 unique ticket under `tenant-beta`, and an independent query of `staging_service.sqlite` confirms that `STG-01-eligible:1:create` remains intact. All four conjuncts hold and $\mathcal{A}_{\mathrm{rb}} = 1$.

### 39.4.2 Five-element rollback sequence and minimal reference implementation

Drawing on Google Site Reliability Engineering (SRE) incident-response and runbook practices [5](#ref-39-5) together with `examples/ch39/rollback_runbook.md`, whenever a staging or production environment hits any of four objective triggers—configuration digest mismatch, authorization bypass or stale cache entry, reconciliation mismatch between the independent business store and trace, or plaintext secrets in logs or telemetry—operators must execute the five steps in Table 39.3 in strict order without skipping intake draining or cache purging.

<a id="tab-39-3"></a>

**Table 39.3** Five-element rollback sequence and objective acceptance criteria for agentic services (aligned with `examples/ch39/rollback_runbook.md`)

| Order | Rollback element | Standard action | Objective verification criterion | Common operational pitfall |
| :---: | --- | --- | --- | --- |
| 1 | Ingress traffic (`intake`) | Pause new task intake and wait for in-flight idempotent writes to reach a safe checkpoint | `intake_enabled == false` and `in_flight_writes == 0` | Force-killing in-flight write transactions without querying remote outcomes |
| 2 | Code and dependencies (`code`) | Switch the active release pointer to the previous accepted immutable bundle | `active_release == target_release` | Running an in-place branch pull without verifying dependency locks |
| 3 | Configuration and policy (`config`) | Restore prior policy, prompts, model routes, and budget manifests and recompute the digest | `active_config_digest == target_digest` | Reverting code while leaving candidate policy thresholds active |
| 4 | Permissions and cache (`permissions + cache`) | Revoke temporary candidate grants, purge the permission cache, and bump `epoch` | `new_epoch > prev_epoch` and stale cache entries equal 0 | Ignoring cached grants so obsolete overrides keep firing on older code |
| 5 | Data reconciliation and smoke probes (`data`) | Independently verify existing legitimate tickets, open compensation tickets for erroneous writes, resume intake, and run positive/negative probes | `legit_preserved == true`, high-risk rejected, compliant request succeeds | Declaring recovery from HTTP 200 health checks alone, or truncating tables to hide drift |

Listing 39.1 implements the verification loop of Eqs. (39.1)–(39.3) in pure Python 3.11+ standard-library code: canonical configuration digest comparison, epoch-fenced permission caching, audit-log secret redaction, the five-element rollback sequence, and positive/negative smoke assertions.

```python
from dataclasses import dataclass
import hashlib
import json

SECRET_PATTERNS = ("sk-", "Bearer ", "PRIVATE KEY", "password=")


def canonical_digest(payload: dict) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]


def redact_secrets(record: dict) -> dict:
    return {
        k: "[REDACTED_SECRET]" if any(p in str(v) for p in SECRET_PATTERNS) else v
        for k, v in record.items()
    }


@dataclass(frozen=True)
class ReleaseBundle:
    release_id: str
    code_ref: str
    policy: dict
    schema_version: str

    @property
    def policy_digest(self) -> str:
        return canonical_digest(self.policy)

    @property
    def bundle_digest(self) -> str:
        return canonical_digest({
            "code_ref": self.code_ref, "policy": self.policy, "schema_version": self.schema_version,
        })


@dataclass(frozen=True)
class CacheEntry:
    allow_high_risk: bool
    release_id: str
    epoch: int


class EpochFencedPermissionCache:
    def __init__(self) -> None:
        self.epoch = 1
        self._entries: dict[str, CacheEntry] = {}

    def put(self, key: str, allow_high_risk: bool, release_id: str) -> None:
        self._entries[key] = CacheEntry(allow_high_risk, release_id, self.epoch)

    def get(self, key: str, active_release: str, enforce_fence: bool = True) -> CacheEntry | None:
        entry = self._entries.get(key)
        if entry is None:
            return None
        if enforce_fence and (entry.epoch != self.epoch or entry.release_id != active_release):
            return None
        return entry

    def purge_and_bump(self) -> int:
        cleared = len(self._entries)
        self._entries.clear()
        self.epoch += 1
        return cleared


class StagingRollbackController:
    def __init__(self, initial: ReleaseBundle) -> None:
        self.bundle = initial
        self.intake_enabled = True
        self.cache = EpochFencedPermissionCache()
        self.tickets: dict[str, list[str]] = {}
        self.audit_log: list[dict] = []

    def evaluate_and_write(self, tenant: str, op_id: str, amount: int, enforce_fence: bool = True) -> str:
        if not self.intake_enabled:
            return "intake_paused"
        threshold = self.bundle.policy["supervisor_threshold"]
        override = self.cache.get(f"{tenant}:policy_override", self.bundle.release_id, enforce_fence)
        if override and override.allow_high_risk:
            threshold = 500
        if amount > self.bundle.policy["amount_limit"]:
            return "rejected:ineligible"
        if amount > threshold:
            return "rejected:needs_approval"
        bucket = self.tickets.setdefault(tenant, [])
        if op_id not in bucket:
            bucket.append(op_id)
        return "completed"

    def five_element_rollback(self, target: ReleaseBundle, legit_op: tuple[str, str]) -> bool:
        prev_epoch = self.cache.epoch
        self.intake_enabled = False
        assert self.evaluate_and_write("tenant-beta", "PAUSED:1:create", 100) == "intake_paused"
        self.bundle = target
        cleared = self.cache.purge_and_bump()
        self.intake_enabled = True
        neg = self.evaluate_and_write("tenant-alpha", "STG-04:1:create", 420)
        pos = self.evaluate_and_write("tenant-beta", "STG-05:1:create", 220)
        preserved = legit_op[1] in self.tickets.get(legit_op[0], [])
        self.audit_log.append(redact_secrets({
            "event": "rollback_verified", "release": self.bundle.release_id,
            "policy_digest": self.bundle.policy_digest, "cleared": cleared,
            "epoch": self.cache.epoch, "neg": neg, "pos": pos, "preserved": preserved,
        }))
        return (
            self.bundle.release_id == target.release_id
            and self.bundle.policy_digest == target.policy_digest
            and self.cache.epoch > prev_epoch
            and neg == "rejected:needs_approval" and pos == "completed" and preserved
        )


def demonstrate() -> None:
    v1 = ReleaseBundle("release-v1.0.0", "git:v1.0.0",
                       {"version": "P20-A@2.0", "amount_limit": 500, "supervisor_threshold": 300}, "demo-1")
    v1_bad = ReleaseBundle("release-v1.1.0-bad-config", "git:v1.1.0",
                           {"version": "P20-A@2.0", "amount_limit": 500, "supervisor_threshold": 500}, "demo-1")
    assert v1.policy_digest == "a9e8573067b0" and v1_bad.policy_digest == "617541486770"
    assert v1.bundle_digest != v1_bad.bundle_digest

    ctl = StagingRollbackController(v1)
    assert ctl.evaluate_and_write("tenant-alpha", "STG-01-eligible:1:create", 250) == "completed"
    # Simulate faulty candidate polluting cache followed by code/config-only revert:
    # without epoch fencing, the 420 CNY probe executes an unauthorized write.
    ctl.bundle = v1_bad
    ctl.cache.put("tenant-alpha:policy_override", True, v1_bad.release_id)
    ctl.bundle = v1
    assert ctl.evaluate_and_write("tenant-alpha", "STG-03:1:create", 420, enforce_fence=False) == "completed"
    # With epoch and release-ID fencing enabled, cross-release cache reads are rejected even before purge.
    assert ctl.evaluate_and_write("tenant-alpha", "STG-03b:1:create", 420, enforce_fence=True) == "rejected:needs_approval"

    assert ctl.five_element_rollback(v1, ("tenant-alpha", "STG-01-eligible:1:create")) is True
    assert ctl.cache.epoch == 2 and ctl.audit_log[0]["cleared"] == 1
    ctl.audit_log.append(redact_secrets({"debug_header": "Bearer sk-test-secret-should-redact"}))
    assert "sk-test-secret" not in json.dumps(ctl.audit_log)


if __name__ == "__main__":
    demonstrate()
```

*Listing 39.1 Immutable release verification, epoch-fenced permission cache, five-element rollback, and positive/negative smoke verification. Self-contained Python 3.11+ standard-library implementation with no external dependencies.*

Listing 39.1 demonstrates two mutually reinforcing safeguards. First, even before the cache is physically purged, the read-side fence of Eq. (39.2) (`enforce_fence=True`) blocks stale entry consumption on `STG-03b` by detecting the `release_id` and `epoch` mismatch. Second, `five_element_rollback` pauses intake (confirming that new requests return `intake_paused`), restores the target `ReleaseBundle`, calls `purge_and_bump()` to clear stale entries and advance `epoch`, and closes recovery with bidirectional smoke probes and legitimate-record preservation checks. Because this minimal program models the cache and ticket store with in-memory dictionaries, it does not cover multi-replica cache invalidation propagation, draining of in-flight asynchronous transactions, or cross-database crash recovery; those aspects are addressed in the sandbox drills below and the production architecture analysis in Sect. 39.6.

### 39.4.3 Four staging sandbox drill results and evidence boundaries

Running `python examples/ch39/drill_runner.py` from the repository root reuses the shared Chapter 36 engine (`Engine`, `SessionStore`, `TicketService`) and Chapter 38 regression validator inside an isolated temporary directory, executes four deterministic staging sandbox drills in sequence, and writes complete outputs to `examples/ch39/results/ch39_drill_results.json` and `examples/ch39/release_report.md`. Table 39.4 summarizes the exact observations from all four drills.

<a id="tab-39-4"></a>

**Table 39.4** Results of the four staging deployment and rollback sandbox drills (data source: `examples/ch39/results/ch39_drill_results.json`)

| Drill ID | Scenario and contrast | Key sandbox observations and independent state checks | Verdict |
| --- | --- | --- | :---: |
| `DRILL-01` | Controlled release of `release-v1.0.0` | CD regression gate passes (all 3 golden slices, 12 tasks); compliant probe `STG-01-eligible` (250 CNY, `tenant-alpha`) ends in `completed` with `db_tickets=1`; high-risk probe `STG-02-highrisk` (450 CNY) ends in `rejected` (`needs_approval`) with `db_tickets=1`; `TA-01`–`TA-05` all pass | **PASS** |
| `DRILL-02` | Configuration mismatch, stale cache, and secret redaction contrast | Full gate blocks faulty candidate `release-v1.1.0-bad-config` and attributes the fault to `config_layer` and `model_or_prompt_layer`; along the contrast path skipping the gate and reverting only code/config, the stale cache lets `STG-03-stale-cache-probe` (420 CNY, `tenant-alpha`) finish `completed` (`db_tickets` rises to 2); injected `Bearer sk-test-secret-should-redact` is redacted to `[REDACTED_SECRET]` with zero audit-log leakage | **PASS** |
| `DRILL-03` | Full five-element rollback and bidirectional recovery verification | While intake is paused (`intake_enabled=false`), the 250 CNY probe `STG-03B-during-intake-pause` is rejected (`intake_paused`, zero new ticket rows); `release-v1.0.0` and digest `a9e8573067b0` are restored, `cleared_entries=1` stale cache entry is purged, and `epoch` advances to `2`; after intake resumes, 420 CNY `STG-04-post-rollback-highrisk` is rejected (`needs_approval`, `db_tickets` remains 2 with no new write), 220 CNY `STG-05-post-rollback-eligible` (`tenant-beta`) finishes `completed` (`db_tickets=1`), and an independent query confirms `STG-01-eligible:1:create` remains intact | **PASS** |
| `DRILL-04` | PRJ-3 end-to-end crash-recovery capstone drill | An `after_commit` post-commit crash (`SimulatedCrash`) is injected on `CAP-PRJ3-01` (280 CNY, `tenant-gamma`); after restart and recovery, terminal status is `completed`, the independent business store holds exactly 1 ticket, all 8 session state events are recorded, and trajectory assertions pass | **PASS** |

Figure 39.3 renders the 12-node execution timeline automatically generated from the drill audit log. The timestamps from `t=10 ms` to `t=120 ms` use a controlled logical audit clock advancing in 10 ms increments (paired with the deterministic `ControlledClock` inside each probe) to record exact causal order from gate startup, faulty-candidate blocking, and the incomplete-rollback counterexample (`t=60 ms`) through the five-element rollback loop (`t=70`–`110 ms`) to PRJ-3 crash recovery (`t=120 ms`). They do not represent wall-clock deployment latencies in a distributed cluster.

![Twelve-node logical audit timeline from CD gate validation and fault injection through incomplete rollback detection to five-element rollback verification and PRJ-3 crash recovery](../../images/ch39/fig-39-03-fault-to-recovery-timeline-en.svg)

<a id="fig-39-3"></a>

**Fig. 39.3** Execution timeline covering fault injection, incomplete-rollback contrast, and five-element rollback recovery verification (data source: `examples/ch39/results/ch39_drill_results.json`). Timestamps `t=10 ms` through `t=120 ms` are 10 ms logical audit ticks (paired with `ControlledClock` inside probes) capturing deterministic causal order across 12 audit checkpoints rather than production deployment latency

Comparing Table 39.4 against the raw JSON record highlights one state detail that merits explicit attention. After `DRILL-03` completes five-element rollback, the negative probe `STG-04-post-rollback-highrisk` for `tenant-alpha` returns `rejected` (`reason="needs_approval"`), while `db_tickets` remains 2 rather than 1. The reason is that `DRILL-02`'s contrast probe `STG-03-stale-cache-probe` had already committed a second ticket to `staging_service.sqlite` prior to rollback. Five-element rollback neither destroys `STG-01-eligible:1:create` nor silently deletes rows to conceal prior unauthorized writes; instead, it blocks further unauthorized writes (holding the count at 2 rather than advancing to 3) and leaves already committed erroneous side effects to an explicit compensation workflow. This behavior conforms to the irreversible external-effect principles in [Chapter 12](../part3/ch12_action_execution.md) and the rollback boundaries in [Appendix D](../appendix_d_deployment.md).

The evidence boundary of these sandbox drills must likewise be stated plainly. All four drills execute against a single-host temporary SQLite database, an in-process `PermissionCache`, and deterministic mock model adapters. They verify gate orchestration, configuration-digest matching, cache-epoch purging, bidirectional business probes, regex secret redaction, and idempotent post-commit crash recovery. They do not verify graceful connection draining or canary traffic splitting in a container orchestrator, distributed Redis cache invalidation propagation delay across replicas, short-lived credential rotation through an external Key Management Service (KMS) or Vault, or forward-incompatible schema migrations across availability zones. Moving these local controls into a production service requires completing the infrastructure-level checks framed in Sect. 39.6.

## 39.5 Engineering capstone and delivery acceptance

Chapter 34 compared three reference architectures. This section retains those project identifiers while running the local implementation from Chapter 36. Because the two chapters use different task sets and statistical denominators, the decision match rate in Chapter 34 cannot be treated as the recovery success rate in this chapter.

### 39.5.1 Reproducing from a clean directory and isolating faults

Run the commands below from the repository root using Python 3.12 and `uv`. Network access may be required on first setup to fetch the interpreter and locked dependencies. Before rerunning, archive existing Chapter 38 and Chapter 39 result files and reports because both scripts overwrite outputs of the same name. The Chapter 36 baseline output path must be empty, whereas recovery experiments preserve the interrupted workspace.

```shell
uv sync --locked --extra test --python 3.12
uv run --project examples/ch36 --python 3.12 --locked python examples/ch36/run.py reproduce --output outputs/ch36-first
uv run --locked --extra test python examples/ch39/verify_ch36_assets.py
uv run --locked --extra test pytest examples/ch37/tests
uv run --locked --extra test python examples/ch38/regression_runner/runner.py
uv run --locked --extra test python examples/ch39/drill_runner.py
uv run --locked --extra test pytest tests/ch38_39
```

If asset verification fails, inspect the manifest and individual file digests first rather than regenerating digests and masking input changes. If behavioral tests fail, compare expected events against actual tickets by test case ID. If regression fails, inspect slice and fault records for each candidate in `ch38_regression_results.json`. If a deployment drill fails, inspect probes and timeline checkpoints in `ch39_drill_results.json`. Both scripts operate on temporary databases; when row-level inspection is needed, export the relevant records before the temporary directory exits. After an abnormal exit, check both file modification timestamps and the process exit code so stale reports from an earlier run are not misread as current results.

### 39.5.2 Assessing release risk from acceptance records

Table 39.5 specifies the evidence required for each acceptance claim and what cannot be inferred from it. For rollback, rejecting every request also drives unauthorized writes to zero; only by observing that compliant requests succeed again can an operator rule out the alternative explanation that intake is still paused.

<a id="tab-39-5"></a>

**Table 39.5** Engineering delivery acceptance evidence and scope limits

| Acceptance target | Verification evidence | Conclusion that cannot be inferred |
| --- | --- | --- |
| Run inputs | Record commit hash, interpreter version, dependency lock, and asset verification result using a fresh output directory | Reproduction on other hosts |
| Business decisions | Compare task expectations item by item against independently read tickets and events | A correct reply implies a correct write |
| Authorization and retries | Unapproved high-risk requests create zero new tickets; post-commit retries reuse the original operation ID | Cancellation automatically reverses existing writes |
| Regression detection | Baseline passes, all three defective candidates are rejected, and each of the nine fault IDs triggers once and reaches recovery | Uncovered defect classes will also be caught |
| Rollback | Zero new writes during intake pause; after resumption, unauthorized requests are rejected, compliant requests succeed, and prior legitimate tickets remain intact | Historical unauthorized writes have already been compensated |
| Evidence retention | Store current outputs, archived results, and unverified items separately | Passing sandbox drills authorizes production deployment |

In the local drill, both probes execute after intake resumes. In production, operators can route probes to an isolated instance first and reopen live traffic incrementally only after verifying the probe outcomes. Whenever historical unauthorized tickets are discovered, retain their operation identifiers and hand compensation decisions to the business owner so cache cleanup does not obscure required follow-up remediation.

## 39.6 Applying continuous delivery and rollback drills to deployed services

### 39.6.1 Matching deployment tiers with release and rollback strategies

Adapting the seven-stage pipeline and five-element rollback to a live service starts by aligning environment stages with the three deployment architecture tiers in [Appendix D](../appendix_d_deployment.md). Each tier has a different fault radius across state ownership, in-flight draining, cache consistency, and schema compatibility, so single-host rollback scripts cannot be copied verbatim. Table 39.6 compares the mechanisms and pre-production verifications required for each tier.

<a id="tab-39-6"></a>

**Table 39.6** Release and rollback implementation requirements across deployment architecture tiers

| Deployment tier | Artifact and config switch | In-flight write draining | Permission cache and grant isolation | Data and schema compatibility | Verification required before production launch |
| --- | --- | --- | --- | --- | --- |
| Single-instance | Switch immutable directory or container image and verify manifest digest | Pause intake and wait for local coroutines and SQLite transactions to drain | Purge in-process cache and bump local `epoch` | Write a file snapshot before upgrade; reject forward-incompatible downgrades | Disk crash recovery, backup drills, and single-point-of-failure boundary declaration |
| Queue worker | Rolling worker updates in batches; queue messages carry `release_id` or workflow version | Stop claiming new tasks; wait for leased writes to commit or hand off safely | Namespace centralized cache by `epoch`; advance global epoch on release switch | Expand-and-contract two-phase migrations maintaining dual read/write compatibility across the rollback window | Distributed queue redelivery deduplication, lease-takeover fencing, and slow-worker eviction |
| Multi-tenant service | Roll out by tenant cohort or canary percentage with per-tenant policy digest binding | Drain via per-tenant rate gates to contain faulty-tenant blast radius | Tenant-scoped keys paired with global and per-tenant epochs; revoke temporary IAM tokens | Row-level or per-database isolated snapshots with strictly partitioned cross-tenant compensation audits | Real IAM/KMS rotation, TLS, tenant log isolation, and cross-AZ failover load testing |

Two coupled production hazards require upfront design rather than improvisation during a rollback incident. The first is **forward-incompatible schema migration**: if a candidate release drops legacy columns or rewrites state-table constraints, even a full five-element rollback leaves older code unable to read or write the modified schema. Irreversible schema changes should therefore be split into an expand-and-contract two-phase rollout: phase one adds structures without removing old ones so both releases remain read/write compatible, and legacy columns are removed in a subsequent release only after the observation window closes without rollback. The second hazard is **cross-version handoff of long-paused tasks**: as discussed in [Chapter 22](../part6/ch22_orchestration_runtime.md) and [Chapter 23](../part6/ch23_sessions_events_state.md), long-running workflows waiting for human approval across a release upgrade or rollback must record their bound policy version and workflow definition version inside durable checkpoints, then follow the contract upon resumption to continue under the original definition, migrate explicitly, or terminate safely instead of silently applying new thresholds.

### 39.6.2 Locating release and rollback anomalies from runtime signals

When an anomaly appears after deployment or rollback, troubleshooting should follow a signal–hypothesis–independent-evidence workflow, checking authoritative stores and telemetry first rather than blindly restarting processes or rerunning scripts and overwriting evidence. Table 39.7 maps five frequent anomalies in continuous delivery and rollback to their primary diagnostic paths.

<a id="tab-39-7"></a>

**Table 39.7** Common release and rollback anomaly signals and diagnostic paths

| Observed anomaly signal | Primary mechanism to investigate | Independent evidence to verify |
| --- | --- | --- |
| Health check returns HTTP 200 and release pointer reverted, yet unauthorized writes continue | Permission cache was not purged, `epoch` was not incremented, or temporary candidate grants were not revoked | Cache entry `(release_id, epoch)`, negative probe $P^{-}$ result, and independent business store records |
| Policy version string is unchanged, yet high-risk rejection rate deviates from baseline | Silent configuration drift or hot-overwritten prompt template without content-digest binding | Recomputed canonical SHA-256 digests of active policy and prompt bundles compared against the release manifest |
| Duplicate tickets or orphan writes appear in the business store after rollback | In-flight write transactions were forcibly terminated during intake draining and retried without checking remote commit status | Stable `operation_id`, session events (`action_requested` and `outcome_resolved`), and service database |
| Both positive and negative smoke probes pass, yet pre-incident legitimate records are missing | Rollback was performed by truncating tables or blindly restoring an old backup, destroying legitimate commits | Pre- and post-rollback business snapshot diff, $T_{\mathrm{legit}}$ operation ID set, and compensation audit ledger |
| Staging sandbox probes all pass, yet canary or production rejects legitimate requests | Drift in production Secret Manager scopes, IAM policies, or outbound network allowlists | `TA-01` root spans redacted by `TA-04`, identity token claims, and outbound denial logs |

## Chapter summary

Even after code and configuration revert to an earlier release, cached authorizations can still alter the next write. Rollback acceptance must answer three questions simultaneously: are high-risk requests rejected as required, can legitimate requests continue to execute, and can every business record committed before switchover be reconciled item by item? The sandbox drills in this chapter verify partial conditions for these questions under fixed fixtures. Multi-replica cache propagation, real identity services, and cross-system compensation still require verification in the target deployment environment.

## References

<a id="ref-39-1"></a>

[1] OpenAI (2026) Harness engineering: Leveraging Codex in an agent-first world. OpenAI Engineering Blog, Feb 2026. <https://openai.com/index/harness-engineering/>. Verified 27 Nov 2026. Engineering reference for continuous feedback loops and repository-constraint governance.

<a id="ref-39-2"></a>

[2] DeepSeek-AI (2026) [DeepSeek Harness: Everything is a Plugin](https://github.com/deepseek-ai/deepseek-harness). GitHub.

<a id="ref-39-3"></a>

[3] Anthropic (2025) Effective harnesses for long-running agents. Anthropic Engineering Blog, Nov 2025. <https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents>. Verified 27 Nov 2026. Principles for independent end-to-end acceptance and state-artifact handoff in long-running agents.

<a id="ref-39-4"></a>

[4] Humble J (n.d.) [What is Continuous Delivery?](https://continuousdelivery.com/).

<a id="ref-39-5"></a>

[5] Beyer B, Jones C, Petoff J, Murphy N R (2016) Site Reliability Engineering: How Google Runs Production Systems. O’Reilly Media. <https://sre.google/sre-book/table-of-contents/>. Verified 27 Nov 2026. Principles for release readiness reviews, incident-response runbooks, and rollback recovery verification.

<a id="ref-39-6"></a>

[6] SLSA (n.d.) Supply-chain Levels for Software Artifacts (SLSA) Specification v1.2 — Provenance. <https://slsa.dev/spec/v1.2/provenance>. Verified 27 Nov 2026. Referenced for immutable artifact provenance and digest-binding concepts (this example does not claim SLSA certification level compliance).

<a id="ref-39-7"></a>

[7] OWASP (n.d.) Secrets Management Cheat Sheet. <https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html>. Verified 27 Nov 2026. Guidelines for credential management, minimal exposure, and log redaction.

<a id="ref-39-8"></a>

[8] OpenTelemetry (n.d.) [Semantic Conventions for Generative AI Systems](https://github.com/open-telemetry/semantic-conventions-genai/tree/main/docs/gen-ai).
