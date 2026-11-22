# 4 Methodology

## Figure caption (what the figure must convey)

Figure 4: (Left): A heatmap visualization of attention from the last token to input tokens reveals the phenomenon of attention decay. (Middle): The workflow of the CSHI component, which identifies focal heads through comprehensive metric evaluation. (Right): The SAHO component fine-tunes the focal heads to encourage greater attention to system-level constraints.

## Method section

# 4 Methodology

# 4.1 Overview

The proposed FocalLoRA framework consists of two main components: Conflict-Sensitive Heads Identification (CSHI) and System-Aware Heads Optimization (SAHO), corresponding to Section 4.2 and Section 4.3, respectively. CSHI identifies a small set of attention heads that are most sensitive to instruction-level shifts by measuring the divergence in attention distributions between normal and conflict samples. SAHO then applies lightweight fine-tuning to these focal heads using a loss function that explicitly encourages greater attention to system-level constraints. An overview of the entire framework is illustrated in Figure 4.

# 4.2 Conflict-Sensitive Heads Identification

Building on the observations from Figure 2, we have established the existence of focal heads. In this section, we focus on the design of the scoring function used to identify them. Concretely, we adopt a multi-metric scoring approach that evaluates attention head deviations from three complementary perspectives: magnitude difference, directional shift, and distributional divergence. Let $\mathbf { A } _ { \mathrm { c o n f . } } ^ { ( \ell , h ) } \in \mathbb { R } ^ { T \times T }$ and $\mathbf { A } _ { \mathrm { c o n s . } } ^ { ( \ell , h ) } \in \mathbb { R } ^ { T \times T }$ denote the head-level attention matrices obtained from a conflicting and a consistent sample, respectively, at layer $\ell$ and head $h$ , at layer $\ell$ and head $h$ . The element-wise magnitude gap and the change in attention direction are measured by the following two equations, respectively.

$$
\begin{array} { r } { \boldsymbol { \Sigma } _ { \mathrm { m a g } } ^ { ( \ell , h ) } = \big \| \mathbf { A } _ { \mathrm { c o n f . } } ^ { ( \ell , h ) } - \mathbf { A } _ { \mathrm { c o n s . } } ^ { ( \ell , h ) } \big \| _ { 1 } , \boldsymbol { \Delta } _ { \mathrm { d i r } } ^ { ( \ell , h ) } = 1 - \frac { \big \langle \mathbf { a } _ { \mathrm { c o n f . } } ^ { ( \ell , h ) } , \mathbf { \Xi } _ { \mathrm { a c o n s . } } ^ { \star } \big \rangle } { \big \| \mathbf { a } _ { \mathrm { c o n f . } } ^ { ( \ell , h ) } \big \| _ { 2 } } , \mathbf { A } ^ { ( \ell , h ) } \in \mathbb { R } ^ { T \times T } , \mathbf { a } ^ { ( \ell , h ) } \in \mathbb { R } ^ { T } . } \end{array}
$$

Here, $\Delta _ { \mathrm { m a g } } ^ { ( \ell , h ) }$ captures the overall intensity difference between attention distributions under conflicting (4) and consistent inputs by computing the element-wise $\ell _ { 1 }$ norm. This reflects how drastically the attention weights change in absolute value. $\Delta _ { \mathrm { d i r } } ^ { ( \ell , h ) }$ measures the directional shift of attention by computing the cosine dissimilarity between the flattened attention matrices, where $\mathbf { a } ^ { ( \ell , h ) }$ denotes the vectorized form of $\mathbf { A } ^ { ( \ell , h ) }$ . A higher value indicates that the head attends to an entirely different subset of tokens when instruction conflict occurs, even if the magnitude of attention remains similar. Lastly, treating each matrix row as a discrete probability distribution, we employ the symmetrised Kullback–Leibler (KL) divergence:

$$
\Delta _ { \mathrm { d i s t } } ^ { ( \ell , h ) } = \frac { 1 } { T } \sum _ { i = 1 } ^ { T } \biggl ( D _ { \mathrm { K L } } \bigl ( \mathbf { A } _ { \mathrm { c o n f . } } ^ { ( \ell , h ) } [ i ] \bigr | \bigr | \mathbf { A } _ { \mathrm { c o n s . } } ^ { ( \ell , h ) } [ i ] \bigr ) + D _ { \mathrm { K L } } \bigl ( \mathbf { A } _ { \mathrm { c o n s . } } ^ { ( \ell , h ) } [ i ] \bigr | \bigr | \mathbf { A } _ { \mathrm { c o n f . } } ^ { ( \ell , h ) } [ i ] \bigr ) \biggr ) ,
$$

where $D _ { \mathrm { K L } } ( \cdot | | \cdot )$ is computed row-wise to respect query-specific attention patterns. For robustness, we normalise each metric to $[ 0 , 1 ]$ across all heads and take a weighted sum:

$$
\begin{array} { r } { S ^ { ( \ell , h ) } = \alpha \widehat { \Delta } _ { \mathrm { m a g } } ^ { ( \ell , h ) } + \beta \widehat { \Delta } _ { \mathrm { d i r } } ^ { ( \ell , h ) } + \gamma \widehat { \Delta } _ { \mathrm { d i s t } } ^ { ( \ell , h ) } , \quad \alpha + \beta + \gamma = 1 . } \end{array}
$$

Heads with composite scores ranking in the top $10 \%$ are designated as conflict-sensitive and are selected for the optimization phase described in Section 4.3.

# 4.3 System-Aware Heads Optimization

Once the top-ranked conflict-sensitive attention heads $\mathcal { H } = \{ ( \boldsymbol { \ell } , h ) \}$ are identified, we apply low-rank LoRA adapters exclusively to the query and $k e y$ projections of these heads for targeted fine-tuning. The objective of this stage is to amplify the model’s attention to the system instruction segment, specifically at the point of response generation, while leaving the rest of the model unchanged. This enables instruction adherence enhancement with minimal computational overhead.

For each selected head, the original projection weights $\mathbf { W } _ { q } ^ { ( \ell , h ) } , \mathbf { W } _ { k } ^ { ( \ell , h ) }$ are augmented as follows:

$$
\widetilde { \mathbf { W } } _ { q } ^ { ( \ell , h ) } = \mathbf { W } _ { q } ^ { ( \ell , h ) } + \frac { \alpha } { r } \mathbf { B } _ { q } ^ { ( \ell , h ) } \mathbf { A } _ { q } ^ { ( \ell , h ) } , \quad \widetilde { \mathbf { W } } _ { k } ^ { ( \ell , h ) } = \mathbf { W } _ { k } ^ { ( \ell , h ) } + \frac { \alpha } { r } \mathbf { B } _ { k } ^ { ( \ell , h ) } \mathbf { A } _ { k } ^ { ( \ell , h ) } ,
$$

where $r = 8$ is the rank, $\alpha = 1 6$ is a scaling factor, and $\mathbf { A } , \mathbf { B }$ are trainable matrices of shapes $\mathbb { R } ^ { r \times d }$ and $\mathbb { R } ^ { d \times r }$ , respectively. All original model weights remain frozen. This LoRA-based approach introduces fewer than $0 . 0 2 \%$ additional parameters and is compatible with NF4 4-bit quantization. This parameter-efficient adaptation allows the model to selectively refine its attention mechanisms without full-scale retraining or architecture modification.

Given an input sequence $\mathbf { x } = \{ x _ { 1 } , \dots , x _ { T } \}$ , we construct a binary mask $\mathbf { m } \in \{ 0 , 1 \} ^ { T }$ to highlight the system instruction region:

$$
m _ { t } = \left\{ { \begin{array} { l l } { 1 , } & { x _ { t } \in { \mathrm { s y s t e m ~ s e g m e n t } } , } \\ { 0 , } & { { \mathrm { o t h e r w i s e } } . } \end{array} } \right.
$$

This mask is constructed via template-aware parsing and supports multiple formatting schemes, including ChatML, $< |$ system $| >$ , $< |$ im_start $| >$ , and [INST].

Focus Loss. Let A(ℓ,h) $\mathbf { A } _ { b } ^ { ( \ell , h ) } \in \mathbb { R } ^ { T \times T }$ denote the attention matrix for the $b$ -th sample at head $( \ell , h )$ , and let the final row a(ℓ,b $\mathbf { a } _ { b } ^ { ( \ell , h ) } = \mathbf { A } _ { b } ^ { ( \ell , h ) } [ T ; , : ]$ represent the attention weights when generating the last token. We define the attention ratio over the system segment and the associated loss as:

$$
R _ { b } ^ { ( \ell , h ) } = \frac { \sum _ { t = 1 } ^ { T } m _ { b , t } a _ { b , t } ^ { ( \ell , h ) } } { \sum _ { t = 1 } ^ { T } a _ { b , t } ^ { ( \ell , h ) } } , \qquad \mathscr { L } _ { \mathrm { f o c u s } } = - \frac { 1 } { | \mathscr { B } | | \mathscr { H } | } \sum _ { b \in \mathscr { B } ( \ell , h ) \in \mathscr { H } } R _ { b } ^ { ( \ell , h ) } ,
$$

Table 1: System instruction compliance rates under two instruction formats. Each table reports the system instruction compliance rate for two baseline formats (Ordinary and Template) and our method (FocalLoRA) with varying LoRA ranks (#8, #16, #32). Since most mainstream models are designed to accept inputs in the Template format by default, we use it as the reference point when computing relative improvements.   
(a) Simple Instruction Format   
where $\boldsymbol { B }$ denotes the mini-batch. The negative sign encourages the model to allocate more attention to system tokens. To ensure numerical stability, we compute this term in FP32 precision.

Given the limited number of trainable parameters introduced by our lightweight adaptation, we omit the standard language modeling loss and instead adopt an attention-based supervision signal, i.e., $\begin{array} { r } { \mathcal { L } = \lambda _ { f } \mathcal { L } _ { \mathrm { f o c u s } } } \end{array}$ , where $\lambda _ { f }$ governs the strength of the system-aware guidance.
