# 3 Method

## Figure caption (what the figure must convey)

Figure 1: In each FLYT training loop, the scoring model takes features extracted from a batch of upstream data and generates a score for each example. These scores are converted to weights via softmax. A reference model processes the upstream batch, and the resulting embeddings, together with the weights, are used to compute a weighted CLIP loss. The reference model is then updated using gradients from this loss. Next, this updated reference model processes downstream data to compute a downstream loss, which produces a gradient signal that passes through the updated reference model all the way to the scoring model parameters.

## Method section

# 3 Method

In this section, we describe FLYT in detail. We introduce our notation by going over standard CLIP training (Section 3.1), then move to describing FLYT (Section 3.2). We then go over the weighted CLIP loss we use to train FLYT (Section 3.3), followed by two different feature extractors for FLYT’s implementation (Section 3.4), and our choice of downstream data (Section 3.5). Finally, we present SCS (Section 3.6).

# 3.1 Notation and problem setting

CLIP training. We denote a CLIP training example $z = ( z ^ { I } , z ^ { T } ) \in D$ where $D$ is our pretraining dataset and $z ^ { \widetilde { I } } , z ^ { T }$ are the training image and text, and denote a batch of $B$ training examples by $z _ { 1 : B }$ . We train a CLIP model with parameters $\theta$ that maps each example $z$ to features $f _ { \theta } ( z ) =$ $( f _ { \theta } ( z ^ { I } ) , f _ { \theta } ( z ^ { T } ) )$ . Letting $f _ { \theta } { \left( z _ { 1 : B } \right) }$ denote the features of all the examples in the batch, the standard

CLIP loss is

$$
\ell _ { \mathrm { { C } } } \left( f _ { \theta } ( z _ { 1 : B } ) \right) = ( \ell _ { \mathrm { { i m a g e } } } + \ell _ { \mathrm { { t e x t } } } ) / 2 ,
$$

$$
\begin{array} { r l } & { \ell _ { \mathrm { i m a g e } } = \ell _ { \mathrm { c o n t r a s t } } ( f _ { \boldsymbol { \theta } } ( \boldsymbol { z } ^ { I } ) , f _ { \boldsymbol { \theta } } ( \boldsymbol { z } ^ { T } ) ) , \quad \ell _ { \mathrm { t e x t } } = \ell _ { \mathrm { c o n t r a s t } } ( f _ { \boldsymbol { \theta } } ( \boldsymbol { z } ^ { T } ) , f _ { \boldsymbol { \theta } } ( \boldsymbol { z } ^ { I } ) ) , } \\ & { \ell _ { \mathrm { c o n t r a s t } } ( \boldsymbol { u } _ { 1 : B } , \boldsymbol { v } _ { 1 : B } ) = \displaystyle \sum _ { i = 1 } ^ { B } - \log \left( \frac { e ^ { \tau \langle \boldsymbol { u } _ { i } , \boldsymbol { v } _ { i } \rangle } } { \sum _ { j = 1 } ^ { B } e ^ { \tau \langle \boldsymbol { u } _ { i } , \boldsymbol { v } _ { j } \rangle } } \right) , } \end{array}
$$

and $\tau$ is the learnable temperature parameter.

# 3.2 Filter Like You Test (FLYT)

In this section we describe FLYT. Our goal is to learn a scoring model $q _ { \phi }$ parameterized by $\phi$ . The scoring model takes a feature vector $\zeta = \Psi ( z )$ produced by applying feature extractor $\Psi$ to example $z$ , and maps it to a score $s$ , such that the higher $s$ is, the more useful $z$ is as a pretraining example. We overload notation to let

$$
\begin{array} { r } { s _ { 1 : B } = q _ { \phi } ( \zeta _ { 1 : B } ) } \end{array}
$$

denote the scores computed element wise over the batch. We obtain weights over the batch $w _ { 1 : B }$ using a softmax transformation:

$$
w _ { 1 : B } = \mathrm { s o f t m a x } ( s _ { 1 : B } ) \mathrm { w h e r e \ s o f t m a x } ( s _ { i } ) = { \frac { \exp ( s _ { i } ) } { \sum _ { j = 1 } ^ { B } \exp ( s _ { j } ) } } .
$$

Now consider a reference CLIP model $f _ { \theta }$ . We define a weighted CLIP loss

$$
L _ { \mathrm { u p } } = \ell _ { \mathrm { W C L } } ( f _ { \theta } ( z _ { 1 : B } ) , w _ { 1 : B } )
$$

which is a function of both the reference model embeddings, and the weights produced by the scoring model. This loss serves as an approximation to the loss we would have gotten had we used the scoring model to filter the batch. We discuss the weighted CLIP loss in detail in section Section 3.3.

We can use this loss and its gradient to update $\theta$ ; let

$$
\theta _ { + } ( w _ { 1 : B } ) = \mathrm { u p d a t e } ( \nabla _ { \theta } L _ { \mathrm { u p } } )
$$

be the result of a gradient-based update to $\theta$ . For example, using SGD with learning rate $\eta$ , we have $\theta _ { + } ( w _ { 1 : B } ) = \theta - \eta \nabla _ { \theta } L _ { \mathrm { u p } }$ . Using a more sophisticated optimizer like AdamW, $\theta _ { + } ( w _ { 1 : B } )$ takes a more complicated form, but we can still think about it as a function of $w _ { 1 : B }$ .

Next, we introduce the key part of our approach, a batch of downstream data (e.g., the ImageNet training set). Let $\hat { z } _ { 1 : B ^ { \prime } }$ denote this batch (note that $B ^ { \prime }$ does not necessarily have to be equal to $B$ ). We use this batch to obtain a gradient signal for updating $w _ { 1 : B }$ and hence the scoring model parameters $\phi$ . To that end, define:

$$
\hat { L } _ { \mathrm { d o w n } } = \ell _ { \mathrm { D S } } ( f _ { \theta _ { + } ( w _ { 1 : B } ) } ( \hat { z } _ { 1 : B ^ { \prime } } ) ) ,
$$

Where $\ell _ { \mathrm { D S } }$ is some loss over the downstream data: we experiment with standard CLIP loss $\ell _ { \mathbf { C } }$ , as well as cross-entropy (CE), with or without temperature; see Appendix C.8 for details. We can then update $\phi$ using $\nabla _ { \phi } \hat { L } _ { \mathrm { d o w n } }$ .

Finally, we score each example with our trained scoring model, then filter based on these scores.

# 3.3 Weighted CLIP loss

Our definition of weighted CLIP loss follows these guiding principles:

1. Crucially, a larger weight means the corresponding example is more represented in the loss.   
2. Setting an example’s weight to 0 should be equivalent to excluding it from the batch.   
3. Uniform weights should result in the standard CLIP loss.   
4. The weight should reflect the example’s importance both as a positive and as a negative example.

To realize these principle we modify the CLIP loss Equation (1), showing modifications in red:

$$
\ell _ { \mathrm { W C L } } \big ( f _ { \theta } \big ( z _ { 1 : B } \big ) , \qquad \big ) = \frac { \ell _ { \mathrm { i m a g e } } ^ { \mathrm { w } } + \ell _ { \mathrm { t e x t } } ^ { \mathrm { w } } } { 2 } ,
$$

where

$$
\begin{array} { l } { { \ell _ { \mathrm { i m a g e } } ^ { \mathrm { w } } = \ell _ { \mathrm { c o n t r a s t } } ^ { \mathrm { w } } \left( f _ { \theta } ( z ^ { I } ) , f _ { \theta } ( z ^ { T } ) , w _ { 1 : B } \right) , \quad \ell _ { \mathrm { t e x t } } ^ { \mathrm { w } } = \ell _ { \mathrm { c o n t r a s t } } ^ { \mathrm { w } } \left( f _ { \theta } ( z ^ { T } ) , f _ { \theta } ( z ^ { I } ) , w _ { 1 : B } \right) , \mathrm { a n d } } } \\ { { \ell _ { \mathrm { c o n t r a s t } } ^ { \mathrm { w } } \left( u _ { 1 : B } , v _ { 1 : B } , w _ { 1 : B } \right) = \displaystyle \sum _ { i = 1 } ^ { B } - w _ { i } \log \left( \frac { w _ { i } e ^ { T \langle u _ { i } , v _ { i } \rangle } } { \sum _ { j = 1 } ^ { B } w _ { j } e ^ { T \langle u _ { i } , v _ { j } \rangle } } \right) . } } \end{array}
$$

# 3.4 Feature extractors

Mixing-FLYT (M-FLYT) Inspired by past success in mixing multiple filtering heuristics [17, 22, 49, 53], we implement FLYT using existing scoring methods as our feature extractor. Specifically, the feature extractor $\Psi$ produces a vector $\zeta \in \mathbb { R } ^ { k }$ of $k$ different scores, generated by $k$ different scoring methods. Our scoring model $q _ { \phi } : \mathbb { R } ^ { k } \overset { \cdot } {  } \mathbb { R }$ then takes as input the different scores to output a single unified score $s$ . We refer to this implementation of a scoring model as a mixing model.

Using M-FLYT gives us the advantage of not needing to learn example importance from scratch, and instead use the information gained by other scoring methods. In fact, we notice that a simple linear mixing model is enough for obtaining strong results.

Embedding-FLYT (E-FLYT) With E-FLYT, we use a pretrained CLIP model as the feature extractor $\Psi$ to generate image and text embeddings. Our scoring model $q _ { \phi }$ then maps the concatenated image and text embeddings to a score $s$ .

Despite CLIP’s ability to produce semantically rich representations, our current E-FLYT implementation does not yet match M-FLYT’s performance. Appendix C.7 documents our experiments, which show improvements but suggest further work is needed to fully leverage these embeddings.

# 3.5 Choice of downstream data

FLYT requires high-quality downstream data to effectively learn which examples are more valuable for pretraining. For our implementation, we use the ImageNet training set as a proxy for downstream task data, which aligns with the DataComp competition rules permitting “use of other images associated with these tasks (e.g., supervised training sets)” [17]. This approach follows standard practice, as all other top-performing methods [17, 49, 53, 16] similarly utilize the ImageNet training set for their filtering algorithms. The DataComp benchmark includes 38 diverse tasks, some of which differ significantly from ImageNet. This range of evaluation tasks means that the average downstream score provides a practical measure of model performance on unfamiliar tasks.

# 3.6 Soft Cap Sampling (SCS)

We now consider the task of obtaining a filtered pretraining dataset from per-example scores. A principled data filtering approach should use these scores for deciding the number of repetitions of each example in the filtered dataset. It is not clear how to do that when using a similarity based score as in most prior work. In contrast, a sampling strategy emerges directly from the definition of FLYT, since the scores naturally correspond to the (log) probabilities of including examples in the batch.

A straightforward approach would be to sample from this distribution 128M times to create our final dataset. In practice, doing that results in over-represented examples. To correct this, we introduce SCS (Soft Cap Sampling): every time we add an example to our filtered data, we subtract a “repetition penalty” $\alpha$ from its score, reducing the probability it is sampled again. For implementation efficiency, we perform the sampling procedure iteratively. In each iteration, we sample a batch of $G = 1 0 0 K$ examples without repetitions, then subtract $\alpha$ from the score of each batch member. Algorithm 2 presents SCS, and Figure 2 illustrates the distribution generated via SCS.

# C.4 Comparing M-FLYT to aggregation methods in prior work

Table 10 compares M-FLYT against the original mixing strategies of HYPE and s-CLIPLoss. For HYPE’s components, M-FLYT outperforms the simple summation approach on both ImageNet $( + 1 . 3 \% )$ and average $( + 0 . 6 \% )$ metrics. When mixing s-CLIPLoss scores, M-FLYT performs similarly to the original two-stage filtering method, showing marginal improvement on ImageNet $( 0 . 3 \% )$ but slightly lower average performance $( 0 . 6 \% )$ .

# C.5 M-FLYT baseline - ImageNet-weighted standardized sum

Here we explain the ImageNet-weighted standardized sum baseline we compare against in Section 4.2. For $K$ ImageNet accuracies $\mathrm { I N } _ { 1 : K }$ corresponding to $K$ scoring methods, we first standardize the per-example scores produced by these methods individually across all training examples to have zero mean and unit standard deviation. We denote by $s _ { i } ^ { j }$ the standardized score that method $i \in { 1 , . . . , K }$ gave example $z _ { j }$ .

We then normalized the ImageNet accuracies $\mathrm { I N } _ { 1 : K }$ between zero and one, and add a scalar to achieve our desired ratio $r$ :

$$
\begin{array} { l } { { \displaystyle \hat { w } _ { i } = \frac { \mathrm { I N } _ { i } - \mathrm { m i n } ( \mathrm { I N } _ { 1 : K } ) } { \mathrm { m a x } ( \mathrm { I N } _ { 1 : K } ) - \mathrm { m i n } ( \mathrm { I N } _ { 1 : K } ) } , } } \\ { { \displaystyle w _ { i } = \hat { w } _ { i } + \frac { 1 } { r - 1 } , } } \end{array}
$$

where $\operatorname* { m i n } ( \operatorname { I N } _ { 1 : K } )$ is the lowest ImageNet score, and $\operatorname* { m a x } ( \operatorname { I N } _ { 1 : K } )$ is the highest. This ensures that the ratio between the maximum and minimum weights equals $r$ :

$$
r = \frac { \operatorname* { m a x } ( w _ { 1 : K } ) } { \operatorname* { m i n } ( w _ { 1 : K } ) } .
$$

The final score for example $z _ { j }$ is then $\textstyle \sum _ { i = 1 } ^ { K } w _ { i } s _ { i } ^ { j }$ 1 w i s ji .

In Table 2 we experiment with max-to-min ratios $r \in \{ 2 , 4 , 8 , 1 6 \}$ .

# C.6 E-FLYT learning rate tuning

Table 11 compares different scoring model and reference model learning rates using the E-FLYT-LR configuration. We notice that E-FLYT is not very sensitive to the scoring model LR (with reference LR fixed at 1e-4) and select 1e-3 based on slightly better results. E-FLYT is somewhat sensitive to reference model LR, and with scoring model LR fixed at 1e-3, 5e-5 gives the best results. These values are used for subsequent experiments.
