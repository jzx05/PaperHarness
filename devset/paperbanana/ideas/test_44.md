# 3 Pretraining Long Sequences With Markovian Knowledge

## Figure caption (what the figure must convey)

Figure 1: Proposed Pretraining Framework. We extend a LLaMA-style decoder with a transition matrix module to capture global nucleotide co-occurrence. The model uses sliding-window attention with rotary embeddings and local caching, reducing attention complexity from $\bar { O ( n ^ { 2 } ) }$ to $O ( n )$ . The transition matrix complements local attention by preserving long-range dependencies efficiently.

## Method section

# 3 Pretraining Long Sequences With Markovian Knowledge

We adopt a causal Transformer inspired by LLaMATouvron et al. [2023], where each layer computes hidden representations $\mathbf { h } ^ { ( l ) }$ from input tokens $\mathbf { x } = ( x _ { 1 } , x _ { 2 } , \ldots , x _ { n } )$ and the previous layer’s outputs $\mathbf { h } ^ { ( l - 1 ) }$ , using multi-head self-attention to predict the next token. To scale to long sequences, we replace full self-attention with SWA, where each token attends only to a fixed-size $k$ window of preceding tokens, $x _ { t - k } , \ldots , x _ { t - 1 }$ , reducing complexity from $O ( n ^ { 2 } )$ to $O ( k n )$ . This not only improves efficiency but also reflects the local nature of most biological dependencies in genomic sequences. We further improve efficiency with FlashAttention-2 Dao [2023] and enhance positional encoding via Rotary Positional Embeddings (RoPE) Su et al. [2024], enabling better extrapolation to long contexts.

# 3.1 Unified $n$ -th Order Transition Tensor Formulation

To complement the next-token prediction objective, we introduce a unified probabilistic framework that captures higher-order dependencies through a transition tensor. Let $\mathbf { P } _ { t } \in \mathbb { R } ^ { V }$ denote the model’s predicted probability distribution over the vocabulary $\nu$ at position $t$ , where $[ \mathbf { P } _ { t } ] _ { i } = \mathbb { P } ( x _ { t } = i \mid x _ { < t } )$ .

We define the $n$ -th order transition tensor $\mathcal { T } ^ { ( n ) } \in \mathbb { R } ^ { V ^ { n } }$ as:

$$
\mathcal { T } _ { i _ { 1 } i _ { 2 } \ldots i _ { n } } ^ { ( n ) } = \frac { 1 } { B ( L - n + 1 ) } \sum _ { b = 1 } ^ { B } \sum _ { t = 1 } ^ { L - n + 1 } \prod _ { s = 0 } ^ { n - 1 } \left[ \mathbf { P } _ { t + s } ^ { ( b ) } \right] _ { i _ { s + 1 } } ,
$$

where $B$ is the batch size, $L$ is the sequence length, $V$ is the vocabulary size, and $i _ { 1 } , \dots , i _ { n }$ index token values in the $n$ -gram.

This formulation approximates the joint distribution over $n$ consecutive model predictions, providing a global summary of sequential dynamics. In practice, we focus on the first-order case $( n = 2$ ), which corresponds to modeling bigram transitions. This strikes a balance between expressiveness and computational efficiency, and directly supports the TM loss introduced in the next section.

# 3.2 Pretraining Objective

Our pretraining objective combines two complementary components: next-token prediction and transition matrix alignment. The primary objective is the standard autoregressive language modeling loss, which minimizes the negative log-likelihood of predicting each token $x _ { t }$ given its preceding context:

$$
\mathcal { L } _ { \mathrm { N T } } = - \sum _ { t = 1 } ^ { n } \log P _ { \theta } ( x _ { t } \mid x _ { 1 } , \ldots , x _ { t - 1 } ) ,
$$

where $P _ { \theta }$ denotes the model’s predicted token distribution.

To reinforce global sequence structure, we introduce a Transition Matrix (TM) loss that encourages the model to match the empirical token transition dynamics. Let $p _ { i j }$ and $q _ { i j }$ denote the smoothed n-gram distributions of the input and model outputs, respectively. The KL divergence between these distributions defines the TM loss:

$$
\mathcal { L } _ { \mathrm { T M } } = \sum _ { i , j } p _ { i j } \log \frac { p _ { i j } } { q _ { i j } } .
$$

Figure 2: Comparison of training losses with and without explicit TM loss enforcement ( $\beta = 1$ vs. $\beta = 0$ ). Left: Both models show similar reductions in next-token prediction loss. Right: Without TM loss $\mathcal { B } = 0$ ), the model partially learns transition structure—TM loss rises then stabilizes—indicating implicit alignment with n-gram patterns.

Table 1: Ablation study showing the impact of TM loss and attention type on model performance (F1 Macro, BLEU) and compute cost. All models are trained on the Scorpio-Gene–Taxa dataset. F1 Macro is evaluated on the Antimicrobial Resistance (AMR) classification tasks, while BLEU and Relative FLOPs are computed on the Human Genome–Short dataset using 10,000 fragments from the $\mathrm { G R C h } 3 8 / \mathrm { h g } 3 8$ reference genome. Relative FLOPs are reported with respect to the Sliding Window attention baseline, which has an absolute compute cost of approximately $1 6 . 7 \times 1 0 ^ { 1 2 }$ FLOPs per sequence.

The full loss combines both terms:

$$
\begin{array} { r } { \mathcal { L } _ { \mathrm { F u l l } } = \mathcal { L } _ { \mathrm { N T } } + \beta \mathcal { L } _ { \mathrm { T M } } , } \end{array}
$$

where $\beta$ is a tunable hyperparameter controlling the influence of the TM loss.
