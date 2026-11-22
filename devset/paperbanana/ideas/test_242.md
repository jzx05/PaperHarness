# 3 Sparse Autoencoders for VLMs

## Figure caption (what the figure must convey)

Figure 2: Computation of our MonoSemanticity score (MS). (A) Embeddings and activations are extracted for a set of images (B) to compute the pairwise embedding similarities and pairwise neuron activations. (C) MS is the average of embedding similarities weighted by the neuron activations.

## Method section

# 3 Sparse Autoencoders for VLMs

# 3.1 Background and Formulation of SAEs

SAEs implement a form of sparse dictionary learning, where the goal is to learn a sparse decomposition of a signal into an overcomplete dictionary of atoms [42]. More specifically, an SAE consists of linear layers $\mathbf { W } _ { \mathrm { e n c } } \in \mathbb { R } ^ { d \times \omega }$ and $\mathbf { W } _ { \mathrm { d e c } } \in \mathbb { R } ^ { \omega \times \check { d } }$ as encoder and decoder, with a non-linear activation function $\sigma : \mathbb { R } ^ { \omega }  \mathbb { R } ^ { \omega }$ . Both layers share a bias term $\mathbf { b } \in \mathbb { R } ^ { d }$ subtracted from the encoder’s input and later added to the decoder’s output. The width $\omega$ of the latent SAE layer is chosen as a factor of the original dimension, such that $\omega : = d \times \varepsilon$ , where $\varepsilon$ is called the expansion factor.

In general, SAEs are applied on embeddings $\mathbf { v } \in \mathbb { R } ^ { d }$ of a given layer $l$ of the model to explain $f : \mathbb { X } \to \mathbb { Y }$ , such that $\hat { f _ { l } } : \mathbb { X } \to \mathbb { R } ^ { d }$ represents the composition of the first $l$ layers and $\mathbb { X } \subset \mathbb { R } ^ { d _ { i } }$ is the space of input images. A given input image $\mathbf { x } \in \mathbb { X }$ is first transformed into the corresponding embedding vector $\mathbf { v } : = f _ { l } ( \mathbf { x } )$ , before being decomposed by the SAE into a vector of activations $\phi ( \mathbf { v } ) \in \mathbb { R } ^ { \omega }$ , and its reconstruction vector $\hat { \mathbf { v } } \in \mathbb { R } ^ { d }$ is obtained by:

$$
\phi ( \mathbf { v } ) : = \sigma ( \mathbf { W } _ { \mathrm { e n c } } ^ { \top } ( \mathbf { v } - \mathbf { b } ) ) , \quad \psi ( \mathbf { v } ) : = \mathbf { W } _ { \mathrm { d e c } } ^ { \top } \mathbf { v } + \mathbf { b } , \quad \hat { \mathbf { v } } : = \psi ( \phi ( \mathbf { v } ) ) .
$$

The linear layers $\mathbf { W } _ { \mathrm { e n c } }$ and $\mathbf { W } _ { \mathrm { d e c } }$ composing the SAE are learned through a reconstruction objective $\mathcal { R }$ and sparsity regularization $s$ , to minimize the following loss:

$$
\begin{array} { r } { \begin{array} { r } { \mathcal { L } ( \mathbf { v } ) : = \mathcal { R } ( \mathbf { v } ) + \lambda \mathcal { S } ( \mathbf { v } ) , } \end{array} } \end{array}
$$

where $\lambda$ is a hyperparameter governing the overall sparsity of the decomposition. The most simple instantiation [7, 49] uses a ReLU activation, an $L ^ { 2 }$ reconstruction objective and an $L ^ { 1 }$ sparsity penalty, such that

$$
\sigma ( \cdot ) : = \mathrm { R e L U } ( \cdot ) , \quad \mathscr { R } ( \mathbf { v } ) : = \| \mathbf { v } - \hat { \mathbf { v } } \| _ { 2 } ^ { 2 } , \quad S ( \mathbf { v } ) : = \| \phi ( \mathbf { v } ) \| _ { 1 } .
$$

The (Batch) TopK SAEs [8, 23, 37] use a TopK activation function governing the sparsity directly through $K$ . Finally, Matryoshka SAEs [9, 39] group neuron activations $\phi ^ { i } ( \mathbf { v } )$ into different levels of sizes $\mathcal { M }$ , to obtain a nested dictionary trained with multiple reconstruction objectives:

$$
\mathcal { R } ( \mathbf { v } ) : = \sum _ { m \in \mathcal { M } } \| \mathbf { v } - \mathbf { W } _ { \mathrm { d e c } } ^ { \top } \phi ^ { 1 : m } ( \mathbf { v } ) \| _ { 2 } ,
$$

where $\phi ^ { 1 : m }$ corresponds to keeping only the first $m$ neuron activations, and setting the others to zero. It is important to note that Matryoshka SAEs can be combined with any SAE variant, e.g. with BatchTopK [9] or ReLU [39], as only the reconstruction objective is modified.

# 3.2 Monosemanticity Score

A neuron’s interpretability increases as its representation becomes disentangled into a single, clear concept. Therefore, quantifying the monosemanticity of individual neurons helps identify the most interpretable ones, while aggregating these scores across an entire layer allows assessing the overall semantic clarity and quality of the representations learned by the SAE. We propose measuring monosemanticity by computing pairwise similarities between images that strongly activate a given neuron, where high similarity indicates these images likely represent the same concept. These similarities can be efficiently approximated using deep embeddings from a pretrained image encoder $E$ . Since selecting a fixed number of top-activating images is challenging due to varying levels of specialization across neurons, we instead evaluate monosemanticity over a large, diverse set of unseen images, weighting each image by its activation strength for the neuron.

We formally describe our proposed MonoSemanticity score (MS) below, with an illustration given in Figure 2. This metric can be computed for each of the $\omega$ neurons extracted from the SAE. Given a diverse set of images $\mathcal { T } = \{ \mathbf { x } _ { n } \in \mathbb { X } \} _ { n = 1 } ^ { N }$ , and a pretrained image encoder $E$ , we first extract embeddings to obtain a pairwise similarity matrix $\dot { \mathbf { S } } = [ s _ { n m } ] _ { n , m } \in [ - 1 , 1 ] ^ { N \times N }$ , which captures semantic similarity between each pair of images. The similarity $s _ { n m }$ of the pair $\left( \mathbf { x } _ { n } , \mathbf { x } _ { m } \right)$ is computed as the cosine similarity between the corresponding pair of embedding vectors:

$$
s _ { n m } : = \frac { E ( \mathbf { x } _ { n } ) \cdot E ( \mathbf { x } _ { m } ) } { | E ( \mathbf { x } _ { n } ) | | E ( \mathbf { x } _ { m } ) | } .
$$

We then collect activation vectors $\{ \mathbf { a } ^ { k } = [ a _ { n } ^ { k } ] _ { n } \in \mathbb { R } ^ { N } \} _ { k = 1 } ^ { \omega }$ across all $\omega$ neurons, for all images in the dataset $\mathcal { T }$ . Specifically, for each image ${ \bf x } _ { n }$ , the activation of the $k$ -th neuron:

$$
\begin{array} { r } { \mathbf { v } _ { n } : = f _ { l } ( \mathbf { x } _ { n } ) , \quad a _ { n } ^ { k } : = \phi ^ { k } ( \mathbf { v } _ { n } ) , } \end{array}
$$

where $l$ represents the layer at which the SAE is applied, $f _ { l }$ is the composition of the first $l$ layers of the explained model, and $\phi ^ { k }$ is the $k$ -th neuron of $\phi ( \mathbf { v } _ { n } )$ (or of $\mathbf { v } _ { n }$ when evaluating neurons of the original layer $l$ of $f$ ). To ensure a consistent activation scale, we apply min-max normalization to each $\mathbf { a } ^ { k }$ , yielding $\dot { \tilde { \mathbf { a } } } ^ { k } : = [ \tilde { a } _ { n } ^ { k } ] _ { n } \in [ 0 , 1 ] ^ { N }$ , where

$$
\tilde { a } _ { n } ^ { k } = \frac { a _ { n } ^ { k } - \operatorname* { m i n } _ { n ^ { \prime } } a _ { n ^ { \prime } } ^ { k } } { \operatorname* { m a x } _ { n ^ { \prime } } a _ { n ^ { \prime } } ^ { k } - \operatorname* { m i n } _ { n ^ { \prime } } a _ { n ^ { \prime } } ^ { k } } .
$$

Using these normalized activations, we compute a relevance matrix $\mathbf { R } ^ { k } = [ r _ { n m } ^ { k } ] _ { n , m } \in [ 0 , 1 ] ^ { N \times N }$ for each one of the $\omega$ neurons, which quantifies the shared neuron activation of each image pair:

$$
r _ { n m } ^ { k } : = \tilde { a } _ { n } ^ { k } \tilde { a } _ { m } ^ { k } .
$$

Figure 3: Top activating images of neurons with MonoSemanticity (MS) scores ranging from high MS = MS = 0.90.9  MS = MS = 0.9MS = 0.70.7  MS = MS = 0.9MS = 0.40.70.4  MS = MS = 0.3MS = 0.40.70.3  MS = MS = 0.3MS = 0.40.7MS = 0.20.2(left) to low (right). Higher scores correlate with more similar images, reflecting monosemanticity.

Finally, our proposed score $\mathbf { M S } ^ { k } \in [ - 1 , 1 ]$ for the $k$ -th neuron is computed as the average pairwise similarity weighted by the relevance, without considering same image pairs $\left( \mathbf { x } _ { n } , \mathbf { x } _ { n } \right)$ :

$$
\mathbf { M S } ^ { k } : = \frac { 1 } { N ( N - 1 ) } \sum _ { n = 1 } ^ { N } \sum _ { \underset { m \neq n } { m = 1 } } ^ { N } r _ { n m } ^ { k } s _ { n m } .
$$

# 3.3 Steering MLLMs with Vision SAEs

Finding monosemantic neurons is not only useful for interpretability. The SAEs let us induce controllable semantic biases in the response of MLLMs without modifying the underlying model parameters, and without touching any textual part. In other words, we can steer the model into seeing N#10024  N#320  N#3181  N#6664  N#or not targeted concepts in the image. Our MS score becomes a strong tool to help select the most monosemantic neurons for a precise and efficient steering.

We first describe LLaVA [36] as an example MLLM architecture. The LLaVA model $g : \mathbb { X } \times \mathbb { T } \to \mathbb { T }$ expects a pair of image and text $\mathbf { \rho } ( \mathbf { x } , \mathbf { t } )$ and outputs a text answer $\mathbf { o }$ , where $\mathbb { T } \subset \bar { \mathbb { R } } ^ { d _ { t } }$ is the word embedding space. Internally, it converts the image $\mathbf { x }$ into $t _ { \mathbf { x } } \in \mathbb { N }$ token embeddings $\{ { \mathbf { v } } _ { i } \} _ { i = 1 } ^ { t _ { \mathbf { x } } }$ obtained from vision encoder $f _ { l } : \mathbb { X } \to \mathbb { R } ^ { d \times t _ { \mathbf { X } } }$ composed of the first $l$ layers of CLIP [47]. These embeddings are then projected into visual tokens $\mathbf { H } _ { \mathbf { x } } \in \mathbb { R } ^ { d _ { t } \times t _ { \mathbf { x } } }$ in the word embedding space, and are finally fed along with tokenized text $\mathbf { H } _ { \mathbf { t } } \in \mathbb { R } ^ { d _ { t } \times t _ { \mathbf { t } } }$ into the pretrained LLM (e.g. LLaMA [54] or Vicuna [10]) to obtain the output text o.

We modify this architecture by injecting a pretrained SAE $( \phi , \psi )$ of width $\omega$ at the token-level after the vision encoder $f _ { l }$ . For all token embeddings $\mathbf { v } _ { i } \in \mathbb { R } ^ { d } , i \in \left. 1 , \dots , t _ { \mathbf { x } } \right.$ , we first extract the SAE decomposition into activation $\mathbf { a } _ { i } : = \phi ( \mathbf { v } _ { i } ) \in \mathbb { R } ^ { \omega }$ across all neurons. After identifying the neuron $k \in \{ 1 , \ldots , \omega \}$ representing the targeted concept, to steer the overall model $g$ towards this concept, we manipulate the SAE activations of all token embeddings for the neuron $k$ to obtain $\{ \hat { \mathbf { a } } _ { i } \in \mathbb { R } ^ { \omega } \} _ { i = 1 } ^ { t _ { \mathbf { X } } }$

$$
\forall j \in \{ 1 , \dots , \omega \} , \quad \hat { a } _ { i } ^ { j } = \left\{ \begin{array} { l l } { \alpha , } & { j = k } \\ { a _ { i } ^ { j } , } & { j \ne k } \end{array} \right.
$$

where $\alpha \in \mathbb { R }$ is the intervention value we want to apply to the activation of neuron $k$ . Finally, we decode the manipulated activation vectors for each token $\hat { \mathbf { a } } _ { i }$ back into a manipulated token embedding $\hat { \mathbf { v } } _ { i } = \psi ( \hat { \mathbf { a } } _ { i } ) \in \mathbb { R } ^ { d }$ with the SAE decoder. Token embeddings are then processed as usual to generate the steered LLaVA’s response. We include an illustration of the overall process in the Appendix.
