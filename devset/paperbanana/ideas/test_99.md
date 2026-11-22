# 4 Frequency-guided Generalized Category Discovery Framework

## Figure caption (what the figure must convey)

Figure 3: The overall framework of our proposed FREE method.

## Method section

# 4 Frequency-guided Generalized Category Discovery Framework

The overall framework of our proposed FREE method is illustrated in Fig. 3. We first introduce a frequency-guided domain separation strategy to effectively distinguish between known and unknown domains. Then, we design domain-specific frequency perturbation strategies tailored for known and unknown domains, respectively, and jointly optimize the model using contrastive loss and clustering loss. Finally, we further propose a clustering difficulty-aware sampling strategy to enhance the model’s ability to cluster challenging categories more effectively.

# 4.1 Frequency-Based Domain Separation (FDS)

Previous studies have demonstrated that the amplitude component predominantly captures the style information of an image [42, 39]. Motivated by this insight, we exploit the amplitude discrepancies between unlabeled samples and labeled anchor samples to facilitate domain separation. Specifically, given an image $x _ { i } \in \mathbb { R } ^ { \mathbf { \bar { H } } \times W \times C }$ , where $C$ , $H$ , and $W$ denote the number of channels, height, and width, respectively. We apply the Fast Fourier Transform (FFT) [4] to each channel to convert the image into the frequency domain: $\hat { x } _ { i } ( u , v ) = \mathcal { F } ( x _ { i } )$ . Here, $\mathcal { F }$ denotes the FFT operator. The frequency representation can then be decomposed into an amplitude component $\mathbf { \mathcal { A } } _ { i }$ and a phase component $\mathcal { P } _ { i }$ , defined as:

$$
\begin{array} { r } { A _ { i } = \sqrt { \mathcal { R } ( \hat { x } _ { i } ) ^ { 2 } ( u , v ) + \mathcal { I } ( \hat { x } _ { i } ) ^ { 2 } ( u , v ) } , \mathcal { P } _ { i } = \arctan \left( \frac { \mathcal { I } ( \hat { x } _ { i } ) ( u , v ) } { \mathcal { R } ( \hat { x } _ { i } ) ( u , v ) } \right) , } \end{array}
$$

where $u$ and $v$ are the corresponding frequency coordinates in the spectral domain. $\mathcal { R } ( \hat { x } _ { i } )$ and $\mathcal { T } ( \hat { x } _ { i } )$ represent the real and imaginary parts of the frequency representation $\hat { x }$ . To enhance interpretability, we centralize the amplitude spectrum by shifting low-frequency components to the center of the spectrum. To determine whether an unlabeled sample originates from a known or unknown domain, we analyze the discrepancy between its amplitude component and the anchor set of amplitude representations from labeled known-domain samples. Specifically, we define a density-based function between the unlabeled amplitude feature $\mathbf { \mathcal { A } } _ { i }$ and the anchor set $\mathcal { D } _ { A }$ :

$$
d ( \boldsymbol { A } _ { i } , \mathcal { D } _ { \boldsymbol { A } } ) = \frac { 1 } { K } \sum _ { \boldsymbol { A } _ { j } \in \mathcal { Q } ( \boldsymbol { A } _ { i } , \mathcal { D } _ { \boldsymbol { A } } ) } \frac { \boldsymbol { A } _ { i } ^ { \top } \boldsymbol { A } _ { j } } { \| \boldsymbol { A } _ { i } \| _ { 2 } \cdot \| \boldsymbol { A } _ { j } \| _ { 2 } }
$$

where $\mathcal { Q } ( \mathcal { A } _ { i } , \mathcal { D } _ { A } )$ denotes the set of $K$ -nearest neighbors (KNN) of the amplitude representation $A _ { i }$ , retrieved from the anchor set $\mathcal { D } _ { A }$ , where each element in $\mathcal { D } _ { A }$ corresponds to the amplitude component of a labeled sample from the known domain.

To model the distribution of this density score, we employ a Gaussian Mixture Model (GMM) [28] with two components, corresponding to known and unknown domains. Let $\zeta \in \mathcal { Z } \ =$ {known, unknown} be a latent variable representing domain membership. The GMM parameters are denoted as $\gamma = \{ \bar { \mu _ { \zeta } } , \Sigma _ { \zeta } , \pi _ { \zeta } \} _ { \zeta \in \mathcal { Z } }$ , where $\mu _ { \zeta }$ , $\Sigma _ { \zeta }$ , and $\pi _ { \zeta }$ denote the mean, covariance, and mixture weight of component $\zeta$ , respectively. The posterior probability $p _ { \gamma } ( \zeta \mid x , \mathcal { D } _ { A } )$ can be decomposed into: $\begin{array} { r } { p _ { \gamma } ( \zeta \mid x , \mathcal { D } _ { A } ) = \frac { p _ { \gamma } ( x \mid \zeta , \mathcal { D } _ { A } ) \cdot p _ { \gamma } ( \zeta \mid \mathcal { D } _ { A } ) } { p _ { \gamma } ( x \mid \mathcal { D } _ { A } ) } } \end{array}$ , where $p _ { \gamma } ( \zeta \mid \mathcal { D } _ { A } ) = \pi _ { \zeta }$ representing the ownership probability of $\zeta$ , and $p _ { \gamma } ( x \mid { \mathcal { D } } _ { A } )$ being a normalisation factor. $p _ { \gamma } ( x \mid \zeta , { \mathcal { D } } _ { A } )$ is modeled using a Gaussian distribution:

$$
p _ { \gamma } ( x \mid \zeta , \mathcal { D } _ { A } ) = \mathcal { N } \left( d ( A , \mathcal { D } _ { A } ) \mid \mu _ { \zeta } , \Sigma _ { \zeta } \right) .
$$

The parameters $\gamma$ are estimated via the Expectation-Maximization (EM) algorithm [3]. This probabilistic modeling enables a soft partitioning of unlabeled samples into known and unknown domains based on their amplitude similarity profiles.

# 4.2 Cross-Domain Frequency Perturbation (CDFP)

Given that the model is more familiar with the known domain and benefits from partial label supervision, training on the known domain can help the model learn domain-invariant feature representations. We propose a class-aware cross-domain frequency perturbation strategy to bridge the domain gap. Specifically, we first generate pssamples. Then, for each known-domain sample $x _ { i , k } ^ { k d }$ o-labels of class $k$ r both known and unknown do, we randomly select a sample $x _ { j , k } ^ { u d }$ from the unknown domain that is also predicted as class , and obtain a perturbed known-domain sample by replacing the low-frequency amplitude components:

$$
\widetilde { x } _ { i , k } ^ { k d } = \mathcal { F } ^ { - 1 } [ \tilde { f } \{ \mathcal { F } ( x _ { j , k } ^ { u d } ) , \mathcal { F } ( x _ { i , k } ^ { k d } ) \} ] .
$$

where $\tilde { f }$ represents the low frequency swapping operation in [42]. To mitigate the impact of noisy pseudo-labels, we perform class-aware low-frequency amplitude spectrum exchange only between samples whose predictions have confidence exceeding a predefined threshold $\eta$ . To address the case where a pseudo-labeled class may be absent within a mini-batch, we maintain a memory bank $\mathcal { M }$ using a first-in-first-out (FIFO) mechanism to store the most recent $M$ unknown-domain samples. During the early training stage, when class coverage is limited, we randomly sample from the unknown domain to perform frequency perturbation. As training progresses, the memory bank gradually accumulates samples from all classes. Once the perturbed samples are generated via cross-domain frequency manipulation, we train the model using the same loss formulation as in Eq. (3), now adapted for the perturbed known-domain samples. The modified contrastive and clustering losses for cross-domain training are denoted as:

$$
\mathcal { L } _ { k d } = ( 1 - \beta ) \sum _ { x \in \mathcal { B } ^ { k d } } ( \mathcal { L } _ { k d } ^ { r e p } ( x ) + \mathcal { L } _ { k d } ^ { c l s } ( x ) ) + \beta \sum _ { x \in \mathcal { B } ^ { l } } ( \mathcal { L } _ { k d } ^ { r e p } ( x ) + \mathcal { L } _ { k d } ^ { c l s } ( x ) ) ,
$$

where $B ^ { k d }$ denotes the known domain samples within the unlabeled dataset. Note that we also apply perturbation to the labeled known domain samples to fully leverage the available label information.

# 4.3 Intra-Domain Frequency Perturbation (IDFP)

To further improve the model’s recognition performance on unknown domains, we propose an intradomain frequency perturbation strategy to enhance the model’s invariance to variations within the unknown domain. Specifically, for each unlabeled sample in the unknown domain, we apply two independent random data augmentations to generate two distinct views. We then apply the FFT to convert both views into the frequency domain, exchange their low-frequency amplitude components, and use the inverse Fast Fourier Transform ${ \mathcal { F } } ^ { - 1 }$ to reconstruct the perturbed samples:

$$
\widetilde { \boldsymbol { x } } _ { i } = \mathcal { F } ^ { - 1 } [ \tilde { f } \{ \mathcal { F } ( \tilde { S } \left( \boldsymbol { x } _ { i } \right) ) , \mathcal { F } ( S \left( \boldsymbol { x } _ { i } \right) ) \} ]
$$

where $s$ and $\tilde { \cal S }$ represent different data augmentations. Note that there are two augmented samples at this stage, and we randomly select one of them for training. To encourage the model to focus on learning semantically meaningful features while remaining invariant to domain-specific styles, we employ the loss defined in Eq. (3). The key difference is that we treat the frequency-perturbed views as additional positive pairs in contrastive learning, thereby promoting robust representations. For the clustering loss, we replace the soft assignment $q$ with pseudo-labels obtained by sharpening the predictions from the frequency-augmented counterpart. The modified contrastive and clustering loss for intra-domain learning is defined as:

$$
\mathcal { L } _ { u d } = \sum _ { x \in \mathcal { B } ^ { u d } } \left( \mathcal { L } _ { u d } ^ { r e p } ( x ) + \mathcal { L } _ { u d } ^ { c l s } ( x ) \right) ,
$$

where $B ^ { u d }$ denotes the unknown domain samples within the unlabeled dataset.

Finally, by combining the losses from known-domain and unknown-domain, the overall training objective of our framework is defined as: $\mathcal { L } _ { t o t a l } = \mathcal { L } _ { k d } + \mathcal { L } _ { u d } + \epsilon \triangle$ .

# 4.4 Clustering Difficulty-Aware Sampling (CDAS)

While the above approaches have effectively alleviated the impact of domain distribution shift in GCD, it overlooks the varying levels of clustering difficulty across categories. This limitation may lead to suboptimal representation learning and clustering performance. To address this issue, we propose a clustering difficulty-aware sampling strategy, which adaptively samples data according to the difficulty level of each class. By focusing more on hard-to-cluster categories, the model can better allocate learning capacity where it is most needed. To quantify clustering difficulty, we introduce a new metric based on the class prototypes $\mathbf { O } = [ o _ { 1 } ; \dots ; o _ { C ^ { u } } ]$ learned by the prototype classifier. The metric integrates two complementary components: intra-class compactness and interclass separability. The intra-class compactness is measured by evaluating the variance of feature embeddings within each predicted class: $\begin{array} { r } { d _ { c } ^ { \mathrm { i n t r a } } = \frac { 1 } { N _ { c } } \sum _ { \hat { y } _ { i } = c } ( \bar { E } ( x _ { i } ) - \check { o _ { c } } ) ( E ( x _ { i } ) - o _ { c } ) ^ { \top } } \end{array}$ , where $\hat { y } _ { i } = \arg \operatorname* { m a x } _ { c } p _ { i } ^ { ( c ) }$ denotes the predicted label for sample $x _ { i }$ , $E ( x _ { i } )$ denotes the feature embedding of sample $x _ { i }$ , and $N _ { c }$ is the number of samples assigned to class $c$ . A higher variance $d _ { c } ^ { \mathrm { i n t r a } }$ indicates greater dispersion of features within the class, suggesting increased clustering difficulty. The interclass separability is designed to assess the degree of distinction between different class prototypes. Classes with closer prototype distances are more prone to confusion. This is formally defined as: $\begin{array} { r } { d _ { c } ^ { \mathrm { i n t e r } } = \frac { 1 } { | C ^ { u } | - 1 } \sum _ { j = 1 , j \neq c } ^ { C ^ { \bar { u } } } \mathrm { s i m } ( o _ { c } , o _ { j } ) } \end{array}$ , where $\sin ( \cdot , \cdot )$ is the cosine similarity, a larger $d _ { c } ^ { \mathrm { i n t e r } }$ implies reduced inter-class margin and higher difficulty in distinguishing class $c$ from others. Based on intra-class variance and inter-class similarity, we compute a comprehensive learning difficulty score and convert it into a sampling probability for each category:

$$
p _ { \mathrm { d i f f i c u l t y } } ^ { c } = \frac { \exp ( d _ { c } ^ { \mathrm { i n t r a } } + d _ { c } ^ { \mathrm { i n t e r } } ) } { \sum _ { j = 1 } ^ { C ^ { u } } \exp ( d _ { j } ^ { \mathrm { i n t r a } } + d _ { j } ^ { \mathrm { i n t e r } } ) }
$$

where $c = 1 , \ldots , C ^ { u }$ is the category index. During training, a category $c$ is drawn from the categorical distribution $p _ { \mathrm { d i f f i c u l t y } } ^ { c }$ , where $p _ { \mathrm { d i f f i c u l t y } } ^ { c }$ indicates the relative clustering difficulty of each class. Feature embeddings predicted by the model as belonging to the selected category are then retrieved and used in subsequent classification or contrastive learning to refine the feature space. By assigning higher sampling probabilities to more challenging categories, the model is encouraged to focus on difficult clusters, thereby improving overall clustering performance.
