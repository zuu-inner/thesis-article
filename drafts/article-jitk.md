%%TYPE: Original Research Article
%%TITLE: On-Demand JSON Parsing in Node.js Servers via WebAssembly: A Multi-Boundary Evaluation
%%AUTHOR: Rafi Indra Pramudhito Zuhayr1*
%%AFFIL: 1Department of Informatics Engineering, Institut Teknologi PLN, Jl. Duri Cengkareng Raya No.3, Jakarta Barat, Daerah Khusus Ibukota Jakarta, Indonesia
%%AUTHORINFO: *Corresponding author: Rafi Indra Pramudhito Zuhayr (rafizuhayr001@gmail.com); ORCID: https://orcid.org/0009-0006-3162-5646
%%HISTORY: Submitted: 26 December 2026, Revised: —, Accepted: —, Published: —.
%%KEYWORDS: JSON parsing; on-demand parsing; WebAssembly; Node.js; performance evaluation
%%ABSTRACT:
JSON parsing is critical in many Node.js server applications, where JSON.parse fully materializes documents before individual fields can be accessed, introducing unnecessary overhead when applications access only a subset of fields. However, existing on-demand evaluations mostly measure isolated in-process parsing; the extent to which on-demand parsing reduces end-to-end execution time across different access patterns and storage architectures remains unclear. This study evaluates ZE, an on-demand JSON parser implemented in C++23 and integrated with Node.js through a 64-bit WebAssembly binding, enabling selective materialization of application-accessed document regions. It is evaluated against the V8 JSON.parse baseline on a real-world Node.js state-store workload across three boundaries—in-process data access, the repository layer, and the HTTP endpoint—on two experimental sites. Each configuration comprises 15 paired rounds, with performance evaluated using a predefined speedup ratio and 95% paired bootstrap confidence intervals with 10,000 resamples. The contribution is multi-boundary evidence of where ZE outperforms, ties with, or loses to V8. ZE is 15–23 times slower than V8 under full materialization and 6–13 times slower under partial projection, is payload-dependent under selective traversal (speedup ratio 0.05–1.65), and is 2.88 times faster on a warmed canonical-bytes repository but not on the file store. At the endpoint the advantage is not distinguishable on the dev device and modest on the server (1.15 times). These results show ZE wins where the store design avoids re-parsing but loses to V8 under full materialization.

# INTRODUCTION

JavaScript Object Notation (JSON) is the default data-interchange format of modern web services [1], and Node.js servers parse JSON on nearly every request. Node.js inherits its strategy from V8: JSON.parse validates the whole document and materializes an object graph before the first field is read, an eager cost paid in full however little the request needs [2]; on-demand parsing calls that materialization unnecessary when only a subset is accessed [2].

On-demand parsing keeps a DOM-like interface but reads raw bytes directly and materializes only what is accessed [2], building on single-pass SIMD indexing introduced by simdjson [2]; vectorized classification scans formats such as HTML at tens of gigabytes per second [3], and production systems including Node.js use the approach [2]. For store-shaped workloads, parsing cost thus becomes a property of the access pattern [2].

A second line reduces parsing to what a query needs: selection pushdown skips rejected rows with bit manipulation [4], predicate pushdown moves filters through data-science pipelines [5], streaming parsers fast-forward over uninteresting regions [6], specialized parsers couple decompression and parsing for spreadsheets [7], and pattern-based compression preserves random access [8]. DynQ compiles and reuses queries [9]; nested columnar scans reconstruct nesting on the fly [10]; GPUs accelerate JSON processing [11]; SIMD JSONPath supports descendants [12]; streaming validators check schemas without materializing documents [13]. Surveys compare multi-model query languages [14], JSON algebras support optimization [15], [16], zero-copy serialization stores documents in a B-tree [17], asynchronous skipping accelerates columnar storage [18], instance-aware rewriting reasons over document stores [19], and distributed engines push projection and filter into the parser [20]. All assume only queried parts need touching.

These parsers rely on production-grade scalar primitives: fast number parsing without fallback [21], SIMD integer-to-decimal conversion under two nanoseconds [22], millions of URLs [23] and DNS records [24] parsed per second, AVX-512 Unicode transcoding [25], billions of characters transcoded per second [26], shortest-decimal floating-point conversion [27], SIMD repair of ill-formed UTF-16 [28], and forgiving Base64 decoding [29]. Several are integrated in V8 and Node.js, forming a demanding baseline.

WebAssembly delivers native parsing code inside JavaScript without engine changes, but performance depends on the runtime stack: container-runtime measurements attribute overhead to containerization, the Wasm VM, and the system interface [30], serverless benchmarks compare Wasm with containers [31], an empirical study documents Wasm usage in Node.js packages [32], the runtime landscape is surveyed in [33], and benchmarks document interpreter and JIT overheads on constrained targets [34]. Crossing the JavaScript/Wasm boundary costs marshalling and switching, although sandboxed code can approach zero-cost transitions [35], module exchange can be optimized at the ABI level [36], and the streaming I/O tax splits into data-path and guest-computation costs [37].

Existing evaluations largely measure a single boundary—a parse loop, a projection micro-benchmark, or an analytics query—whereas a server adds projections, repository layers that cache and reshape bytes, and the HTTP stack; a speedup at one boundary does not imply another. Benchmarking cloud-native applications therefore requires an explicit, configurable design with stated metrics and load conditions [38]. Serverless performance varies over time, requiring repeated measurements [39]; estimates of configurable systems carry uncertainty better quantified than scalar points summarize [40], BCa bootstrap suits small, skewed samples [41], and interval-method choice affects coverage and width [42].

This article evaluates ZE, an on-demand JSON parser for Node.js servers combining a DOM-like interface over raw bytes [2], a C++23 parser with generated lookup tables for number parsing and UTF-8 validation, and a 64-bit WebAssembly binding through a minimal C-ABI; the baseline is V8 JSON.parse on the same application. RQ1 asks how the access pattern (full materialization, partial projection, or selective traversal) and the repository boundary affect ZE's performance relative to V8 on a real Node.js state-store workload (phases A–D), extending to GET /rekap (phase E), measured on two sites over 15 paired rounds with a locked round-level estimand and paired bootstrap inference. Contributions are boundary-resolved evidence of where ZE wins, ties, or loses, a protocol recomputed from archived exhibits, and a checksum-proven pipeline; scope is latency-only and the treatment is the wasm64 binding, not a native build.

# MATERIALS AND METHODS

## Study Systems and Corpus

The treatment system is ze_json (ZE), a header-first C++23 on-demand JSON parser following the lazy interface [2]. Its core avoids the C++ standard library: a Document opens raw bytes, a Value walks to a position, and iteration is a stateless cursor. Compiled to wasm64, it loads into Node.js through a minimal C-ABI exposing ZeDocument, ZeParser, and structural-scanner exports; the default byte-level scanner (scanner8) is enabled because vectorized alternatives measured slower. Values come from an arena, parser state lives in a fixed slot pool, and generated lookup tables carry recorded algorithm provenance.

The baseline is saq-report, a Node.js/Express reporting server whose state store holds six JSON domains (assistants, courses, lecturers, schedules, reports, and globalConfig). Its file-store repository reads pretty-printed JSON and counts through read().length, paying one eager JSON.parse per read; the Mongo repository caches canonical bytes and serves counts through readCount() without materialization. GET /rekap reads four repositories, renders an EJS template, and returns a 47,888-byte response.

The saq_payload_v1 corpus contains six anonymized, store-shaped documents from 360 to 39,209 bytes (88,381 bytes total), generated deterministically (seed 20261108) with per-document SHA-256 provenance and both wrapped and bare roots. The server endpoint read a local MongoDB store whose seed files were recorded only as provenance, so cross-site content identity is not claimed.

## Boundaries, Protocol, and Inference

Figure 1 shows the three boundaries and five phases. Phase A (full materialization) parses each full document on both engines. Phase B (partial projection) projects a partial shape: V8 parses then projects, ZE applies an L2 projection over the lazy document. Phase C (selective traversal) performs deep selective access: V8 parses then selects, ZE traverses the lazy cursor at level one. Phase D (repository) compares read().length with readCount() on cached canonical bytes for the warmed Mongo cache and the file store. Phase E measures V8- and ZE-bound server instances serving identical sequential requests to GET /rekap. Pairing requires byte-identical outputs; phase E gates all 300 response bodies, and phase D compares repository designs that include the parser.

%%FIGURE|article/scripts/Grapher/diagram/fig1-boundaries.png|Figure 1. Three execution boundaries and five measurement phases.

Each run executes three untimed warmups per path and 15 measured rounds with round-robin path order; phase E alternates the starting engine each round. A round's value is the mean within-round repetitions in phases A–D (30 for small documents, 5 for large ones, 2 at the repository phase) and the median of 10 requests per engine in phase E. Phase E issues 20 sequential requests per round (150 per engine per run) after three warmups, with a parity hash over all 300 response bodies. Eleven primary runs cover the phases (A–D once per site; E two dev and one server), and four core-0.3.1 runs corroborate A–D on the dev device; all 11 pass schema validation.

Fifteen rounds is a documented protocol choice, not a power-analysis optimum: it supports nonparametric resampling while remaining small enough that normality cannot be assumed [41], follows explicit configurable measurement design [38], and reflects temporal variation in serverless performance [39]. For each cell, round-level V8 and ZE times across the 15 rounds yield the speedup ratio defined in Equation (1), the ratio of across-round medians rather than the median of paired ratios; values above one favor ZE and below one favor V8. The 15 pairs are resampled jointly with 10,000 bootstrap replicates (seed 20261117) for a 95% percentile interval; a BCa variant is archived as sensitivity analysis. Intervals quantify estimation uncertainty [40], [41]; an interval containing one means not distinguishable, never a tie.

%%EQ|S = median(T_V8,i)/median(T_ZE,i), i = 1, ..., 15

The dev device is an AMD Ryzen 5 5500U (12 threads, 7.4 GB RAM, Windows 10.0.26200); the server is an Intel Core i5-9400 at 2.90 GHz (6 cores, 7.9 GB RAM, Windows 10.0.26300). Both run Node 26.13.1 with V8 14.6.202.34-node.40 and the same wasm64 artifact (SHA-256 beginning 9795f2e8; ABI 2026000302; core 0.3.2, binding 0.3.0). Phases A–D bind workload commit 8c7f2d4; phase E binds 534d9a8, and the first dev run (pairing 501cc03) was re-run. All artifacts are archived with SHA-256 provenance; memory, CPU time, energy, and cold-cache behavior are excluded.

# RESULTS AND DISCUSSION

## Access-Pattern Boundaries (Phases A–C)

Phase A pays the eager strategy's full price on the baseline, and the on-demand path pays more still. Every phase-A ratio lies far below one (Table 1): the speedup ratio ranges from 0.0428 (lecturers) to 0.0613 (reports) on the dev device and from 0.0493 (courses) to 0.0669 (assistants) on the server. V8's full parse plus materialization was roughly 15–23 times faster; all twelve intervals lie entirely below one, and dev and server intervals overlap for every document (for example, courses 0.0494, 95% CI 0.0385–0.0631 versus 0.0493, 95% CI 0.0426–0.0549). V8's advantage is the least boundary-sensitive result.

%%TCAP|Table 1. Phase A (full materialization): speedup ratio and 95% CI by document and site.
| Document | Dev device speedup [CI] | SAQ server speedup [CI] |
| courses | 0.0494 [0.0385, 0.0631] | 0.0493 [0.0426, 0.0549] |
| assistants | 0.0544 [0.0356, 0.0620] | 0.0669 [0.0472, 0.0689] |
| lecturers | 0.0428 [0.0361, 0.0509] | 0.0520 [0.0479, 0.0550] |
| schedules | 0.0446 [0.0390, 0.0500] | 0.0569 [0.0495, 0.0580] |
| reports | 0.0613 [0.0501, 0.0688] | 0.0576 [0.0494, 0.0596] |
| globalConfig | 0.0445 [0.0424, 0.0532] | 0.0501 [0.0482, 0.0532] |

Phase B narrows but does not close the gap when the baseline parses first and projects a partial shape: the on-demand projection path is 6–13 times slower across all cells (speedup ratio 0.08–0.16; Table 2), every interval lies entirely below one (largest upper bound 0.1716), and projection roughly halves the phase-A disadvantage; the largest cross-site difference in point estimates is about 0.016.

%%TCAP|Table 2. Phase B (partial projection): speedup ratio and 95% CI by document and site.
| Document | Dev device speedup [CI] | SAQ server speedup [CI] |
| courses | 0.1229 [0.0763, 0.1361] | 0.1228 [0.1034, 0.1326] |
| assistants | 0.1059 [0.0779, 0.1172] | 0.1130 [0.0692, 0.1170] |
| lecturers | 0.0755 [0.0678, 0.1233] | 0.0828 [0.0729, 0.1260] |
| schedules | 0.1287 [0.1158, 0.1386] | 0.1282 [0.1209, 0.1383] |
| reports | 0.1594 [0.0808, 0.1651] | 0.1436 [0.0860, 0.1583] |
| globalConfig | 0.0987 [0.0639, 0.1716] | 0.1043 [0.0735, 0.1594] |

Phase C stops favoring V8 uniformly (Table 3). V8 is clearly faster on the reports array (speedup ratio 0.29, 95% CI 0.24–0.32 on the dev device; 0.31, 95% CI 0.26–0.33 on the server) and the 360-byte globalConfig object (speedup ratio 0.05, 95% CI 0.04–0.06 on both sites), where cursor setup dominates. The comparison is not distinguishable on courses (0.92, 95% CI 0.75–1.12 dev; 0.86, 95% CI 0.75–1.04 server) and dev lecturers (1.05, 95% CI 0.87–1.13), while server lecturers slips below one (0.96, 95% CI 0.91–0.98). ZE is faster on schedules (1.65, 95% CI 1.51–1.97 dev; 1.50, 95% CI 1.09–1.56 server) and server assistants (1.42, 95% CI 1.23–1.45), with dev assistants still containing one (1.17, 95% CI 0.93–1.24). This fits a cost model: V8 pays one full parse then cheap field access, whereas ZE avoids the parse but pays cursor navigation per accessed position; small objects and accesses touching much of the document leave ZE behind, while on larger schedules and assistants the cursor can win. Per-field access counts were not instrumented, so the mechanism is not proven.

%%TCAP|Table 3. Phase C (selective traversal): speedup ratio and 95% CI by document and site.
| Document | Dev device speedup [CI] | SAQ server speedup [CI] |
| courses | 0.9223 [0.7527, 1.1191] | 0.8561 [0.7492, 1.0427] |
| assistants | 1.1680 [0.9287, 1.2401] | 1.4194 [1.2267, 1.4548] |
| lecturers | 1.0455 [0.8701, 1.1343] | 0.9562 [0.9052, 0.9767] |
| schedules | 1.6454 [1.5058, 1.9726] | 1.4983 [1.0874, 1.5556] |
| reports | 0.2861 [0.2382, 0.3228] | 0.3087 [0.2581, 0.3280] |
| globalConfig | 0.0452 [0.0353, 0.0595] | 0.0469 [0.0392, 0.0531] |

%%FIGCOL|article/drafts/charts/jitk/chart1-diagnostic-phase-speedup.png|Figure 2. Access-pattern boundaries (phases A–C): speedup ratio on both sites.

## Repository Boundary (Phase D)

Phase D measures the repository layer (Table 4). The warmed Mongo canonical-bytes path is 2.88 times faster (95% CI 2.57–3.05) on the dev device and 2.67 times faster (95% CI 2.51–2.86) on the server, the largest on-demand advantage measured here, both intervals entirely above one. The file-store path shows no advantage: 0.95 (95% CI 0.77–1.11) on the dev device and 0.99 (95% CI 0.97–1.04) on the server, both intervals containing one. Phase D compares repository designs, not parsers in isolation, combining cached canonical bytes with an on-demand count; it is warm-cache only, since building the cache first lies outside the measurement window. Supporting core-0.3.1 runs show the same shape.

%%TCAP|Table 4. Phase D (repository): speedup ratio and 95% CI by store path and site.
| Store path | Dev device speedup [CI] | SAQ server speedup [CI] |
| Mongo cache (warmed, canonical bytes) | 2.8802 [2.5724, 3.0451] | 2.6654 [2.5083, 2.8573] |
| File store | 0.9526 [0.7673, 1.1093] | 0.9871 [0.9705, 1.0387] |

%%FIGCOL|article/drafts/charts/jitk/chart2-repository-phase-d.png|Figure 3. Repository boundary: speedup ratio and 95% confidence intervals.

## HTTP Endpoint Evaluation (Phase E)

Phase E spans middleware, routing, four repository reads, template rendering, and the HTTP stack. On the dev device the advantage is not distinguishable: 1.05 (95% CI 0.93–1.15) in the first run and 1.03 (95% CI 0.97–1.11) in the re-run on the final pairing, both intervals containing one. On the server the interval lies entirely above one: 1.15 (95% CI 1.08–1.18), less than half the phase-D repository estimate (2.67). The 1.5-times acceptance threshold belongs to the phase-D Mongo-cache path; no gate was pre-registered for the endpoint, and the server upper bound (below 1.18) does not reach it. The legacy pooled-request median ratios (1.076, 1.041, 1.134), not the estimand used here, agree in direction and verdicts.

%%FIGCOL|article/drafts/charts/jitk/chart3-http-endpoint-phase-e.png|Figure 4. HTTP endpoint: speedup ratio and 95% confidence intervals by run and site.

## Discussion

Access pattern is the first-order variable, but its direction reverses the expectation: ZE's disadvantage is largest when every field is read and shrinks as access becomes more selective—V8 is 15–23 times faster at full parse (phase A), 6–13 times faster under projection (phase B), and the comparison becomes payload-dependent, from 0.05 (V8 faster) to 1.65 (ZE faster) under selective traversal (phase C). This ordering reproduces on both sites, the study's most portable conclusion. At the repository boundary store design dominates: the warmed canonical-bytes path wins by 2.7–2.9 times, but that belongs to caching, canonical bytes, and lazy counting together; the same parser over the file store wins nothing.

At the endpoint the advantage compresses to 1.03–1.15 because middleware, routing, four repository reads, template rendering, and HTTP serialization add work no parser can amortize; whether 1.15 times (about 13% lower latency) justifies binding complexity is a deployment decision. The delivery mechanism plausibly contributes but was not isolated: the on-demand contract turns one parse call into many small boundary crossings, which phase D replaces with a single canonical-bytes count while the endpoint amortizes them over non-parsing work. Transition cost is not inherent [35], residual Wasm cost splits into data-path and guest-computation components [37], and module exchange can be optimized at the ABI level [36]. Native delivery would avoid crossing but sacrifices portability and sandboxing [30], [33].

All results come from Node 26.13.1 with V8 14.6; earlier Node 24/V8 13.6 measurements (about 2.85 times dev and 1.30 times server repository-level) are labeled history and excluded. The full-materialization result runs opposite to native on-demand advantages against eager DOM parsing [2]; here the disadvantage is consistent with binding calls combined with V8's optimized parser on full documents, a combination the protocol does not isolate. Narrowing under projection and crossover under traversal agree with selective-access trade-offs [4], [6], [9]. Limits: one run of 15 paired rounds per cell (two only for dev phase E); phase D measures a repository design and phase E includes non-parsing latency; memory, CPU time, energy, and cold cache are unmeasured; two sites, one workload family, one corpus shape, Windows hosts, and a wasm64-only treatment limit generalization; intervals at 15 rounds are wide, and intervals containing 1 mean not distinguishable, never equality.

# CONCLUSION

This study located where an on-demand JSON parser can beat V8 on a real Node.js server: the answer is boundary-resolved. V8 is 15–23 times faster under full materialization (speedup ratios of 0.04–0.07) and 6–13 times faster under partial projection (speedup ratios of 0.08–0.16); selective traversal is payload-dependent (speedup ratios of 0.05–1.65). At the repository boundary the warmed canonical-bytes path is 2.88 times faster (dev) and 2.67 times faster (server) for ZE, while the file store shows no advantage. At the HTTP endpoint the advantage is not distinguishable on the dev device (1.05 and 1.03) and modest on the server (1.15). On-demand parsing through WebAssembly is therefore most valuable where store design lets lazy counting replace re-parsing and selective traversal touches few fields of a large document; endpoint expectations should come from endpoint measurements. Future work covers cold-path repository measurement, memory and CPU-time accounting, a native comparator, additional endpoints and payload shapes, and repeated runs.

%%SUPP|Declaration of Generative AI and AI-assisted Technologies|During the preparation of this manuscript, the author used an AI coding agent (the OpenCode harness with the GLM model) for drafting assistance, for generating figures from archived data, and for writing deterministic scripts (data ledger, chart generation, and document assembly). All statistics were recomputed from checksum-verified raw exhibits by deterministic pipelines; the author reviewed and verified every reported number against the archived exhibits, edited the manuscript, and takes full responsibility for its content. No AI tool was used to collect or generate measurement data, and no AI tool is an author of this manuscript.
%%SUPP|Author Contributions|Rafi Indra Pramudhito Zuhayr: Conceptualization, Methodology, Software, Validation, Formal analysis, Investigation, Data curation, Writing – original draft, Writing – review & editing, Visualization. The author conceived the study, designed and executed the measurement campaign, implemented the parser configuration and harnesses, analyzed the data, and wrote the manuscript.
%%SUPP|Data and Supplementary Materials|The parser (https://github.com/zuudevs/ze_json) and workload (https://github.com/zuudevs/saq-report) repositories are public. Measurement records, raw exhibits, corpus manifests, chart data, and the evidence ledger underlying every number in this article are archived with SHA-256 provenance and are available from the corresponding author and the project repository.
%%SUPP|Funding and Acknowledgment|This research received no specific grant from any funding agency in the public, commercial, or not-for-profit sectors.
%%SUPP|Conflict of Interest|The authors declare no conflict of interest.

# REFERENCE

[1] M.-A. Baazizi, D. Colazzo, G. Ghelli, C. Sartiani, and S. Scherzinger, "Classical and modern JSON Schema: A tutorial," ACM Computing Surveys, vol. 59, no. 2, pp. 1–35, 2026, doi: 10.1145/3859866.
[2] J. Keiser and D. Lemire, "On-demand JSON: A better way to parse documents?," Software: Practice and Experience, vol. 54, no. 6, pp. 1074–1086, 2024, doi: 10.1002/spe.3313.
[3] D. Lemire, "Scanning HTML at tens of gigabytes per second on ARM processors," Software: Practice and Experience, vol. 55, no. 7, pp. 1256–1265, 2025, doi: 10.1002/spe.3420.
[4] Y. Li, J. Lu, and B. Chandramouli, "Selection pushdown in column stores using bit manipulation instructions," Proceedings of the ACM on Management of Data, vol. 1, no. 2, pp. 1–26, 2023, doi: 10.1145/3589323.
[5] C. Yan, Y. Lin, and Y. He, "Predicate pushdown for data science pipelines," Proceedings of the ACM on Management of Data, vol. 1, no. 2, pp. 1–28, 2023, doi: 10.1145/3589281.
[6] L. Jiang and Z. Zhao, "JSONSki: Streaming semi-structured data with bit-parallel fast-forwarding," in Proc. 27th ACM International Conference on Architectural Support for Programming Languages and Operating Systems (ASPLOS), 2022, pp. 200–211, doi: 10.1145/3503222.3507719.
[7] H. Gavriilidis, F. Henze, E. Tzirita Zacharatou, and V. Markl, "SheetReader: Efficient specialized spreadsheet parsing," Information Systems, vol. 115, art. no. 102183, 2023, doi: 10.1016/j.is.2023.102183.
[8] J. Zhang, Z. Shen, S. Yang, L. Meng, C. Xiao, W. Jia, Y. Li, Q. Sun, W. Zhang, and X. Lin, "High-ratio compression for machine-generated data," Proceedings of the ACM on Management of Data, vol. 1, no. 4, pp. 1–27, 2023, doi: 10.1145/3626732.
[9] F. Schiavio, D. Bonetta, and W. Binder, "DynQ: A dynamic query engine with query-reuse capabilities embedded in a polyglot runtime," The VLDB Journal, vol. 32, no. 5, pp. 1111–1135, 2023, doi: 10.1007/s00778-023-00784-2.
[10] A. Rey, M. Rieger, and T. Neumann, "Nested Parquet is flat, why not use it? How to scan nested data with on-the-fly key generation and joins," Proceedings of the ACM on Management of Data, vol. 3, no. 3, pp. 1–24, 2025, doi: 10.1145/3725329.
[11] S. Talluri, G. W. Di Donato, L. Danelutti, K. R. Vlaswinkel, M. Arnaboldi, A. Delamare, M. D. Santambrogio, and D. Bonetta, "GpJSON: High-performance JSON data processing on GPUs," Proceedings of the VLDB Endowment, vol. 18, no. 9, pp. 3216–3229, 2025, doi: 10.14778/3746405.3746439.
[12] M. Gienieczko, F. Murlak, and C. Paperman, "Supporting descendants in SIMD-accelerated JSONPath," in Proc. 28th ACM International Conference on Architectural Support for Programming Languages and Operating Systems, Volume 4 (ASPLOS), 2023, pp. 338–361, doi: 10.1145/3623278.3624754.
[13] A. Le Glaunec, A. W. Li, and K. Mamouras, "Streaming validation of JSON documents against schemas," Proceedings of the VLDB Endowment, vol. 19, no. 3, pp. 509–522, 2025, doi: 10.14778/3778092.3778109.
[14] Q. Guo, C. Zhang, S. Zhang, and J. Lu, "Multi-model query languages: Taming the variety of big data," Distributed and Parallel Databases, vol. 42, no. 1, pp. 31–71, 2024, doi: 10.1007/s10619-023-07433-1.
[15] T. Llano-Rios, M. Khalefa, and A. Badia, "A JSON document algebra for query optimization," Information Systems, vol. 132, art. no. 102537, 2025, doi: 10.1016/j.is.2025.102537.
[16] A. J. Langerak, F. Frasincar, and J. Klinkhamer, "JAL: An algebra for JSON query optimization," World Wide Web, vol. 28, no. 3, art. no. 28, 2025, doi: 10.1007/s11280-025-01336-0.
[17] T. Chen, X. Guan, S. Shuai, C. Huang, and M. Aibin, "Lite2: A schemaless zero-copy serialization format," Computers, vol. 13, no. 4, art. no. 89, 2024, doi: 10.3390/computers13040089.
[18] W. Li, Z. Yang, L. Deng, Z. Cheng, W. Wen, and Y. He, "Accelerating columnar storage based on asynchronous skipping strategy," Big Data Research, vol. 31, art. no. 100352, 2023, doi: 10.1016/j.bdr.2022.100352.
[19] O. Rodriguez, F. Ulliana, and M.-L. Mugnier, "Scalable reasoning on document stores via instance-aware query rewriting," Proceedings of the VLDB Endowment, vol. 16, no. 11, pp. 2699–2713, 2023, doi: 10.14778/3611479.3611481.
[20] M. Saeedan, A. Eldawy, and Z. Zhao, "dsJSON: A distributed SQL JSON processor," Proceedings of the ACM on Management of Data, vol. 1, no. 1, pp. 1–25, 2023, doi: 10.1145/3588957.
[21] N. Mushtak and D. Lemire, "Fast number parsing without fallback," Software: Practice and Experience, vol. 53, no. 7, pp. 1467–1471, 2023, doi: 10.1002/spe.3198.
[22] J. Champagne Gareau and D. Lemire, "Converting an integer to a decimal string in under two nanoseconds," Software: Practice and Experience, vol. 56, no. 8, pp. 963–977, 2026, doi: 10.1002/spe.70079.
[23] Y. Nizipli and D. Lemire, "Parsing millions of URLs per second," Software: Practice and Experience, vol. 54, no. 5, pp. 744–758, 2024, doi: 10.1002/spe.3296.
[24] J. Koekkoek and D. Lemire, "Parsing millions of DNS records per second," Software: Practice and Experience, vol. 55, no. 4, pp. 778–788, 2025, doi: 10.1002/spe.3396.
[25] R. Clausecker and D. Lemire, "Transcoding unicode characters with AVX-512 instructions," Software: Practice and Experience, vol. 53, no. 12, pp. 2430–2462, 2023, doi: 10.1002/spe.3261.
[26] D. Lemire and W. Muła, "Transcoding billions of Unicode characters per second with SIMD instructions," Software: Practice and Experience, vol. 52, no. 2, pp. 555–575, 2022, doi: 10.1002/spe.3036.
[27] J. Champagne Gareau and D. Lemire, "Converting binary floating-point numbers to shortest decimal strings: An experimental review," Software: Practice and Experience, vol. 56, no. 4, pp. 462–478, 2026, doi: 10.1002/spe.70056.
[28] R. Clausecker and D. Lemire, "Fixing ill-formed UTF-16 strings with SIMD instructions," Software: Practice and Experience, vol. 56, no. 12, pp. 1498–1509, 2026, doi: 10.1002/spe.70105.
[29] D. Lemire, "Fast forgiving Base64 decoding with SIMD instructions," ACM Transactions on Architecture and Code Optimization, vol. 24, no. 1, pp. 1–23, 2026, doi: 10.1145/3859286.
[30] M. Liu, H. Shen, Y. Zhang, H. Mei, and Y. Ma, "WebAssembly for container runtime: Are we there yet?," ACM Transactions on Software Engineering and Methodology, vol. 34, no. 6, pp. 1–22, 2025, doi: 10.1145/3712197.
[31] V. Kjorveziroski and S. Filiposka, "WebAssembly as an enabler for next generation serverless computing," Journal of Grid Computing, vol. 21, no. 3, art. no. 34, 2023, doi: 10.1007/s10723-023-09669-8.
[32] M. Thalakottur, M. Bernstein, D. Lehmann, M. Pradel, and F. Tip, "An empirical study of WebAssembly usage in Node.js," in Proc. 2026 IEEE/ACM 48th International Conference on Software Engineering (ICSE), 2026, pp. 1482–1493, doi: 10.1145/3744916.3764533.
[33] Y. Zhang, M. Liu, H. Wang, Y. Ma, G. Huang, and X. Liu, "Research on WebAssembly runtimes: A survey," ACM Transactions on Software Engineering and Methodology, vol. 34, no. 8, pp. 1–47, 2025, doi: 10.1145/3714465.
[34] K. Moron and S. Wallentowitz, "Benchmarking WebAssembly for embedded systems," ACM Transactions on Architecture and Code Optimization, vol. 22, no. 3, pp. 1–21, 2025, doi: 10.1145/3736169.
[35] M. Kolosick, S. Narayan, E. Johnson, C. Watt, M. LeMay, D. Garg, R. Jhala, and D. Stefan, "Isolation without taxation: Near-zero-cost transitions for WebAssembly and SFI," Proceedings of the ACM on Programming Languages, vol. 6, no. POPL, pp. 1–30, 2022, doi: 10.1145/3498688.
[36] L. Silva, J. Metrôlho, and F. Ribeiro, "Efficient data exchange between WebAssembly modules," Future Internet, vol. 16, no. 9, art. no. 341, 2024, doi: 10.3390/fi16090341.
[37] H. Kim and J. Kim, "ePipe: Decomposing the WebAssembly streaming I/O tax into data-path and guest-computation costs," IEEE Access, vol. 14, pp. 143952–143969, 2026, doi: 10.1109/ACCESS.2026.3732375.
[38] S. Henning and W. Hasselbring, "A configurable method for benchmarking scalability of cloud-native applications," Empirical Software Engineering, vol. 27, no. 6, art. no. 143, 2022, doi: 10.1007/s10664-022-10162-1.
[39] S. Eismann, D. E. Costa, L. Liao, C.-P. Bezemer, W. Shang, A. van Hoorn, and S. Kounev, "A case study on the stability of performance tests for serverless applications," Journal of Systems and Software, vol. 189, art. no. 111294, 2022, doi: 10.1016/j.jss.2022.111294.
[40] J. Dorn, S. Apel, and N. Siegmund, "Mastering uncertainty in performance estimations of configurable software systems," Empirical Software Engineering, vol. 28, no. 2, art. no. 33, 2023, doi: 10.1007/s10664-022-10250-2.
[41] L. Eeckhout, "Establishing confidence in average metrics," IEEE Computer Architecture Letters, vol. 25, no. 2, pp. 363–366, 2026, doi: 10.1109/LCA.2026.3730505.
[42] H. Schulz-Kümpel, S. F. Fischer, R. Hornung, A.-L. Boulesteix, T. Nagler, and B. Bischl, "Constructing confidence intervals for 'the' generalization error — a comprehensive benchmark study," Journal of Data-centric Machine Learning Research, vol. 2, art. no. 6, pp. 1–73, 2025, URL: https://openreview.net/forum?id=x7kCj9OU2c.
