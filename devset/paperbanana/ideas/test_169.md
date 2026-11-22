# 4.1 Model Overview

## Figure caption (what the figure must convey)

Figure 1: The illustration of the co-occurrence-aware diffusion model. The example comes from the MS-COCO dataset, where the label set has been corrupted to $\{ P e r s o n , \qquad , B o a t \}$ . The true co-occurrence probability of the label pair $<$ Elephant, $B o a t >$ is very low, so our intuition is to constrain the learning weight of this pair during the reverse process. The pseudo-clean label set $\{ P e r s o n , D o g , B o a t \}$ , estimated through latent neighborhood space, is more suitable as the starting point $\mathbf { y } _ { 0 }$ for label diffusion after being transformed into matrix form.

## Method section

# 4.1 Model Overview

Our co-occurrence-aware diffusion (CAD) model addresses the NML problem, with the overall framework shown in Figure 1. We use a diffusion paradigm to model the multi-label matrix, recovering clean labels from a noisy label distribution based on features and co-occurrence awareness. Instead of using point estimates, we replace them with the multi-label distribution of neighboring instances and leverage its stability to extract a subset of metadata (i.e., a clean subset). This strategy enables the estimation of a meta-co-occurrence probability matrix. During the training phase of the diffusion-based model, the estimated neighborhood label distribution is formatted into a matrix structure to serve as the generation target, $\mathbf { y } _ { 0 }$ , which is progressively corrupted into a standard Gaussian distribution, $\mathcal { N } ( \bar { 0 } , \mathbf { I } )$ in the forward process. In the reverse process, we not only utilize feature-conditioned guidance but also incorporate co-occurrence-aware strategy to prevent the generation of unrealistic label combinations.

# 4.2 Diffusion-based Multi-label Learning

Inspired by CARD, we redefine NML as a stochastic process of conditional label generation (i.e., label diffusion). However, there are two issues can be optimized. First, multi-labels inherently offer greater scalability than single-labels, as a multi-label can be extended as $C$ one-hot vectors (denoting C as the number of classes). Therefore, we model the label matrix instead of a single-dimensional label vector. Second, when $f _ { \phi }$ fails to accurately map to the true classes, especially in datasets with label noise, it significantly interferes with the learning direction. As a result, we discard $f _ { \phi }$ and remodel the conditional multi-label diffusion paradigm.

Forward process. In the forward process, we redefine a conditional Markov diffusion process similar to the unconditional multi-label forward distribution $q$ (detailed theoretical framework in Appendix A), assuming that when conditioned on features $\mathbf { x }$ , the prior distribution of $\hat { q }$ is the same as $q$ :

$$
\begin{array} { r l } & { \hat { q } \left( \mathbf { y } _ { t } \middle | \mathbf { y } _ { t - 1 } , \mathbf { x } \right) : = q \left( \mathbf { y } _ { t } \middle | \mathbf { y } _ { t - 1 } \right) } \\ & { \qquad = \mathcal { N } \left( \mathbf { y } _ { t } ; \sqrt { 1 - \beta _ { t } } \mathbf { y } _ { t - 1 } , \beta _ { t } \mathbf { I } \right) , } \end{array}
$$

$$
\begin{array} { l } { \hat { q } \left( { \bf y } _ { 1 : T } \mid { \bf y } _ { 0 } , { \bf x } \right) : = \displaystyle \prod _ { t = 1 } ^ { T } \hat { q } \left( { \bf y } _ { t } \mid { \bf y } _ { t - 1 } , { \bf x } \right) } \\ { = \mathcal { N } \left( { \bf y } _ { t } ; \sqrt { \bar { \alpha } _ { t } } { \bf y } _ { 0 } , \left( 1 - \bar { \alpha } _ { t } \right) { \bf I } \right) , } \end{array}
$$

where parameters $\bar { \alpha } _ { t }$ and $\beta _ { t }$ are consistent with those in DDPM, meaning the forward diffusion process of the labels is not influenced by any features, and the endpoint conditional distribution of label diffusion is $q \left( \mathbf { y } _ { T } \mid \mathbf { x } \right) = \mathcal { N } \left( \bar { \mathbf { y } _ { T } } ; 0 , \bar { \mathbf { I } } \right)$ . It is important to note that, unlike single-label classification tasks where the diffusion target is a one-hot vector, our diffusion target is a $C \times C$ one-hot matrix obtained by forming the multi-label into a matrix structure. The higher-dimensional diffusion target is more stable in generative learning compared to a single vector, facilitating the establishment of a stronger mapping from features to true multi-labels.

We derive the conditional posterior distribution during the forward diffusion process using Bayes’ rule and Taylor expansion:

$$
\hat { q } \left( \mathbf { y } _ { t - 1 } \mid \mathbf { y } _ { t } , x \right) = \mathcal { N } \left( \mathbf { y } _ { t - 1 } ; \hat { \mu } _ { t } , \sigma _ { t } ^ { 2 } \mathbf { I } \right) ,
$$

where µˆt = βt α¯t−1 y + (1−α¯t−1) αt1−α¯t yt + σ2t ∇yt−1 log p (x|yt−1) and σt = q $\begin{array} { r } { \sigma _ { t } = \sqrt { \frac { 1 - \bar { \alpha } _ { t - 1 } } { 1 - \bar { \alpha } _ { t } } \beta _ { t } } } \end{array}$ 1−α¯t−11−α¯ βt. The last term in $\hat { \mu } _ { t }$ can be considered a deviation to the unconditional distribution mean, guided by the first derivative of $p \left( \mathbf { x } | \mathbf { y } _ { t - 1 } \right)$ , indicating that during training, the decoding information from $\mathbf { y } _ { t }$ to $\mathbf { x }$ must be introduced, otherwise the predictions of the diffusion model will become completely random, and no generative knowledge will be learned (See Appendix $\mathbf { B }$ for detailed proof).

Reverse process. During the reverse generation process, we directly use feature information as input for the neural network model to predict the reverse posterior distribution:

$$
p _ { \theta } \left( \mathbf { y } _ { t - 1 } \mid \mathbf { y } _ { t } , \mathbf { x } , t \right) : = \mathcal { N } \left( \mathbf { y } _ { t - 1 } ; \mu _ { \theta } \left( \mathbf { y } _ { t } , \mathbf { x } , t \right) , \tilde { \beta } _ { t } \mathbf { I } \right) .
$$

where 1−α¯t−11−α¯t βt. Based on the analysis of the forward process, reverse prediction requires training a class decoder $p \left( \mathbf { x } | \mathbf { y } _ { t } \right)$ for gradient guidance, which may incur additional costs. We adopt a straightforward approach which naturally integrates the decoding process into the diffusion model architecture. Specifically, we use a trainable decoding layer $L _ { 1 }$ to map $\mathbf { y } _ { t }$ into the feature space of $\mathbf { x }$ . However, this is impractical due to the much lower dimensionality of $\mathbf { y } _ { t }$ compared to the conditional feature space dimensions. Therefore, we utilize a pre-trained encoder to obtain quality information during the label purification process, concatenating it with the labels for joint decoding. This enriches the original label information, effectively improving the learning quality of the decoding layer. Detailed information about the specific diffusion model network structure is shown in Appendix Figure B.1. By reparameterizing the training objective, our final training loss is simplified to

$$
\mathcal { L } _ { \epsilon } = { \left| \right| \epsilon - \epsilon _ { \theta } \left( \sqrt { \bar { \alpha } _ { t } } \mathbf { y } _ { 0 } + \sqrt { 1 - \bar { \alpha } _ { t } } \epsilon , \mathbf { x } , t \right) \left| \right| ^ { 2 } } ,
$$

Inference. Since the classification diffusion model is deterministic in inference and the dimensionality of the multi-label vector is much lower than that of features, we mimic the inference process of denoising diffusion implicit models (DDIM) [46] to generate multi-labels in as few steps as possible without affecting the generated results. Appendix C introduces the inference algorithm, its implementation details, and the recorded inference times. In experiments, we use settings of $S = 1 0$ and $T = 1 0 0 0$ , where the inference efficiency of the diffusion model is on the same order of magnitude as that of traditional classification models (See Appendix Table H.1).

# 4.3 Neighborhood Label Estimation and Co-Occurrence-Aware

By optimizing the diffusion-based multi-label learning, we can effectively guide the model to learn a generative mapping from features to true multi-labels. However, in noisy environments, excessive contamination of the generative target can lead to a wrong shift in learning target distribution. To mitigate this issue, we propose optimizations from both the forward and reverse process simultaneously.

Neighborhood label estimation for forward process. A key challenge in label estimation in noisy environments is the reliance on single-point estimates, which may fail to capture wrong label distributions. To address this, we adopt a neighborhood-based label distribution estimation as a proxy for each instance. This approach is grounded in the neighborhood consistency assumption [47], which posits that in a latent space, instances with similar features tend to cluster. Ensuring this assumption holds requires an unbiased latent space, which we achieve by leveraging pre-trained encoders trained via self-supervised learning or on meta-data, thus mitigating the influence of label noise. In fact, pre-training not only significantly enhances adversarial robustness but is also widely used in LNL to improve resilience against noisy labels.

Table 1: The mean and standard deviation of results $( \% )$ on noisy Pascal-VOC 2007   
Specifically, given a noisy training dataset $\mathcal { D } = \left\{ ( x _ { i } , \tilde { y } _ { i } ) \vert x _ { i } \in \mathbb { R } ^ { d } , \tilde { y } _ { i } \in \mathbb { R } ^ { m } , i = 1 , \dots , n \right\}$ , for each instance $x _ { i }$ in the latent space, we assign the label sets of its $K$ nearest neighbors, i.e., $\mathcal { V } _ { i } =$ $\{ y _ { i } ^ { ( 1 ) } , \ldots , y _ { i } ^ { ( K ) } \}$ y(K)i }. Then we compute the normalized frequency distribution of these labels by y¯i = $\begin{array} { r } { \frac { 1 } { | \mathcal { V } _ { i } | } \sum _ { k = 1 } ^ { K } y ^ { ( k ) } } \end{array}$ , which estimates distribution then serves as the generation target $\mathbf { y } _ { 0 }$ for diffusion model’s training. To this end, the model mimics the human annotation process, where labels are assigned based on contextual information from similar features. This approach parallels how humans retrieve similar features from memory for semantic labeling, allowing the model to learn and infer semantic similarities. While the neighborhood proxy method mitigates errors in the generation target, severe noise contamination can still introduce estimation bias (see detailed analysis in Appendix F). To address this, we incorporate co-occurrence awareness into the reverse process to refine the generation direction.

Co-occurrence-aware in reverse process. Our goal is to pre-estimate a label co-occurrence probability matrix that captures relationships between label pairs, guiding the diffusion model to to be aware of implausible label combinations and avoid generating them(e.g., elephant vs. boat). Ideally, such estimation would rely on a meta-dataset, as seen in meta-learning, to ensure robustness. However, in real-world noisy multi-label learning, directly available meta-data is often lacking. To overcome this, we secondary use the latent neighborhood space to extract a clean meta-subset from noisy data. Specifically, for each instance $x _ { i }$ , we estimate its neighborhood label distribution $\bar { y } _ { i }$ while measure its instability by $\begin{array} { r } { \delta _ { i } = \frac { 1 } { | \mathscr { V } _ { i } | } \sum _ { y _ { j } \in \mathscr { y } _ { i } } ( y _ { j } - \bar { y } _ { i } ) ^ { 2 } . } \end{array}$ . To differentiate samples with varying instability, we employ a binary Gaussian mixture model (GMM) to model the distribution of $\delta _ { i }$ , and define the meta-subset(clean subset) $\mathcal { D } ^ { \prime }$ as the subset of samples belonging to the lower mean component in GMM (i.e., lower instability samples). This aligns with our neighborhood consistency assumption, as samples with more stable neighborhood distributions are more likely to be clean and thus more valuable for estimating the co-occurrence matrix.

For the selected meta-subset $\mathcal { D } ^ { \prime }$ , we estimate the co-occurrence probability of each label category using the co-occurrence matrix $\mathcal { C }$ , where ${ \mathcal { C } } _ { m , n } = P ( y _ { m } = 1 , y _ { n } = 1 | x \in { \mathcal { D } } ^ { \prime } )$ . Each element $\mathcal { C } _ { m , n }$ represents the probability of labels $m$ and $n$ appearing together within the meta-subset. Then, we com

# Algorithm 1 CAD Training

pute the mean co-occurrence rate across all label pairs for samples $x _ { i }$ by $\begin{array} { r } { \bar { \mathcal { C } } _ { i } = \frac { 1 } { | \mathcal { V } _ { i } | } \sum _ { ( y _ { m } , y _ { n } ) \in \mathcal { V } _ { i } } \mathcal { C } _ { m , n } } \end{array}$ Note that we use a hard truncation to count co-occurrence label combinations $\mathcal { \mathrm { V } } _ { i }$ , i.e., a positive label is assigned if its value is greater than 0.5. Finally, we apply Min-Max normalization at the batch level to obtain the learning weight $w _ { i }$ for each sample, which is used to adjust the learning weight by modifying Eq. 8:

$$
\mathcal { L } _ { \epsilon } ^ { \prime } = \mathbf { w } \cdot \big \| \epsilon - \epsilon _ { \theta } \left( \sqrt { \bar { \alpha } _ { t } } \bar { \mathbf { y } } + \sqrt { 1 - \bar { \alpha } _ { t } } \epsilon , \mathbf { x } , t \right) \big \| ^ { 2 } ,
$$

Algorithm 1 describes the overall training procedure. Steps 1–3 correspond to data preparation, while steps 4–8 cover diffusion model training. After obtaining the trained diffusion model and its parameters, inference is performed using Appendix Algorithm C.1, which progressively generates the label matrix from input instances. Finally, the multi-label set is recovered through matrix inversion.
