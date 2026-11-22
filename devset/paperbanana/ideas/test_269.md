# 2 Method

## Figure caption (what the figure must convey)

Figure 1: An overview for Týr-the-Pruner. Large language models (a) will be effectively locally pruned across multiple sparsity ratios and constructed into a supernet (b). An iterative prune-and-search strategy will be used to select the optimal sparse structure for each layer while maintaining a target overall sparsity ratio: pruning and sparsity-shift-driven evolutionary search are implemented iteratively with a coarse-to-fine sparsity interval granularity (c). Ultimately, the post-pruned LLM with the optimal sparsity distribution (d) is obtained.

## Method section

# 2 Method

This section presents Týr-the-Pruner, a novel structural pruning framework for large language models (cf. Section 2.1 for preliminaries), as illustrated in Figure 1. This framework (1) constructs a supernet by applying local pruning across various sparsity ratios to each model layer, aiming to (2) search the optimal sparsity distribution under a target overall sparsity ratio. Specifically, we propose an effective local pruning approach (cf. Section 2.2) and an expectation error accumulation approach (cf. Section 2.3) to enhance supernet construction. An iterative prune-and-search strategy with coarse-to-fine sparsity granularity (cf. Section 2.4) ensures efficient search convergence.

# 2.1 Preliminaries

Large language models typically use the Transformer decoder architecture [42], as shown in Figure 1(a). Each Transformer layer consists of two key components: the multi-head self-attention (MHA) and the feed-forward network (FFN), followed by a residual connection and layer normalization. Given the input $\mathbf { X } _ { \ell - 1 }$ to the $\ell$ -th layer, the output $\mathbf { X } _ { \ell }$ can be expressed as:

$$
\small \begin{array} { r l } & { \mathbf { X } = \mathrm { L a y e r N o r m } \left( \mathbf { X } _ { \ell - 1 } + \mathrm { M H A } ( \mathbf { X } _ { \ell - 1 } ) \right) , } \\ & { \mathbf { X } _ { \ell } = \mathrm { L a y e r N o r m } \left( \mathbf { X } + \mathrm { F F N } ( \mathbf { X } ) \right) . } \end{array}
$$

The MHA mechanism captures dependencies across different positions in the input sequence with multiple attention heads, each with its query $( \mathbf { W } _ { q } )$ , key $( \mathbf { W } _ { k } )$ , value $( \mathbf { W } _ { v } )$ , and out $( \mathbf { W } _ { o } )$ linear transformations. Modern LLMs typically employ a SwiGLU-based FFN [34], consisting of gate $( \mathbf { W } _ { g a t e } )$ , up $( \mathbf { W } _ { u p } )$ , and down $( \mathbf { W } _ { d o w n } )$ linear transformations, with activation after the gate. This structure aids in extracting non-linear representations.

Figure 1: An overview for Týr-the-Pruner. Large language models (a) will be effectively locally pruned across multiple sparsity ratios and constructed into a supernet (b). An iterative prune-andsearch strategy will be used to select the optimal sparse structure for each layer while maintaining a target overall sparsity ratio: pruning and sparsity-shift-driven evolutionary search are implemented iteratively with a coarse-to-fine sparsity interval granularity (c). Ultimately, the post-pruned LLM with the optimal sparsity distribution (d) is obtained.

Structural pruning for LLMs can be applied across four key dimensions: (1) attention heads, (2) FFN intermediate neurons, (3) embedding dimension size, and (4) model depth. It can be isotropic (uniform sparsity across layers) or non-isotropic (layer-specific sparsity). This paper focuses on pruning attention heads and FFN intermediate neurons with non-uniform sparsity: pruning functionally independent heads and neurons allows for controllable accuracy loss, while layer-specific sparsity further enhances pruning by tailoring compression to each layer’s characteristics.

# 2.2 Effective Local Pruning

Redundant structure identification and weight adjustment. When pruning is scoped to the local level, one can determine the pruning outcome by eliminating the redundant input channels of each o_proj and down_proj modules, with a consistent sparsity across layers. Assuming the weight of a layer is $\mathbf { W } \in \mathbb { R } ^ { d _ { \mathrm { i n } } \times d _ { \mathrm { o u t } } }$ and its input activation is $\mathbf { X } \in \mathbb { R } ^ { d _ { \mathrm { N } } \times d _ { \mathrm { i n } } }$ , the pruned weight $\widehat { \bf W }$ satisfies the sparsity constraint $C$ . The corresponding optimization objective is expressed as:

$$
\operatorname { a r g m i n } _ { \widehat { \mathbf { W } } } | | \mathbf { X } \mathbf { W } - \mathbf { X } \widehat { \mathbf { W } } | | _ { 2 } ^ { 2 } \quad \mathrm { s . t . } \quad \mathcal { C } ( \widehat { \mathbf { W } } ) = C .
$$

The pruning process can be viewed as a perturbation applied to the weights: $\widehat { \mathbf { W } } = \mathbf { W } - \delta \mathbf { W }$ . Therefore, the error function is given by $E = \| \mathbf { X } \mathbf { W } - \mathbf { X } \widehat { \mathbf { W } } \| _ { 2 } ^ { 2 } = \| \mathbf { X } \delta \mathbf { W } \| _ { 2 } ^ { 2 }$ , which can be approximated by a Taylor series expansion around W and whose local fluctuations can be defined as:

$$
\delta E = \underbrace { \left( \frac { \partial E } { \partial \mathbf { W } } \right) ^ { \top } } _ { \mathbf { G } ^ { \top } \ne 0 } \delta \mathbf { W } + \frac { 1 } { 2 } \delta \mathbf { W } ^ { \top } \underbrace { \frac { \partial ^ { 2 } E } { \partial \mathbf { W } ^ { 2 } } } _ { \mathbf { H } \ne 0 } \delta \mathbf { W } + \underbrace { O \left( \| \delta \mathbf { W } \| ^ { 3 } \right) } _ { \approx 0 } .
$$

$\delta E$ reflects the effect of $\delta \mathbf { W }$ on the pruning error, which we aim to minimize. The first-order gradient $\mathbf { G }$ cannot be neglected, as the calibration samples are inevitably misaligned with the proprietary closed-source pre-training data. The Hessian matrix $\mathbf { H }$ helps to identify pruning-sensitive weights from a curvature perspective. Considering the sparsity constraint $( \delta \mathbf { W } _ { p , : } = \mathbf { W } _ { p , : }$ :: the $p$ -th input channel of $\mathbf { W }$ is to be pruned), we design the redundant channels and weight adjustment as follows:

$$
\mathbf { W } _ { p , : } = \operatorname { a r g m i n } _ { \mathbf { W } _ { p , : } } \left( \left| \mathbf { G } _ { p , : } \mathbf { W } _ { p , : } ^ { \top } \right| + \frac { \| \mathbf { W } _ { p , : } \| _ { 2 } ^ { 2 } } { 2 \left[ \mathbf { H } ^ { - 1 } \right] _ { p , p } } \right) , \delta \mathbf { W } _ { \sim p , : } = - \mathbf { H } _ { \sim p , \sim p } ^ { - 1 } \mathbf { G } _ { \sim p , : } .
$$

$\mathbf { H } = \mathbf { X } ^ { \top } \mathbf { X }$ and $\mathbf { G } = \mathbf { H } \mathbf { W }$ (analytic solutions computed without backpropagation, efficient) are used as estimates of the local optimization information. The channel $p$ with the least error impact is identified and pruned, while $\delta \mathbf { W }$ adjusts the remaining weights to compensate for pruning errors $\sim p$ represents other channels that have not been pruned).

Pruning heads and neurons. In our framework, feed-forward network neurons are pruned based on individual channel saliency computed from the down_proj layer, where each channel acts as the atomic unit for ranking and removal. For multi-head self-attention, saliency is first computed per output channel of the o_proj layer, then aggregated (averaged) across channels belonging to the same head, which is treated as the atomic unit for pruning.

Progressively pruning and weight adjustment. We adopt progressive pruning with an appropriately fine granularity: finer granularity enables unpruned weights to gradually and uniformly compensate for pruning losses in small increments while enabling precise and dynamic redundant channel identification. Reducing granularity does not significantly complicate pruning, as the key intermediate variable ${ \bf H } ^ { - 1 }$ can be rapidly adjusted to account for partial channel pruning in $O ( d _ { \mathrm { i n } } ^ { 2 } )$ complexity [8].

Detailed analysis can be found in Section A.1.

# 2.3 Prune-to-supernet across Multiple Sparsity Ratios

As illustrated in Figure 1(b), a supernet will be constructed by repeatedly applying local pruning across a range of sparsity ratios to each LLM layer, producing pruned copies with varying sparsity ratios. However, this introduces challenges in error accumulation across layers. Error accumulation introduces an additional forward pass of the postpruned layer, using its output activation as input for the next layer. The change in the input directly affects the optimization of the subsequent layer. In the ex

Figure 2: Implementing layerwise error accumulation gives a more accurate pruning result than not. Solid lines indicate forward propagation, and dashed lines indicate pruning.

ample shown in Figure 2, pruning half of Llama-3.1-8B’s parameters using the local pruning approach with error accumulation results in significantly lower language comprehension perplexity than pruning without it. This performance gap highlights the critical role of error accumulation: it enables deeper layer pruning to be aware of shallower layer pruning.

The existence of multiple sparse structures complicates error accumulation, making it unclear which pathway to prioritize. To address this issue, we propose an expectation error accumulation approach to enable balanced mutual awareness among the sparse structures in the supernet. Let the output activation of the $e$ -th sparse structure with sparsity $S _ { e }$ in layer $\ell$ be $\mathbf { X } _ { \ell + 1 , e }$ . We define the expectation output activation $\mathbf { X } _ { \ell + 1 }$ for this layer as:

$$
\mathbf { X } _ { \ell + 1 } = \sum _ { e = 1 } ^ { E } \frac { 1 - S _ { e } } { \sum _ { e = 1 } ^ { E } ( 1 - S _ { e } ) } \mathbf { X } _ { \ell + 1 , e } .
$$

A higher scaling factor is assigned to low sparsity weights because their output activations are more stable and reliable. By enabling expectation error accumulation and applying the local pruning approach, we can prune Llama-3.1-8B to create nine sparse structures in each layer, with $12 . 5 \%$ as the sparsity interval (covers complete pruning and abandoned pruning). The post-pruned model achieves a language comprehension perplexity of 66.38 on the WikiText-2 task, with manually picking the $50 \%$ sparse structure as an example. This result is close to the ideal perplexity of 58.09 achieved under full error accumulation and significantly better than the 208.92 perplexity from random error accumulation and 538.23 perplexity with abandoned error accumulation.

# 2.4 Týr-the-Pruner

By introducing effective local pruning and expectation error accumulation approaches, we can construct a supernet to tackle the global sparsity allocation problem. Specifically, we address the following issues to achieve efficient and effective sparsity allocation: (1) defining generalizable criteria for selecting a better sparse structure, (2) achieving an efficient search-based sparse structure selection while maintaining overall sparsity, and (3) handling the contradiction between fine-grained sparsity intervals and the large search space.

Align to dense model behaviors to win. Towards the definition of better sparse structures, we consider that large language models are designed for multi-task generalization. Thus, guiding sparse structure selection on a single task risks overfitting. To mitigate this, we adopt a distillation-inspired metric to measure the similarity between sparse and dense models. A salient similarity indicates that the current sparse structufor selection. Specifically, let $\mathbf { h } _ { \ell } ^ { \mathrm { d e n s e } }$ betteand $\mathbf { h } _ { \ell , e } ^ { \mathrm { s p a r s e } }$ ed with the dense model, making it modenote the activations of the dense and $e$ e suitable-th sparse (structure) models at layer $\ell$ , and $\mathbf { z } ^ { \mathrm { d e n s e } }$ and ${ \bf z } _ { \{ e \} } ^ { \mathrm { s p a r s e } }$ represent the logits of the dense model and selected $( \{ e \} = \{ e _ { \ell } \} _ { \ell = 1 } ^ { L } )$ sparse subnet. The optimization objective is formulated as follows:

$$
\{ \hat { e } \} = \mathrm { a r g m i n } _ { \{ e \} } \sum _ { \ell } \alpha _ { \ell } \left\| \mathbf { h } _ { \ell } ^ { \mathrm { d e n s e } } - \mathbf { h } _ { \ell , e } ^ { \mathrm { s p a r s e } } \right\| _ { 2 } ^ { 2 } + \beta \mathrm { K L } ( \mathbf { z } ^ { \mathrm { d e n s e } } | | \mathbf { z } _ { \{ e \} } ^ { \mathrm { s p a r s e } } ) .
$$

Sparse structure selection via evolutionary search. Evolutionary search can achieve convergence in model architecture optimization [36, 22]. Compared to intuitive router training, evolutionary search requires no additional parameters. It maintains constant overall sparsity by shifting sparsity between sparse structures from different layers, whereas router training relies on penalty terms for suboptimal soft sparsity control. Evolutionary search is efficient, as it allows the just-in-time loading (cf. Section 3.5) of sparse structures and leverages the backpropagation-free feature.

Mutation (stochastic perturbation) in our evolutionary search arises from sparsity shifts across layers (cf. Select Sparse Structure in Figure 1). For instance, the sparsity of the $\ell$ -th layer may decrease by $s \%$ , while the $\ell ^ { \prime }$ -th layer increases by $s \%$ (achieved by selecting different sparse structures). In each generation, we randomly generate such a group of sparsity distributions as candidates. Starting from the root generation, the performance of candidates is evaluated, and the best-performing ones are selected to generate new candidates for the next generation. Generations continue to be explored until the optimal sparsity distribution is found.

Iterative prune-to-supernet and evolutionary search. The search space for selecting sparse structures with fine-grained sparsity is enormous. For instance, constructing a supernet with a sparsity interval of $1 . 5 6 2 5 \%$ would result in 65 sparse structures per MHA/FFN layer. For a 40-layer LLM, this would lead to over 5K sparse structures, creating a $1 0 ^ { 1 4 5 }$ -scaled search space. Identifying solutions in this large search space is difficult and costly. To address this challenge, Týr-the-Pruner adopts an iterative prune-and-search strategy that progressively refines sparsity granularity. In each iteration, we (1) prune the model, (2) construct a supernet with a narrower sparsity interval, and (3) perform evolutionary search to locate the optimal sparsity distribution. This coarse-to-fine paradigm improves both search efficiency and accuracy in sparse structure discovery, as illustrated below.

# Example: Týr-the-Pruner

Týr-the-Pruner starts by constructing a coarse-grained supernet (e.g., Figure 1(b)) using a $12 . 5 \%$ sparsity interval, where each MHA/FFN layer contains only nine candidate structures. Evolutionary search is then applied to determine the optimal sparsity pattern at this iteration. In the subsequent iteration, a new supernet (e.g., Figure 1(c)) is constructed by halving the sparsity interval to $6 . 2 5 \%$ and centering it on the current optimum (e.g., $3 7 . 5 \%$ ), yielding nine refined candidates from sparsity $12 . 5 \%$ to $6 2 . 5 \%$ , followed by evolutionary search to update the optimal sparsity. With the sparsity interval halved at each iteration, Týr-the-Pruner narrows the search space to about $1 0 ^ { 7 6 }$ per iteration and reaches a $1 . 5 6 2 5 \%$ sparsity granularity within four iterations. This coarse-to-fine refinement enhances both efficiency and accuracy in identifying the optimal fine-grained sparsity for final model compression (e.g., Figure 1(d)).

The algorithmic procedures for local pruning, supernet construction, evolutionary search, and the overall Týr-the-Pruner framework are detailed in Algorithms 1 to 4 of Section A.2.

Table 1: Post pruning performance comparison of different methods. Language comprehension perplexity is validated on the Wikitext2 test set with a sequence length of 4096, where a lower value reflects better performance. Downstream accuracy ( $\%$ , higher is better) is averaged across ARC-Easy, ARC-Challenge, BoolQ, HellaSwag, OpenbookQA, RTE, WinoGrande, and MMLU, with MMLU using a 5-shot benchmark and others a 0-shot benchmark. The best results are shown in bold.   
# A.5 Sparsity Distribution of Different Pruning Methods

Different pruning methods vary in the distribution of sparsity. Figure 6(a) and Figure 6(b) show the sparsity distributions of MHA and FFN of Llama-3.1-8B after $50 \%$ pruning by a series of LLM structural pruning methods, respectively.

Figure 6: Sparsity distributions with different structural pruning methods.

ZipLM and OSSCAR maintain isotropic sparsity distribution. LLM-Pruner incorporates prior knowledge, recognizing that the shallow and deep layers of LLMs are more pruning-sensitive and thus preserve them while only isotropically pruning the intermediate layers. These three methods fail to account for the unique characteristics of different LLMs, leading to clear suboptimal sparsity assignments. Conversely, FLAP combines local activations and weights to assess the global sparsity distribution, resulting in non-isotropic pruning. While this method seeks a balance between local and global sparsity, it does not fully address the gap between them, making it challenging to achieve an optimal sparsity distribution.

Týr-the-Pruner’s sparsity distribution clearly differs from that of other methods. It directly searches for the optimal sparsity distribution at the global level without the local and global gaps. The resulting sparsity distribution does not adhere to prior assumptions: for instance, the 2-nd FFN layer is largely retained, while the 12-th FFN layer is entirely pruned, and there is no discernible pattern in the sparsity ratio as layers become deeper or shallower. This demonstrates that model optimization should fully account for the model’s unique characteristics.

# A.6 Prune and Tune

Table 10: Results of pruning and finetuning. Perplexity on Wikitext2 (lower is better) and accuracy $\%$ , higher is better) serve as the comparison metrics. MMLU employed a 5-shot benchmark, while other tasks used 0-shot benchmarks. An asterisk $( ^ { * } )$ indicates a fine-tuned result. Optimal and suboptimal results are bolded and underlined, respectively.   
Structured pruning is often followed by parameter-efficient fine-tuning to restore model performance [23, 40, 20]. To evaluate the benefits of our proposed method, Týr-the-Pruner, in the context of post-pruning fine-tuning, we conducted fine-tuning experiments on the Llama-3.1-8B model. The fine-tuning employed the parameter-efficient method LoRA (rank $= 1 6$ ) [14], and the post-pruned LLM was fine-tuned for three epochs on the Alpaca-GPT4 dataset [32].

Table 10 presents the experimental results. Týr-the-Pruner demonstrates superior performance at both $3 7 . 5 \%$ and $50 \%$ sparsity, with many of the results without fine-tuning already outperforming those fine-tuned by other methods. Furthermore, Týr-the-Pruner surpasses the state-of-the-art trainingaware pruning method, NutePrune [20].

# A.7 Statistical Significance Analysis

To verify the robustness of the proposed method, Týr-the-Pruner, we adjust the random seeds (the change of random seeds triggers the change of calibration samples and the change in random sparsity shift) for multiple (number of tests: $\mathrm { n } { = } 5$ ) experiments and observe the error bar $\pm$ standard deviation), as shown in Table 11.

Table 11: Statistical significance analysis for Týr-the-Pruner.   
From the global observation of experimental results, the proposed method performs relatively consistently in multiple randomized trials, with standard deviations within acceptable limits $( < 0 . 2 1$ for Wikitext2 perplexity and $< 0 . 3 3$ for downstream performance). From the local observation of experimental results, it can be seen that pruning yields a more stable performance for larger models or under lower sparsity ratios.
