# 3 Method

## Figure caption (what the figure must convey)

Figure 3: Model framework. AANet operates in two phases: alignment and aggregation. During alignment, representations of the ligand, holo pocket, and cavity—encoded separately—are aligned via contrastive losses. In the aggregation phase, the encoders are frozen, and a cross-attention module aggregates representations from candidate cavities (via the cavity encoder) using the ligand embedding as the query. This phase is trained on AlphaFold2-predicted structures without pocket annotations. The ligand embedding is further projected through a trainable linear layer, and a final contrastive loss aligns the adapted ligand and aggregated cavity representations.

## Method section

# 3 Method

# 3.1 Formulating virtual screening under structural uncertainty

SBVS aims to identify bioactive molecules from a candidate library $\mathcal { M } = \{ m _ { 1 } , m _ { 2 } , . ~ . ~ . , m _ { n } \}$ , given a protein structure $\dot { x _ { n } } \in \mathbb { R } ^ { 3 \times N }$ . In conventional settings, the protein is provided in holo form, and the binding pocket $P _ { l }$ is defined by the spatial neighborhood surrounding a co-crystallized ligand xm ∈ R3×M:

$$
P _ { l } = \left\{ x _ { n } \in \mathbb { R } ^ { 3 } \bigg | \operatorname* { m i n } _ { m \in \{ 1 , . . . , M \} } \| x _ { n } - x _ { m } \| \leq d \right\}
$$

where $d$ is typically set to $6 \mathring \mathrm { A }$ . This holo pocket allows physics-based docking methods or learningbased scoring functions to estimate binding affinity.

However, holo structures are often unavailable in realistic drug discovery pipelines. Instead, predicted or experimental apo structures are used, in which the protein has not undergone ligand-induced conformational changes. In such cases, where ligand positions are unknown, binding pockets must be inferred solely from the protein structure. To address this, various pocket detection tools have been developed [16, 25, 26, 27, 28]. They identify potential binding sites by characterizing geometric cavities on the protein surface. Specifically, let {x(s)c }Ss=1 b e the centers of $S$ cavities detected by pocket prediction software. A candidate pocket is then defined as:

$$
P _ { c } ^ { ( s ) } = \Big \{ x _ { n } \in \mathbb { R } ^ { 3 } \Bigm | \lVert x _ { n } - x _ { c } ^ { ( s ) } \rVert \leq d \Big \}
$$

Given an apo protein structure $x _ { n }$ and a set of candidate pockets $P _ { c } ^ { ( s ) }$ identified via geometric cavity detection, the problem of structure-based virtual screening (SBVS) under structural uncertainty is to accurately identify bioactive molecules from the compound library $\mathcal { M }$ .

# 3.2 Disentangling failure modes in virtual screening without holo structures

While prior studies [6, 7, 8] have reported significant performance drops when using apo or predicted structures, their focus has largely been on traditional docking methods. In this work, we systematically evaluate both docking-based and deep learning (DL) approaches, identifying the key challenges that limit performance under structural uncertainty.

Figure 2: Cavity-based pocket augmentation with hard negative mining. For each protein–ligand complex, the holo pocket is defined by the ligand, and a pocket detection tool scans cavities on the protein structure. Cavities are labeled positive or negative based on their IoU with the holo pocket.

We curated a benchmark from the DUD-E dataset [14] to assess SBVS under both structural and pocket-level uncertainty. For each target, we collected a matched set of experimentally determined holo and apo structures, as well as AlphaFold2-predicted models [9], enabling controlled comparisons across structure types under consistent ligand–target pairs. A total of 38 targets with all three structure types were retained. Compared to holo structures, apo and predicted proteins lack ligand-induced conformational changes, introducing two types of uncertainty: (i) structure mismatch, where the backbone conformation differs but pocket location is assumed fixed; and (ii) pocket localization mismatch, where the true binding site must be inferred due to missing ligand supervision. To isolate these effects, we define evaluation settings along two axes. From the structure perspective, we consider apo-exp (experimental apo) and apo-pred (AlphaFold2). For pocket localization, we evaluate: oracle, where the ligand-defined pocket is used; annotated, where the detected cavity with highest IoU to the true pocket is selected; and blind, where no ligand or annotation is available and pockets are detected purely from geometry.

We evaluated Glide and the DL-based DrugCLIP [3] across these settings. As shown in Figure 1 and Table 1, Glide shows a sharp drop even in the apo-exp (oracle) setting, revealing its sensitivity to conformational changes. In contrast, DrugCLIP maintains performance across holo, apo-exp, and apo-pred (oracle), indicating robustness to moderate structural noise. However, its performance declines significantly in the annotated and blind settings, where pocket localization is uncertain. Even slight misalignments in pocket position lead to notable degradation (see Appendix A.1).

These findings expose a key limitation of current DL-based SBVS methods: while tolerant to structural variation, they remain dependent on accurate pocket definitions. Without them, performance drops sharply—highlighting the need for models that can infer relevant pockets under uncertainty. In the next section, we introduce a contrastive learning framework that addresses this challenge through cavity alignment and multi-pocket aggregation.

# 3.3 Tri-modal contrastive alignment

We propose a tri-modal contrastive alignment framework that aligns representations across ligand, holo pocket, and cavity modalities to overcome localization-induced failures. The key idea is to disentangle pocket representations from their dependence on ligand-defined positions and encourage alignment with geometry-derived cavities.

Cavity-based pocket augmentation via proxy selection. Due to the performance loss caused by pocket deviation, we introduced a pocket-side augmentation that aligns both holo ligand and holo pocket with cavity intrinsically residing on the protein structure. To be specified, we adapt Fpocket [16] to detect potential pockets, and randomly select one candidate cavity $P _ { c }$ whose overlap with the holo pocket $P _ { l }$ exceeds a predefined threshold $\tau$ , measured by Intersection over Union (IoU):

$$
I o U ( P _ { l } , P _ { c } ) = \frac { | P _ { l } \cap P _ { c } | } { | P _ { l } \cup P _ { c } | } .
$$

Figure 3: Model framework. AANet operates in two phases: alignment and aggregation. During alignment, representations of the ligand, holo pocket, and cavity—encoded separately—are aligned via contrastive losses. In the aggregation phase, the encoders are frozen, and a cross-attention module aggregates representations from candidate cavities (via the cavity encoder) using the ligand embedding as the query. This phase is trained on AlphaFold2-predicted structures without pocket annotations. The ligand embedding is further projected through a trainable linear layer, and a final contrastive loss aligns the adapted ligand and aggregated cavity representations.

Contrastive objective. The detected cavity $P _ { c }$ is treated as a third modality alongside the holo pocket $P _ { l }$ and the ligand $l$ . Let $\mathcal { F }$ and $\mathcal { G }$ denote the encoders for holo pockets and ligands, respectively, and let $\mathcal { F } _ { s }$ (sharing weights with $\mathcal { F }$ ) encode detected cavities. We define two positive pairwise-sigmoid loss [29] functions: one for pocket–ligand pairs $( P , l )$ , and one for pocket–pocket pairs $( P _ { c } , P _ { l } )$ :

$$
\begin{array} { r } { \mathcal { L } _ { p , l } ( P , l ) = \log \bigl ( 1 + e ^ { - t \mathcal { F } ( P ) \cdot \mathcal { G } ( l ) + b } \bigr ) , \quad \mathcal { L } _ { p , p } ( P _ { c } , P _ { l } ) = \log \bigl ( 1 + e ^ { - t \mathcal { F } _ { s } ( P _ { c } ) \cdot \mathcal { F } ( P _ { l } ) + b } \bigr ) , } \end{array}
$$

where “·” is the dot product, $t > 0$ is a learnable temperature, and $b$ is a learnable bias.

Combining these, the positive alignment objective becomes:

$$
\mathcal { L } _ { \mathrm { C L } } = \mathcal { L } _ { p , l } \big ( \mathcal { F } ( P _ { l } ) , \mathcal { G } ( l ) \big ) + \mathcal { L } _ { p , l } \big ( \mathcal { F } _ { s } ( P _ { c } ) , \mathcal { G } ( l ) \big ) + \mathcal { L } _ { p , p } \big ( \mathcal { F } _ { s } ( P _ { c } ) , \mathcal { F } ( P _ { l } ) \big ) .
$$

Aligning both the holo pocket and the holo ligand with the detected pocket modality mitigates overfitting caused by ligand-dependent pocket extraction. This encourages the model to learn intrinsic spatial features of the protein structure rather than artifacts closely tied to the holo ligand’s location.

In addition, given the observation that the detected pockets can substantially deviate from holo pockets, especially when cramped regions within a pocket cause the detected cavity to split into smaller sub-pockets (see Appendix A.2), we increased the pocket extraction radius from $6 \mathring { \mathrm { A } }$ to $1 0 \mathring \mathrm { A }$ while maintaining the same maximum number of atoms by applying atom down-sampling to mitigate this issue.

Hard negative mining from non-binding cavities. We then complement the positive terms with negative sampling to equip the model with the ability to distinguish true binding pockets from a set of candidate cavities. We introduce negative samples by selecting non-binding detected pockets during training. Specifically, half of the detected cavities with low IoU are treated as non-binding $P _ { c } ^ { - }$ and used as negative pairs under the same pairwise-sigmoid loss (Equation 4) with label $z = - 1$ for both $( P _ { c } ^ { - } , l )$ and $( P _ { c } ^ { - } , P _ { l } )$ .

# 3.4 Cross-attention Adapter for Cavity Aggregation

Given that AANet has learned to distinguish binding from non-binding cavities via contrastive supervision, we extend its applicability to activity datasets where the true binding site is unknown. To enable dynamic inference over multiple candidate cavities, we introduce a lightweight cross-attention adapter that aggregates cavity embeddings conditioned on the ligand representation.

Cross-attention design. The adapter consists of a single-head dot-product attention layer on the cavity side and a linear projection on the ligand side. Given ligand embedding $\mathcal { G } ( l )$ and cavity embeddings $\{ \mathcal { F } _ { s } ( P _ { c } ^ { ( s ) } ) \} _ { s = 1 } ^ { S }$ , the adapter computes a unified cavity representation:

$$
\tilde { e } _ { c } = \sum _ { s = 1 } ^ { S } a ^ { ( s ) } \cdot \mathcal { F } _ { s } ( P _ { c } ^ { ( s ) } ) ,
$$

where attention weights $a ^ { ( s ) }$ are computed with the ligand as query and cavity embeddings as keys and values. The ligand is projected to $\tilde { e } _ { l }$ and used in contrastive alignment with $\tilde { e } _ { c }$ .

Initialization. We initialize the adapter near identity: cavity embeddings are initially averaged, and the ligand embedding remains unchanged. The attention temperature is set high so that softmax approximates a hard max, smoothly transitioning from ensemble scoring to learnable attention during fine-tuning.

Training with pocket-agnostic data. To enable training without known binding annotations, we adopt two stabilization strategies: (1) retain a subset of complex-based samples with known binding pockets; and (2) supervise attention weights using soft or hard labels depending on the data source. For activity-only samples, we use the pretrained AANet’s cavity scores as soft labels. For complexbased samples, we apply one-hot labels based on ground-truth or high-IoU cavities. Attention supervision is implemented via KL divergence:

$$
\mathcal { L } _ { \mathrm { K L } } ^ { \prime } = \sum _ { i } s _ { i } \log \frac { s _ { i } } { a _ { i } } ,
$$

where $s$ is either a soft distribution or a one-hot vector.

We also define a contrastive loss between the aggregated cavity embedding $\tilde { e } _ { c }$ and projected ligand embedding $\tilde { e } _ { l }$ , using the pairwise-sigmoid form from Equation 4:

$$
\begin{array} { r } { \mathcal { L } _ { \mathrm { C L } } ^ { \prime } = \log \left( 1 + e ^ { - t \tilde { e } _ { c } \cdot \tilde { e } _ { l } + b } \right) , } \end{array}
$$

where $t$ and $b$ are shared with the pretraining objective.

The final training objective combines both terms:

$$
\mathcal { L } _ { \mathrm { a g g } } = \mathcal { L } _ { \mathrm { C L } } ^ { \prime } + \lambda \cdot \mathcal { L } _ { \mathrm { K L } } ^ { \prime } ,
$$

allowing the model to infer binding-relevant cavities through dynamic cross-attention, even in the absence of explicit structural annotations.

# 4.4.2 Generalization to different pocket detection methods.

Since AANet was primarily trained and evaluated using pockets detected by Fpocket, one potential concern is whether its performance stems from overfitting to Fpocket-specific biases rather than learning features intrinsic to the protein structure. To address this, we evaluated AANet using alternative pocket detection methods [25]. As shown in Table 4, AANet maintains a comparable level of performance on experimental apo structures among alternative pocket detection methods, while that on predicted ones shows a slight decline. To further investigate this discrepancy, we re-detected pockets and re-evaluated performance on predicted apo manually truncated low-confidence regions near the binding site (denoted as apo-pred-t). AANet remained stable across detectors on apo-predt, suggesting that the observed gap on full predicted apo structures is more likely attributable to differences in robustness of the detection methods to structural inaccuracies, rather than inherent limitations of the model itself. These results indicate that AANet generalizes well across different pocket sources and does not overly rely on artifacts introduced by a specific detector.

Table 3: BEDROC scores on DUD-E $\left( \mathbf { n } = 3 8 \right)$ ) under different ablation settings. $\mathrm { { C A } = }$ cavity augmentation, ${ \mit \mathrm { N S } } =$ negative sampling, $\mathrm { E P = }$ enlarged pocket; $\mathrm { P A } =$ pocket adapter, $\mathbf { P } \mathbf { L } =$ pocket label supervision. For PA column, $\mathbf { M } =$ argmax pocket adapter, $\mathbf { A } =$ cross-attention adapter.   
Table 4: Performance of AANet across different pocket detection methods and structural subsets. apo-pred-t denotes truncated predicted apo structures.   
4.4.3 t-SNE analysis of embedding consistency under pocket uncertainty   
Figure 4: t-SNE comparison of pocket–ligand embeddings from three structures. (a) DrugCLIP: embeddings for holo and apo-exp/pred (annonated) pockets are widely separated. (b) AANet: embeddings for each target cluster closely.

We randomly selected 20 targets from DUD-E with holo and both apo pockets (annotated) whose IoU values fell within a moderate range ([0.3, 0.7]). For both DrugCLIP and AANet, pocket and holo ligand embeddings were combined via element-wise multiplication to form joint representations, which were projected to two dimensions using t-SNE [35]. As shown in Figure 4, DrugCLIP’s embeddings for apo-exp and apo-pred detected pockets lie close to each other but remain distant from the corresponding holo embeddings, indicating a lack of robustness to pocket variation. In contrast, AANet produces tightly clustered embeddings across holo, apo-exp, and apo-pred conditions for each target, demonstrating strong consistency and pocket-invariant representation.

# C.6 Comparison with ligand-based methods

ligand-based virtual screening (LBVS) can bypass the need for protein structural information and is particularly useful when high-quality ligands are available or when protein structures are unreliable.

Table S10: Performance on DEKOIS (77 targets) under holo, apo-pred-annotated (the cavity detected by FPocket that is closest to the holo pocket), and apo-pred-blind settings.   
Table S11: Performance on DUD-E under de-redundant and de-homologous $( 9 0 \% )$ ) settings.   
However, LBVS is often more straightforward when good query ligands are available (e.g., potent, exogenous ligands), but may be less effective in identifying novel chemotypes or in the absence of relevant prior ligands. In contrast, SBVS leverages the protein’s structural context, which can help discover structurally diverse actives but depends on structure quality.

We evaluated several widely-used LBVS methods, covering both 2D and 3D paradigms, including ECFP (2D topology-based), USR (3D shape-based), and Shape from Schrödinger suite (3D shape overlap). The results are summarized in Table S12.

Table S12: Performance of common LBVS methods on DUD-E benchmark.   
The notably strong performance of ECFP4 is likely due to the fact that many actives in virtual screening benchmarks such as DUD-E share similar topological scaffolds, whereas decoys are specifically designed to have similar physicochemical properties but divergent topologies. As a result, ECFP4 can effectively distinguish actives from decoys based on topological similarity alone, leading to higher enrichment factors. However, such advantages may not always generalize to real-world screening scenarios, where novel actives are often needed.
