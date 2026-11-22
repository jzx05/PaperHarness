# 3.3 Framework Architecture

## Figure caption (what the figure must convey)

Figure 2: Overview of Venus-MAXWELL. Venus-MAXWELL utilizes matrix-driven scoring to enable PLMs to learn the mutation landscape of a protein through a single forward-backward computation process.

## Method section

# 3.3 Framework Architecture

The overview of Venus-MAXWELL is shown in Figure 2. Specifically, by reformulating zero-shot mutation scoring (Equation 2) as matrix-driven scoring, Venus-MAXWELL enables PLMs to compute the mutation landscape in a single forward pass. Crucially, the process is differentiable, allowing PLMs to be fine-tuned on protein mutation $\Delta \Delta G$ landscapes through backpropagation.

For a protein sequence $\mathbf { A } = ( a _ { 1 } , a _ { 2 } , \ldots , a _ { n } )$ , Venus-MAXWELL computes the landscape as follows:

Sequence encoding. The sequence $\mathbf { A }$ is first tokenized into a one-hot encoding matrix $\textbf { X } \in$ $\{ 0 , 1 \} ^ { n \times | \mathrm { \bf A } | }$ . For each position $i$ , the row $\mathbf { X } _ { i }$ is a one-hot vector where the entry corresponding to the wild-type amino acid $a _ { i }$ is set to 1, and all other entries are set to 0.

Figure 2: Overview of Venus-MAXWELL. Venus-MAXWELL utilizes matrix-driven scoring to enable PLMs to learn the mutation landscape of a protein through a single forward-backward computation process.

Probability prediction. The PLM computes a log-probability matrix $\mathbf { Q } \in \mathbb { R } ^ { n \times | \mathcal { A } | }$ :

$$
\mathbf { Q } = \log ( \mathbf { P } ) = \log f _ { \theta } ( \mathbf { A } ) ,
$$

where $f _ { \theta }$ is the parameterized PLM function, and the logarithm is applied element-wise. Each entry $\mathbf { Q } _ { i , j }$ represents the log-probability of amino acid $a _ { j }$ at position $i$ .

Wild-type probability extraction. To isolate the log-probabilities associated with the wild-type amino acids, we compute the Hadamard product (element-wise multiplication) between the logprobability matrix Q and the one-hot encoding matrix X, yielding a matrix Qwt ∈ Rn×|A|:

$$
\mathbf { Q } _ { \mathrm { w t } } = \mathbf { Q } \circ \mathbf { X } ,
$$

where $\circ$ is the Hadamard product. Since $\mathbf { X } _ { i , j } = 1$ only for the wild-type amino acid $a _ { i }$ at position $i$ , $\mathbf { Q } _ { \mathrm { w t } }$ retains log-probabilities at wild-type positions and zeros elsewhere.

Wild-type vector construction. The matrix $\mathbf { Q } _ { \mathrm { w t } }$ is then aggregated to produce a compact representation of the wild-type probabilities by summing $\mathbf { Q } _ { \mathrm { w t } }$ over the amino acid dimension:

$$
\begin{array} { r } { \pmb { v } = \mathbf { Q } _ { \mathrm { w t } } \mathbf { 1 } _ { | \mathcal { A } | } , } \end{array}
$$

where $\mathbf { 1 } _ { | \mathcal { A } | } \in \mathbb { R } ^ { | \mathcal { A } | }$ is a unity vector and $v _ { i }$ is the log-probability of the wild-type amino acid $a _ { i }$

Wild-type matrix replication. To enable comparison between wild-type and mutant probabilities, the wild-type log-probability vector $\textbf {  { v } }$ is replicated along the column dimension $| { \cal A } |$ times to form a matrix ${ \bf V } _ { \mathrm { w t } } ^ { \mathrm { r e p } } \in \mathbb { R } ^ { n \times | \mathcal { A } | }$ . Specifically, we form $\mathbf { V } _ { \mathrm { w t } } ^ { \mathrm { r e p } }$ through multiplication of $\pmb { v }$ with the unity vector $\mathbf { 1 } _ { | \mathcal { A } | } ^ { T } \in \mathbb { R } ^ { 1 \times | \mathcal { A } | }$ :

$$
{ \bf V } _ { \mathrm { w t } } ^ { \mathrm { r e p } } = { \pmb v } \cdot { \bf 1 } _ { | \mathcal { A } | } ^ { T } .
$$

In this matrix, each row $i$ contains the log-probability of the wild-type amino acid $a _ { i }$ , repeated across all columns $j$ .

Mutation landscape computation. Finally, we subtract the replicated wild-type matrix $\mathbf { V } _ { \mathrm { w t } } ^ { \mathrm { r e p } }$ from the log-probability matrix $\mathbf { Q }$ to obtain the mutation landscape matrix $\mathbf { L } \in \mathbb { R } ^ { n \times | \mathcal { A } | }$ :

$$
\mathbf { L } = \mathbf { Q } - \mathbf { V } _ { \mathrm { w t } } ^ { \mathrm { r e p } } .
$$

Each entry $\mathbf { L } _ { i , j }$ represents the log-probability difference between the $j$ -th amino acid and the wildtype amino acid at position $i$ . To formalize this computation, we define a function $g _ { \boldsymbol { \theta } }$ as follows:

$$
\begin{array} { r l } & { g _ { \theta } ( \mathbf { A } ) = \mathbf { L } = \mathbf { Q } - \mathbf { V } _ { \mathrm { w t } } ^ { \mathrm { r e p } } } \\ & { \qquad = \log f _ { \theta } ( \mathbf { A } ) - ( ( \log f _ { \theta } ( \mathbf { A } ) \circ \mathbf { X } ) \cdot \mathbf { 1 } _ { | A | } ) \cdot \mathbf { 1 } _ { | A | } ^ { T } . } \end{array}
$$

It is clear that $g _ { \theta }$ is differentiable because the protein language model $f _ { \theta }$ is differentiable. Additionally, the mutation score is equal to the zero-shot scoring formula shown in Equation 2. We also provide the algorithm and pseudo-code of Venus-MAXWELL for training and landscape prediction in Appendix A.1 and Appendix A.2.

# 3.3.1 Training objective

The training objective ensures the predicted $\Delta \Delta G$ landscape closely aligns with the ground-truth $\Delta \Delta G$ landscape. Given a protein sequence $\mathbf { X }$ , the experimentally measured mutation stability landscape $\mathbf { Y } \in \mathbb { R } ^ { n \times | \mathcal { A } | }$ , and a binary mask $\mathbf { M } \in \{ 0 , 1 \} ^ { n \times | \mathcal { A } | }$ indicating observed entries, the model predicts a landscape $\mathbf { L } = g _ { \boldsymbol { \theta } } ( \mathbf { A } )$ .

The training loss comprises two components: Ranking loss $\mathcal { L } _ { \mathrm { { R a n k i n g } } }$ and mean squared error loss $\mathcal { L } _ { \mathrm { M S E } }$ . The first component encourages correct ranking of mutations by minimizing the negative Pearson correlation between the predicted and measured $\Delta \Delta G$ values:

$$
{ \mathcal { L } } _ { \mathrm { R a n k i n g } } ( \mathbf { Y } , \mathbf { M } , \mathbf { L } ) = 1 - { \frac { \sum _ { i , j } \mathbf { M } _ { i , j } ( \mathbf { L } _ { i , j } - { \bar { \mathbf { L } } } ) ( \mathbf { Y } _ { i , j } - { \bar { \mathbf { Y } } } ) } { { \sqrt { \sum _ { i , j } \mathbf { M } _ { i , j } ( \mathbf { L } _ { i , j } - { \bar { \mathbf { L } } } ) ^ { 2 } \cdot \sum _ { i , j } \mathbf { M } _ { i , j } ( \mathbf { Y } _ { i , j } - { \bar { \mathbf { Y } } } ) ^ { 2 } } } } } ,
$$

where $\bar { \mathrm { L } }$ and $\bar { \mathrm { Y } }$ represent the mean predicted and ground-truth $\Delta \Delta G$ values over the masked positions. The second component, a mean squared error (MSE) loss, aligns absolute values:

$$
\mathcal { L } _ { \mathrm { M S E } } ( \mathbf { Y } , \mathbf { M } , \mathbf { L } ) = \sum _ { i , j } \mathbf { M } _ { i , j } ( \mathbf { Y } _ { i , j } - \tilde { \mathbf { L } } _ { i , j } ) ^ { 2 } .
$$

Here, $\tilde { \mathbf { L } } = \mathbf { M } \mathbf { L } \mathbf { P } ( \mathbf { L } ) = \mathbf { W } _ { 2 } \sigma ( \mathbf { W } _ { 1 } \mathbf { L } + b _ { 1 } ) + b _ { 2 }$ is the output of a two-layer multilayer perceptron (MLP), where $\sigma ( \cdot )$ denotes SELU activation function [40]. This transformation adjusts for the scale mismatch between log-probability scores and experimental $\Delta \Delta G$ values. The parameters $\mathbf { W } _ { 1 } , \mathbf { W } _ { 2 } , b _ { 1 }$ , and $b _ { 2 }$ are learnable. Specifically, the learnable weights have dimensions $\mathbf { W } _ { 1 } ^ { \mathbf { \bar { \alpha } } } \in \mathbb { R } ^ { V \times D }$ and $\mathbf { W } _ { 2 } \in \mathbb { R } ^ { D \times 1 }$ , where $V$ is the PLM’s vocabulary size and $D$ is the hidden dimension.

The total loss is a weighted sum of both components:

$$
\mathcal { L } ( \boldsymbol { \theta } ) = \sum _ { ( \mathbf { A } , \mathbf { Y } , \mathbf { M } ) \in \mathcal { D } } \mathcal { L } _ { \mathrm { R a n k i n g } } ( \mathbf { Y } , \mathbf { M } , g _ { \boldsymbol { \theta } } ( \mathbf { A } ) ) + \boldsymbol { \lambda } \cdot \mathcal { L } _ { \mathrm { M S E } } ( \mathbf { Y } , \mathbf { M } , g _ { \boldsymbol { \theta } } ( \mathbf { A } ) ) ,
$$

where $\lambda$ is a hyperparameter weighting factor that balances the two loss components. $\mathcal { D }$ is the training dataset, comprising multiple protein sequences annotated with a sparse mutation landscape and a corresponding binary mask. Each data point in $\mathcal { D }$ is a tuple $( \mathbf { A } , \mathbf { Y } , \mathbf { M } )$ . The training objective is to minimize the total loss: $\theta ^ { * } = \arg \operatorname* { m i n } _ { \theta } \mathcal { L } ( \theta )$ . Since $g _ { \theta }$ is differential, we can utilize backpropagation and gradient descent to optimize the parameters $\theta$ , which are initialized from the pre-trained model weights. The specific optimization details, hyperparameter selection, and implementation settings are described in Section 5.1 and Appendix A.3.
