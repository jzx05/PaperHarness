# 3 Multimodal Causal Discovery

## Figure caption (what the figure must convey)

Figure 1: Illustration of MLLM-CD in lung cancer diagnosis. It first employs contrastive factor discovery with MLLMs to identify potential causal variables and form structured data. Then, a CD algorithm is performed to infer causal structures. To further reduce ambiguities, it leverages MLLM’s world knowledge to generate multimodal counterfactual samples for iterative refinement.

## Method section

# 3 Multimodal Causal Discovery

# 3.1 Problem Definition

We consider a dataset $\mathcal { D } = \{ { \mathbf { X } } _ { 1 } , { \mathbf { X } } _ { 2 } , \cdots , { \mathbf { X } } _ { n } \}$ , where each sample $\mathbf { X } _ { k } \in \mathcal { X }$ comprises observations from multiple modalities. Let $\mathbf { X } _ { k } = ( \mathbf { x } _ { k 1 } , \mathbf { x } _ { k 2 } , \cdot \cdot \cdot , \mathbf { x } _ { k m } )$ , where $\mathbf { x } _ { k j }$ represents the $j$ -th modality (e.g., text, image, video) of the $k$ -th sample. We assume there exists a set of true, unobserved potential factors (i.e., causal variables) $\mathbf { V } ^ { * } = \{ V _ { 1 } ^ { * } , V _ { 2 } ^ { * } , \cdots , V _ { d ^ { \prime } } ^ { * } \}$ that, along with a target variable $Y$ , govern the data generation process. The true causal relationships among $\mathbf { V } ^ { * } \cup \{ Y \}$ are represented by an unknown true causal directed acyclic graph (DAG) $\mathcal { G } ^ { \ast } = \left( \mathbf { V } ^ { \ast } \cup \{ Y \} , \mathbf { E } ^ { \ast } \right)$ . To discover the true causal graph, two main tasks need to be accomplished: (1) identifying potential factors from multimodal unstructured data, and (2) inferring the causal structure among these factors as a causal graph.

Factor Identification. This task involves identifying the relevant set of causal variables $\mathbf { V }$ from multimodal unstructured data $\mathcal { D }$ . Crucially, it also requires annotating the value $v _ { k j }$ for each variable $V _ { j } \in \mathbf { V }$ corresponding to each sample $\mathbf { X } _ { k } \in \mathcal { D }$ . This process essentially transforms the unstructured multimodal data $\mathcal { D } = \{ ( \mathbf { x } _ { k 1 } , \cdot \cdot \cdot , \mathbf { x } _ { k m } ) \} _ { k = 1 } ^ { n }$ into a structured dataset $\mathcal { D } _ { \mathrm { S } } = \{ ( v _ { k 1 } , \cdot \cdot \cdot , v _ { k d } ) \} _ { k = 1 } ^ { n }$ Moving beyond solely unimodal factor discovery [20], this step must consider the multimodal nature of the data, and handle: (1) Intra-modal complexity to extract high-level semantic concepts within each modality (e.g., identifying the lesion in a medical image); (2) Inter-modal dependencies to recognize how concepts span or relate across different modalities (e.g., linking the lesion in medical images to the examination findings in clinical notes).

Causal Structure Discovery. Given the identified variables $\mathbf { V }$ and their annotated values in $\mathcal { D } _ { \mathrm { { S } } }$ , the goal is to infer causal relationships among $\mathbf { V }$ and the target variable $Y$ , forming a causal graph ${ \mathcal { G } } = ( \mathbf { V } \cup \{ Y \} , \mathbf { E } )$ that best explains the statistical dependencies observed in $\mathcal { D } _ { \mathrm { { S } } }$ . However, even with the identified variables, this task remains challenging due to issues like Markov equivalence classes [13], where multiple DAGs encode the same conditional independencies.

Our proposed MLLM-CD framework aims to address the challenges in these tasks by leveraging the advanced understanding and reasoning capabilities of MLLMs. It consists of three key components: (1) a contrastive factor discovery (CFD) module, which probes intra- and inter-modal interactions using contrastive signals, facilitating accurate factor identification; (2) a causal structure discovery module to infer causal structures based on statistical dependencies; and (3) an iterative multimodal counterfactual reasoning (MCR) module to iteratively refine the CD and reduce ambiguities by incorporating both observational data and counterfactual samples generated from the world knowledge of MLLMs. The overall framework is illustrated in Figure 1.

# 3.2 Contrastive Factor Discovery

We propose a CFD module to identify potential causal factors $\mathbf { V } ^ { ( t ) }$ and annotate corresponding values in the $t$ -th round. This module adopts an MLLM, denoted as $\Psi$ , to explore the intra- and inter-modal interactions with contrastive signals, from which it can identify the underlying factors.

Semantic Representation: We begin by obtaining semantically aligned multimodal representations for each sample. As a common practice [74], we utilize pre-trained multimodal foundation models, such as CLIP [75], known for their ability to extract consistent embeddings from heterogeneous modalities. By adopting appropriate foundation models [76–78] as $f _ { i } ( \cdot )$ , we can effectively extract semantic representations for the $k$ -th sample in $i$ -th modality $\mathbf { e } _ { k i } = f _ { i } ( \mathbf { x } _ { k i } )$ .

Intra-modal Contrastive Exploration: To uncover factors embedded within $i$ -th modality, we select the top- $K$ pairs of samples $\mathcal { P } _ { i } = \{ ( \mathbf { x } _ { a i } , \mathbf { x } _ { b i } ) _ { o } \} _ { o = 1 } ^ { K }$ with the maximum distance $d ( a , b ) =$ $1 - \sin ( \mathbf { e } _ { a i } , \mathbf { e } _ { b i } )$ , where $\sin ( \mathbf { e } _ { a i } , \mathbf { e } _ { b i } ) = \mathbf { e } _ { a i } \cdot \mathbf { e } _ { b i } / ( \| \mathbf { e } _ { a i } \| \| \mathbf { e } _ { b i } \| )$ measures cosine similarity, and $\| \cdot \|$ is the Euclidean norm. These samples are then presented to $\Psi$ with a prompt $\mathbf { p } _ { \mathrm { i n t r a } }$ (see Appendix D.2) to analyze the underlying intra-modal interactions and identify the contributing factors.

Inter-modal Contrastive Exploration: To highlight the inter-modal interactions, we construct crossmodal contrastive pairs of samples with the maximum misalignment. We quantify this mismatch using a combined score $s ( a , b ) { \bar { } } = ( 1 - \sin ( \mathbf { e } _ { a i } , \mathbf { e } _ { b j } ) ) + ( | y _ { i } - y _ { j } | )$ that considers both semantic distance in subspace and the difference in their scores of the target variable $Y$ . We present the top- $K$ pairs $\mathcal { P } _ { \mathbf { x } }$ with the highest mismatch scores to the model, along with a prompt $\mathbf { p } _ { \mathrm { i n t e r } }$ (see Appendix D.2) that highlights the potential contradiction across modalities. This encourages reasoning about the expected correspondence across modalities and helps pinpoint specific attributes or concepts where this correspondence breaks down, thereby revealing factors governing inter-modal relationships.

Factor Consolidation and Annotation: The contrastive analyses generate multiple sets of candidate factors, which may contain redundancies or overlap with previously identified factors $\mathbf { V } ^ { ( t - 1 ) }$ . For deduplication, we prompt $\Psi$ with $\mathbf { p } _ { \mathrm { m } }$ to merge similar factors and produce a final factor set $\mathbf { V } ^ { ( t ) }$ . Then, we use the model with prompt $\mathbf { p _ { a } }$ to annotate corresponding values, forming a structured dataset $\mathcal { D } _ { \mathrm { S } } ^ { ( t ) }$ for causal structure discovery. The overall process of the CFD module is summarized as:

$$
\mathbf { V } ^ { ( t ) } : = \Psi \big ( \Psi \big ( \{ \mathcal { P } _ { i } \} _ { i = 1 } ^ { m } , \mathbf { p } _ { \mathrm { i n t r a } } \big ) , \Psi \big ( \mathcal { P } _ { \mathrm { x } } , \mathbf { p } _ { \mathrm { i n t e r } } \big ) , \mathbf { V } ^ { ( t - 1 ) } , \mathbf { p } _ { \mathrm { m } } \big ) , \quad \mathcal { D } _ { \mathrm { S } } ^ { ( t ) } : = \Psi \big ( \mathcal { D } ^ { ( t ) } , \mathbf { V } ^ { ( t ) } , \mathbf { p } _ { \mathrm { a } } \big ) .
$$

# 3.3 Causal Structure Discovery

ith the identified factors $\mathbf { V } ^ { ( t ) }$ and their annotated values in $\mathcal { D } _ { \mathrm { S } } ^ { ( t ) }$ , we adopt a statistical CD method $\mathcal { C }$ (e.g., FCI or PC [31]) to infer the causal structure into a causal graph:

$$
\mathcal { G } ^ { ( t ) } = \mathcal { C } ( \mathcal { D } _ { \mathrm { S } } ^ { ( t ) } , { \bf V } ^ { ( t ) } \cup \{ Y \} ) .
$$

Given the potential presence of unobserved confounders in real-world scenarios, algorithms robust to latent variables, such as FCI algorithm [31] or its variants (e.g., RFCI [79]), are particularly relevant. In this work, we instantiate our framework with the standard FCI algorithm. However, it can be easily adapted with other algorithms [31] for different causal assumptions and data types [80].

While statistical methods provide a principled foundation for structure learning, they rely solely on observational data and thus struggle to address ambiguities [29]. This motivates the need for integrating additional knowledge and reasoning capabilities to refine the discovered structure.

# 3.4 Multimodal Counterfactual Reasoning

The causal graph $\mathcal { G } ^ { ( t ) }$ inferred by statistical methods from the derived datasets $\mathcal { D } _ { \mathrm { S } } ^ { ( t ) }$ often contains ambiguity (e.g., represented by undirected edges in a partial ancestral graph) due to potential limitations of finite and noisy observational data. To alleviate this issue, we introduce the MCR module, which leverages the implicit world knowledge and reasoning capabilities of an MLLM $\Psi$ to refine the causal graph iteratively.

The core idea is to use the MLLM to explore “what if ” scenarios regarding the uncertainty in $\mathcal { G } ^ { ( t ) }$ , thereby generating counterfactuals to support genuine causal relationships. By simulating interventions on specific factors and predicting how other factors are affected and how the sample changes, we generate counterfactual samples that implicitly encode causal assumptions derived from MLLM’s knowledge. Once validated for plausibility and consistency, they are combined with observational data to provide complementary evidence supporting statistical discovery.

Counterfactual Generation: We first identify the uncertain relationships in the inferred graph $\mathcal { G } ^ { ( t ) }$ . This typically includes factors connected with ambiguous endpoints, indicating uncertainty about the direction of causation or the possibility of latent confounders. These factors then become candidates for counterfactual intervention. For an uncertain factor $V _ { a }$ , we prompt $\Psi$ with pMCR to perform counterfactual reasoning based on selected samples $\mathcal { P } ^ { ( t ) } = \{ \mathcal { P } _ { i } ^ { ( t ) } \} _ { i = 1 } ^ { m } \cup \mathcal { P } _ { \mathrm { x } } ^ { ( t ) }$ . The model predicts the counterfactual values $\mathbf v _ { k } ^ { \prime } = [ v _ { k 1 } ^ { \prime } , \cdot \cdot \cdot , v _ { k d } ^ { \prime } ]$ for $\mathbf { X } _ { k } \in \mathcal { P } ^ { ( t ) }$ under the hypothetical scenario

$V _ { a \mathrm { ~ } } =  { v _ { k a } ^ { \prime } }$ . Based on the reasoning results, it generates the corresponding multimodal samples $\mathbf { X } _ { k } ^ { \prime }$ . For instance, it revises the original text $\mathbf { x } _ { k t }$ minimally to reflect the changes in factor values, producing a counterfactual text $\mathbf { x } _ { k t } ^ { \prime }$ . For visual counterfactuals, it generates a brief description of the image modifications and leverages an image generation model $\Phi$ (e.g., Gemini 2.0) to produce $\mathbf { x } _ { k i } ^ { \prime }$ . If no changes are needed, then $\mathbf { x } _ { k i } ^ { \prime } = \mathbf { x } _ { k i }$ . Formally, this process is summarized as:

$$
( \mathbf { X } _ { k } ^ { \prime } , \mathbf { v } _ { k } ^ { \prime } , y _ { k } ^ { \prime } ) : = \Psi ( \mathbf { X } _ { k } , \mathbf { v } _ { k } , V _ { a } = v _ { k a } ^ { \prime } , \mathbf { p } _ { \mathbf { M C R } } ; \Phi ) .
$$

Since MLLMs may suffer from hallucination issues [81], we also need to validate the generated counterfactual samples for plausibility and consistency. We mainly apply the following two checks.

Semantic Plausibility: We ensure the generated counterfactual sample $\mathbf { S } _ { k } ^ { \prime } \ = \ ( \mathbf { X } _ { k } ^ { \prime } , \mathbf { v } _ { k } ^ { \prime } , y _ { k } ^ { \prime } )$ is semantically coherent and not drastically different from the original sample. This is approximated by measuring the similarity between the original and counterfactual embeddings:

$$
I _ { \mathrm { s e m } } ( \mathbf { S } _ { k } ^ { \prime } ) = \mathbb { I } [ \frac { 1 } { m } \sum _ { i = 1 } ^ { m } ( \sin ( \mathbf { e } _ { k i } , \mathbf { e } _ { k i } ^ { \prime } ) ) \geq \tau _ { \mathrm { s e m } } ] ,
$$

where $\mathbb { I } [ \cdot ]$ is the indicator function, and $\tau _ { \mathrm { s e m } }$ is a threshold.

Causal Consistency: This check verifies if the changes in factor values from $\mathbf { v } _ { k }$ to $\mathbf { v } _ { k } ^ { \prime }$ are consistent with the causal structure implied by $\mathcal { G } ^ { ( t ) }$ . A key principle is that an intervention on $V _ { a }$ should ideally not cause changes in its causal non-descendants, assuming no confounding paths are activated in unexpected ways by the MLLM’s reasoning. To assess this, we first identify the set of nondescendants of the intervened variable $V _ { a }$ in $\mathcal { G } ^ { ( t ) }$ , denoted as $\mathrm { N o n D e s c } ( V _ { a } , \mathcal { G } ^ { ( t ) } )$ . Then, we calculate the proportion of non-descendant nodes that exhibit a significant change. Let $\Delta \dot { v } _ { k j } = | v _ { k j } ^ { \prime } - v _ { k j } |$ for $V _ { j } \in \operatorname { N o n D e s c } ( V _ { a } , \mathcal { G } ^ { ( t ) } )$ , we have

$$
R _ { \mathrm { i n d e p } } ( \mathbf { S } _ { k } ^ { \prime } , V _ { a } , \mathcal { G } ^ { ( t ) } ) = \frac { \Sigma _ { V _ { j } \in \mathrm { N o n D e s c } ( V _ { a } , \mathcal { G } ^ { ( t ) } ) } \mathbb { I } \big [ \Delta v _ { k j } \ge \epsilon \big ] } { | \mathrm { N o n D e s c } ( V _ { a } , \mathcal { G } ^ { ( t ) } ) | } .
$$

The counterfactual $\mathbf { S } _ { k } ^ { \prime }$ is considered causally consistent if the proportion of changed non-descendants is below a threshold $\tau _ { \mathrm { c a u s a l } }$ , i.e.,

$$
I _ { \mathrm { c a u s a l } } ( { \mathbf { S } } _ { k } ^ { \prime } , V _ { a } , \mathcal { G } ^ { ( t ) } ) = \mathbb { I } [ R _ { \mathrm { i n d e p } } ( { \mathbf { S } } _ { k } ^ { \prime } , V _ { a } , \mathcal { G } ^ { ( t ) } ) \leq \tau _ { \mathrm { c a u s a l } } ] .
$$

Note that, since the current graph $\mathcal { G } ^ { ( t ) }$ used for the check is not ground truth and may contain errors, a non-zero threshold $\tau _ { \mathrm { c a u s a l } }$ is necessary. This threshold serves as a trade-off between injecting MLLM’s knowledge and maintaining consistency with a potentially improvable graph. The validated samples ${ \mathcal { D } } _ { \mathrm { C F } } ^ { ( t ) }$ )F with Isem ∧ Icausal = 1 are included for the next round as D(t+1) = D(t) ∪ D(t)CF. In this way, the observational dataset is effectively augmented using the MLLM’s knowledge and reasoning capabilities, facilitating the iterative refinement of causal factor and structure discovery. The overall process of MLLM-CD is summarized in Algorithm 1 (Appendix C).

Despite the promise of modern MLLMs in demonstrating high-level general knowledge and reasoning capabilities [15], it is important to acknowledge that they may still fall short in challenging scenarios requiring cross-domain or domain-specific expertise. In such cases, we recommend applying stricter validation to filter out noisy counterfactuals and integrating with strategies like retrieval-augmented generation (RAG) [82, 83] or knowledge graph (KG) grounding [84, 85] to enhance the model’s knowledge base and reasoning capabilities.
