# 3 Proposed Method

## Figure caption (what the figure must convey)

Figure 2: Illustration of our DCBoost framework. During training, the gradient backpropagation of the target network is detached, and the parameters of $f _ { t } ( \cdot )$ are updated using exponential moving average (EMA) from those of $f _ { o } ( \cdot )$ . The overall discriminative loss contains three terms: positive loss $L _ { p o s }$ , negative loss $L _ { n e g }$ , and instance consistency loss $L _ { i n s }$ . The inference branch outputs the pseudo labels of all samples at the end of each epoch.

## Method section

# 3 Proposed Method

Overview. Given an unlabeled dataset $\mathbb { X } =$ $\{ x _ { i } \} _ { i = 1 } ^ { n }$ containing $n$ unlabeled samples belonging to $c$ semantic clusters, deep clustering aims to group these samples into $c$ different clusters. The proposed DCBoost is a generic plug-andplay algorithm for boosting existing deep clustering models. As illustrated in Fig. 2, we initialize DCBoost by adopting any pre-trained deep clustering model as the target network $f _ { t } \left( \cdot \right)$ and duplicating it to construct the online network $f _ { o } \left( \cdot \right)$ , followed by a randomly initialized non

# Algorithm 1 The proposed algorithm DCBoost

Require: Input data $X$ , pre-trained existing deep clustering model $\mathcal { M }$   
1: Initialize $f _ { o } ( \cdot )$ and $f _ { t } ( \cdot )$ with $\mathcal { M }$ , and initialize $g ( \cdot )$ randomly   
2: while Clustering do   
3: Apply $k$ -means on the output of $f _ { t } ( x )$ to assign pseudo-labels $y$   
4: for $b = 1$ to $N / B$ do   
5: Randomly augment x   
6: Select high-confidence samples using adaptive $k$ -NN by Eq. (2)   
7: Compute the discriminative loss using Eqs. (3), (4), (6), and (8)   
8: Update $g ( f _ { o } ( \cdot ) )$ and $f _ { t } ( \cdot )$ with the SGD optimizer and exponential   
moving average, respectively   
9: end for   
10: end while   
11: Apply $k$ -means on the output of $f _ { t } ( x )$ for final clustering

linear predictor $g ( \cdot )$ . We apply two types of weak augmentations $\mathcal { T } ^ { 1 } ( \cdot )$ and $\mathcal { T } ^ { 2 } ( \cdot )$ to each sample to generate two different views ${ \mathcal { T } } ^ { 1 } ( x _ { i } )$ and $\mathcal { T } ^ { 2 } ( x _ { i } )$ , which are encoded into $L 2 \mathrm { . }$ - normalized feature vectors $z _ { o }$ and $z _ { t }$ by $f _ { o } \left( \cdot \right)$ and $f _ { t } \left( \cdot \right)$ . For each training batch $B$ of size $n _ { B }$ , DCBoost selects a set of high-confidence samples using an adaptive $k$ -NN method (Sec. 3.1, local structure mining), which are further utilized to construct a discrimination loss to fine-tune the model (Sec. 3.2, local-guided global refinement). To obtain pseudo-labels for all samples $\mathbb { Y } = \{ y _ { i } \} _ { i = 1 } ^ { n }$ , we apply $k$ -means clustering on the output of the target network at the end of each training epoch for all samples (i.e., the inference branch of Fig. 2). Algorithm 1 lists the overall process of our DCBoost.

Figure 2: Illustration of our DCBoost framework. During training, the gradient backpropagation of the target network is detached, and the parameters of $f _ { t } ( \cdot )$ are updated using exponential moving average (EMA) from those of $f _ { o } ( \cdot )$ . The overall discriminative loss contains three terms: positive loss $L _ { p o s }$ , negative loss $L _ { n e g }$ , and instance consistency loss $L _ { i n s }$ . The inference branch outputs the pseudo labels of all samples at the end of each epoch.

# 3.1 High-Confidence Sample Selection Leveraging Local Structure via Adaptive $k$ -NN Filtering

As previously discussed, empirical evidence indicates that existing deep clustering models excel at capturing local structure, which can be used to refine the global feature space to improve the overall clustering performance. However, it is crucial to acknowledge that not all local structures are inherently dependable. Local regions, particularly near cluster boundaries, can harbor noisy or ambiguous data points. Thus, it becomes imperative to discern and utilize only the most reliable samples–those exhibiting clear structural coherence–to provide stable guidance for training.

To this end, we propose a parameter-free approach to extract high-confidence samples by leveraging neighborhood label agreement. Specifically, for each sample’s feature $z _ { i }$ (i.e., the features obtained through the online and target networks, and Appendix. A provides more details), we retrieve its $k$ nearest neighbors and validate their pseudo-labels. A sample is deemed high-confidence only if all $k$ neighbors share the same pseudo-label with $z _ { i }$ : $y _ { i } = y _ { j } , \forall j \in \mathbb { N } _ { k } \left( z _ { i } \right)$ , where $\mathbb { N } _ { k } ( z _ { i } )$ is the neighbor set for $z _ { i }$ . Conversely, if any neighbor exhibits a different pseudo-label, the sample likely resides near a class boundary, and should be excluded from high-confidence sample set. However, determining the value of $k$ is a challenging task, as the quality of local structures may vary significantly across datasets, models, and training stages, influenced by the number of underlying classes. A small $k$ will include more samples in the high-confidence set but may reduce the average correctness of the pseudo labels due to looser agreement criteria. Conversely, a large $k$ ensures higher label consistency and thus reliability, but may result in fewer selected samples, potentially weakening the overall self-supervision signal. Figs. 3(a) and (b) illustrate this phenomenon on three typical datasets.

To solve the above issue, we propose an adaptive determination method to better control the number and quality of high-confidence samples across different training batches. Specifically, we first define a set of candidate values for $k$ , denoted as $\mathbb { K } = \{ k _ { s } ~ | ~ k _ { s } = s , ~ \bar { s } = 1 , 2 , \ldots , m \}$ . In all experiments, we set $m = 5 0$ to ensure a comprehensive search space while maintaining computational efficiency. Then, for each $k _ { s }$ , we compute the corresponding $\mathrm { s c o r e } _ { k _ { s } }$ as:

$$
{ \mathrm { s c o r e } } _ { k _ { s } } = k _ { s } \times { \frac { n _ { s } } { n _ { B } } } ,
$$

whergiven $\begin{array} { r } { n _ { s } = \sum _ { i = 1 } ^ { n _ { B } } \mathbb { I } \left( y _ { i } = y _ { j } , \forall z _ { j } \in \mathbb { N } _ { k _ { s } } \left( z _ { i } \right) \right) } \end{array}$ is the number of selected high-confidence samples, 1 if the condition is met and 0 otherwise. We finally $k _ { s }$   
select the candidate yielding the highest score as the value of $k$ .

Remark. Geometrically, the score in Eq. 1 can also be interpreted as the area of the shaded rectangle as illustrated in Fig. 3(b). Specifically, the $x$ -axis represents the number of neighbors $k$ , and the

Figure 3: Impact of the value of $k$ on (a) the true accuracy of high-confidence samples, and $\mathbf { ( b ) }$ the proportion of high-confidence samples, i.e., the ratio of selected high-confidence samples to the total number of samples in a batch under given $k$ . A smaller $k$ may reduce the reliability of the selection, whereas a larger $k$ generally improves sample quality but selects fewer samples. (c) Comparison of imbalance ratios between high-confidence samples and all samples across classes. The number of high-confidence samples selected per class can be imbalanced, without proper constraints, classes with larger sample counts may dominate training and negatively affect performance.

$y$ -axis represents the corresponding proportion $\frac { n _ { s } } { n _ { B } }$ . The score thus corresponds to the rectangular area surrounded by them. This intuitive perspective helps to understand the trade-off being optimized.

After determining the value of $k$ , the high-confidence samples set $X _ { h }$ will be computed by:

$$
{ \mathbb X } _ { h } = \{ x _ { i } \in B | y _ { i } = y _ { j } , \forall z _ { j } \in { \mathbb N } _ { k _ { s } } ( z _ { i } ) \} .
$$

Our method strikes a well trade-off between the quality and quantity of self-supervision signals, which allows the model to efficiently exploit abundant self-supervision early, while later focusing on highly confident samples, ultimately improving clustering performance. This trade-off is further demonstrated by the variation of selected $k$ values during training shown in Appendix C, Fig. 9.

# 3.2 Global Structure Refinement via Pseudo Label-augmented Discriminative Loss

We propose to refine the global feature representation by fine-tuning the model with the following discriminative loss:

$$
{ \cal L } = { \cal L } _ { p o s } + { \cal L } _ { n e g } + { \cal L } _ { i n s } ,
$$

where $L _ { p o s } , L _ { n e g }$ , and $L _ { i n s }$ are positive loss term, negative loss term, and instance consistency loss term, respectively. In each batch, $L _ { p o s }$ and $L _ { n e g }$ are applied to high-confidence samples to enhance the clustering quality, while $L _ { i n s }$ is applied to all samples to maintain instance-level consistency.

Positive loss $L _ { p o s }$ . To enhance intra-class compactness, $L _ { p o s }$ brings together high-confidence samples with identical pseudo-labels through the formula:

$$
L _ { p o s } = \frac { 1 } { 2 c _ { B } } \sum _ { c = 1 } ^ { c _ { B } } \sum _ { i , j \in \mathbb { X } _ { c } } w _ { c } d _ { i j } ^ { 2 } .
$$

Here, $c _ { B }$ represents the number of distinct classes among high-confidence samples set within a batch $B$ , and $\mathbb { X } _ { c } \subset \mathbb { X } _ { h }$ represents the set of samples with pseudo-label $c$ in the high-confidence set $\mathbb { X } _ { h }$ . The term $d _ { i j } ^ { 2 } = \lVert z _ { i } ^ { o } - \dot { z _ { j } ^ { t } } \rVert _ { 2 } ^ { 2 } = 2 - 2 z _ { i } ^ { o } z _ { j } ^ { t }$ signifies the squared Euclidean distance between the outputs of the online and target networks for samples $i$ and $j$ sharing the same pseudo-label. Furthermore, as depicted in Fig. 3(c), we notice a concentration of high-confidence samples in specific classes, i.e., the dominant class will have much more number of samples than the nondominant ones, leading to the pseudo class imbalance problem, which can potentially bias the fine-tuning process. Hence, we introduce a normalization coefficient $w _ { c }$ to reduce the impact of class imbalance during optimization:

$$
w _ { c } = \frac { 1 } { \| \sum _ { x \in \mathbb { X } _ { c } } z ^ { o } \| _ { 2 } \| \sum _ { x \in \mathbb { X } _ { c } } z ^ { t } \| _ { 2 } } .
$$

Specifically, $w _ { c }$ can be seen as the inverse of the square of the $L 2$ norms of the aggregated features from class $c$ . When a class has more high-confidence samples (thus a larger summed feature norm), its influence on the loss is automatically reduced. In this way, the loss naturally compensates for the imbalance in the number of high-confidence samples across classes. As a summary, the positive loss in Eq. 4 enforces intra-class compactness on high-confidence samples and introduces the weight coefficient to balance class-wise contributions, refining the feature space and improving overall clustering performance.

Negative loss $L _ { n e g }$ . To increase inter-class separability, we repel $c _ { B }$ cluster prototypes derived from high-confidence samples in each batch. The proposed inter-class separation loss is formulated as:

$$
L _ { n e g } = - \sum _ { c _ { 1 } = 1 } ^ { c _ { B } } \sum _ { c _ { 2 } = 1 } ^ { c _ { B } } \| v _ { c _ { 1 } } ^ { o } - v _ { c _ { 2 } } ^ { t } \| _ { 2 } ^ { 2 } ( c _ { 1 } \neq c _ { 2 } ) = \sum _ { c _ { 1 } = 1 } ^ { c _ { B } } \sum _ { c _ { 2 } = 1 } ^ { c _ { B } } ( - 2 + 2 v _ { c _ { 1 } } ^ { o } v _ { c _ { 2 } } ^ { t } ( c _ { 1 } \neq c _ { 2 } ) ) ,
$$

where $v ^ { o }$ and $v ^ { t }$ represent the $L 2$ -normalized prototypes computed from the online networks $z ^ { o }$ and target networks $z ^ { t }$ , respectively:

$$
v _ { c _ { 1 } } ^ { o } = \frac { \sum _ { x \in \mathbb { X } _ { c _ { 1 } } } z ^ { o } } { \| \sum _ { x \in \mathbb { X } _ { c _ { 1 } } } z ^ { o } \| _ { 2 } } , v _ { c _ { 2 } } ^ { t } = \frac { \sum _ { x \in \mathbb { X } _ { c _ { 2 } } } z ^ { t } } { \| \sum _ { x \in \mathbb { X } _ { c _ { 2 } } } z ^ { t } \| _ { 2 } } .
$$

By minimizing the loss in Eq. 6, our method encourages the inter-class separation through Euclidean distance-based repulsion between prototypes.

Instance consistency loss $L _ { i n s }$ . To preserve consistency of an instance in the online network and target network, $L _ { i n s }$ aligns augmented views of the same instance:

$$
L _ { i n s } = \left\| g \left( f ^ { o } \left( \mathcal { T } ^ { 1 } \left( x \right) \right) + \sigma \varepsilon \right) - f ^ { t } \left( \mathcal { T } ^ { 2 } \left( x \right) \right) \right\| _ { 2 } ^ { 2 } , \mathrm { w h e r e } \varepsilon \sim N \left( 0 , I \right) ,
$$

where $\varepsilon$ represents Gaussian noise sampled from a normal distribution $N ( 0 , I )$ define $I$ here the identity matrix, and $\sigma$ controls its intensity, which is set to 0.001 in all experiments. We treat the feature-space vicinity of one augmented view as positive samples for the other view, assuming they share the same semantics. By minimizing the loss in Eq. 8, out method stabilizes global structure and prevents representation collapse.
