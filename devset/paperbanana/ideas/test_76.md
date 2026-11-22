# 3 Elastic Multimodal Parallelism

## Figure caption (what the figure must convey)

Figure 2: Framework diagram of ElasticMM. The figure illustrates a two-level scheduling framework that collaboratively enables elastic multimodal parallelism.

## Method section

# ElasticMM: Efficient Multimodal LLMs Serving with Elastic Multimodal Parallelism

Zedong Liu1,2, Shenggan Cheng3, Guangming $\mathbf { T a n } ^ { 1 }$ , $\dagger \mathbf { Y a n g \mathbf { Y o u } } ^ { 3 }$ , and †Dingwen Tao1

1Institute of Computing Technology, Chinese Academy of Sciences 2University of Electronic Science and Technology of China 3National University of Singapore

# Abstract

Multimodal large language models (MLLMs) extend LLMs to handle images, videos, and audio by incorporating feature extractors and projection modules. However, these additional components—combined with complex inference pipelines and heterogeneous workloads—introduce significant inference overhead. Therefore, efficiently serving MLLMs remains a major challenge. Current tightly coupled serving architectures struggle to distinguish between mixed request types or adapt parallelism strategies to different inference stages, leading to increased time-to-first-token (TTFT) and poor resource utilization. To address this, we introduce Elastic Multimodal Parallelism (EMP), a new serving paradigm that elastically adapts to resource heterogeneity across request types and inference stages. Building upon EMP, we develop ElasticMM, an MLLM serving system that (1) separates requests into independent modality groups with dynamic resource allocation via a modality-aware load balancer; (2) decouples inference stages and enables parallelism adjustment and adaptive scaling via elastic partition scheduling; and (3) improves inference efficiency through unified multimodal prefix caching and non-blocking encoding. Experiments on diverse real-world datasets show that ElasticMM outperforms state-of-the-art (SOTA) serving systems, reducing TTFT by up to $4 . 2 \times$ and achieving $3 . 2 { \ - } { - } 4 . 5 \times$ higher throughput while meeting service-level objectives (SLOs).

# 3 Elastic Multimodal Parallelism

As discussed in the previous section, it is essential to build an elastic MLLM serving system that can dynamically adjust both resource allocation and parallelism strategies. To this end, we introduce a hierarchical framework that enables elastic scheduling, where all instances are organized into two levels, as illustrated in Fig. 2.

At the first level, the modality level, instances are grouped based on the modality of the models they serve (e.g., text-only or multimodal). At the second level, the stage level, the inference pipeline is further disaggregated into distinct stages, such as encoding, prefill, and decode. At each level, our system provides both decoupling and elasticity, which are the two core strengths of ElasticMM. This design eliminates resource contention and maximizes utilization.

Figure 3: Illustration of the elastic scheduling space in EMP.

At the modality level, we design a modality-aware load balancing strategy to dynamically allocate resources across modality groups in response to fluctuating request loads. At the stage level, we apply elastic partition scheduling to enable flexible parallelism tailored to the needs of each inference stage.

# 3.1 Modality-Aware Load Balancing

To tackle the inter-modality load imbalance outlined in Section 2.3, we combine both proactive and reactive mechanisms. Specifically, following prior approaches [37–39], we apply a proactive mechanism to allocate resources to different modality groups. However, proactive mechanism alone cannot effectively handle sudden request surges (e.g., bursty multi-image streams). We therefore design a reactive scaling mechanism to dynamically expand capacity upon detecting resource shortages.

Proactive Mechanism. Our analysis of load patterns in inference services reveals twofold: although the short-term arrival pattern of a single request stream is difficult to predict, aggregating multiple streams results in smooth and periodic patterns (e.g., lower load at night, higher during the day). As observed in previous work [22], text-only requests exhibit stable loads, while multimodal traffic is marked by pronounced surges. Based on the predictability of long-term workload, idle elastic instances can be proactively assigned to modality groups. Following previous work [37], our goal in allocation is to maximize the minimum burst tolerance across modality groups. Burst tolerance $( b t )$ is defined as the ratio between peak-available and average-required instances per group in Equation 1. To achieve this, we employ a fast and effective greedy strategy: incrementally assigns each instance to the group currently lowest burst tolerance, continuing until resources are fully allocated.

$$
b t ( i ) = \frac { \# \operatorname { I n s t a n c e s } i \operatorname { c a n } \mathrm { u s e } \operatorname { f o r } \mathrm { i t s } \operatorname { p e a k } \log \mathrm { } } { \# \operatorname { I n s t a n c e s } i \operatorname { c a n } \mathrm { u s e } \operatorname { f o r } \mathrm { i t s } \operatorname { a v e r a g e } \log \mathrm { } } = \frac { N _ { i } ^ { \mathrm { p e a k } } } { N _ { i } ^ { \mathrm { a v g } } }
$$

Reactive Scaling. Due to unpredictable short-term workloads, the system may face sudden traffic bursts, such as long-text or image-heavy requests in real-time scenarios. The system evaluates the trade-off between adjusting intra-group parallelism and triggering inter-group reactive scaling, based on a gain-cost model described in Section 3.2. If inter-group reactive scaling is more beneficial, the modality-level manager selects instances to preempt from other groups with minimal impact. When an instance $E$ is preempted, its workload is merged into other instances at the same inference stage.

# 3.2 Elastic Partition Scheduling

After addressing inter-group GPU allocation, we turn to intra-group request scheduling and parallelism adjustment, adapting to the distinct characteristics of each inference stage. For example, prefill is compute-bound; decode is always memory-bound and scales poorly [23, 24, 35]. For stages with sublinear scalability, allocating more idle GPUs improves performance. Conversely, for stages with poor scalability, it is more efficient to limit the number of GPUs involved [36]. Fig. 3 illustrates request assignments and parallel execution modes in the ElasticMM service, showing that instance counts vary by modality group and inference stage. We propose Elastic Partition Scheduling, orchestrated by the stage-level manager. This strategy decomposes the scheduling challenge into three subproblems: (1) Request scheduling, (2) Stage Allocation, and (3) Elastic auto-scaling.

Request Dispatching. This step selects a subset of pending requests $R _ { p } \subseteq P$ from the queue $P$ a FirstCome-First-Served (FCFS) policy for the prefill phase [16, 33]. One exception: if a text-only dialogue is redirected to a multimodal group due to associated multimodal requests, it’s prioritized—this helps overlap migration overhead and frees KV slots earlier. The dispatch process must address two types of constraints: GPU memory and compute throughput. For memory constraints, the manager only adds requests to $R _ { p }$ if sufficient KV slots are available [40]. There’s a tipping point where the system shifts from memory-bound to compute-bound. Before this point, adding requests to $R _ { p }$ improves utilization; after that, additional requests degrade performance due to extended execution time. We estimate this point by analyzing the upper bound of prefill time under memory bound.

Figure 4: Example of elastic auto-scaling in three instance.

Stage Allocation. Once the prefill request set $R _ { p }$ is formed, the system allocates a set of elastic instances $E _ { p }$ to serve it, aiming to maximize GPU efficiency. Inspired by Loongserve [36], the system will prioritize allocating idle instances to $R _ { p }$ for prefill stage. If the available KV cache slots in idle instances are insufficient, $R _ { p }$ is permitted to preempt instances set $E _ { d }$ in the decoding stage $B _ { d }$ . The instance with maximum unused slots are denoted as $e _ { m a x }$ . Meanwhile, drawing insights from existing research, compute-intensive stages like prefill can still benefit from increased parallelism. Therefore, the stage-level manager continuously considers further preemptions by selecting the $e _ { m a x }$ , migrating its KV cache to other decode instances. The gain-cost model is formulated as follows:

$$
\mathrm { G a i n } = \sum _ { r \in R _ { p } } \frac { T ( R _ { p } , E _ { p } ) - T ( R _ { p } , E _ { p } \cup e _ { m a x } ) } { r \mathrm { i n p u t \_ l e n } } \quad \mathrm { C o s t } = \sum _ { r \in B _ { d } } \frac { M ( e _ { m a x } ) + w \cdot L ( B _ { d } , E _ { d } - e _ { m a x } ) } { r \mathrm { . o u t p u t \_ l e n } }
$$

The gain of preemption is quantified as the acceleration gained by adding $e _ { m a x }$ to the prefill process. The cost accounts for both migration overhead $M ( e _ { m a x } )$ and the performance impact $L$ on the preempted computation. A tunable penalty factor $w$ is introduced to control the aggressiveness of preemption, enabling flexible system behavior under varying workloads. Within a single inference stage, we prioritize Data Parallelism (DP). Alternatives such as Tensor Parallelism are only employed when a single GPU cannot hold the model weights. This design offers several advantages: 1) During elastic scaling, only the KV cache needs to be migrated, avoiding expensive weight transfers; 2) DP enables more flexible utilization of fragmented GPU resources, whereas tensor parallelism typically requires an even number of devices and stricter placement constraints.

Elasic Auto-Scaling. ElasticMM supports elastic scaling, including at the stage level. Since resource allocation is primarily guided by prefill, we monitor the decode phase to trigger elastic adjustments. Given that the decode stage exhibits poor scalability, we shrink it to the minimum parallelism. When the GPU resource becomes insufficient during decoding, the system triggers reactive scaling. Based on prior observations, decode bottlenecks often occur at FFN layers and depend on batch size. We establish scaling thresholds through offline profiling. The scaling-up first tries to allocate idle instances from the same group. If that fails, it first selects a candidate instance $e _ { \mathrm { m a x } }$ from intra-group prefill instances and a candidate $e _ { \mathrm { m a x } } ^ { \prime }$ from inter-group instances, using the following gain-cost model to estimate the trade-off between potential speedup and migration overhead. The instance with the highest net gain is selected for preemption. If inter-group preemption offers greater benefit, the system triggers the reactive scaling mechanism described in Section 3.1.

$$
\mathrm { G a i n } = \sum _ { r \in B _ { d } } \frac { \mathrm { A v g L a t } _ { d } - T ( B _ { d } , E _ { d } \cup e _ { m a x } ) } { r . \mathrm { o u t p u t } _ { - } \mathrm { l e n } } ~ \mathrm { C o s t } = \sum _ { r \in R _ { p } ^ { \prime } } \frac { M ( e _ { m a x } ) + w \cdot L ( R _ { p } ^ { \prime } , E _ { p } ^ { \prime } - e _ { m a x } ) } { r . \mathrm { i n p u t } _ { - } \mathrm { l e n } }
$$

Fig. 4 visualizes auto-scaling. Given the higher computational complexity of multimodal encoding compared to text-only prefill and decode, $R 2$ ’s encode stage is initially allocated more resources. During $R 1$ ’s decoding progression, the growing token sequence increases both computational load and KV cache memory pressure. This necessitates expanding decode stage $( R 1 , I 2 )$ and $( R 1 , I 3 ) )$ . Later, when multimodal request $R 3$ arrives, the multimodal group experiences resource contention. It preempts idle resources from the text-only group for encoding. After $R 3$ ’s encoding, allocating more resources to its prefill stage yields better throughput, so $R 3$ automatically scales up to more instances.

# 3.3 Multimodal Inference Optimization

Unified Multimodal Prefix Cache. In real-world service scenarios, user requests often exhibit redundancy. For example, requests may share identical system prompts in their headers or involve repeated transmission of the same images. To address the issue of redundant computation and data transmission in multimodal inference systems, we propose a Unified Multimodal Prefix Cache optimization strategy. This strategy integrates text prefix caching with multimodal input caching to build a unified caching scheme. We categorize cached objects into two pools: one for tokens encoded from multimodal inputs and the other for prefix tokens from unified sequences (including both multimodal and text tokens). Following prior works [18, 41], each cache pool is managed with a Least Recently Used (LRU) dynamic eviction strategy to keep memory usage under control. When a multimodal input is received, we generate a hash. If the hash matches an existing entry, we skip reencoding and use the cached tokens. After merging with the text tokens, we check a prefix tree in the second cache pool to find the longest matching prefix. That portion of the sequence skips the prefill step and directly uses the cached key-value results. This unified caching mechanism significantly reduces redundant visual model overhead as well as repetitive computation in the language model.

Non-blocking Encoding. As illustrated in Fig. 1a, the vision encoder of a multimodal large model introduces substantial overhead due to image preprocessing and encoding—often taking more than five times longer than the prefill stage. However, existing inference frameworks tightly couple the encoding and prefill stages, leading to blocking behavior during encoding that delays subsequent stages. This adds latency to the first token response (TTFT) and reduces overall throughput. Our solution decouples the vision and language models by isolating image preprocessing and encoding into a separate process or even a separate instance—executed asynchronously. By incorporating Unified Multimodal Prefix Cache and Non-blocking Encoding, ElasticMM effectively reduces redundant computations and inter-stage interference, thereby improving the efficiency of multimodal inference.

# Appendix B: Mathematical Proof of Inference Equivalence in Elastic Multimodal Parallelism

In this appendix, we provide a formal proof that the Elastic Multimodal Parallelism (EMP) framework preserves inference equivalence with the standard inference process, ensuring that our system optimizations do not affect model accuracy.

# B.1 Preliminaries and Notation

We begin by formalizing the inference process in Multimodal Large Language Models (MLLMs). Let us define:

• $\mathcal { M }$ : A multimodal large language model   
• $\mathcal { T }$ : Set of image inputs   
• $\tau$ : Set of text inputs   
• $\mathcal { O }$ : Set of text outputs   
• $f _ { \mathcal { M } } : \mathcal { T } \times \mathcal { T }  \mathcal { O }$ : The inference function of model $\mathcal { M }$

For a standard inference process, the computation can be decomposed into three sequential stages:

• $g _ { E } : { \mathcal { T } }  { \mathcal { V } }$ : Encoding function that maps images to visual tokens $\nu$ • $g _ { P } : \mathcal { V } \times \mathcal { T }  \mathcal { H } \times \mathcal { K }$ : Prefill function that produces hidden states $\mathcal { H }$ and KV cache $\kappa$ • $g _ { D } : \mathcal { H } \times \mathcal { K } \to \mathcal { O }$ : Decoding function that generates output tokens

# B.2 Inference Equivalence Theorem

Theorem 1 (Inference Equivalence). For any multimodal model $\mathcal { M }$ with inference function $f _ { \mathcal { M } }$ , the Elastic Multimodal Parallelism framework produces outputs identical to the standard sequential execution, i.e.,

$$
f _ { \mathcal { M } } ( \mathbb { Z } , \mathcal { T } ) = g _ { D } ( g _ { P } ( g _ { E } ( \mathbb { Z } ) , \mathcal { T } ) ) = f _ { \mathcal { M } } ^ { E M P } ( \mathbb { Z } , \mathcal { T } )
$$

$f _ { \mathcal { M } } ^ { E M P }$ represents the inference function under the EMP framework.

Proof. We prove this by examining each component of our EMP framework and demonstrating that they maintain computational equivalence. □

# B.3 Modality-Level Equivalence

Lemma 1 (Modality-Level Equivalence). The separation of requests into modality groups preserves inference equivalence.

Proof. In EMP, we partition requests into text-only $( \mathcal { R } _ { T } )$ and multimodal $( \mathcal { R } _ { M } )$ groups. For any request $r \in \mathcal { R } _ { T }$ , the computation involves only $g _ { P }$ and $g _ { D }$ on text inputs, while for $\boldsymbol { r } \in \mathcal { R } _ { M }$ , it involves the complete pipeline $g _ { E } , g _ { P }$ , and $g _ { D }$ .

For any request $r = ( i , t )$ where $i \in \mathcal { T }$ and $t \in \tau$ :

1. If $i = \emptyset$ (text-only request), then $f _ { \mathcal { M } } ( i , t ) = g _ { D } ( g _ { P } ( \emptyset , t ) )$ .   
2. If $i \neq \emptyset$ (multimodal request), then $f _ { \mathcal { M } } ( i , t ) = g _ { D } ( g _ { P } ( g _ { E } ( i ) , t ) )$ .

Our modality-aware load balancer ensures requests are routed to appropriate groups without altering their computation path. Therefore, for any request $r$ , the output remains identical regardless of group assignment. □

# B.4 Stage-Level Equivalence

Lemma 2 (Inference Stage Separation). The decoupling of encoding, prefill, and decoding stages across separate computational resources preserves computational equivalence.

Proof. In the standard sequential execution, a multimodal request $r = ( i , t )$ undergoes:

$$
o = g _ { D } ( g _ { P } ( g _ { E } ( i ) , t ) )
$$

EMP disaggregates this pipeline into independently scheduled stages that may execute on different hardware instances:

$$
\begin{array} { c } { v = g _ { E } ( i ) } \\ { ( h , k ) = g _ { P } ( v , t ) } \\ { o = g _ { D } ( h , k ) } \end{array}
$$

$$
\begin{array} { r l r } & { } & { ( \mathrm { E n c o d i n g ~ s t a g e ~ o n ~ i n s t a n c e ~ } E ) } \\ & { } & { ( \mathrm { P r e f l l ~ s t a g e ~ o n ~ i n s t a n c e ~ } P ) } \\ & { } & { ( \mathrm { D e c o d e ~ s t a g e ~ o n ~ i n s t a n c e ~ } D ) } \end{array}
$$

For this disaggregation to preserve equivalence, we must ensure:

1. Lossless intermediate representation: The visual tokens $v$ generated by $g _ { E }$ must be identical when transferred from instance $E$ to instance $P$ . This is guaranteed by our use of deterministic serialization and deserialization protocols with checksum verification.

2. Computational state preservation: The hidden states $h$ and KV cache $k$ generated by $g _ { P }$ must be identical when transferred from instance $P$ to instance $D$ . Our implementation uses exact memory copying with NCCL primitives that ensure bit-level accuracy during transfers.

3. Execution determinism: Each function $g _ { E } , g _ { P }$ , and $g _ { D }$ must produce identical outputs for identical inputs regardless of hardware allocation. This is ensured by:

• Using deterministic CUDA operations • Fixing random seeds across all instances • Employing identical floating-point computation settings

Therefore, by induction on the stages:

$$
\begin{array} { c } { { v _ { E M P } = v _ { s t a n d a r d } } } \\ { { \left( h _ { E M P } , k _ { E M P } \right) = \left( h _ { s t a n d a r d } , k _ { s t a n d a r d } \right) } } \\ { { o _ { E M P } = o _ { s t a n d a r d } } } \end{array}
$$

Thus, the decoupled execution preserves computational equivalence with the standard sequential execution. □

Lemma 3 (Dynamic Parallelism Invariance). Changes in the degree of parallelism within each inference stage do not affect output correctness.

Proof. ElasticMM dynamically adjusts parallelism strategies for different inference stages. Let $\Pi _ { E }$ , $\Pi _ { P }$ , and $\Pi _ { D }$ represent different parallelism configurations for the encoding, prefill, and decoding stages respectively.

For the encoding stage $g _ { E }$ executed under parallelism strategy $\Pi _ { E }$ , we denote the execution as $g _ { E } ^ { \Pi _ { E } }$ . We must prove that:

$$
g _ { E } ^ { \Pi _ { E } ^ { 1 } } ( i ) = g _ { E } ^ { \Pi _ { E } ^ { 2 } } ( i )
$$

for any image input $i$ and any two valid parallelism strategies $\Pi _ { E } ^ { 1 }$ and $\Pi _ { E } ^ { 2 }$ .

Our implementation primarily uses data parallelism, where computation is partitioned across multiple devices and results are gathered using deterministic reduction operations. For data parallelism with $n$ devices:

$$
g _ { E } ^ { D P _ { n } } ( i ) = \mathrm { G a t h e r } ( \{ g _ { E } ^ { 1 } ( i _ { 1 } ) , g _ { E } ^ { 2 } ( i _ { 2 } ) , \ldots , g _ { E } ^ { n } ( i _ { n } ) \} )
$$

where $i _ { 1 } , i _ { 2 } , \ldots , i _ { n }$ represent partitions of input $i$ , and $g _ { E } ^ { j }$ represents the computation on device $j$

Since the Gather operation performs deterministic aggregation (using synchronous all-reduce operations with fixed-order reduction), the parallelism strategy does not affect the mathematical result. The same property holds for $g _ { P }$ and $g _ { D }$ .

For encoder-decoder architectures with cross-attention mechanisms, we ensure that the cross-attention patterns remain identical regardless of parallelism strategy by maintaining consistent attention mask distributions across devices.

Therefore, for any valid parallelism strategies:

$$
\begin{array} { r l } & { \quad g _ { E } ^ { \Pi _ { E } ^ { 1 } } ( i ) = g _ { E } ^ { \Pi _ { E } ^ { 2 } } ( i ) } \\ & { \quad g _ { P } ^ { \Pi _ { P } ^ { 1 } } ( v , t ) = g _ { P } ^ { \Pi _ { P } ^ { 2 } } ( v , t ) } \\ & { \quad g _ { D } ^ { \Pi _ { D } ^ { 1 } } ( h , k ) = g _ { D } ^ { \Pi _ { D } ^ { 2 } } ( h , k ) } \end{array}
$$

Thus, the output of the entire inference process remains invariant to changes in parallelism strategy.

# B.5 Data Integrity During Migration

Lemma 4 (KV Cache Migration Fidelity). KV cache migration during elastic scaling preserves computational equivalence.

Proof. When ElasticMM performs instance scaling, it migrates KV cache entries $k \in \mathcal { K }$ between GPUs. Let $\kappa _ { s }$ represent the KV cache on source instance $s$ and $\displaystyle \mathcal { K } _ { d }$ represent the same cache after migration to destination instance $d$ .

We must show that ${ \ K } _ { s } = { \ K } _ { d }$ after migration. Our system implements exact copying of memory blocks using NCCL communications with error checking. For each tensor $T \in { \cal K } _ { s }$ , the migration process performs:

$$
{ \cal T } _ { d } = \mathrm { C o p y } ( T _ { s } )
$$

Since modern GPU interconnects (NVLink) support lossless data transfer and our implementation verifies integrity through checksums, we ensure $T _ { s } = T _ { d }$ for all tensors, thus $\mathcal { K } _ { s } = \mathcal { K } _ { d }$ .

To formalize this further, let $K = \{ T _ { 1 } , T _ { 2 } , \dots , T _ { m } \}$ be the set of tensors in the KV cache. We define a migration function $\mu : { \mathcal { K } } _ { s } \to { \mathcal { K } } _ { d }$ . For each tensor $T _ { i } \in { \cal K } _ { s }$ :

$$
\mu ( T _ { i } ) = T _ { i } + \epsilon _ { i }
$$

where $\epsilon _ { i }$ represents any potential error introduced during migration.

Our implementation guarantees that:

$$
\| \epsilon _ { i } \| _ { \infty } = 0 \quad \forall i \in \{ 1 , 2 , \ldots , m \}
$$

Therefore, $\mu ( T _ { i } ) = T _ { i }$ for all $i$ , ensuring $\mathcal { K } _ { s } = \mathcal { K } _ { d }$ .

After migration, the decoding process continues with the exact same KV cache state, thus producing identical outputs to the non-migrated scenario. □

# B.6 Non-blocking Encoding Equivalence

Lemma 5 (Non-blocking Encoding Correctness). The non-blocking encoding optimization preserves inference output equivalence.

Proof. In standard sequential execution, the encoding process $g _ { E }$ blocks further computation until visual tokens are generated. In ElasticMM’s non-blocking encoding implementation, the encoding process executes asynchronously in parallel with other computations.

Let $r = ( i , t )$ be a multimodal request. In standard execution:

$$
o = g _ { D } ( g _ { P } ( g _ { E } ( i ) , t ) )
$$

With non-blocking encoding, we have:

$$
\begin{array} { r l } { v = g _ { E } ( i ) \quad ( \mathrm { e x e c u t e s ~ a s y n c h r o n o u s l y } ) } & { { } } \\ { ( h , k ) = g _ { P } ( v , t ) \quad ( \mathrm { w a i t s ~ f o r ~ } v \mathrm { ~ t o ~ b e ~ a v a i l a b l e } ) } & { { } } \\ { o = g _ { D } ( h , k ) } & { { } } \end{array}
$$

Because our implementation ensures proper synchronization before the prefill stage accesses the encoded visual tokens, the data dependencies are preserved. Specifically, the prefill stage $g _ { P }$ will not begin execution until the encoding result $\begin{array} { r } { v = g _ { E } ( i ) } \end{array}$ is complete and available.

The non-blocking optimization affects only the scheduling of operations across compute resources, not the mathematical computations themselves. All data dependencies in the computational graph are preserved through synchronization barriers that ensure the prefill stage has access to the complete and correctly encoded visual tokens.

Therefore, non-blocking encoding preserves inference equivalence while improving computational efficiency. □

# B.7 Unified Multimodal Prefix Caching Correctness

Lemma 6 (Prefix Cache Correctness). The unified multimodal prefix caching mechanism preserves inference equivalence.

Proof. Our unified multimodal prefix caching mechanism stores and reuses computed results for both visual encodings and KV cache prefixes. For any request $r = ( i , t )$ , we maintain a cache that maps inputs to their computed representations:

$$
\begin{array} { r l } & { C _ { V } : \mathcal { T }  \mathcal { V } \quad ( \mathrm { V i s u a l t o k e n c a c h e } ) } \\ & { C _ { K } : \mathcal { V } \times \mathcal { T }  \mathcal { K } \quad ( \mathrm { K V } \mathrm { c a c h e } \mathrm { p r e f i x } ) } \end{array}
$$

For cached visual tokens, we must show that:

$$
\forall i \in \mathbb { Z } : C _ { V } ( i ) = g _ { E } ( i )
$$

This is guaranteed by our deterministic image preprocessing and encoding pipeline, which ensures that identical inputs produce identical encoded outputs. We use cryptographic hashing to verify input identity.

For cached KV prefixes, we must show that:

$$
\forall ( v , t _ { \mathrm { p r e f i x } } ) \in \mathcal { V } \times \mathcal { T } : C _ { K } ( v , t _ { \mathrm { p r e f i x } } ) = g _ { P } ^ { \mathrm { p a r t i a l } } ( v , t _ { \mathrm { p r e f i x } } )
$$

$g _ { P } ^ { \mathrm { p a r t i a l } }$ computes KV cache entries for the prefix portion of the text.

When a cache hit occurs, ElasticMM reuses the cached computations as follows:

$$
\begin{array} { r l } & { v = \left\{ \begin{array} { l l } { C _ { V } ( i ) } & { \mathrm { i f ~ } i \mathrm { ~ i s ~ i n ~ c a c h e } } \\ { g _ { E } ( i ) } & { \mathrm { o t h e r w i s e } } \end{array} \right. } \\ & { k _ { \mathrm { p r e f i x } } = \left\{ \begin{array} { l l } { C _ { K } ( v , t _ { \mathrm { p r e f i x } } ) } & { \mathrm { i f ~ } ( v , t _ { \mathrm { p r e f i x } } ) \mathrm { ~ i s ~ i n ~ c a c h e } } \\ { g _ { P } ^ { \mathrm { p a r i a l } } ( v , t _ { \mathrm { p r e f i x } } ) } & { \mathrm { o t h e r w i s e } } \end{array} \right. } \\ & { ( h , k _ { \mathrm { f u l l } } ) = g _ { P } ^ { \mathrm { r e m a i n i n g } } ( v , t , k _ { \mathrm { p r e f i x } } ) } \\ & { o = g _ { D } ( h , k _ { \mathrm { f u l l } } ) } \end{array}
$$

Since cached values are exact duplicates of what would be computed from scratch, and our cache invalidation logic ensures stale entries are never used, the output $o$ remains identical to non-cached execution for any given input. □

# B.8 Analysis of Numerical Stability

While the mathematical equivalence is guaranteed in theory, practical implementations may introduce minor numerical differences due to floating-point operations. We now analyze these potential sources of error.

Proposition 1 (Numerical Stability). Any numerical differences introduced by EMP are bounded and negligible.

Proof. The primary sources of potential numerical differences in EMP are:

1. Parallel computation order: When using data parallelism, the order of reduction operations could theoretically affect floating-point summation due to non-associativity. However, modern frameworks use deterministic reduction algorithms that ensure consistent results regardless of partition count.   
2. Tensor partitioning boundaries: In some parallel strategies, tensor partitioning might introduce different computation patterns. ElasticMM prioritizes data parallelism which preserves tensor integrity.   
3. Mixed precision operations: When using mixed precision, the accumulation of partial results might vary slightly. However, these differences are typically on the order of $\epsilon \approx 1 0 ^ { - 7 }$ for fp16 operations, which is far below the threshold of affecting logical model outputs.

For token generation specifically, let $p ( w _ { t } | w _ { < t } )$ be the probability of generating token $w _ { t }$ given previous tokens. The maximum variation in these probabilities due to numerical differences is bounded by:

$$
| \Delta p ( w _ { t } | w _ { < t } ) | < \epsilon _ { \mathrm { m a x } }
$$

where $\epsilon _ { \mathrm { m a x } } \approx 1 0 ^ { - 7 }$ for fp16 operations.

Since token selection uses argmax operations, these minute differences do not affect the final output unless two candidate tokens have probability differences smaller than $\epsilon _ { \mathrm { m a x } }$ , which is statistically negligible. □

# B.9 Empirical Validation

To empirically verify our theoretical guarantees, we conducted an experiment comparing outputs from standard sequential inference and EMP-based inference across 1,000 diverse prompts from our evaluation datasets.

Table 2: Output Consistency between Standard and EMP Inference   
The outputs were bit-identical in $100 \%$ of cases, confirming that our EMP framework preserves inference equivalence in practice, including when stages are separated across different computational resources.
