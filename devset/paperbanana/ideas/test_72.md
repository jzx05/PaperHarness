# 3 Method

## Figure caption (what the figure must convey)

Figure 2: Overall architecture of DyCC. (a): The GIBMS module identifies the sampling probabilities of nodes in the molecular graph, based on graph information bottleneck theory. (b): During reconstruction, both the hard labels of the tokens $\mathbf { H } ^ { y }$ and the predictions $\mathbf { H } ^ { p }$ are mapped into soft labels $s ^ { y }$ and soft predictions $s ^ { p }$ through the SLG module, forming probability distributions. The training objective ${ \mathcal { L } } _ { \mathrm { s o f t } }$ is to minimize the distance between these two distributions.

## Method section

# 3 Method

To meet the constraints of chemical priors and enable dynamic adaptability in proxy tasks, we have designed the GIBMS and SLG, as depicted in Fig. 2. Next, we will provide detailed explanations of these two modules.

# 3.1 GIBMS: Graph Information Bottleneck for Mask Strategy

Subgraph recognition [52, 51, 53] aims to identify a condensed core substructure within a graph that maximizes its informativeness regarding the graph property while discarding redundant information. Inspired by this, we propose to dynamically generate a core subgraph for each molecule (CC1) and place greater emphasis on masking the important atoms within this core substructure (CC2). Subgraph recognition can be formulated by optimizing GIB [52] with a mutual information estimator. For a graph $\mathcal { G }$ and its label information $\mathbf { Y }$ , the optimal IB-graph $\mathcal { G } _ { \mathrm { I B } }$ which keeps minimal sufficient information:

$$
\mathcal { G } _ { \mathrm { I B } } = \underset { \mathcal { G } _ { \mathrm { I B } } } { \arg \operatorname* { m i n } } - I \left( \mathbf { Y } ; \mathcal { G } _ { \mathrm { I B } } \right) + \beta I \left( \mathcal { G } ; \mathcal { G } _ { \mathrm { I B } } \right)
$$

where $\beta$ serves as a Lagrangian multiplier to balance the two mutual information terms.

Obtaining node representations of molecular graph To begin, it is essential to convert the molecular graph $\mathcal { G }$ into a vector representation. GNNs have emerged as the predominant approach for handling molecular graphs due to their effectiveness in capturing graph-structured data. Let $\Phi$ denote a GNN encoder, which is used to generate the node-level representations of the graph. Formally, this process can be expressed as:

$$
\mathbf { H } = \Phi ( { \mathcal { G } } )
$$

where $\mathbf { H }$ represents the node representations of the graph.

Injecting Noise to Obtain the IB-Graph The discrete nature of graphs renders direct acquisition of the $\mathcal { G } _ { \mathrm { I B } }$ impractical due to the exponential proliferation of candidates $( 2 ^ { N } )$ for a given graph $\mathcal { G }$ with $N$ nodes. Therefore, we propose a relaxation by assuming a gilbert random graph [13], where node selection from the input graph $\mathcal { G }$ is conditionally independent. This assumption enables us to factorize the probability of the $\mathcal { G } _ { \mathrm { I B } }$ as:

$$
{ \mathcal { P } } ( { \mathcal { G } } _ { \mathrm { I B } } | { \mathcal { G } } ) = \prod _ { i \in \mathcal { V } } { \mathcal { P } } \left( \mathcal { V } _ { i } | { \mathcal { G } } \right)
$$

Here, $\nu$ denotes the nodes of $\mathcal { G }$ , and $\mathcal { P } \left( \nu _ { i } | \mathcal { G } \right)$ signifies the probability distribution for node $\nu _ { i }$ . A straightforward instantiation of $\mathcal { P } \left( \mathcal { V } _ { i } | \mathcal { G } \right)$ is the Bernoulli distribution $\mathcal { V } _ { i } \sim \mathrm { B e r n o u l l i } ( p _ { i } )$ parameterized by $p _ { i }$ . We compute the probability $p$ for each node based on its embedding $\mathbf { H }$ using a Multi-Layer Perceptron network $\mathcal { M }$ , expressed as:

$$
p = \mathrm { S i g m o i d } ( \mathcal { M } ( \mathbf { H } ) )
$$

Here, the Sigmoid function ensures the probabilities are normalized. The graph $\mathcal { G } _ { \mathrm { I B } }$ is then derived by performing Bernoulli sampling on all nodes:

$$
{ \mathcal { G } } _ { \mathrm { I B } } = \{ \mathcal { V } _ { i } \mid \mathcal { V } _ { i } \sim \mathrm { B e r n o u l l i } ( p _ { i } ) , i = 1 , 2 , \ldots , N \}
$$

Here $\mathcal { G } _ { \mathrm { I B } }$ is a sampled combination of nodes. Furthermore, we adopt noise injection following VGIB [51] to optimize the subgraph, as it has been proven to mitigate inefficiency and instability in GIB optimization caused by mutual information estimation. The key idea is to introduce more noise into less informative subgraphs while injecting less noise into more informative ones. Specifically, with the calculated probability $p$ , we perturb the representation $\mathbf { H }$ by adding noise $\epsilon$ :

$$
\hat { \bf H } = \lambda { \bf H } + ( 1 - \lambda ) \epsilon
$$

where $\lambda \sim \mathrm { B e r n o u l l i } \left( p \right)$ and $\epsilon \sim \mathcal { N } \left( \mu _ { \mathbf { H } } , \sigma _ { \mathbf { H } } ^ { 2 } \right)$ . Here, $\mu _ { \mathbf { H } }$ and $\sigma _ { \mathbf { H } } ^ { 2 }$ are the mean and variance of $\mathbf { H }$ , respectively, and Bernoulli represents the Bernoulli distribution. Thus, the information of $\mathcal { G }$ is compressed into $\mathcal { G } _ { \mathrm { I B } }$ with the probability of $\lambda$ by replacing non-important nodes with noise. Moreover, to make the sampling process differentiable, we adopt a gumbel-sigmoid [26, 19] for discrete random variable $\lambda$ , i.e.,

$$
\lambda = { \mathrm { S i g m o i d } } ( { \frac { 1 } { t } } \log \left[ { \frac { p } { ( 1 - p ) } } \right] + \log \left[ { \frac { u } { ( 1 - u ) } } \right] )
$$

where $u \sim$ Uniform $( 0 , 1 )$ , and $t$ is the temperature hyperparameter.To ensure that the obtained $\mathcal { G } _ { \mathrm { I B } }$ is meaningful, we need to solve Eq. (1). Next, we will discuss the optimization of the first prediction term $- I \left( \mathbf { Y } ; \mathcal { G } _ { \mathrm { I B } } \right)$ and the second compression term $I \left( \mathcal { G } ; \mathcal { G } _ { \mathrm { I B } } \right)$ separately.

Minimizing the Prediction Term The first term, $- I \left( \mathbf { Y } ; \mathcal { G } _ { \mathrm { I B } } \right)$ , encourages $\mathcal { G } _ { \mathrm { I B } }$ to be informative about the label $\mathbf { Y }$ . Since the goal of pre-training is to enhance the performance of downstream tasks, $\mathbf { Y }$ here refers to the labels of the downstream task dataset. To avoid confusion in notation moving forward, we will denote the labels of the downstream tasks as $\mathbf { Y } ^ { \mathrm { s u p } }$ . Given the input $\mathcal { G } _ { \mathrm { I B } }$ and the downstream task labels $\mathbf { Y } ^ { \mathrm { s u p } }$ , our objective is to learn a vector representation of $\mathcal { G } _ { \mathrm { I B } }$ , denoted as ${ \bf Z } _ { \mathcal { G } _ { \mathrm { I B } } } ^ { \mathrm { s u p } } = \mathrm { P o o l } ( \hat { \bf H } )$ , which can effectively predict the labels $\mathbf { Y } ^ { \mathrm { s u p } }$ . Here, Pool represents the pooling function.

$$
\begin{array} { r } { { \bf { Z } } _ { \mathcal { G } _ { \mathrm { { I B } } } } ^ { \mathrm { s u p } } = \underset { { \bf { Z } } _ { \mathcal { G } _ { \mathrm { I B } } } } { \arg \operatorname* { m a x } } I \left( { \bf { Z } } _ { \mathcal { G } _ { \mathrm { { I B } } } } ; { \bf { Y } } ^ { \mathrm { s u p } } \right) } \end{array}
$$

However, since GIBMS is applied during the pretraining stage, obtaining downstream task labels $\mathbf { Y } ^ { \mathrm { s u p } }$ is not feasible. Here we approach it from a self-supervised learning perspective. Considering the input $\mathcal { G } _ { \mathrm { I B } }$ and self-supervised signals S (e.g., augmentations of $\mathcal { G } _ { \mathrm { I B } }$ ) as two different views of the data, we aim to derive sufficient self-supervised representations $\mathbf { Z } _ { \mathcal { G } _ { \mathrm { I B } } } ^ { \mathrm { s s l } }$ that can maximize the preservation of

$$
\mathbf { Z } _ { \mathcal { G } _ { \mathrm { I B } } } ^ { \mathrm { s s l } } = \underset { \mathbf { Z } _ { \mathcal { G } _ { \mathrm { I B } } } } { \arg \operatorname* { m a x } } I \left( \mathbf { Z } _ { \mathcal { G } _ { \mathrm { I B } } } ; \mathbf { S } \right)
$$

where $\mathbf { Z } _ { \mathcal { G } _ { \mathrm { I B } } }$ is the representation of the graph, obtained by pooling the node representations $\hat { \bf H }$ , i.e., $\mathbf { Z } _ { \mathcal { G } _ { \mathrm { I B } } } = \mathrm { P o o l } ( \hat { \mathbf { H } } )$ , where Pool is the pooling function. By adopting the common multi-view assumption [30, 42], we have (Appendix E.1):

$$
I ( { \mathcal { G } } _ { \mathrm { I B } } ; { \mathbf { Y } } ^ { \mathrm { s u p } } ) = I \left( { \mathbf { Z } } _ { { \mathcal { G } } _ { \mathrm { I B } } } ^ { \mathrm { s u p } } ; { \mathbf { Y } } ^ { \mathrm { s u p } } \right) \geq I \left( { \mathbf { Z } } _ { { \mathcal { G } } _ { \mathrm { I B } } } ^ { \mathrm { s l } } ; { \mathbf { Y } } ^ { \mathrm { s u p } } \right) \geq I ( { \mathcal { G } } _ { \mathrm { I B } } ; { \mathbf { Y } } ^ { \mathrm { s u p } } ) - \epsilon _ { \mathrm { i n f o } } ; \quad \epsilon _ { \mathrm { i n f o } } > 0
$$

In this paper, we assume that with appropriate self-supervised signals S, $\epsilon _ { \mathrm { i n f o } }$ is negligible. Consequently, the above formula suggests that the self-supervised learned representations $\bar { \mathbf { Z } } _ { \mathcal { G } _ { \mathrm { I B } } } ^ { \mathrm { s s } \bar { \mathrm { I } } }$ can capture almost as much task-this case, minimizing mation about  is approxim $\mathbf { Y } ^ { \mathrm { s u p } }$ as the supervised represe equivalent to maximizing Z G IB . Inince $- I ( \mathcal { G } _ { \mathrm { I B } } ; \mathbf { Y } ^ { \mathrm { s u p } } )$ $I ( \mathbf { Z } _ { \mathcal { G } _ { \mathrm { I B } } } ^ { \mathrm { s u p } } ; \mathbf { S } )$ closer and push negative samples apart in the representation space, have been theoretically proven to maximize the mutual information between positive pairs, we leverage this approach. Given $\mathcal { G } _ { \mathrm { I B } , i }$ , we can repeatedly sample from Eq. (5) to obtain its positive sample $\mathcal { G } _ { \mathrm { I B } , i } ^ { \prime }$ as the self-supervised signal $\mathbf { S }$ . Then, we can maximize $I ( \mathbf { Z } _ { \mathcal { G } _ { \mathrm { I B } } } ^ { \mathrm { s u p } } ; \mathbf { S } )$ using a contrastive learning loss, such as InfoNCE [37]:

$$
I \left( \mathbf { Y } ^ { \mathrm { s u p } } ; \mathcal { G } _ { \mathrm { I B } } \right) = \mathcal { L } _ { \mathrm { p r e d } } \left( \mathbf { Y } ^ { \mathrm { s u p } } , \mathcal { G } _ { \mathrm { I B } } \right) = - \frac { 1 } { K } \sum _ { i = 1 } ^ { K } \log \frac { \exp \left( \sin \left( \mathbf { Z } _ { \mathcal { G } _ { \mathrm { I B } , i } } , \mathbf { Z } _ { \mathcal { G } _ { \mathrm { I B } , i } ^ { \prime } } \right) / \tau \right) } { \sum _ { j = 1 , j \ne i } ^ { K } \exp \left( \sin \left( \mathbf { Z } _ { \mathcal { G } _ { \mathrm { I B } , i } } , \mathbf { Z } _ { \mathcal { G } _ { \mathrm { I B } , j } } \right) / \tau \right) }
$$

Here, the representations $\mathbf { Z } _ { \mathcal { G } _ { \mathrm { I B } , i } }$ and $\mathbf { Z } _ { \mathcal { G } _ { \mathrm { I B } , i } ^ { \prime } }$ of two IB-graphs $\mathcal { G } _ { \mathrm { I B } , i }$ and $\mathcal { G } _ { \mathrm { I B } , i } ^ { \prime }$ are considered as positive samples, while representations $\mathbf { Z } _ { \mathcal { G } _ { \mathrm { I B } , j } }$ of $\mathcal { G } _ { \mathrm { I B } , j }$ from other graphs in the same batch are treated as negative samples. and indicate the number of paired graphs in a batch and the temperature hyperparameter, respectively.

Optimizing the Compression Term The second term minimizes the mutual information of $\mathcal { G }$ and $\mathcal { G } _ { \mathrm { I B } }$ so that $\mathcal { G } _ { \mathrm { I B } }$ only receives limited information from the input graph $\mathcal { G }$ . We can derive its variational upper bound (see Appendix E.2):

$$
I \left( \mathcal { G } ; \mathcal { G } _ { \mathrm { I B } } \right) \le \mathbb { E } _ { \mathcal { G } } \left( - \frac { 1 } { 2 } \log A + \frac { 1 } { 2 N } A + \frac { 1 } { 2 N } B ^ { 2 } \right) = \mathcal { L } _ { \mathrm { c o m p } } \left( \mathcal { G } , \mathcal { G } _ { \mathrm { I B } } \right)
$$

where N represents the number of nodes in G, A = PNj=1 (1 − λj )2 and B = PNj=1 λj (Hj−µH)σH .

The Final Training Objective Based on the aforementioned analysis, the training objective of GIBMS is as follows:

$$
\mathcal { L } _ { \mathrm { t o t a l } } = \mathcal { L } _ { \mathrm { p r e d } } \left( \mathbf { Y } ^ { m } , \mathcal { G } _ { \mathrm { I B } } \right) + \mathcal { L } _ { \mathrm { p r e d } } \left( \mathcal { G } _ { \mathrm { I B } } , \mathbf { Y } ^ { \mathrm { s u p } } \right) + \beta \mathcal { L } _ { \mathrm { c o m p } } \left( \mathcal { G } , \mathcal { G } _ { \mathrm { I B } } \right)
$$

Dynamic Masking Strategy The trained GIBMS is able to generate an importance score $p _ { i }$ for each atom node $v _ { i }$ in the molecular graph $\mathcal { G }$ according to Eq.(7), where $p _ { i }$ represents the probability of retaining the node under the information bottleneck framework. Subsequently, we adopt the Gumbel-Sigmoid approximation to sample a dynamic masking factor $\lambda _ { i }$ for each node, as shown in Eq.(7). Here, $\lambda _ { i }$ is a continuous variable in the range $[ 0 , 1 ]$ , which is further converted into a binary masking decision by applying a threshold $r$ , where $\lambda _ { i } > r$ indicates that the corresponding atom will be masked. This strategy allows the masking ratio to be adaptively adjusted at the molecule level according to the specific structural characteristics of each graph, without the need to predefine a fixed global masking ratio (CC1). Moreover, the mechanism tends to preferentially mask nodes with higher importance scores (CC2), thereby encouraging the pretraining model to focus on capturing the key structures within molecular graphs and enhancing the discriminability and generalization of the learned representations.

# 3.2 Soft Label Generator

The output of the tokenizer can be either discrete values (e.g., atomic numbers) or continuous vectors (e.g., representations of subgraphs). For the sake of convenience in subsequent discussions, we map the categorical variable $y$ of tokens through embedding into a vector, unifying the reconstruction label as a $d$ -dimensional vector $\mathbf { H } ^ { y } \in \mathbb { R } ^ { d }$ .

Regardless of the tokenizer used, existing methods reconstruct masked atoms into specific types. In the preceding discussion, we emphasized the importance of soft labels. The question now arises: how do we obtain soft label $s ^ { y }$ ? Since we cannot access all molecules in the world, it is not feasible to directly acquire the probability of reconstructing a masked atom into different tokens. To address this limitation, we introduce soft label assignment [7, 4, 2]. We assume the existence of $n$ learnable latent prototypes $\mathbf { Q } \in \mathbb { R } ^ { n \times d }$ , where each masked atom has a probability of being reconstructed into all these prototypes. Firstly, we map hard labels $\mathbf { H } ^ { y }$ to soft labels $s ^ { y }$ :

$$
s ^ { y } = \operatorname { s o f t m a x } \left( \frac { \mathbf { H } ^ { y } \cdot \mathbf { Q } } { \tau _ { y } } \right)
$$

where $\tau _ { y } \in ( 0 , 1 )$ is a temperature. Similarly, for the node representations $\mathbf { H } ^ { p }$ outputted by the encoder $\Phi ^ { \prime }$ , we generate their predictions $s ^ { p }$ by measuring the cosine similarity to the same prototype matrix $\mathbf { Q }$ with temperature $\tau _ { p } \in ( 0 , 1 )$ .

$$
s ^ { p } = \operatorname { s o f t m a x } \left( \frac { \mathbf { H } ^ { p } \cdot \mathbf { Q } } { \tau _ { p } } \right)
$$

Note, we always choose $\tau _ { y } < \tau _ { p }$ to encourage sharper target predictions, which implicitly guides the model to produce confident low entropy anchor predictions. We penalize when the prediction $s ^ { p }$ is different from the soft label $s ^ { y }$ . We enforce this criterion using a standard cross-entropy loss $H \left( s ^ { y } , s ^ { p } \right)$ . We also incorporate the mean entropy maximization (ME-MAX) regularizer [3, 5] to encourage the model to utilize the full set of prototypes. Denote the average prediction of a batch of $M$ samples as $\bar { s ^ { p } }$ :

$$
\bar { s ^ { p } } = \frac { 1 } { M } \sum _ { i = 1 } ^ { K } s _ { i } ^ { p }
$$

The ME-MAX regularizer simply seeks to maximize the entropy of $\bar { s ^ { p } }$ , denoted $H ( \bar { s ^ { p } } )$ , or equivalently, minimize the negative entropy of $\bar { s ^ { p } }$ . Thus, the overall objective is:

$$
\mathcal { L } _ { \mathrm { s o f t } } ( s ^ { y } , s ^ { p } ) = \frac { 1 } { K } \sum _ { i = 1 } ^ { K } H \left( s _ { i } ^ { y } , s _ { i } ^ { p } \right) - \alpha H ( \bar { s ^ { p } } )
$$

where $\alpha > 0$ controls the weight of the ME-MAX regularization.
