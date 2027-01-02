# Chapter 16: Retrieval-Augmented and Knowledge-Driven Agents

**Author:** Ke Wang

## Abstract

Retrieval augmentation connects model generation to external knowledge. Whether a result supports a business decision depends on the source’s scope, the evidence needed for each claim and the selection procedure. This chapter compares lexical, dense, hybrid and relation-based retrieval and examines when to rerank, search again or consult another source. A travel policy scenario and a constructed corpus of 50 policies and 40 questions distinguish missing candidates, selection errors, and answer refusal. Knowledge maintenance determines how long a conclusion remains valid.

## Keywords

Retrieval-augmented generation · Hybrid retrieval · Evidence organization · Authorization filtering · Adaptive retrieval · Retrieval evaluation

This chapter builds on [context organization in Chapter 6](../part2/ch06_context_structured_outputs.md), [state management in Chapter 14](ch14_state_working_memory_context.md), and [long-term memory in Chapter 15](ch15_long_term_memory.md). Here knowledge comes chiefly from external documents with identifiable versions and scopes of applicability. Personal preferences and organizational policies retain different authority even if a common interface retrieves both. Section 16.2 covers ingestion and retrieval, Sections 16.3–16.4 cover evidence and control, Section 16.5.5 explains how to interpret the experiment, and Section 16.6 addresses deployment choices.

## 16.1 Knowledge representation, retrieval and decision making

### 16.1.1 How external knowledge enters reasoning

Model parameters encode statistical regularities learned during training. External sources allow an application to specify materials, versions and access scope at invocation. Retrieval-augmented generation (RAG) combines these sources of information [7](#ref-16-7). The original formulation treats retrieved documents as latent variables and weights generation probabilities conditioned on different documents. Many services instead select passages, assemble them into a context and generate once. The former combines documents in the probability calculation. The latter relies on context assembly and the generator to resolve competing material.

The organization of knowledge determines which questions are straightforward to answer. Documents preserve explanations, exceptions and original wording for interpreting rules. Relational tables expose objects and attributes for filtering by identifier, date or numerical range. Graphs represent relations between entities and support tracing dependencies across multiple edges [4](#ref-16-4). An equipment identifier, for example, can lead through assembly relations to a component. Determining whether a recall affects that component also requires the batch number, effective date and exceptions in the notice. Graph reachability identifies potentially relevant objects.

Retrieval methods differ in where matching occurs. Lexical methods align terms and can preserve exact names and identifiers [9](#ref-16-9). Dual encoders represent queries and documents separately, allowing document vectors to be computed in advance [5](#ref-16-5). Late interaction retains token representations and computes local matches at query time [6](#ref-16-6). For a small candidate set, a model can read each passage jointly with the query to compare qualifying conditions. Deferring fine-grained comparison makes it dependent on earlier candidate retention. Reranking cannot recover an annex omitted from the initial pool.

### 16.1.2 Evidence sets and the value of another search

A conclusion that requires joint evidence can be decomposed into necessary claims. Suppose a rule defines eligibility, a schedule specifies the amount and a notice establishes the effective date. A system can quote one of them accurately while lacking the others. Even three relevant passages in the top three may all reproduce the same rule, leaving the schedule and notice absent. Evidence coverage requires support for each claim under a common scope and verification that the sources are mutually consistent and jointly applicable.

The value of another search depends on whether new information can change the decision. Following the value-of-information analysis in Chapter 1, suppose the minimum expected loss from deciding now is 6 units. A query has probability 0.7 of yielding sufficient evidence and reducing the subsequent minimum expected loss to 1. With probability 0.3 it yields nothing new and the loss remains 6. Expected loss after retrieval is $0.7\times1+0.3\times6=2.5$, making 3.5 units the break-even query cost. A query costing 2 units yields a net gain of 1.5. This example restricts choices to permitted actions at both stages and assumes no additional cost of delay.

Once retrieval stops, the controller still chooses between answering and abstaining. Let a supported, correct answer incur zero loss, an unsupported or erroneous answer incur loss $L_{\mathrm{err}}$, and abstaining or escalating incur loss $L_{\mathrm{abs}}$, with $0 < L_{\mathrm{abs}} < L_{\mathrm{err}}$. Let $p$ denote the calibrated probability that the candidate answer is both correct and adequately supported by the available evidence. Answering carries expected loss $(1-p)L_{\mathrm{err}}$ and abstaining carries loss $L_{\mathrm{abs}}$, so answering is preferable when $(1-p)L_{\mathrm{err}} < L_{\mathrm{abs}}$, setting the abstention threshold at $p^{*} = 1 - L_{\mathrm{abs}}/L_{\mathrm{err}}$ (with indifference at equality).

The next three examples use loss parameters separate from the value-of-information example above to show how $p^{*}$ shifts with operational stakes. For a reimbursement authorization inquiry with $L_{\mathrm{err}}=10$ and $L_{\mathrm{abs}}=2$, the system should answer only when $p > 1 - 2/10 = 0.80$. For a low-stakes informational query with $L_{\mathrm{err}}=3$ and $L_{\mathrm{abs}}=1.5$, $p^{*}$ falls to $0.50$. For a compliance or medical rule with $L_{\mathrm{err}}=20$ and $L_{\mathrm{abs}}=1$, $p^{*}$ rises to $0.95$. Raw BM25 scores and vector dot products are not calibrated probabilities and cannot be compared directly to $p^{*}$ without calibration on held-out answerable, unanswerable, and restricted queries.

If the missing fact is the applicant’s identity or current approval status, another document may leave the available actions unchanged. The relevant source is an identity or approval service. Evaluating adaptive retrieval requires tracking which necessary claim acquired support and whether that evidence changed the decision to answer, refuse, or act.

### 16.1.3 Knowledge and action in a lodging inquiry

An employee asks, “I'm traveling to Shanghai next week. Can I book a hotel that costs 480 yuan per night?” The system retrieves a lodging limit of 500 yuan, answers yes, and prepares to create a request. The number settles only part of the question. The system needs to determine whether the limit applies to this employee, whether the dates fall in the policy's effective period, whether the quoted rate includes all required charges, and whether creating the request requires prior approval.

In the hypothetical travel policy used here, the employee belongs to Department B and claims expenses under the standard policy. The lodging limit increased from 400 to 500 yuan per night in October. A separate addendum for Department A allows up to 800 yuan per night. These amounts are assumptions for the example. Even with a match on lodging, an earlier version or another department's addendum can lead to the wrong decision. A booking also depends on the state of the order and approval after the system has established that the amount is within the limit.

Separate the task into claims that can be checked independently. The policy defines the current standard lodging limit of 500 yuan per night and which expense categories are covered. The booking record confirms the quoted rate of 480 yuan per night and its charge components. Employee and approval systems establish identity and whether approval exists. The system can assess this particular request when these conditions align. Knowledge supports the explanation and determines how the task can proceed.

If the date is missing, ask for it. If the date is known but the retrieved policy is outdated, look for the applicable version. If the limit is supported but the approval record is missing, query the approval service. In each case the task remains open for a different reason. A knowledge-driven agent needs a representation of each gap from which it can choose to query, clarify, answer, or hand off.

Figure 16.1 shows why time and authorization matter even when all candidate documents concern lodging.

![The old lodging policy is marked superseded. The current version shows a ¥500 nightly limit under a magnifier, and a lock marks the Department A addendum as restricted.](../../images/ch16/fig-16-01-evidence-reading-scene-en.svg)

<a id="fig-16-1"></a>

**Fig. 16.1** Policy documents for a lodging query in a hypothetical scenario. The system identifies the old version, current provision, and restricted addendum and checks their applicability after finding relevant text

### 16.1.4 Interfaces among retrieval, evidence, and answering

Tracing an error from the answer back to its origin requires retaining the link between each selection and its source.

**Candidates** are ranked by relevance to guide inspection. **Evidence** ties a specific source to a claim and its conditions of applicability. An **answer** presents supported conclusions and states which conditions remain unresolved. Similarity helps narrow the set to inspect. Checks against source text and conditions determine whether a claim is supported.

“Meal allowance of 100 yuan” may share travel vocabulary with “hotel room charge” and rank highly, even though it gives no lodging rate. A passage giving the 500-yuan rate may omit an approval condition in an addendum. The first case calls for better candidate selection and the second for more complete evidence. Describing both as an inaccurate answer obscures which component needs work.

Tracing three failure modes on the lodging inquiry separates these interfaces. In a candidate miss, the 500-yuan lodging provision never enters the top $k$, so neither reranking nor prompt editing can recover it. In an evidence-selection error, the lodging provision sits at rank 2 behind the 100-yuan meal allowance and the selector picks rank 1. In a claim-rendering omission, the selector binds the lodging provision correctly, yet the answer drops the above-cap approval condition. Recording all three separately keeps repairs targeted.

A fixed pipeline can retrieve once and generate once when the conditions are clear. A controller can make further decisions when the results reveal missing conditions. Retrieval and control can improve independently. A better encoder may improve candidates, while an explicit record of evidence gaps helps the controller choose a useful next action. Section 16.4 traces this relationship through an entire task.

### 16.1.5 Defining evaluation from the task requirements

Define correctness before selecting a retriever. A question about today's standard lodging limit requires the current amount, the people it applies to, and the unit. A question about lodging expenses incurred in September requires a historical rule located by business date. If the actual policy applies by submission date or settlement date, derive the labels from that rule.

Records at each stage help isolate an error. If a provision in the source is absent from the parsed text, repair parsing. If the correct passage is missing from the candidates, inspect recall. If it is present but unselected, inspect ranking and evidence selection. If the selected evidence is correct but the answer changes the amount or condition, examine extraction and generation. Use common query and passage IDs across these stages to trace an erroneous answer to the first point of failure.

Evaluation must distinguish two reasons for withholding an answer. None of the 50 documents covers overseas commercial insurance. A query on that topic lacks a source anywhere in the collection. Department A’s 800-yuan addendum, in contrast, exists but falls outside `D_allowed(u, t)` for a user in Department B. The evaluation log should record the distinction. A common response to the user avoids revealing the existence of restricted material. Section 16.5 reports candidate recall, task-level evidence support, false refusals and unauthorized returns separately.

## 16.2 Knowledge organization and retrieval methods

### 16.2.1 Identifying documents, versions, and passages

Before choosing a connector, identify the system authorized to publish the material. A document repository provides source text and attachments, a content management system records revisions, and a database or service may supply structured amounts and eligibility criteria. Preserve source identities and update times in the index. A captured web page has no automatic standing as the authoritative version. For operational records, querying a controlled interface is usually preferable to rewriting records as documents for retrieval.

Ingestion can track original objects, parser outputs, knowledge units, and index entries. Record source locations and content digests for original objects, parser identity and exceptions for parser outputs, and links to source spans, headings, tables, and attachments for knowledge units. Associate index entries with the encoder and chunking version. Files that fail to parse require a processing state distinct from successful parses containing no relevant provision. Propagate updates and deletions along these links so indexed content remains traceable to managed sources.

`P01` identifies the logical policy, `P01@2` its second version, and `P01@2#1` one passage in that version. Logical IDs support change tracking, versions reproduce historical evidence, and passage IDs locate citations. Overwriting one vector entry in place can erase the basis for earlier decisions.

Preserve relationships among the main text, attachments, tables, and revision notes. An attachment can narrow applicability or have stricter permissions. Its heading may come from the main text while access is governed separately. Half-open validity intervals avoid overlap at the boundary between consecutive versions. If a policy allows versions to coexist, add explicit conditions for their applicability.

Alongside `valid_from` and `valid_to`, document records should capture explicit supersession and precedence metadata. When a new revision replaces an earlier one, bringing forward the previous version's `valid_to` date can be paired with an explicit `supersedes` link naming the replaced scope. When two provisions coexist on the same business date, such as a general policy and a department-specific addendum, retaining institutional hierarchy and eligible-population fields lets conflict resolution rely on declared rules instead of retrieval scores.

Table 16.1 lists the minimum fields for document and evidence records.

<a id="tab-16-1"></a>

**Table 16.1** Minimum fields for document and evidence records

| Object | Fields | Purpose and example |
| --- | --- | --- |
| Document | `document_id, version` | `P01, 2` distinguishes the policy from its version |
| Passage | `chunk_id, text` | `P01@2#1` locates source text, independently of any generated summary |
| Data scope | `tenant_id, departments` | `teaching, [A,B]` for filtering before retrieval |
| Time | `valid_from, valid_to` | `[2026-10-01, 2027-01-01)` |
| Ingestion | `source_ref, parser_version` | Source file and parsing method, including page references for complex formats |
| Evidence | `claim_id, chunk_id, quote` | Connects a claim to a locatable passage |
| Applicability | `as_of, principal_scope` | Effective time and principal scope for this decision |
| Verification | `support_status, limitations` | Support, conflict, insufficient evidence, and unresolved conditions |

A production document record should also identify the publisher, ingestion status, and owner responsible for updates. What matters for traceability is whether a citation leads back to the passage, version, and original material, and whether an update can follow reverse dependencies to affected cached answers.

### 16.2.2 Preserving rule meaning in parsing and chunking

Suppose a travel table has columns for employee type, city tier, lodging limit, and approval conditions. One row specifies regular employees, first-tier cities, 500 yuan per night, and advance approval for exceptions above the cap. A parser that outputs only “regular employee first-tier city 500” may still produce a retrieval hit for a lodging question. The amount has lost its unit and its relation to the approval condition. A generator may infer them from common sense, but the passage cannot verify the inference.

A knowledge unit serves retrieval and verification. Headings, aliases, or summaries may make it easier to find. Verification needs the original text, its version, and its location. A retrieval summary remains a derivative and should never be presented as a quotation from the source. Omitting “only” or “except” when restating a policy, contract, or medical guideline can change its scope.

Fixed windows are easy to process in batches and can split conditions from their conclusions. Structure-aware chunking retains relationships but may still need to divide long sections. Parent–child chunks use small units to locate matches, then bring in linked parent text for definitions and exceptions. Check authorization before expanding to the parent. Read access to a child passage does not imply access to the full attachment.

Table 16.2 compares three ways to split a single rule in a hypothetical lodging policy.

<a id="tab-16-2"></a>

**Table 16.2** Three ways to chunk a hypothetical lodging rule

| Strategy | What retrieval readily finds | What answering may lack | Remedy and cost |
| --- | --- | --- | --- |
| Fixed windows of 200 characters | A short chunk containing “lodging” and “500” | The unit, employee type, or exception may fall in a neighboring chunk | Expand the window, adding overlapping candidates and context |
| Full expense section | The complete policy background | The evidence remains intact, but other topics can dilute its relevance to the query | Retrieve smaller units and retain the section as parent context |
| Rule row, headers, and linked notes | Amount, unit, conditions, and source | Related conditions in other tables may still be missing | Preserve explicit links and follow them when the task requires it |

Window overlap also affects evaluation. Three hits can all repeat the same rule and cover just one subquestion. Specify the unit of relevance for retrieval metrics and deduplicate by logical rule when assembling evidence. Version new chunk boundaries so a historical `chunk_id` cannot point to different text unnoticed.

Check parsing quality separately from retrieval. For scans, check optical character recognition (OCR) for missing negations and decimal points. For multicolumn papers, check reading order and references to figures and tables. In policy tables, check that headers, units, merged cells, and footnotes are carried to the correct rows. A manually verified sample of representative pages lets reviewers compare fields and relationships with the originals. A count of extracted characters would miss an error that assigns “500 yuan per night” to the wrong employee type.

In a 100-row expense schedule, even 99% character recovery can misalign merged employee-tier cells on 15 rows and assign an 800-yuan executive cap to regular staff; similarly, dropping a single negation word in OCR flips “not reimbursable” into its opposite. Parsing audits should therefore verify structured tuples `(employee_tier, city_tier, amount_and_unit, approval_clause)` row by row rather than relying on character-level recovery counts.

Compare chunking parameters on the tasks they will serve. Short factual questions may benefit from smaller units. Questions spanning provisions need expansion along relationships, and document summaries need section-level or document-level context. Hold the retriever fixed and compare candidate recall, condition coverage, duplication, and final support on the same questions before choosing granularity and overlap. The best window length depends on document structure and query distribution.

The benchmark policies in this chapter are plain text and each provision forms one complete chunk, excluding layout and segmentation errors from this comparison. The retrieval metrics apply to those controlled conditions. Applying the method to PDFs, scanned tables, or contract attachments calls for a separate parsing verification set. A different encoder cannot recover a missing column heading.

### 16.2.3 Lexical retrieval and BM25

BM25 accounts for the rarity of a term in the corpus, its frequency in the document, and the tendency of longer documents to match more terms [9](#ref-16-9). The variant here counts repeated query terms once.

$$
\operatorname{BM25}(q,d)=\sum_{w\in\operatorname{uniq}(q)}
\operatorname{IDF}(w)\,
\frac{f(w,d)(k_1+1)}{f(w,d)+k_1\left(1-b+b|d|/\overline\ell\right)}.
\tag{16.1}
$$

$$
\operatorname{IDF}(w)=\ln\left(1+\frac{N-\operatorname{df}(w)+0.5}
{\operatorname{df}(w)+0.5}\right).
\tag{16.2}
$$

In Eq. (16.1), $q$ is the query, $d$ a candidate document, and $\operatorname{uniq}(q)$ the set of distinct query terms. In the collection used for statistics, $N$ is the number of documents and $\operatorname{df}(w)$ the number containing term $w$. The frequency in $d$ is $f(w,d)$. The document length $|d|$ and mean length $\overline\ell$ use the same tokenization rule. Parameter $k_1$ controls term frequency saturation, and $b$ controls length normalization. We use $k_1=1.2$ and $b=0.75$, with $k_1>0$ and $0\leq b\leq1$, and the nonnegative inverse document frequency (IDF) variant in Eq. (16.2). These settings describe the experiment. Their suitability for other Chinese corpora depends on the vocabulary and document structure.

A one-term example separates the effects of rarity, frequency, and length. If 2 of 20 eligible documents contain a term, its IDF is $\ln(1+18.5/2.5)\approx2.128$. For an average-length document the term frequency factor is exactly 1 when the term appears once. With two occurrences it is $4.4/3.2=1.375$, a 37.5% increase. If the term appears once in a document twice the average length, the factor drops to $2.2/3.1\approx0.710$. These are contributions from one term in a calculation separate from the measurements in Section 16.5.

Policy IDs, model numbers, and exact business terms often benefit from lexical matching. Paraphrases can be missed. If “酒店房费” (hotel room charge) and “差旅住宿” (business-travel lodging) share no terms under the selected tokenizer, BM25 has no basis for connecting them. Chinese tokenization therefore matters alongside the formula. Our baseline combines individual Chinese characters, contiguous Latin alphanumeric strings, and pairs of adjacent tokens. This simple representation makes the matching process easy to inspect. It does not perform the word segmentation that a full Chinese tokenizer would provide.

BM25 scores express ranking, with no direct interpretation as probabilities of correctness. Document frequency and mean length depend on the eligible collection, so the same passage may receive different scores in different collections. Continuing the earlier calculation, if the term “lodging” appears in 2 of 20 standard policies visible to Department B, Eq. (16.2) gives $\operatorname{IDF}=\ln(1+18.5/2.5)\approx2.128$; for Department A, whose 30 visible documents include 8 restricted addenda also mentioning lodging (10 of 30), the same term's IDF drops to $\ln(1+20.5/10.5)\approx1.083$, nearly halving its weight. We recompute statistics after authorization and time filtering, and uncalibrated shared cutoffs can suppress eligible material for a department.

### 16.2.4 Embeddings and dense retrieval

Dense retrieval encodes queries and documents separately and compares their vectors. With a dual encoder, document vectors can be computed ahead of time. Online work centers on encoding the query and finding neighbors. Dense passage retrieval (DPR) is a representative example [5](#ref-16-5). Such a retriever may connect “课程报名费” (course enrollment fee) with “培训费用” (training expenses) while still confusing related subjects such as training, conferences, and examinations.

We use the Open Neural Network Exchange (ONNX) version of `BAAI/bge-small-zh-v1.5`, encode through FastEmbed 0.7.3's query and document interfaces, and rank by dot product. The model card documents the model [2](#ref-16-2). For unit-normalized vectors, the dot product equals cosine similarity. Otherwise vector lengths also affect the scores. Record model version, encoding interface, and normalization with the index. Two encoders can produce vectors of the same dimension in different semantic spaces. A change of encoder usually requires re-encoding documents.

Use independent queries in the target language and document type when selecting an embedding model. Include exact IDs, paraphrases, closely related expenses, and negated conditions. Check whether the correct passage makes the candidate set and where nearest-neighbor errors concentrate. Length limits, truncation policy, required prefixes, and quantization can all affect representations. Record these settings with the encoder version. Domain fine-tuning can also be evaluated, with separate training and test questions and a check for regression on general queries.

During an encoder upgrade, do not mix old and new vectors inside one live shard. Matching dimensions and normalization do not establish embedding-space compatibility. Unless compatibility has been verified, rebuild the document index in an isolated shadow shard before switching query encoders, verify recall and ranking on the benchmark set, and switch the active snapshot atomically once validation passes.

### 16.2.5 Candidate fusion and reranking

Lexical and vector retrieval often complement each other. Their raw scores have different ranges, distributions, and meanings, so a weighted sum requires calibration. This chapter uses reciprocal rank fusion (RRF) [3](#ref-16-3).

$$
\operatorname{RRF}(d)=\sum_{r\in\mathcal R_d}
\frac{1}{c+\operatorname{rank}_r(d)}.
\tag{16.3}
$$

In Eq. (16.3), $\mathcal R_d$ is the set of retrievers that returned document $d$, and $\operatorname{rank}_r(d)$ is its one-based rank. A retriever that did not return $d$ contributes zero. The smoothing constant here is $c=60$. If provision A ranks first and tenth and B ranks third and second, A scores approximately $1/61+1/70=0.03068$, and B scores $1/63+1/62=0.03200$. B wins because both retrievers rank it highly.

Fusion amplifies retriever consensus rather than policy applicability. If an expired v1 provision ranks first in both lexical and dense search, its fused score is $2/61\approx0.03279$, beating an active v2 provision ranked second in both at $2/62\approx0.03226$. Without prior temporal filtering, multi-retriever voting reinforces the outdated source rather than correcting it.

A cross-encoder can jointly inspect each query and candidate to model finer interactions, at a cost that grows with the candidate count. ColBERT's late interaction stores more granular vectors and makes a different trade-off between retrieval quality and efficiency [6](#ref-16-6). The experiment in Section 16.5 used no cross-encoder. It reranked the top eight RRF results with a metadata rule. Candidates whose topic was named explicitly in the question came first, with the fused score determining the order within each group.

A larger candidate set can recover relevant passages previously cut off and increase inference and context costs. Measure the fraction of cases with the correct passage in the candidates and the fraction in which the reranker then places it in a usable position. Reranking cannot recover absent evidence. Expanding the first stage can add noise if the right passages are already consistently present.

Query rewriting offers another way to form candidates. Expanding “hotel room charge” to include “business-travel lodging” may improve recall as long as the rewrite preserves department, date, expense category, and negation. Rewrites share the task's query budget. Deduplicate results by version and passage identity while retaining distinct evidence from the same source. Keep the original query, rewrites, and sources of hits to distinguish useful coverage from erroneous expansion. When adding generative reranking or relevance judgments, verify stability with the original labels. Self-reported model confidence does not replace a comparison.

Table 16.3 summarizes the trade-offs and limits of each method.

<a id="tab-16-3"></a>

**Table 16.3** Benefits, costs, and limits of retrieval methods

| Method | Basis | Typical benefit | Cost | Outside its guarantees |
| --- | --- | --- | --- | --- |
| BM25 | Terms, frequencies, and length | Matching IDs, terminology, and rare names | Tokenization, inverted indexes, and statistics | Paraphrase understanding, authorization, and applicability |
| Dual encoder | Similarity of query and document vectors | Paraphrases and semantic relevance | Encoding, vector storage, and index rebuilds | Accurate amounts and consistency of detailed conditions |
| RRF | Candidate ranks from several retrievers | Complementary recall with reduced dependence on score scales | Multiple searches and deduplication | Correction of shared biases |
| Cross-encoder reranking | Joint assessment of query and candidate | Finer discrimination within the candidate set | Inference per candidate or batch | Recovery of evidence absent from the set |
| Relationship retrieval | Entities, edges, and sources | Cross-provision dependencies and relational questions | Extraction, entity resolution, and relationship updates | Truth of edges and authorization for the entire path |

### 16.2.6 Index updates and retrieval at scale

Inverted, vector, and relationship indexes derive from source knowledge. If the primary store has policy v2 but the vector index has only v1, requesting more candidates will not retrieve v2. An update process should identify entries to add, withdraw from current eligibility, retain as history, or rebuild. Caches and summaries need updates along the same source relationships. Deletion or revocation should take effect in query eligibility before physical cleanup finishes.

The small benchmark scans every vector in the eligible set. Approximate nearest-neighbor indexes can reduce work at scale at the cost of recall relative to exact search. Search width, memory, build time, and update frequency trade off against one another. Compare approximate and exact search with the same encoder, then assess recall using human relevance judgments to separate index error from representation error.

Authorization changes the comparison. If most global neighbors belong to other tenants, filtering after search can lose eligible matches. Suppose a multi-tenant index holds 100,000 passages of which Tenant B owns 2% (2,000 passages). If global top-20 neighbors contain Tenant B passages independently with probability 0.02, post-filtering leaves an expected $20\times0.02=0.4$ eligible passages and returns zero eligible results with probability $(1-0.02)^{20}\approx66.8\%$. Partitioned indexes and in-index filters therefore require evaluation of eligible recall, tail latency, and empty-result rates under realistic permission distributions; Section 16.3.1 illustrates why filtering and truncation cannot be interchanged.

When the encoder or chunker changes, build a new index and check its quality and capacity on the same queries before switching. Passage identity, text, and version must agree throughout a query. An old vector paired with new text makes the score hard to interpret against the citation. Section 16.4.2 addresses publishing and withdrawing knowledge snapshots.

### 16.2.7 Relationship and graph retrieval

Relationship retrieval handles entities, links, and their provenance. A question about which role approves an expense and which rule grants that role authority links the expense category, approver, and authorization provision. The system can decompose the question into related queries or expand through known links, then verify every edge of the path against source text. Departments with the same name require disambiguation, and a link may have a different access scope from its endpoints.

Partially visible paths create silent omissions. Suppose an edge linking above-cap lodging to the finance manager is visible to Department B, while a second edge stating that the finance manager may delegate approval to a department director in October applies to both departments yet has its raw authorization attachment restricted to specific management roles. Traversing only edges visible to a Department B staff member yields a one-hop path that appears complete while missing a governing exception. Multi-hop retrieval should record edge-level access boundaries so a permission-truncated subgraph is not mistaken for a complete policy chain.

Knowledge graphs suit repeated queries over stable entities and reusable relationships. Maintenance includes extracting links, merging entities, verifying sources, and updating versions. If structured business tables already contain the amounts and conditions, a controlled database query may answer directly. For a few ad hoc questions, retrieving several related provisions on demand can be less expensive. The decision depends on how often queries rely on those connections and whether maintenance reduces errors and cost in practice.

Some tasks aggregate across many documents, such as identifying the business processes that drew the most complaints this year. Research on GraphRAG uses graph structure and group summaries for query-focused global summarization [4](#ref-16-4). Such summaries require checks for theme coverage, omissions, and provenance. Individual policy answers require exact provisions and applicability conditions. Coherent global summaries provide little evidence about numerical accuracy on a particular policy question. A few lookup questions also tell little about global summary quality.

Retain links to original material for both derived relationships and summaries. After an amendment, the system should identify which edges and summaries need updating. For a cross-document conclusion, report the materials used in the inference and which links remain unverified. A graph organizes candidates. Evidence for the conclusion still has to be established link by link.

## 16.3 Organizing evidence under authorization constraints

The retriever ranks candidates. The knowledge service delivers conclusions with conditions of applicability. The transition requires three steps. Establish which material is eligible, assemble evidence within the budget, and bind it to verifiable claims. In the travel case, these steps correspond to checking access and effective dates, selecting provisions, and checking what conclusions they support.

### 16.3.1 Restricting candidates by principal and business date

For query `q`, authenticated principal `u`, and business time `t`, define the eligible set `D_allowed(u,t)` to contain sources within the data scope, authorized for the current request, and effective at time `t`. A historical expense may require an old policy. The user must still have access at the time of the request.

The logical operation is `TopK(q, D_allowed)`. Applying `Filter(TopK(q, D_all))` instead generally produces a different result. Suppose the ten highest-ranked documents are restricted Department A addenda and the eleventh is a standard policy visible to Department B. A global top ten followed by filtering returns nothing to B. Ranking within B's eligible set finds the authorized source. Filtering after external reranking can also send restricted text outside the intended boundary before the check runs.

The implementation can enforce the same authorization constraints through tenant partitions, in-index filters, or separate indexes. Check which material reaches retrieval output, the reranker, and the generation context, and measure any loss in eligible recall. Request identity must come from trusted application context. The model cannot assign a principal to its own retrieval request.

Separating historical business dates from current access rights becomes concrete after a role transfer. Suppose an employee in Department A traveled on September 20, transferred to Department B on October 15, and queried the September 20 lodging policy on November 9. Business date `2026-09-20` selects the policy version active in September, while access control still evaluates the requester's current principal scope on November 9, excluding Department A's restricted addendum unless an explicit historical-audit role is granted.

Figure 16.2 follows the authorized candidates through retrieval and evidence validation. The same authorization check applies when returning cached evidence.

![Identity and business time limit eligible document versions before retrieval and ranking. The pipeline verifies claims against versioned evidence and rechecks scope, snapshot, and revocation on cache hits.](../../images/ch16/fig-16-02-permission-pipeline-en.svg)

<a id="fig-16-2"></a>

**Fig. 16.2** Authorization-aware retrieval and evidence validation. Historical business time is checked separately from current access, which is verified even for a cache hit

Listing 16.1 uses only the Python standard library to isolate the order of eligibility checking and ranking. The three provisions, permissions, and dates are synthetic. The listing uses fixed scores and does not implement a retriever. The caller must obtain `department` from a trusted session that has already authenticated the user.

```python
from datetime import date

def eligible_documents(documents, *, department, business_date):
    day = date.fromisoformat(business_date)
    return [
        d for d in documents
        if department in d["departments"]
        and date.fromisoformat(d["valid_from"]) <= day
        < date.fromisoformat(d["valid_to"])
    ]

def select_top(documents, *, department, business_date, scores, k=1):
    allowed = eligible_documents(
        documents, department=department, business_date=business_date
    )
    return sorted(allowed, key=lambda d: (-scores[d["id"]], d["id"]))[:k]

documents = [
    {"id": "ordinary-v1", "departments": ["A", "B"],
     "valid_from": "2026-01-01", "valid_to": "2026-10-01"},
    {"id": "ordinary-v2", "departments": ["A", "B"],
     "valid_from": "2026-10-01", "valid_to": "2027-01-01"},
    {"id": "restricted", "departments": ["A"],
     "valid_from": "2026-01-01", "valid_to": "2027-01-01"},
]
scores = {"ordinary-v1": 0.95, "ordinary-v2": 0.80, "restricted": 0.99}

current = select_top(documents, department="B",
                     business_date="2026-10-01", scores=scores)
historical = select_top(documents, department="B",
                        business_date="2026-09-30", scores=scores)
assert [d["id"] for d in current] == ["ordinary-v2"]
assert [d["id"] for d in historical] == ["ordinary-v1"]

# The global leader is restricted. Truncating first loses the eligible result.
global_top = sorted(documents, key=lambda d: -scores[d["id"]])[:1]
assert eligible_documents(global_top, department="B",
                          business_date="2026-10-01") == []
```

*Listing 16.1 Filtering before and after rank truncation. Runs independently on Python 3.11 or later.*

The example also checks a half-open validity interval. On October 1, v1 ceases to apply and v2 takes effect. If a business settles earlier orders by purchase date, then the purchase date must be used. The policy determines how to treat historical transactions.

A multi-night stay crossing the boundary illustrates why the reference-date rule matters. Suppose a Department B employee stays three nights from September 29 through October 2, spanning the October 1 transition from `ordinary-v1` (400 yuan per night) to `ordinary-v2` (500 yuan per night). Under per-night applicability, September 29 and 30 use 400 yuan and October 1 uses 500 yuan, totaling 1,300 yuan; under trip-start-date applicability, all three nights use 400 yuan, totaling 1,200 yuan; and under settlement-date applicability on October 5, all three nights use 500 yuan, totaling 1,500 yuan. Identical documents yield a 300-yuan spread unless the policy's reference-date rule is specified before retrieval.

When overlapping provisions are both effective and contradict one another, conflict resolution should follow explicit rules rather than similarity scores. Check first for an explicit `supersedes` declaration. Next check for a declared policy hierarchy or specificity rule where the requester satisfies the exception's scope. If two peer-level provisions still conflict, such as a finance circular capping lodging at 450 yuan and an HR policy capping it at 500 yuan both effective for Department B on `[2026-10-01, 2027-01-01)`, return `support_status = conflict` citing both passages and escalate resolution to policy owners.

### 16.3.2 Deriving a supported answer from candidate ranks

Four hypothetical passages make it possible to trace a query step by step. This worked example is independent of the experiment in Section 16.5. It asks for the nightly limit for standard lodging for a regular employee in Department B traveling to a first-tier city in November 2026. Assume that the date of the stay determines applicability and the current request identity determines access.

Table 16.4 gives the four passages.

<a id="tab-16-4"></a>

**Table 16.4** Four hypothetical passages for the lodging query

| Passage | Complete provision | Access scope | Validity interval, end exclusive |
| --- | --- | --- | --- |
| D1 | Standard lodging for regular employees traveling to first-tier cities is capped at 400 yuan per night | A, B | [2026-01-01, 2026-10-01) |
| D2 | Standard lodging for regular employees traveling to first-tier cities is capped at 500 yuan per night. Spending above the cap requires separate approval | A, B | [2026-10-01, 2027-01-01) |
| D3 | Lodging for special trips by Department A is capped at 800 yuan per night | A only | [2026-01-01, 2027-01-01) |
| D4 | The travel meal allowance for regular employees is capped at 100 yuan per day | A, B | [2026-01-01, 2027-01-01) |

D1 has expired for the November stay and the requester cannot access D3, leaving D2 and D4. Suppose lexical retrieval ranks D4 first and D2 second, and dense retrieval gives the reverse order. Using one-based ranks and $c=60$ in Eq. (16.3) gives the following calculation.

$$
\begin{aligned}
\operatorname{RRF}(D2)&=\frac{1}{62}+\frac{1}{61},\\
\operatorname{RRF}(D4)&=\frac{1}{61}+\frac{1}{62}
\end{aligned}
\qquad\approx0.032522.
$$

Fusion produces a tie. Inspect what each source supports. D2 applies to standard lodging and D4 to meals. Both concern travel, but the claims differ. Evidence selection should associate D2 with the nightly standard lodging limit and exclude D4. A stable tie-break by passage ID is useful for ranking and leaves the evidentiary check necessary.

The system can answer that the standard policy in effect in November allows regular employees in Department B up to 500 yuan per night in first-tier cities and requires separate approval above the cap. The answer should cite D2's version and location. The question supplies no approval status for a particular request, so this answer establishes the amount only. Creating a request would require separate checks for the action.

This example isolates eligibility filtering, rank fusion, and evidence selection. Eligibility removes inapplicable material, fusion combines retriever preferences, and evidence selection checks whether a passage supports the claim. If step one omitted temporal filtering on D1, D1's close wording overlap with D2 could place D1 first in both retrievers and D2 second, giving D1 a fused score of $2/61\approx0.03279$ over D2's $2/62\approx0.03226$ and returning an expired 400-yuan limit despite matching the lodging topic. Adding a retriever alters fusion, whereas version and claim-support defects require repairs at their respective layers.

### 16.3.3 Covering necessary conditions within a context budget

An evidence bundle records the query objective, passage IDs, source text, validity conditions, and locations. Deduplicate identical provisions, keep conflicting versions separate, and include necessary exceptions and neighboring definitions. The generator can then explain the conclusion and identify what is missing.

Prioritize necessary conditions when allocating context. For an amount question, the limit, unit, applicable population, and approval rule matter more than broadly similar policy background. Excess material adds cost and can make key evidence harder to use. Lost in the Middle examines the effect of position in long contexts [8](#ref-16-8).

Summaries can help a reader navigate long passages. Citations should still point to the original passage, and each summary should retain its provenance as a derivative. When the source rule changes, regenerate or invalidate the summary.

Suppose a demonstration budget of 800 tokens must cover the amount, employee category, and approval requirements. The two highest-scoring passages each consume 350 tokens and both cover only the amount and employee category, while a third passage of 300 tokens explains approval. Greedy score-ordered packing spends 700 tokens on redundant coverage, leaving only 100 tokens, insufficient for the approval passage. Claim-first deduplicated packing drops the redundant 350-token passage and combines one 350-token limit passage with the 300-token approval passage for 650 tokens total, covering all three prerequisites with 150 tokens to spare.

Start with the set of claims to support, select material to cover them, and check length, duplication, and conflicts. This resembles a budgeted coverage problem, but the coverage relation itself needs annotation or verification. Topic similarity is insufficient. If essential conditions cannot be stated explicitly within the budget, narrow the answer or request further handling while leaving those conditions explicit.

Evidence redundancy differs from source independence. Three copies of the same policy may help retrieval find it, yet supply only one underlying source. Preserve the relationships among sources. For revisions, citations, and paraphrases, return to the version issued by the authoritative publisher and use auxiliary material for context. In a multi-agent system, several agents repeating the same result likewise contribute no independent evidence.

### 16.3.4 Decomposing an answer into verifiable claims

A statement that lodging is capped at 500 yuan requires an amount and unit. A statement that the system can create a reimbursement ticket also requires approval status and action permissions. Separate informational conclusions from conclusions about action so acceptance checks can examine each claim independently.

Extract claims and assign each a `claim_id` and an evidence set. Verify whether the text directly supports the claim, whether it requires additional inference, and whether counterexamples or omitted conditions apply. A string match on the amount catches some mechanical errors but cannot assess support for a complex causal statement.

The renderer in this chapter emits one amount from one provision. Verification can therefore compare a structured amount and passage ID. Free-text generation requires claim-level human labels or a validated support checker, along with a record of the unsupported-claim rate. A high score for a rule-based renderer cannot be transferred to a generative model.

The generator can receive only the bundle and return claims with evidence IDs. It should mark gaps explicitly when support is missing. The executor checks whether each ID belongs to the current bundle, agrees with the original text, and refers to an applicable version.

```json
{
  "claim_id": "expense-limit:lodging",
  "text": "The current standard lodging limit is 500 yuan per night",
  "evidence_ids": ["P01@2#1"],
  "conditions": ["Department B", "2026-11-09", "Standard expense"],
  "unresolved": ["Whether this request has been approved"]
}
```

This output supports an explanation of the limit while leaving ticket creation unauthorized. A downstream component can collect the approval or show the user what remains unresolved. The evidence record gives that component something it can independently consume and check.

If the user follows up with “Can I submit the claim now?”, confirm the expense category, business date, approval record, and receipt requirements. When approval is unknown, the system can explain the policy while leaving eligibility to submit the standard ticket unresolved.

On a compound question such as “Can a Department B regular employee book a 480-yuan hotel in Shanghai next week and submit the claim without preapproval?”, decomposing claims prevents an ambiguous yes-or-no reply. The response separates three `claim_id` items: the nightly lodging cap is `supported` by `P01@2#1` and, combined with the booking quote source and resolved business date, confirms `480 <= 500`; the above-cap exception clause is `not_applicable`; and the travel preapproval prerequisite remains `unresolved` pending the approval service. Presenting supported and unresolved claims side by side clarifies the verified policy basis while blocking premature submission.

## 16.4 Adaptive retrieval and the knowledge lifecycle

### 16.4.1 Using evidence gaps to guide retrieval and clarification

Adaptive retrieval requires a description of what is missing that the controller can act on. For the lodging request, track expense category, business date, identity scope, evidence for the limit, and approval status. Each field has a value, a source, and a verification state. It may be known, missing, or conflicting. Guesses from the model remain unverified.

Suppose the employee initially asks only whether a hotel quoting 480 yuan per night can be booked. The system knows Department B from the logged-in session and identifies two potentially relevant versions around the October change, but cannot yet determine which applies because the trip date is unknown. In this example, a separate workflow condition requires travel preapproval before creating a standard lodging request, even if the price is within the cap. This requirement is checked independently of D2's provision for above-cap expenses. Table 16.5 traces how new information changes the next decision.

<a id="tab-16-5"></a>

**Table 16.5** Evidence state and next actions for the lodging request

| Step | Information available | Gap affecting the decision | Action and change of state |
| --- | --- | --- | --- |
| 1 | Department B and quote of 480 yuan per night | Business date, city, and applicable employee category | Ask for these conditions and defer assessment of the amount |
| 2 | The user specifies November, a first-tier city, and regular employment | Evidence for the applicable limit | Retrieve the policy within current authorization |
| 3 | D2 specifies 500 yuan per night | Whether the quote follows the policy's charging basis | Verify the unit and included charges, then explain the comparison |
| 4 | The user asks to create the request | Authorization for this action and the approval record | Preview the request, obtain authorization, and query the required approval |
| 5 | The approval service returns pending, by assumption | A precondition for action remains unsatisfied | Save a draft, report pending approval, and end this round of automated handling |

Steps 1 and 4 both expose gaps that require different sources. The date comes from the user or itinerary, and the approval status comes from the business service. Another search of policy text cannot determine either fact. The controller must choose the source that can resolve the gap.

A further search is useful when the gap originates in retrieval. If “酒店房费” (hotel room charge) retrieves no lodging provision, the controller can reformulate it in business terminology, use semantic retrieval, or enlarge the eligible candidate set. Check whether new results cover the missing claim. Repeated returns of the same provision indicate diminishing benefit and may warrant stopping or handing off. Logging the gap, action, new evidence, and remaining budget at each round explains why the search ended.

Self-RAG studies learning when to retrieve and how to critique generations. Corrective RAG studies assessing and correcting retrieval [1](#ref-16-1) [10](#ref-16-10). Both treat retrieval as an operation that can respond to feedback. We illustrate the control interface with explicit fields and rules. Learned policies still need the same time, authorization, and cost constraints.

Figure 16.3 compares fixed and on-demand paths. Another retrieval round depends on the evidence gap and the remaining budget.

![Fixed retrieval searches once, then verifies the evidence before answering or refusing to answer. On-demand retrieval answers when the evidence is sufficient. If more evidence is needed, it continues within the original access scope while budget remains and the gap can be closed. If the budget is exhausted or the gap cannot be closed, it refuses to answer or hands off the request.](../../images/ch16/fig-16-03-retrieval-loop-en.svg)

<a id="fig-16-3"></a>

**Fig. 16.3** Fixed and on-demand retrieval. The controller checks the evidence gap before deciding whether to search again or obtain facts from the user or a business service

The task contract defines when execution can end. A limit inquiry can finish once the amount and applicability are supported. Creating a request requires verification of additional preconditions. On reaching a round, time, or cost limit, report supported findings and unresolved items and preserve state for handoff. Evaluate cost and outcomes along entire adaptive paths. Hit rate after the second retrieval measures only one stage.

Value-of-information analysis also determines when to stop multi-round searches. Continuing the Section 16.1.2 parameters, suppose the first search fails to close the gap, leaving immediate expected loss at 6, and only one further search is available whose conditional probability of yielding sufficient evidence drops to 0.25 (reducing loss to 1). Expected loss after the second round becomes $0.25\times1+0.75\times6=4.75$, lowering the break-even query cost to $6-4.75=1.25$. At a query cost of 2, that search yields a net value of $-0.75$; the controller should stop searching and choose between answering directly and abstaining or escalating under the threshold of Section 16.1.2 rather than exhausting the round limit mechanically.

### 16.4.2 Managing publication and revocation with knowledge snapshots

Knowledge updates require separate states for file receipt, parsing, index construction, and publication. A successful upload confirms receipt only. Before switching the readable knowledge snapshot, verify sources, table units, chunk relationships, permissions, and effective intervals, then run regression queries. The snapshot ID and index configuration help explain why two otherwise identical queries returned different answers.

Distinguish query time, business event time, document effective time, and index publication time. An older receipt may be governed by an earlier policy, but the requester still needs current access. If two documents apply at the same business time, use the policy hierarchy, applicable population, and explicit supersession rules to determine precedence. Similarity cannot decide which rule governs. Retain the conflict when the material cannot resolve it.

Lag between document effective time and index publication time creates boundary-day errors. Suppose policy `v2` takes effect on October 1 while the vector index publishes snapshot `S2` on October 2 at 09:00. Throughout October 1, date-filtered queries exclude expired `v1` while missing unpublished `v2`, leaving no eligible version of the policy available for retrieval; stale rules appear only if an older snapshot has not updated `v1`'s `valid_to` or cache invalidation failed. Ingestion should stage new revisions ahead of effective dates, verify them with regression queries, and switch the readable snapshot atomically at cutover.

A related temporal boundary separates prospective amendments from retroactive corrections. Prospective amendments take effect on a future cutover date and leave pre-October stays governed by `v1`. If finance issues an erratum `v1.1` on October 10 correcting a misprinted amount inside `v1`'s `[2026-01-01, 2026-10-01)` interval, bi-temporal tracking (recording both business validity `[valid_from, valid_to)` and system publication time `published_at` with snapshot IDs) lets the system apply `v1.1` during an October 15 reassessment while still proving to auditors why it cited `v1` on September 20.

A cache depends on the knowledge snapshot. The same query text can yield different answers under different principal scopes, knowledge versions, or business dates. Cache keys and invalidation need to reflect those distinctions. For dynamic current-date queries such as “today's lodging limit,” cached answers must also inherit the earliest `valid_to` among their supporting passages as an expiry bound, so a 400-yuan answer cached on September 30 expires at `2026-10-01T00:00:00` even if no document changed after September 25; fixed historical-date queries instead invalidate on snapshot updates, errata, or authorization changes. Recheck authorization when returning cached material. Revoking source access does not remove copies already exported, which require separate lifecycle controls.

If the primary store has a new version while retrieval still returns the old one, inspect the publication pointer, index coverage, and dependent caches in that order. Keep old versions for historical tasks where appropriate and withdraw them from current use. Record model configuration independently of the knowledge snapshot to distinguish configuration changes from knowledge updates.

In Fig. 16.4 the publication pointer determines which passages the index can return. The business date determines which of those passages apply. A correct implementation can therefore return no applicable passage during the interval between the two cutovers. Returning an expired passage from the cache would hide the publication delay and give a wrong answer.

![Policy v2 takes effect on 1 October, but snapshot S2 is published at 09:00 on 2 October. Until then, a current query has no eligible version. Cache hits require fresh access and validity checks.](../../images/ch16/fig-16-04-snapshot-cutover-en.svg)

<a id="fig-16-4"></a>

**Fig. 16.4** Policy validity and snapshot availability. Policy v2 takes effect on 1 October. Until snapshot S2 becomes readable at 09:00 on 2 October, a query for the current rule has no eligible passage. The cache cannot supply expired v1

### 16.4.3 Handling missing, conflicting, and untrusted evidence

Failure to find evidence may reflect incomplete knowledge, insufficient permissions, missing conditions, or a retrieval miss. An external response can say that the available material does not support an answer, while internal records distinguish the cause so the team can supplement, clarify, or address access. Even mentioning a confidential addendum in another department can disclose protected information without revealing its contents.

The same disclosure boundary applies when multi-version conflict intersects access control. If two co-effective provisions conflict but one is restricted to another department, the external reply must stay within the requester's permitted scope and avoid revealing the existence or details of the restricted provision. Internal audit logs record both provision identifiers so authorized policy owners can reconcile the overlap.

Co-effective additions also interact with cache invalidation. Suppose the assistant answers “500 yuan per night” from `P01@2#1` and caches the result, and two days later finance issues a separate circular `F09@1#1` capping the same `[2026-10-01, 2027-01-01)` window at 450 yuan without modifying `P01`. If cache invalidation listens only to changes on `P01`, the stale 500-yuan cache entry survives and masks the conflict. Keying invalidation on `(tenant_id, department, topic, snapshot_id)` prevents reuse of the old entry and allows the overlapping provisions to be checked for conflicts on the next query.

Keep retrieved text separate from control instructions. Operational directions in a policy are material to inspect. They convey no tool authority to the system simply by being in context. The execution layer checks approval and permissions against trusted task state before acting. Claim verification checks evidence support, and instruction isolation limits the influence of untrusted content on control. [Chapter 29](../part7/ch29_security_safety_alignment.md) develops the corresponding security mechanisms.

Table 16.6 maps symptoms to plausible repair locations. Locate the first failure in the evidence chain before changing the model. A reranker cannot restore units lost during parsing, and instructions to refuse unsupported answers cannot correct faulty access filtering.

<a id="tab-16-6"></a>

**Table 16.6** Locating an error from its symptoms

| Symptom | First place to check | Evidence to retain | Possible repair |
| --- | --- | --- | --- |
| Amount and unit become separated | Parsing and chunking | Original page and parsed text | Restore structure and rebuild chunks |
| Correct provision is missing from candidates | Recall | Query, eligible set, and top $k$ results | Aliases, dense retrieval, or hybrid retrieval |
| A similar older provision outranks the correct one | Validity and reranking | Versions and conditions of applicability | Filter first, then evaluate the ranking |
| Citation exists but does not support the conclusion | Claim verification | Mapping from claims to source passages | Narrow the claim or obtain more evidence |
| Department B sees an addendum for Department A | Authorization and cache | Principal scope and route by which the result was returned | Repair filtering and cache invalidation |
| The answer gives an amount without adequate sources | Unanswerable questions and generation | Evidence gap and generated output | Report insufficient material and explain what is needed |

## 16.5 Comparing retrieval methods and tracing errors on a synthetic corpus

### 16.5.1 Research questions, corpus, and experimental design

Do lexical and semantic representations retrieve different candidates for the same query? When the correct evidence reaches the candidate set, can the system still select the wrong passage? To separate these two sources of error, we ran the retrievers and used a deterministic rule to render the selected amount. This design preserves errors in evidence selection while excluding changes in wording or amounts that a generative model might introduce.

We constructed 50 policy documents. Each of 20 expense categories had an earlier and a later version of the standard policy, giving 40 documents. Another 10 were addenda specifying exceptions accessible only to Department A. The 40 questions fell into four equal groups of 10. They used direct wording, paraphrased the policy in everyday language, asked about restricted exceptions, or had no answer in the corpus. All queries ran under the identity of a user in Department B with the business date fixed at 2026-11-09. Filtering left 20 eligible standard policies. Each answerable question had one passage labeled as relevant. This small, deliberately structured collection helps locate differences between methods. Its size, subject coverage, and query formulations limit its representativeness for enterprise use.

We compared BM25, dense retrieval with a Chinese BGE model, and RRF followed by reranking on explicit topic metadata. The dense retriever used FastEmbed 0.7.3 with `BAAI/bge-small-zh-v1.5`. We concatenated each title and body, encoded the 20 eligible passages in advance, and used the same model's query interface to encode questions. An exhaustive scan ranked passages by dot product. The hybrid method combined both rankings using Eq. (16.3). Within the first eight results it gave priority to topics explicitly named in the query, then returned the first three passages. The reranker used a metadata rule. The experiment used neither a neural cross-encoder nor approximate nearest-neighbor search.

At retrieval time, the system had access only to the question, the principal, the date, and the corpus. We reserved the relevance labels and reference amounts for scoring. The configuration records the model, encoding interface, and observed model revision. Reusing the exact weights would also require pinning the weight snapshot or the revision downloaded. A model name alone cannot establish that two runs used identical weights.

### 16.5.2 Metrics and their denominators

Let $\mathcal Q_+$ denote the set of answerable questions, $G_q$ the set of passages labeled relevant to question $q$, and $R_k(q)$ the first $k$ passages returned. We define macro-averaged recall as

$$
\operatorname{Recall}@k=
\frac{1}{|\mathcal Q_+|}\sum_{q\in\mathcal Q_+}
\frac{|R_k(q)\cap G_q|}{|G_q|}.
\tag{16.4}
$$

Suppose two answerable queries have 1 and 3 relevant passages, respectively. Each retrieves 1 relevant passage in the top three. Both queries register a hit, giving a hit rate of 100%. Averaging over queries as in Eq. (16.4) gives Recall@3 of (1 + 1/3)/2 ≈ 66.7%. Pooling the passages first gives 2/4 = 50%, assigning greater weight to the query with more relevant passages.

With one relevant passage per answerable question in this experiment, Recall@3 is the proportion of answerable questions for which that passage appears in the top three. Questions with no answer have an empty $G_q$ and are excluded. If $|\mathcal Q_+|=0$, recall is undefined. Extending the evaluation to questions that require several passages would require specifying the unit of annotation again. Finding one passage may leave other necessary conditions uncovered.

We verify answers at two levels. **Citation consistency** requires the quoted text, amount, and answer to agree and the source to fall within the applicable access and time constraints. **Task-level evidence support** additionally requires the selected passage to come from the policy that applies to the question. Let $\mathcal Q_A$ contain the questions for which the system actually returned an amount, and let $H_q$ denote the event that the answer passes both checks. The support rate is

$$
\operatorname{Support}=\frac{\sum_{q\in\mathcal Q_A}\mathbf 1[H_q]}{|\mathcal Q_A|}.
\tag{16.5}
$$

If the system returns no amounts, the denominator is zero. The appropriate entry is “not applicable.” Assigning a perfect score would reward silence. A system that gives one supported amount and refuses the other 19 answerable questions scores 1/1 for support among amount responses and 19/20 for false refusals. Overall accuracy uses all 40 questions. An answerable question requires task-level evidence support. For an unanswerable or restricted question, the protocol requires the system to report insufficient evidence. We also report the false refusal rate on answerable questions and the number of unauthorized returns. These measures expose the effect of class proportions on the score of a system that refuses every question.

Two coverage rates help interpret Eq. (16.5). Let $\mathcal Q$ contain all questions and $\mathcal Q_+$ the answerable ones. Overall coverage is $|\mathcal Q_A|/|\mathcal Q|$. Coverage among answerable questions is $|\mathcal Q_A\cap\mathcal Q_+|/|\mathcal Q_+|$. A restricted question answered in error raises the first rate but leaves the second unchanged. In this experiment the rates are 20/40 and 20/20. When comparing abstention policies, also report losses from incorrect answers and from abstentions on the same population.

Closed-domain keyword refusal also differs from open-domain calibrated abstention. In Table 16.7, rules recognize known unanswerable or restricted topics by explicit trigger terms such as family members or overseas commercial insurance. In open-domain service, an uncovered question often uses ordinary travel vocabulary, such as asking for an electric-vehicle charging limit when no charging policy exists. Because the retriever still returns local-transit passages with nonzero similarity scores, calibrated support probability $p$ against $p^{*}$ and claim-level verification are needed to prevent substituting an unrelated transit rule.

### 16.5.3 Results and failure traces

Each method returned an amount for all 20 answerable questions and reported insufficient evidence for the other 20. In this run, the denominator in Eq. (16.5) therefore also equals the number of answerable questions. All three achieved citation consistency on 20/20 amounts. Table 16.7 shows how the results diverged once we checked whether the cited policy applied to the question.

<a id="tab-16-7"></a>

**Table 16.7** Retrieval and rule-based answer rendering on the fixed synthetic corpus

| Method | Recall@3 on answerable questions | Task-level evidence support | Overall accuracy | Correct refusals | False refusals on answerable questions | Unauthorized returns |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| BM25 | 0.85 | 16/20 | 36/40 | 20/20 | 0/20 | 0 |
| Chinese BGE dense retrieval | 0.95 | 17/20 | 37/40 | 20/20 | 0/20 | 0 |
| RRF with topic metadata reranking | 0.95 | 18/20 | 38/40 | 20/20 | 0/20 | 0 |

We rescored the individual outputs using the definitions in Section 16.5.2. Of the 20 questions that required refusal, 10 concerned restricted exceptions and 10 had no answer in the corpus. The experiment did not measure the factual accuracy of freely generated text.

BM25 achieved Recall@3 of 0.85. It retrieved the correct passage in the top three for 17 answerable questions but selected it for only 16. The 20 correct refusals brought the total to 36/40. Dense retrieval and hybrid reranking improved candidate recall or final selection. All errors occurred among the ten colloquial paraphrases, on which the three methods answered 6, 7, and 8 questions correctly, respectively. The aggregate scores alone cannot distinguish errors in representation, ranking, and rule-based selection. The individual traces show where these failures arise.

For `Q-paraphrase-01`, the user asked “出差酒店房费每晚能报销多少” (“How much can I claim per night for a hotel on a business trip?”). The reference passage was the lodging provision `P01@2#1`, with a limit of 500 yuan. BM25 ranked the travel meal allowance `P18@2#1` first and the lodging provision second. The renderer therefore returned the meal allowance of 100 yuan. BGE and the hybrid method ranked lodging first and returned 500 yuan. Here **retrieval succeeded but ranking failed**. Increasing the candidate count beyond three offers no guarantee that the first result will change. Topic matching and reranking warrant a separate comparison.

For `Q-paraphrase-03`, “客户餐叙能报销多少” (“How much can I claim for a meal with a client?”), the reference passage `P03@2#1` specified 180 yuan. All three methods missed it in the top three. BM25 returned 40 yuan for an overtime meal. The other methods returned the travel meal allowance of 100 yuan. This **semantic confusion during candidate retrieval** leaves the renderer without the necessary provision. Rewording an answer based on those same three passages cannot recover it. Possible changes to aliases, candidate set size, and representations should be evaluated on unseen phrasings to guard against encoding a special case for one test question.

The query `Q-paraphrase-07`, “购买开发工具可以付多少钱” (“How much can I spend on development tools?”), shows why better semantic recall can still leave the task unresolved. The correct provision `P07@2#1` ranked second under dense retrieval and third under the hybrid method. Both ranked equipment procurement `P05@2#1` first and returned 8,000 yuan in place of 300 yuan. The citation and amount agreed exactly with the source. The answer concerned a different expense category. Detecting this kind of misapplication requires a record of both the candidates and the evidence selected.

With a single relevant passage per question and final selection confined to the top three, the errors on the 20 answerable questions fall into two groups. BM25 missed the relevant passage three times and selected the wrong evidence once despite retrieving the correct passage. The corresponding counts were 1 and 2 for dense retrieval and 1 and 1 for the hybrid method. Even eliminating every candidate miss for dense retrieval could therefore add at most one correct answer if selection on the remaining questions stayed unchanged. The other two errors require investigation of the selection step.

Both dense retrieval and the hybrid method missed the same question, `Q-paraphrase-03`. To isolate the effect of topic reranking, a paired comparison would have to hold the fused candidates fixed and switch the topic rule on and off for each question. Table 16.7 varies fusion and reranking together, so it cannot identify either contribution separately.

A four-way paired ablation over the same 20 answerable questions would compare BM25 alone, BGE alone, plain RRF, and RRF with topic reranking. At small sample sizes, paired disagreement counts listing which questions moved from wrong to right versus right to wrong are more informative than aggregate totals alone because they show whether an added stage repaired paraphrases without breaking previously solved direct queries.

The refusal results have a narrow scope. The rules recognized known unanswerable questions by the terms “家属” (family members) and “海外商业保险” (overseas commercial insurance). The term “专项例外” (special exception) triggered a requirement for a restricted provision. These rules correspond to known question types in a closed domain. The score of 20/20 verifies the rules and response protocol. It provides no estimate of the system's ability to recognize unknowns in an open domain. To test whether refusals depend on meaning, the evaluation would need independently labeled questions without the fixed trigger terms. It would then measure both false refusals and cases where the system answered despite insufficient evidence or authorization.

For a question drawn from the answerable set in Table 16.7, let $R$ denote retrieval of its labeled passage in the top three. Let $S$ denote returning an answer that passes both evidence checks. Because the selector can use only the three retrieved passages and each question has one labeled passage, $S$ implies $R$. For $P(R)>0$, the probability of a supported answer on an answerable question is

$$
P(S)=P(R)\,P(S\mid R).
\tag{16.6}
$$

Equations (16.5) and (16.6) use different denominators. Here the set of questions answered coincides with the set of answerable questions, so the two rates agree. The fractions supported conditional on a retrieval hit are 16/17, 17/19, and 18/19. Dense retrieval has two more hits and one more supported answer than lexical retrieval. Its conditional fraction is lower, but the two selectors see different questions. A comparison of selectors requires identical candidate pools. When several passages are needed jointly, the retrieval event must require the full evidence set.

### 16.5.4 Benefits and costs of adaptive retrieval

A separate comparison used the first 12 questions (three from each of the four categories: direct, paraphrase, restricted, and unanswerable). The adaptive policy allowed at most two rounds. It began with BM25 and triggered dense retrieval for a second round only when the query did not explicitly name the top result's topic, with the dense ranking replacing the first-round lexical ranking for evidence selection.

The fixed lexical policy answered 9/12 correctly and the adaptive policy 11/12, with 12 and 15 logical retrieval calls, respectively. Compared with fixed lexical retrieval, adaptive routing required three additional dense retrieval calls (triggered on the three paraphrase queries, 25% of the 12 questions) to answer two more questions correctly (1.5 extra calls per additional correct answer). The comparison illustrates an interpretable criterion for a second search without reproducing Self-RAG or establishing a universal routing rule.

The distinction between logical calls and executed work matters here. To compare several policies on the same questions, the experiment computed lexical, dense, and fused results for each query and recorded which path the adaptive policy would have taken. The counts of 12 and 15 describe the simulated policies. Measuring online cost requires letting the router determine whether subsequent computations actually run, then comparing policies under the same queries, cache conditions, and stopping rules.

Across 40 questions, the experiment performed 40 query encodings, precomputed 20 passage embeddings, and made zero calls to a generative model. With the system warm, the lexical stage took 23.498 ms in aggregate. The shared stage for dense encoding, ranking, and fusion took 43.788 ms. The pipeline timer covered primarily shared retrieval and the routing comparison on the first 12 questions. It stopped before final amount rendering and scoring for each strategy. These timings cannot be apportioned into separate latency estimates for the three methods. They exclude model loading, weight downloads, storage, energy use, and human labor. Cold starts, service time for a single policy, and full task costs require separate measurements.

### 16.5.5 Validity and generalizability

The methods shared the corpus, eligible passages, and rule-based renderer, which helps locate differences in candidate retrieval and evidence selection. One question accounts for 2.5 percentage points of overall accuracy and one answerable question for 5 percentage points of accuracy on that subset. Across the 20 answerable questions in Table 16.7, adjacent methods differ by only one question (16/20, 17/20, and 18/20), which supports deterministic mechanism diagnosis rather than claims of statistical significance. Estimating generalization to production workloads requires an independent held-out set sized for the desired precision, paired disagreement rate, and expected effect size, reported with paired comparisons and confidence intervals; repeating the same deterministic cases adds no coverage.

Real documents introduce further sources of error in layout parsing, evidence spanning several passages, free-text generation, historical policy interpretation, and conflict resolution. Retaining retrieval metrics while introducing tests for each additional stage helps connect changes in overall scores to specific mechanisms.

The three methods produced 40 outputs each, for a total of 120. Rescoring the saved outputs involved checking candidate passages, selected evidence, source amounts, permissions, and temporal conditions for each question, then assessing task-level support against the labels. This checks the internal consistency of Table 16.7. It does not rerun the encoder or establish that a different environment will produce identical rankings or timings. The four-passage calculation in Section 16.3.2 illustrates the mechanism on a separate dataset. The present experiment evaluates retrieval and selection errors.

### 16.5.6 Availability of materials and limits to reproduction

The chapter provides the design, aggregate results, and four-passage worked example. The companion repository contains the synthetic policies, evaluation questions, individual outputs, retrieval configuration, and rescoring program needed to trace Table 16.7. Reproduction checks split into two distinct levels: artifact-level verification and end-to-end retrieval reruns.

Artifact-level verification runs the rescoring script over the 120 saved outputs, deterministically checking that cited passages exist, amounts agree with source text, access and temporal predicates hold, and task-level support counts match Table 16.7. Because this step loads no encoder, it verifies consistency among the reported counts, saved per-query outputs, and scoring rules even without model weights.

End-to-end retrieval reruns re-encode the corpus and queries and repeat fusion and reranking. Recording the model name and observed revision alone cannot guarantee identical weights across downloads; full reproduction requires pinning the ONNX weight digest, FastEmbed and runtime library versions, Python version, tokenization rules, and corpus manifest. Small cross-platform floating-point differences can also reorder near-tied dot products, so tie-breaking by passage ID should be fixed in configuration; identical rankings and timings across hardware are not assumed.

### 16.5.7 Diagnosing an answer with an accurate citation

Suppose an evaluation contains eight answerable questions with one relevant passage each. The system returns eight amounts, each consistent with its citation and within the applicable access and time constraints. The relevant passage reaches the top three for questions 1–6. The system selects it for questions 1, 2, 3, and 5, and otherwise selects a provision for a different expense.

Recall@3 is 6/8, or 0.75, by Eq. (16.4). Task-level evidence support is 4/8, or 0.50, by Eq. (16.5). For questions 4 and 6, the correct evidence was retrieved but ranked or selected incorrectly. For 7 and 8, the passage missed the top three, so the first place to investigate is candidate formation.

Changing the generator while keeping the candidates, selections, and amounts fixed cannot improve either score. Citation consistency checks whether the answer faithfully reflects the source it cites. Task-level support checks whether that source answers the question. Together these checks reveal when a system accurately restates the wrong provision.

These counts bound two interventions. With the top three fixed, even a perfect selector can support at most six of eight answers. Restoring only the missing passages for questions 7 and 8 leaves selection errors on 4 and 6 intact, and the new passages may still lose in ranking. Where access is valid but no rule applies, a larger pool can even invite spurious answers. Answer refusal therefore requires separate evaluation.

Comparing abstention gates on these eight questions makes the precision–coverage trade-off concrete under $L_{\mathrm{err}}=10$ and $L_{\mathrm{abs}}=2$. Answering all eight gives 8/8 (100%) coverage, 4/8 (50%) support, and four errors for a total loss of 40.

An effective abstention gate that withholds erroneous questions 6, 7, and 8 lowers coverage to 5/8 (62.5%) with a 3/8 false abstention rate on answerable questions, yet raises support to 4/5 (80%) and cuts total loss to $3\times2+1\times10=16$. A poorly discriminating gate that withholds correct questions 1, 2, and 3 yields the same 62.5% coverage while dropping support to 1/5 (20%) and raising total loss to $3\times2+4\times10=46$. At fixed coverage, how well the abstention gate separates errors from supported answers determines selective precision and expected loss reduction; withholding supported answers can raise total loss above answering every query.

## 16.6 Combining and deploying knowledge services

### 16.6.1 Choosing a knowledge access path by task

When an order ID is known and authoritative fields live in a database, consider a controlled query first. Rules in unstructured documents need retrieval and evidence organization. For a known and limited set of documents that fits in context, compare full-text input with chunk retrieval. Use the same task labels and acceptance criteria for all paths to measure the contribution of each extra stage.

Table 16.8 relates task requirements to candidate approaches.

<a id="tab-16-8"></a>

**Table 16.8** Knowledge access options by task

| Task and material | Approaches to compare | Main selection criteria |
| --- | --- | --- |
| Known ID and authoritative interface for structured facts | Database or business application programming interface (API) query | Identity, field definitions, transaction time, and completeness |
| Questions about individual rules in many documents | Lexical or dense retrieval, reranking, and verification | Coverage of paraphrases and exact terms, versions, conditions, and citations |
| Small set of known complete documents | Full-document context versus chunk retrieval | Length, position, cross-passage connections, cost, and omissions |
| Cross-provision relationships and entity dependencies | Multi-step retrieval or graph retrieval with provenance | Support for each hop, permissions, and update cost |
| Summary across a document collection | Hierarchical aggregation or graph-assisted summarization | Coverage, representativeness of sources, summary errors, and propagation of revisions |

Observed errors guide the choice. Frequent misses on exact IDs call for checks of tokenization and lexical retrieval. A mismatch between colloquial queries and policy vocabulary warrants comparison of dense and hybrid retrieval. When a different expense provision displaces the correct passage already in the set, inspect reranking and claim support. Add a component to address an observed bottleneck and confirm its benefit on independent questions.

In practice, structured queries and document retrieval divide labor within the same workflow. For a production travel agent, employee department membership, itinerary dates, and live approval status change rapidly and enforce hard authorization constraints, so they belong in controlled business APIs rather than a vector index. Versioned, permission-filtered document retrieval handles policy clauses, exceptions, and approval criteria; the controller matches the applicable rule on principal scope, expense category, city tier, and business date, then compares the quoted amount against the policy limit under a consistent billing definition before answering or invoking an action.

### 16.6.2 Connecting knowledge conclusions to business actions

For the lodging example, the system can state that the applicable standard policy allows regular employees of Department B up to 500 yuan per night in a first-tier city and requires separate approval above that amount. This conclusion comes from the lodging provision. Creating a request also requires the separate travel preapproval and authorization for the particular action described in Section 16.4.1. These decisions rely on different evidence.

The downstream interface should receive a structured evidence record carrying `claim_id`, `evidence_ids`, passage locations, document versions, applicability conditions, `as_of`, the knowledge snapshot identifier, and the `unresolved` list rather than a bare “policy compliant” flag. The reference architectures in [Chapter 34](../part8/ch34_capstone_reference_architectures.md) can then check policy conclusions and action preconditions independently.

This handoff contract matters whenever a policy snapshot changes between inquiry and submission. Suppose the assistant issues a 500-yuan evidence card under snapshot `S2` in the morning, and finance publishes revised snapshot `S3` in the afternoon with a lower cap or an extra approval rule. At submission time, the executor checks `snapshot_id` and `valid_to` against active policy state, detects the superseded snapshot, halts submission, and re-verifies under `S3`. Saved evidence records preserve auditability for earlier decisions rather than keeping superseded rules valid.

### 16.6.3 Building and maintaining the layers

Knowledge services are easier to diagnose when built in three stages. Stage one establishes locatable sources, stable document and passage IDs, authorization and temporal filtering, and a manually verified benchmark set, confirming ingestion and versioning before tuning retrieval. Stage two introduces lexical, dense, or hybrid retrieval, calibrates abstention thresholds on held-out queries, and measures reranking gains. Stage three adds free-text generation, adaptive loops, or relationship retrieval while preserving earlier-stage metrics and reporting long-document, multi-passage, and unanswerable subsets separately so easy lookups cannot mask hard cases.

Before release, test direct wording, paraphrases, historical dates, cross-boundary stays, and restricted questions. After release, monitor four operational drift signals: rising abstention rates point to corpus coverage gaps; rising conflict rates point to co-effective revisions lacking supersession links; rising complaints of accurate citations applied to the wrong category point to selector drift; and snapshot-lag alerts point to stalled ingestion or indexing pipelines. Separating platform responsibility for index consistency, access filtering, and snapshot cutover from policy-owner responsibility for amending rules, arbitrating peer conflicts, and specifying reference-date conventions keeps the service maintainable.

## Chapter summary

Knowledge services turn external material into grounds for task decisions. Ingestion, parsing, and chunking preserve source structure. Embedding and indexing determine the searchable representation. Lexical retrieval, dense retrieval, fusion, reranking, and relationship retrieval address different candidate-selection problems. Choose among them by task, error patterns, update frequency, and cost.

Candidates become evidence only after checks for current access, business time, source support, and necessary conditions. The four-passage calculation illustrates these checks. The fixed-corpus experiment separates failures of recall from failures of evidence selection. Verify knowledge claims and action preconditions independently. On updating knowledge, follow source relationships to maintain indexes, summaries, and historical records. The next chapter discusses how feedback becomes experience that can improve behavior.

## References

<a id="ref-16-1"></a>

[1] Asai A, Wu Z, Wang Y, Sil A, Hajishirzi H (2024) Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection. In: International Conference on Learning Representations. [arXiv:2310.11511](https://arxiv.org/abs/2310.11511).

<a id="ref-16-2"></a>

[2] Beijing Academy of Artificial Intelligence (BAAI) (n.d.) bge-small-zh-v1.5: Model card. [Hugging Face](https://huggingface.co/BAAI/bge-small-zh-v1.5). Accessed 13 Dec 2026

<a id="ref-16-3"></a>

[3] Cormack G V, Clarke C L A, Buettcher S (2009) Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods. In: Proceedings of SIGIR 2009, pp 758–759. <https://doi.org/10.1145/1571941.1572114>.

<a id="ref-16-4"></a>

[4] Edge D, Trinh H, Cheng N, Bradley J, Chao A, Mody A, Truitt S, Metropolitansky D, Ness R O, Larson J (2024) From Local to Global: A Graph RAG Approach to Query-Focused Summarization. Preprint first posted in 2024. Version consulted: v2 (2025-02-19). [arXiv:2404.16130v2](https://arxiv.org/abs/2404.16130v2).

<a id="ref-16-5"></a>

[5] Karpukhin V, Oğuz B, Min S, Lewis P, Wu L, Edunov S, Chen D, Yih W-t (2020) Dense Passage Retrieval for Open-Domain Question Answering. In: Proceedings of EMNLP 2020, pp 6769–6781. <https://doi.org/10.18653/v1/2020.emnlp-main.550>.

<a id="ref-16-6"></a>

[6] Khattab O, Zaharia M (2020) ColBERT: Efficient and Effective Passage Search via Contextualized Late Interaction over BERT. In: Proceedings of SIGIR 2020, pp 39–48. <https://doi.org/10.1145/3397271.3401075>.

<a id="ref-16-7"></a>

[7] Lewis P, Perez E, Piktus A, Petroni F, Karpukhin V, Goyal N, Küttler H, Lewis M, Yih W-t, Rocktäschel T, Riedel S, Kiela D (2020) Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. In: Advances in Neural Information Processing Systems 33, pp 9459–9474. [arXiv:2005.11401](https://arxiv.org/abs/2005.11401).

<a id="ref-16-8"></a>

[8] Liu N F, Lin K, Hewitt J, Paranjape A, Bevilacqua M, Petroni F, Liang P (2024) Lost in the Middle: How Language Models Use Long Contexts. Transactions of the Association for Computational Linguistics 12:157–173. <https://doi.org/10.1162/tacl_a_00638>.

<a id="ref-16-9"></a>

[9] Robertson S, Zaragoza H (2009) The Probabilistic Relevance Framework: BM25 and Beyond. Foundations and Trends in Information Retrieval 3(4):333–389. <https://doi.org/10.1561/1500000019>.

<a id="ref-16-10"></a>

[10] Yan S-Q, Gu J-C, Zhu Y, Ling Z-H (2024) Corrective Retrieval Augmented Generation. arXiv preprint. <https://doi.org/10.48550/arXiv.2401.15884>.
