# 2 How to Map FM Representations into an LLM in a Training-free Manner?

## Figure caption (what the figure must convey)

Figure 1: Comparison of (a) ICL, (b) multi-modal LLM, and (c) in-context representation learning.

## Method section

# RQ1 (Sec. 2 & 3): How to Map FM Representations into an LLM in a Training-free Manner?

DAligned We first study ICRL designs that integrate the FM representation vectors directly in the text prompt as few-shot examples. To fit these high-dimensional vectors as text within LLM’s limited context D Embedding window, we employ dimensionality reduction (i.e., PCA) and find this simple strategy surprisingly dLLM  PCA effective. We also investigate using a projection module to interface between the FM representations Scale1and a text-based LLM’s embedding layer. To enable inference-time integration of the non-text Shift1 modality, we also examine several training-free projection methods that map FM representations Embedding Layer Projector into the LLM’s embedding space without fine-tuning and compare their empirical performances. Notably, our analysis indicates that an approach based on optimal transport theory, which aligns the distribution of FM representations with that of LLM embeddings, yields promising results.

# RQ2 (Sec. 4): What Factors affect ICRL Performance?

We found that key parameters affecting standard ICL, such as the number of few-shot examples, OT similarly influence ICRL. Additionally, we analyze various parameters in ICRL to gain deeper insights into their impact on performance.

# RQ3 (Sec. 5): What are the Mechanisms behind ICRL?

Our findings show that ICRL performance improves when projected FM representations closely resemble their corresponding text embeddings, while larger deviations can harm performance. Additionally, we observed an inverse correlation between the similarity of ICRL-projected representations across different few-shot examples and ICRL performance, implying that excessive uniformity among projected representations may hinder effectiveness. Lastly, we found that when traditional ICL is present, the mode of ICRL representations shifts, leading them to be treated as pause tokens [17].

The main contributions of this paper are as follows: (i) To the best of our knowledge, the proposed in-context representation learning is the first training-free approach to integrate non-text modalities into a text-based LLM. (ii) We explore various design choices and analyze their impact on ICRL performance across a range of molecular domain tasks. (iii) We present mechanistic insights behind ICRL to show how the distribution of projected representation affects performance.

# 2 How to Map FM Representations into an LLM in a Training-free Manner?

In this section, we first discuss the proposed ICRL framework, which encompasses two different locations to integrate FM representations into a text-based LLM: (1) introduction of the representation as a string in the prompt text and (2) injection of the FM features into the LLM embedding spaces. Then, we introduce several methods that constitute the proposed ICRL framework; detailed algorithmic descriptions of the overall pipeline and each injection strategy are provided in Appendix D.

# 2.1 Preliminaries

In-Context Learning & LLM. Consider the general ICL framework [12]: given a set of text inputs $\mathbf { X } = [ x _ { 1 } , \ldots , x _ { n } ]$ , i.e., molecular SMILES sequences, and the task label $y \in \mathcal { V }$ , a pre-trained LLM $\psi$ predicts by selecting the candidate with the highest score based on a demonstration set $E$ . This set comprises the instruction $I$ and $k$ demonstration examples: $E = \{ I , ( x _ { 1 } , y _ { 1 } ) , \dots , ( x _ { k } , y _ { k } ) \}$ , where each $( x _ { i } , y _ { i } )$ represents a few-shot learning exemplar. The final prediction $\hat { y }$ is computed using a scoring function $f$ over the entire input sequence:

$$
\hat { y } = \arg \operatorname* { m a x } _ { y _ { j } \in \mathcal { V } } f _ { \psi } ( y _ { j } , E , \mathbf { X } ) .
$$

where $\mathbf { X }$ represents a set of text examples. Within this framework, the LLM $\psi$ implements the above formulation through sequential token processing. Specifically, for each input sequence $x _ { i }$ , the embedding layer of LLM $\psi _ { e }$ converts it into a sequence of token embeddings: $g _ { i } = \psi _ { e } ( x _ { i } ) \in$ $\mathbb { R } ^ { t _ { i } \times d _ { L L M } }$ , where $t _ { i }$ is the number of tokens corresponding to $x _ { i }$ , and $d _ { L L M }$ is the dimensionality of each token embedding. For convenience, the distribution of LLM outputs is denoted as: $\mathcal { D } _ { L L M } \in$ $\mathbb { R } ^ { T \times d _ { L L M } }$ , where $\textstyle T = \sum _ { i = 1 } ^ { n } t _ { i }$ is the total number of tokens across all inputs.

Foundation Model. We define the FM as a mapping: $\phi : \mathbf { X }  \mathbb { R } ^ { N \times d _ { F M } }$ , and the extracted representations are structured as: $\mathbf { H } \in \mathbb { R } ^ { N \times M \times d _ { F M } }$ , where $M$ is the number of extracted feature vectors, and $d _ { F M }$ is the corresponding dimensionality. In this article, we focus on the sentence-level classification feature, i.e., $M = 1$ , and denote the distribution of the extracted representations as $\mathcal { D } _ { F M } \in \mathbb { R } ^ { N \times d _ { F M } }$ . Further details on feature extraction schemes can be found in Appendix F.6.

Projector. We employ a simple multilayer linear model (MLM) to align the FM and LLM embedding spaces, defined as $P \colon \mathbb { R } ^ { d _ { F \dot { M } } }  \mathbb { R } ^ { d _ { L L \dot { M } } }$ . The projected embedding distribution is denoted as $\mathcal { D } _ { P r o j }$

# 2.2 In-Context Representation Learning

Unlike standard ICL, which constructs examples $( x _ { i } , y _ { i } )$ only from textual inputs, and Multi-modal Large Language Model (MLLM) methods requiring supervised training for modality alignment, ICRL directly injects adjusted FM representations into LLMs without training, i.e., $( r _ { i } , y _ { i } )$ , bypassing raw input $x$ . We classify our methods into two injection levels and discuss their design and theoretical foundations in the following subsections.

# 2.2.1 Text-Level Injection

PCA. A straightforward approach to integrating FM representations into LLMs is to embed the highdimensional vectors directly into the prompt as strings. However, these high-dimensional embeddings often surpass the context window limitations of most models and make them incompatible with ICL approaches. To address this challenge, we implement PCA for dimensionality reduction. This transformation maps the original embeddings to a lower-dimensional space: $\mathcal { D } _ { P C A } \bf { \bar { \Pi } } \in \mathbb { R } ^ { N \times d _ { R e d u c e d } }$ where $d _ { R e d u c e d } \ll d _ { F M }$ . Let $\mathbf { W } _ { P C A } \in \mathbf { \mathbb { R } } ^ { d _ { F M } \times d _ { R e d u c e d } }$ , the reduced-dimensional embeddings $\mathrm { H } _ { p c a } = \mathrm { H } \times \mathrm { W } _ { P C A }$ are subsequently converted into PCA strings $\mathrm { S } _ { p c a }$ , enabling their seamless integration into the prompt while retaining the most critical features of the original representations.

# 2.2.2 Embedding-Level Injection

While dimensionality reduction enables the FM representations to fit within the text prompt, the vector strings still occupy a substantial portion of the prompt and incur information loss, thereby limiting their effectiveness. To address these limitations and enhance the LLM’s understanding of these representations, we propose several embedding-level injection methods that directly inject features into the LLM’s text embedding layer:

Zero-Pad. The simplest approach applies zero padding to FM representations to match the dimensionality of the LLM embedding space, offering a straightforward solution that preserves the original representation components. Then, we apply a normalization step (as detailed in Appendix G.1) to adjust the mean and variance of the padded representation to match the average mean and variance of the LLM’s embeddings before feeding it into the LLM. This prevents the generation of irrelevant or nonsensical outputs due to input embeddings with out-of-distribution statistics.

Random Projection. We employ a randomly initialized MLM as a projector module to address the dimension mismatch problem. In contrast to previous studies [29], this projector is untrained and devoid of activation functions, which is mathematically equivalent to simple matrix multiplication, making it a lightweight and efficient solution. Then the projected features are directly concatenated with the embeddings of the rest of the example.

Optimal Transport Alignment. Directly using random projectors may result in a distribution mismatch between the LLM’s embeddings and the mapped FM representations. As a mathematical framework designed to align two distributions, optimal transport (OT) provides a viable solution to resolve this mismatch [53]. In this approach, we extract the tokens corresponding to the original input $x _ { i }$ or the representation string obtained by the PCA model. These token embeddings serve as the target distribution in OT to adjust the projected results $\mathbf { H } _ { p r o j } = P ( \mathbf { H } )$ . The alignment process is formalized as follows: Let $\mathcal { D } _ { p r o j } \in \mathbb { R } ^ { N \times d _ { L L M } }$ and $\mathcal { D } _ { t a r } \in \mathbb { R } ^ { N ^ { \prime } \times d _ { L L M } }$ represent the source and target distributions, respectively, where $N ^ { \prime }$ denote the number of tokens in the target distribution. The final objective can be formulated as:

$$
\operatorname* { m i n } _ { \gamma \in \Pi ( \mu , \nu ) } \int _ { \mathcal { D } _ { p r o j } \times \mathcal { D } _ { t a r } } c ( u , v ) \partial \gamma ( u , v ) ,
$$

where $\gamma \in \Pi ( \mu , \nu )$ is the transport plan that defines how to map the points in the source distribution to the target one, $\mu$ and $\nu$ are the marginal distributions over $\mathcal { D } _ { \mathrm { p r o j } }$ and $\mathcal { D } _ { \mathrm { t a r } }$ , respectively. $c ( u , v )$ is the function that measures the cost of moving an element $u$ from $\mathcal { D } _ { p r o j }$ to $v$ in $\mathcal { D } _ { t a r }$ .

For practical implementation, we align the mean and variance of each dimension of $\mathcal { D } _ { p r o j }$ to match the corresponding dimension of $\mathcal { D } _ { t a r }$ , i.e., for each dimension $j$ , we have:

$$
s h i f t _ { j } = \bar { \bf v } _ { j } - \bar { \bf u } _ { j } \quad \mathrm { a n d } \quad s c a l e _ { j } = \frac { \sigma _ { t , j } } { \sigma _ { p , j } } ,
$$

where $\bar { \mathbf { u } } _ { j }$ , $\bar { \bf v } _ { j }$ , $\sigma _ { p , j }$ and $\sigma _ { t , j }$ represent the means and standard deviations of the $j$ -th dimension of $\mathcal { D } _ { p r o j }$ and $\mathcal { D } _ { t a r }$ , respectively. The final aligned embeddings ${ \mathbf { H } } _ { a l i g n e d }$ are obtained by applying the following transformation:

$$
O T ( \mathcal { D } _ { p r o j } , \mathcal { D } _ { t a r } ) = s c a l e \cdot \mathbf { H } _ { p r o j } + s h i f t .
$$

Given the differing target distributions, we propose two OT-based alignment methods:

OT - Embed. To enhance the interpretability of the representation for the LLM, a suitable alignment target is the LLM embedding of input text features (e.g., SMILES). Specifically, for each input $x _ { i }$ , the target embedding $\psi _ { e } ( x _ { i } )$ is computed as the mean of its token-level embeddings. The adjusted embeddings can then be represented as: $\mathbf { H } _ { \mathrm { a l i g n e d } } = O T ( \mathbf { H } _ { \mathrm { p r o j } } , \psi _ { e } ( \mathbf { X } ) )$ .

OT - PCA. Another OT variant uses the embeddings of the stringified, dimensionally reduced FM representations $\mathrm { S _ { P C A } }$ as the target distribution, as this approach more closely captures the token embeddings associated with FM representations. This can be expressed as: $\mathbf { H } _ { \mathrm { a l i g n e d } } =$ $O T ( \mathbf { H } _ { \mathrm { p r o j } } , \psi _ { e } ( \mathbf { S } _ { \mathrm { p c a } } ) )$ . Note that the computation of OT shif t and scale parameters needs to be performed only once and takes negligible time, the subsequent use only requires quick adjustments. We describe the OT method in more detail in Alg. 5.

Random Noise. To verify whether the model is learning from the FM representation, we conduct an ablation study by replacing informative FM features with random noise.

Theoretical support for linear projector. In designing the projector, we initially experimented with a commonly used two-layer MLP. However, the mapped representations show greater similarity, suggesting a noticeable loss of information [31]. Here, we conduct a theoretical analysis to examine how nonlinear activations in the projector layers can affect the original embedding geometry.

Following [31], given a linear layer with random initialization. Let $\mathbf { W } \in \mathbb { R } ^ { d \times d }$ be a random square weight matrix such that each entry ${ \bf W } _ { k , l }$ is an i.i.d. Gaussian random variable, i.e., $\mathbf { W } _ { k , l } \sim \mathcal { N } ( \hat { 0 } , \frac { 1 } { d } )$ . We consider affine transformations of the form $\mathbf { W } \mathbf { X } + \mathbf { b }$ , where $\mathbf { b } \in \mathbb { R } ^ { d }$ is a random bias vector. Our objective is to demonstrate that such random linear mappings preserve the norms and angles of high-dimensional vectors, thereby retaining the underlying variability of the original embeddings.

Theorem 1 (Concentration of Norm Under Random Linear Projector). Let $\pmb { u } \in \mathbb { R } ^ { d }$ be a fixed vector, and that $\pmb { W } \in \mathbb { R } ^ { d \times d }$ has i.i.d. entries $\mathbf { { W } } _ { k , l } \sim { \mathcal { N } } ( 0 , 1 / d ) ,$ , independent of a bias vector $\pmb { b } \in \mathbb { R } ^ { d }$ . Then for any $\delta _ { 1 } \in ( 0 , 1 )$ , with probability at least $1 - \delta _ { 1 }$ , there exists $\epsilon _ { 1 } = O ( \sqrt { \log ( 1 / \delta _ { 1 } ) / d } )$ such that:

$$
\left| \| W u + b \| ^ { 2 } - \left( \| b \| ^ { 2 } + \| u \| ^ { 2 } \right) \right| \ \leq \ \epsilon _ { 1 } \left( \| b \| ^ { 2 } + \| u \| ^ { 2 } \right) .
$$

Proof Sketch. Each coordinate $( \mathbf { W } \mathbf { u } + \mathbf { b } ) _ { k }$ is a sum of Gaussian variables with variance on the order of $\| \dot { \mathbf { u } } \| ^ { 2 } / d$ , shifted by $\mathbf { b } _ { k }$ . By applying classical concentration inequalities (e.g., Chebyshev’s), the squared norm $\| \mathbf { W } \mathbf { u } + \mathbf { b } \| ^ { 2 }$ concentrates around its mean $\| \mathbf { b } \| ^ { 2 } + \| \mathbf { u } \| ^ { 2 }$ . We provide the full derivation and proof for all theorems in Appendix E.1 and E.2. □

Theorem 2 (Preservation of Cosine Similarity). Let $u , \pmb { \nu } \in \mathbb { R } ^ { d }$ be any two fixed vectors, and $\pmb { W } \in \mathbb { R } ^ { d \times d }$ have i.i.d. entries $\mathbf { { W } } _ { k , l } \sim { \mathcal { N } } ( 0 , 1 / d )$ . Then for any $\delta _ { 2 } \in ( 0 , 1 )$ , there exists a small $\epsilon _ { 2 } = O ( \sqrt { \log ( 1 / \delta _ { 2 } ) / d } )$ such that with high probability at least $1 - \delta _ { 2 }$ , we have:

$$
\left| \cos \bigl ( W u , \ W \nu \bigr ) \ - \ \cos ( { \pmb u } , { \pmb \nu } ) \right| \ \le \ \epsilon _ { 2 } .
$$

Remark. We set the bias term $\mathbf b = \mathbf 0$ in our theoretical analysis and subsequent experiments. This choice enables exact matching between pre- and post-projection cosine similarities, as any non-zero bias would introduce additional terms that obscure this relationship.

Corollary 1. Nonlinear activations may distort vector angles and inflate similarities. Formally, let $\sigma ( \cdot )$ be a nonlinear activation (e.g., ReLU, sigmoid). Then with high probability:

$$
\left| \cos \bigl ( \sigma ( \mathbf { W } \mathbf { u } ) , \sigma ( \mathbf { W } \mathbf { v } ) \bigr ) - \cos ( \mathbf { u } , \mathbf { v } ) \right| > \left| \cos \bigl ( \mathbf { W } \mathbf { u } , \mathbf { W } \mathbf { v } \bigr ) - \cos ( \mathbf { u } , \mathbf { v } ) \right| .
$$

This effect arises because both norms and dot products tend to concentrate under random linear mappings $\mathbf { x } \mapsto \mathbf { W } \mathbf { x }$ , thus preserving the geometric distinctions (i.e., angles) among points in highdimensional space [31]. In contrast, nonlinear activations with range constraints or sparsity-inducing properties (e.g., ReLU, sigmoid) may suppress variation and exaggerate alignment, leading to inflated cosine similarities even for originally dissimilar inputs. Empirical evidence and theoretical proof supporting this corollary are presented in Sec. 4 and Appendix E.3.
