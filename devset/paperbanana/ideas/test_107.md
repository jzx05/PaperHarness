# 3. Our method: vec2vec

## Figure caption (what the figure must convey)

Figure 2: Given only a vector database from an unknown model, vec2vec translates the database into the space of a known model using latent structure alone. Converted embeddings reveal sensitive information about the original documents, such as the topic of an email (pictured, real example).

## Method section

# 3 Our method: vec2vec

Unsupervised translation has been successful in computer vision, using a combination of cycle consistency and adversarial regularization [36, 69]. Our design of vec2vec is inspired in part by these methods. We aim to learn embedding-space translations that are cycle-consistent (mapping to and from an embedding space should end in the same place) and indistinguishable (embeddings for the same text from either space should have identical latents).

# 3.1 Architecture

We propose a modular architecture, where embeddings are encoded and decoded using space-specific adapter modules and passed through a shared backbone network. Figure 2 shows these components. Input adapters $A _ { 1 } : \mathbb { R } ^ { \dot { d } }  \mathbb { R } ^ { Z }$ and $\mathbf { \bar { \Phi } } _ { A _ { 2 } } : \mathbb { R } ^ { d } \to \mathbb { R } ^ { Z }$ transform embeddings from each encoder-specific space into a universal latent representation of dimension $Z$ . The shared backbone $T : \mathbb { R } ^ { Z } \overset { \cdot } {  } \mathbb { R } ^ { Z }$ extracts a common latent embedding from adapted inputs. Output adapters $B _ { 1 } : \mathbb { R } ^ { Z }  \mathbb { R } ^ { d }$ and $B _ { 2 } : \mathbb { R } ^ { Z }  \mathbb { R } ^ { d }$ translate these common latent embeddings back into the encoder-specific spaces. Thus, translation functions $F _ { 1 } , F _ { 2 }$ and additional reconstruction mappings $R _ { 1 } , R _ { 2 }$ are defined as:

$$
F _ { 1 } = B _ { 2 } \circ T \circ A _ { 1 } , \quad F _ { 2 } = B _ { 1 } \circ T \circ A _ { 2 } \quad R _ { 1 } = B _ { 1 } \circ T \circ A _ { 1 } \quad R _ { 2 } = B _ { 2 } \circ T \circ A _ { 2 }
$$

Parameters of all components are collectively denoted $\theta = \left\{ A _ { 1 } , A _ { 2 } , T , B _ { 1 } , B _ { 2 } \right\}$ .

Unlike images, embeddings do not have any spatial bias. Instead of CNNs, we use multilayer perceptrons (MLP) with residual connections, layer normalization, and SiLU nonlinearities. Discriminators mirror this structure but omit residual connections to simplify adversarial learning.

# 3.2 Optimization

In addition to the ‘generator’ networks $F$ and $R$ , we introduce discriminators operating on both the latent representations of $F ( D _ { 1 } ^ { \ell } , D _ { 2 } ^ { \ell } )$ and the output embeddings $( D _ { 1 } , D _ { 2 } )$ .

Our goal is to train the parameters of $\theta$ by solving:

$$
\theta ^ { * } = \arg \operatorname* { m i n } _ { \theta } \operatorname* { m a x } _ { D _ { 1 } , D _ { 2 } , D _ { 1 } ^ { \ell } , D _ { 2 } ^ { \ell } } \mathcal { L } _ { \mathrm { a d v } } ( F _ { 1 } , F _ { 2 } , D _ { 1 } , D _ { 2 } , D _ { 1 } ^ { \ell } , D _ { 2 } ^ { \ell } ) + \lambda _ { \mathrm { g e n } } \mathcal { L } _ { \mathrm { g e n } } ( \theta ) ,
$$

where ${ \mathcal { L } } _ { \mathrm { a d v } }$ and $\mathcal { L } _ { \mathrm { g e n } }$ represent adversarial and generator-specific constraints respectively and hyperparameter $\lambda _ { \mathrm { g e n } }$ controls their tradeoff.

Adversarial. The adversarial loss encourages generated embeddings to match the empirical distributions of original embeddings both at the embedding and latent levels. Specifically, applying the standard GAN loss formulation [13] to both levels yields:

$$
\begin{array} { r l } & { \mathcal { L } _ { \mathrm { a d v } } ( F _ { 1 } , F _ { 2 } , D _ { 1 } , D _ { 2 } , D _ { 1 } ^ { \ell } , D _ { 2 } ^ { \ell } ) = \mathcal { L } _ { \mathrm { G A N } } ( D _ { 1 } , F _ { 1 } ) + \mathcal { L } _ { \mathrm { G A N } } ( D _ { 2 } , F _ { 2 } ) } \\ & { \qquad + \mathcal { L } _ { \mathrm { G A N } } ( D _ { 1 } ^ { \ell } , T \circ A _ { 1 } ) + \mathcal { L } _ { \mathrm { G A N } } ( D _ { 2 } ^ { \ell } , T \circ A _ { 2 } ) . } \end{array}
$$

Generator. Because adversarial losses alone do not guarantee that translated embeddings preserve semantics [69], we introduce three additional constraints to help the generator learn a useful mapping:

Reconstruction enforces that an embedding, when mapped into the latent space and back into its original embedding space, closely matches its initial representation:

$$
\begin{array} { r } { { \cal L } _ { \mathrm { r e c } } ( R _ { 1 } , R _ { 2 } ) = \mathbb { E } _ { x \sim p } \| R _ { 1 } ( x ) - x \| _ { 2 } ^ { 2 } + \mathbb { E } _ { y \sim q } \| R _ { 2 } ( y ) - y \| _ { 2 } ^ { 2 } . } \end{array}
$$

where $p$ and $q$ are distributions of embeddings sampled from $M _ { 1 }$ and $M _ { 2 }$ , respectively.

Cycle-consistency acts as an unsupervised proxy for supervised pair alignment, ensuring that $F$ and $G$ can translate an embedding to the other embedding space and back again with minimal corruption:

$$
\begin{array} { r } { \mathcal { L } _ { \mathrm { C C } } ( F _ { 1 } , F _ { 2 } ) = \mathbb { E } _ { x \sim p } \| F _ { 2 } ( F _ { 1 } ( x ) ) - x \| _ { 2 } ^ { 2 } + \mathbb { E } _ { y \sim q } \| F _ { 1 } ( F _ { 2 } ( y ) ) - y \| _ { 2 } ^ { 2 } . } \end{array}
$$

Vector space preservation $( V S P )$ ensures that pairwise relationships between generated embeddings remain consistent under translation [46, 65]. Given a batch of $B$ embeddings $x _ { 1 } , . . . , x _ { B }$ and $y _ { 1 } , . . . , y _ { B }$ we sum their average pairwise distances after translation by both $F _ { 1 }$ and $F _ { 2 }$ :

$$
\begin{array} { c } { \displaystyle \mathcal { L } _ { \mathrm { V S P } } ( F _ { 1 } , F _ { 2 } ) = \frac { 1 } { B } \sum _ { i = 1 } ^ { B } \sum _ { j = 1 } ^ { B } \bigg [ \| M _ { 1 } ( x _ { i } ) \cdot M _ { 1 } ( x _ { j } ) - F _ { 1 } ( M _ { 1 } ( x _ { i } ) ) \cdot F _ { 1 } ( M _ { 1 } ( x _ { j } ) ) \| _ { 2 } ^ { 2 } } \\ { + \| M _ { 2 } ( y _ { i } ) \cdot M _ { 2 } ( y _ { j } ) - F _ { 2 } ( M _ { 2 } ( y _ { i } ) ) \cdot F _ { 2 } ( M _ { 2 } ( y _ { j } ) ) \| _ { 2 } ^ { 2 } \bigg ] } \end{array}
$$

Combining these losses yields: $\begin{array} { r } { \mathcal { L } _ { \mathrm { g e n } } ( \theta ) = \lambda _ { \mathrm { r e c } } \mathcal { L } _ { \mathrm { r e c } } ( R _ { 1 } , R _ { 2 } ) + \lambda _ { \mathrm { C C } } \mathcal { L } _ { \mathrm { C C } } ( F _ { 1 } , F _ { 2 } ) + \lambda _ { \mathrm { V S P } } \mathcal { L } _ { \mathrm { V S P } } ( F _ { 1 } , F _ { 2 } ) , } \end{array}$ where hyperparameters $\lambda _ { \mathrm { C C } } , \lambda _ { \mathrm { r e c } }$ , and $\lambda _ {  { \mathrm { V S P } } }$ control relative importance.
