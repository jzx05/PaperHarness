# 3 BioReason Model

## Figure caption (what the figure must convey)

Figure 1: BIOREASON Architecture. Schematic representation of our novel multimodal framework that integrates a DNA foundation model with a Large Language Model.

## Method section

# 3 BioReason Model

We introduce BIOREASON, a multimodal framework designed to unlock deep, interpretable biological reasoning by synergistically integrating genomic and language data. BIOREASON operates on two primary input streams: (i) one or more genomic sequences, denoted $S _ { \mathrm { D N A } }$ ; and (ii) textual queries, $Q _ { \mathrm { T E X T } }$ . These queries are processed by an LLM-specific tokenizer, $T _ { \mathrm { L L M } } ( \cdot )$ , into a sequence of $M$ tokens $( w _ { 1 } , \ldots , w _ { M } )$ from the LLM’s vocabulary $\nu _ { \mathrm { L L M } }$ . Current methods often fall short in this domain: LLMs treat $S _ { \mathrm { D N A } }$ as simple strings, thereby missing rich genomic features, while DNA Foundation Models $( f _ { \mathrm { D N A } } )$ capture these features but primarily yield task-specific discriminative outputs (e.g., classification or regression scores) rather than interpretable natural language. BIOREASON bridges this gap by deriving contextualized DNA embeddings from the $S _ { \mathrm { D N A } }$ input(s) and integrating them with the tokenized $Q _ { \mathrm { T E X T } }$ to form a unified multimodal input sequence, $X _ { \mathrm { L L M } }$ , for its core LLM. This direct integration enables the generation of explanatory text, $Y _ { \mathrm { O U T } } = ( y _ { 1 } , \dots , y _ { K } )$ , grounded in genomic nuances. The output $Y _ { \mathrm { O U T } }$ presents biological reasoning and the final response. Figure 1 depicts the overall architecture.

Figure 1: BIOREASON Architecture. Schematic representation of our novel multimodal framework that integrates a DNA foundation model with a Large Language Model.

# 3.1 DNA Foundation Model $f _ { \mathbf { D N A } } )$ Encoder

$f _ { \mathrm { D N A } }$ transforms each input $S _ { \mathrm { D N A } }$ sequence into contextualized embeddings. We utilize established DNA foundation models such as StripedHyena2 (e.g., Evo2) [6, 33], or the Nucleotide Transformer (NT), [11], as the $f _ { \mathrm { D N A } }$ . Each $S _ { \mathrm { D N A } }$ is first processed by its respective DNA-specific tokenizer, $T _ { \mathrm { D N A } } ( \cdot )$ , which segments it into a sequence of $L ^ { \prime }$ DNA tokens, $D = \mathsf { \bar { ( } } d _ { 1 } , \ldots , d _ { L ^ { \prime } } )$ ; each token $d _ { j }$ can represent one or more nucleotides. If an input $S _ { \mathrm { D N A } }$ sequence, after tokenization by $T _ { \mathrm { D N A } }$ , exceeds a defined context length (e.g., 2048 DNA tokens), it is truncated. The chosen $f _ { \mathrm { D N A } }$ architecture then maps each token sequence $D$ to a sequence of high-dimensional per-token embeddings $E _ { \mathrm { D N A } } =$ $( e _ { 1 } , \bar { } \cdot \cdot \cdot , e _ { L ^ { \prime } } ) \in \mathbb { R } ^ { L ^ { \prime } \times \bar { d } _ { \mathrm { d n a } } }$ . These $d _ { \mathrm { d n a } }$ -dimensional embeddings capture context-dependent genomic features. The weights of the $f _ { \mathrm { D N A } }$ are kept frozen during BIOREASON’s training and inference.

# 3.2 Large Language Model $f _ { \mathbf { L L M } } )$ Backbone

The $f _ { \mathrm { L L M } }$ is the primary reasoning engine and text generator. We employ Qwen3 [41, 42], an autoregressive Transformer-based LLM, initialized with its original pre-trained weights. This model receives the multimodal input sequence $X _ { \mathrm { L L M } }$ and is trained to predict the next token $y _ { i }$ in the sequence $Y _ { \mathrm { O U T } }$ , conditioned on the preceding tokens $y _ { < i }$ and $X _ { \mathrm { L L M } }$ . Mathematically, we optimize the parameters $\theta _ { \mathrm { L L M } }$ of the $f _ { \mathrm { L L M } }$ by maximizing the log-likelihood of the observed sequences:

$$
\mathcal { L } = \sum _ { i } \log P ( y _ { i } | y _ { < i } , X _ { \mathrm { L L M } } ; \theta _ { \mathrm { L L M } } )
$$

The $f _ { \mathrm { L L M } }$ utilizes special tokens to structure conversational interactions and reasoning within its textual output $Y _ { \mathrm { O U T } }$ . These include tokens defining user and assistant roles (e.g., <|im_start|>user/assistant . . . <|im_end $| > \mid$ ), structuring reasoning steps (e.g., <think> . . . </think>), alongside standard padding tokens (<|endoftext $| > _ { \ell }$ ).

# 3.3 Multimodal Genomic Integration

Genomic information, as DNA embeddings from $f _ { \mathrm { D N A } }$ , is integrated into the $f _ { \mathrm { L L M } }$ ’s input by stacking these with embeddings of the user’s query $Q _ { \mathrm { T E X T } }$ and special tokens such as <dna_start> and <dna_end>. Key to this integration is the preparation of the DNA embedding block, ${ \bf { E } } _ { \mathrm { { D N A } } } ^ { \prime }$ , formed from one or more input DNA sequences. For each sequence $S _ { \mathrm { D N A } , k }$ , its $f _ { \mathrm { D N A } }$ -generated embedding sequence $E _ { \mathrm { D N A } , k } \in \mathbb { R } ^ { L _ { k } ^ { \prime } \times d _ { \mathrm { d n a } } }$ (where $L _ { k } ^ { \prime }$ is its tokenized length) is projected by a learnable linear layer, $\mathrm { P r o j } : \mathbb { R } ^ { d _ { \mathrm { d n a } } }  \mathbb { R } ^ { d _ { \mathrm { l l m } } }$ , to yield ${ \bf E } _ { \mathrm { D N A } , k } ^ { \prime }$ of dimension $d _ { \mathrm { l l m } }$ . The resulting ${ \bf { E } } _ { \mathrm { { D N A } } } ^ { \prime }$ block is obtained by stacking all ${ \bf E } _ { \mathrm { D N A } , k } ^ { \prime }$ sequences along the sequence dimension.

Concurrently, the user’s tokenized query $Q _ { \mathrm { T E X T } } ~ = ~ ( w _ { 1 } , \dots , w _ { M } )$ is mapped to its embedding sequence $\mathbf { E } _ { Q _ { \mathrm { t e x t } } } = ( E ( w _ { 1 } ) , \dots , E ( w _ { M } ) )$ by the $f _ { \mathrm { L L M } }$ ’s input embedding layer, $E ( \cdot )$ . Similarly, the special tokens <dna_start> and <dna_end> are embedded via $E ( \cdot )$ to produce e<dna_start> and $e _ { < \mathrm { d n } \mathbf { a } _ { \mathbf { - } } \ e \mathrm { n } \mathbf { d } > }$ . These components are then stacked along the sequence dimension to form the multimodal input $X _ { \mathrm { L L M } }$ for $f _ { \mathrm { L L M } }$ .

$$
X _ { \mathrm { L L M } } = ( e _ { < \mathrm { d n a _ { - } s t a r t } > } , \mathbf { E } _ { \mathrm { D N A } } ^ { \prime } , e _ { < \mathrm { d n a _ { - } e n d } > } , \mathbf { E } _ { Q _ { \mathrm { t e x t } } } )
$$

All constituent embedding vectors within $X _ { \mathrm { L L M } }$ receive positional information via Rotary Position Embedding (RoPE) [39], applied according to their final sequence positions. This strategy enables $f _ { \mathrm { L L M } }$ fine-grained attention over both genomic and textual components within a unified modality.

# 3.4 Group Relative Policy Optimization (GRPO)

To further enhance BIOREASON ’s reasoning performance beyond supervised fine-tuning, we employ Group Relative Policy Optimization (GRPO) [36, 12], a reinforcement learning strategy tailored for refining reasoning generation in language models. GRPO leverages reward signals within groups of sampled outputs, eliminating the need for an explicit value estimator. We implement Dr. GRPO [27], an unbiased variant of GRPO that improves token efficiency while maintaining performance.

For the full formalism, including the composite reward design, advantage normalization, and the clipped surrogate objective with KL regularization, please refer to Appendix A.4.
