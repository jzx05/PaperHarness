# 3 Methodology

## Figure caption (what the figure must convey)

Figure 2: Pipeline of our method. Task ID means task identity. $\hat { t } _ { f }$ and $\hat { t } _ { s }$ denote the outcomes of the initial matching and the re-matching. $p _ { \hat { t } _ { f } }$ and $p _ { \hat { t } _ { s } }$ represent the corresponding parameters of $\hat { t } _ { f }$ and $\hat { t } _ { s }$ in the parameter pool. Re-matching consists of two methods: Direct and Confidence-based scenarios. $\Gamma$ is a set of top-N predicted task identities from initial matching.

## Method section

# 3 Methodology

# 3.1 Continual Learning Formulation

Continual Learning aims to learn a sequence of tasks without forgetting. In CIL, each task is consisting of $n _ { t }$ samples ${ \cal D } _ { t } = \{ ( x _ { 1 } ^ { t } , y _ { 1 } ^ { \hat { t } } ) , ( x _ { 2 } ^ { t } , y _ { 2 } ^ { t } ) , \ldots , ( x _ { n _ { t } } ^ { t } , y _ { n _ { t } } ^ { t } ) \}$ from a set of several classes, where $t$ is task identity, $x _ { i } ^ { t } \in \mathcal X$ represents the $i$ -th input image and $y _ { i } ^ { t } \in \mathcal { V }$ is corresponding class label. Therefore, a total of $T$ tasks are defined as $D = \{ D _ { 1 } , D _ { 2 } , . . . , D _ { T } \}$ . As shown in Fig. 2, at time $t$ , only $D _ { t }$ of task $t$ is available for training. For inference, a unified linear classifier $g _ { \boldsymbol { \theta } _ { g } }$ must distinguish all classes encountered so far. Note that the classes between tasks will not overlap and task identity is unknown during inference following common CIL settings[57, 67, 38]. The deep model $f _ { \theta } : \mathcal { X }  \mathcal { Y }$ parameterized by weights $\theta = \{ \theta _ { h } , \theta _ { g } \}$ is often considered as incremental learners, which is split as a feature extractor $h _ { \theta _ { h } }$ and linear classifier $g _ { \boldsymbol { \theta } _ { g } }$ . In PET-based methods, lightweight parameters $p$ combined with a frozen pre-trained model $h _ { p t m }$ is trained as $\theta _ { h }$ to extract image features. For input test image $x$ from arbitrary tasks, the model outputs probability distributions $g ( h ( x ; \theta _ { h } ) ; \theta _ { g } )$ to predict its label $\hat { y }$ . For rehearsal-based CIL, when training the model on $D _ { t }$ , a small number of exemplars from $\{ D _ { 1 } , \dotsc , D _ { t - 1 } \}$ are available in the storage buffer. This paper deals with the more challenging rehearsal-free setting, where images in the past are never stored.

We follow HiDe-Prompt [80] as our baseline. Given the image $x \in D _ { t }$ of current task $t$ , the frozen pre-trained model $h _ { p t m }$ with parameters $\theta _ { p t m }$ is directly used to extract its features as query $q ( x ) = h ( x ; \theta _ { p t m } )$ . Then, the query feature is input to an auxiliary classifier $g _ { \omega }$ parameterized by $\theta _ { \omega }$ for the prediction of task identity, $\hat { d } ( x ) = g ( q ( x ) ; \theta _ { \omega } )$ represents the output class-level probability distribution, which is optimized by cross-entropy during the training. A parameter (LoRA) pool $P = \{ p _ { 0 } , p _ { 1 } , . . . , p _ { t } \}$ is maintained. During training, we get probability distribution $\tilde { d } ( x ) = g ( h ( x ; p _ { t } , \theta _ { p t m } ) ; \theta _ { g } )$ by using the pre-trained model followed with current parameter $p _ { t }$ . Then, $p _ { t }$ of the current task $t$ and classifier $g _ { \boldsymbol { \theta } _ { g } }$ are optimized by cross-entropy. To maintain valid prediction distributions for past tasks, we follow HiDe-Prompt to model the categorical features as a Gaussian distribution. For further details, please refer to the Supplementary Materials.

Figure 2: Pipeline of our method. Task ID means task identity. $\hat { t } _ { f }$ and $\hat { t } _ { s }$ denote the outcomes of the initial matching and the re-matching. $p _ { \hat { t } _ { f } }$ and $p _ { \hat { t } _ { s } }$ represent the corresponding parameters of $\hat { t } _ { f }$ and $\hat { t } _ { s }$ in the parameter pool. Re-matching consists of two methods: Direct and Confidence-based scenarios. $\Gamma$ is a set of top-N predicted task identities from initial matching.

# 3.2 Hybrid Re-matching

# 3.2.1 Direct Re-matching

During the inference phase as shown in Fig. 2, previous PET-based methods first employ feature query $q ( x )$ to predict the task identity [88, 80]. The corresponding parameter is matched from $P$ and attached to the pre-trained model, then predicts the final classification result $\hat { y }$ . When the initial matching is incorrect, the $\hat { y }$ is likely to be confused. However, for some simple samples, the features extracted by shared information in the parameter pool can also be distinguished. Therefore, the task identity of predicted label $\hat { y }$ for these samples may be correct. Replacing the initial matched task identity with this can readily enhance matching accuracy. Therefore, We propose a simple direct $r e$ -matching (DRM) solution by mapping the predicted class-level distribution $\tilde { d } ( x )$ obtained with the initial matched parameters back to the task identity and conducting a parameter re-matching strategy:

$$
\begin{array} { c } { \hat { t } _ { f } = \mathcal { T } ( \underset { i } { \arg \operatorname* { m a x } } g ( q ( \boldsymbol { x } ) ; \boldsymbol { \theta } _ { \omega } ) ) , } \\ { \hat { t } _ { s } = \mathcal { T } ( \underset { i } { \arg \operatorname* { m a x } } g ( { h } ( \boldsymbol { x } ; \boldsymbol { p } _ { \hat { t } _ { f } } , \boldsymbol { \theta } _ { p t m } ) ; \boldsymbol { \theta } _ { g } ) ) , } \end{array}
$$

where $\tau$ converts class into task identity, $\hat { t } _ { f }$ and $\hat { t } _ { s }$ represent the outcomes of the initial matching and re-matching, respectively. Undoubtedly, we cannot confirm the correctness of $\hat { t } _ { s }$ . To cover all samples of the above scenarios, we restrict DRM to samples where $\hat { t } _ { f } \neq \hat { t } _ { s }$ :

$$
\hat { y } = \left\{ \begin{array} { l l } { \underset { i } { \operatorname { a r g m a x } } g \big ( h ( x ; p _ { \hat { t } _ { s } } , \theta _ { p t m } ) ; \theta _ { g } \big ) , } & { \mathrm { i f } ~ \hat { t } _ { f } \neq \hat { t } _ { s } , } \\ { \underset { i } { \operatorname { a r g m a x } } g \big ( h ( x ; p _ { \hat { t } _ { f } } , \theta _ { p t m } ) ; \theta _ { g } \big ) , } & { \mathrm { o t h e r w i s e . } } \end{array} \right.
$$

For samples with $\hat { t } _ { f } \neq \hat { t } _ { s }$ , if $\hat { t } _ { s }$ is the correct task identity, it can directly improve TII. If $\hat { t } _ { s }$ is incorrect, the worst result is to predict the wrong class like $\hat { t } _ { f }$ . Therefore, this design does not compromise the final performance.

# 3.2.2 Confidence-based Re-matching

However, if $\hat { t } _ { f }$ is identical to $\hat { t } _ { s }$ , directly replacing $\hat { t } _ { f }$ with $\hat { t } _ { s }$ for re-matching would be meaningless. Considering that each group of parameters is trained using images associated with its corresponding task identity, the classifier often outputs an unconfident predicted distribution for mismatched samples during inference [26]. Hence, we further propose an confidence-based re-matching (CRM) strategy. Initially, we calculate the confidence $E ( \tilde { d } ( x ) )$ by function $E ( \cdot )$ . Given advanced performance and advantages in detecting semantic drift , the post-hoc generalized entropy (GEN) function [51] is applied. GEN calculates generalized entropy [13, 22] only relies on $\tilde { d } ( x )$ without any training:

$$
E ( \tilde { d } ( \boldsymbol { x } ) ) = G _ { \gamma } ( \mathbf { d } ^ { * } ) = - \sum _ { c _ { j } } { d _ { c _ { j } } ^ { * } } ^ { \gamma } \left( 1 - { d _ { c _ { j } } ^ { * } } \right) ^ { \gamma } ,
$$

where $\gamma$ is hyperparameter, $\mathbf { d } ^ { * }$ is the first $M$ values after sorting the probability values in $\tilde { d } ( x )$ from descending order, $M$ represents the top-M highest probability, $\tilde { d } ( x )$ is obtained by $\hat { t } _ { s }$ in DRM. Subsequently we assess whether a mismatching may occurr for $x$ by the matching detector $D e ( x )$ :

$$
D e ( x ; p _ { \hat { t } _ { f } } , \theta _ { p t m } , \theta _ { g } ) = \left\{ \begin{array} { l l } { 0 , } & { \mathrm { i f } E ( \tilde { d } ( x ) ) \leq \tau , } \\ { 1 , } & { \mathrm { o t h e r w i s e } , } \end{array} \right.
$$

where $\tau$ is the threshold. When the task identity is inaccurately predicted, $D e ( x )$ classifies it as 0.

Having detected mismatched samples, i.e., $D e ( x ) = 0$ , the critical challenge lies in identifying a more suitable parameter from $P$ . Given that it is impractical to establish a definitive boundary between mismatched and correctly matched samples by $\tau$ , we refrain from directly replacing $\hat { t } _ { f }$ with another task identity. Rather, we compare the confidence of final predicted distributions yielded by the top- $N$ identities $\Gamma$ in initial matching. Specifically, we first obtain the top- $N$ classes with the highest probabilities from the initial matching prediction distribution ${ \hat { d } } ( x )$ :

$$
\Gamma = \underset { \{ c _ { j } \} _ { j = 1 } ^ { N } } { \mathrm { a r g m a x } } \hat { d } _ { c _ { j } } ( x ) ,
$$

where $\Gamma$ is the set of the top- $N$ classes. Candidate task identities are obtained by converting all classes to task identity in $\Gamma$ with $\tau$ . Then, we compare the confidence scores $E$ of the final prediction distributions generated by inferencing with the parameters $p$ corresponding to all task identities. The task identity with the highest confidence is selected as the corrected task identity $\hat { t } _ { s }$ :

$$
\hat { t } _ { s } = \underset { i \in \Gamma } { \arg \operatorname* { m a x } } E \big ( g \big ( h ( x ; p _ { \mathcal { T } ( i ) } , \theta _ { p t m } ) ; \theta _ { g } \big ) \big ) .
$$

The final class prediction $\hat { y } _ { C R M }$ is derived from the prediction distribution corresponding to $\hat { t } _ { s }$

$$
\hat { y } _ { C R M } = \underset { i } { \operatorname { a r g m a x } } g ( h ( x ; p _ { \hat { t } _ { s } } , \theta _ { p t m } ) ; \theta _ { g } ) .
$$

Finally, the classification outcome $\hat { y } _ { C R M }$ associated with the task identity of highest confidence is employed as the re-matching result, thereby diminishing the effects of erroneous detections. Since additional forwards will be introduced when comparing confidence, $_ \mathrm { N }$ is set to be 2. The discussion of N is in the Supplementary Material.

# 3.3 Cross-Task Instance Relationship Distillation

Cross-task instance relationship distillation (CTIRD) aims to facilitate the acquisition of taskinvariant knowledge across different task parameters. We hope that more samples can be predicted as correct classes or task identities of classes, despite the incorrect initial matching. For the current task $t$ , new parameters $p _ { t }$ and old parameters $\{ p _ { 1 } , \dotsc , p _ { t - 1 } \}$ of past tasks are available. Combining arbitrary parameter $p _ { k } \in P$ with the pre-trained model $h _ { p t m }$ , we can acquire the corresponding class token as feature embedding $e _ { k } ( x ) \overset { \vartriangle } { = } h ( x ; \theta _ { p t m } , p _ { k } )$ for $x \in D _ { t }$ . To represent new knowledge, we extract features for each sample in the current task $t$ by task parameters $p _ { t }$ , and then calculate the feature similarity between them to obtain similarity matrix $W _ { t }$ :

Figure 3: Improvement of parameter matching accuracy in HRM-PET. We show the enhancements brought by CRM and DRM in our method compared to the baseline.

Figure 4: Proportion of detected incorrect (blue) and correct matching (green) samples by confidence score from task1 to task10 for Split ImageNet-R in Sup-21K and iBOT-21K.

$$
W _ { t } ^ { i j } = e _ { t } ( x _ { i } ) \cdot e _ { t } ( x _ { j } ) .
$$

During representing old knowledge, images of the current task do not align with any previous tasks, rendering it infeasible to ascertain the most appropriate historical parameters for each current sample. To explore useful knowledge from past parameters, we utilize trained task classifier $g _ { \omega }$ to identify the appropriate, albeit suboptimal, old parameters for each current sample. To incorporate more previous tasks, we select the top-K task identities:

$$
\begin{array} { r } { \mathbf { s } _ { i } = \underset { \{ \mathcal { T } ( c _ { j } ) \} _ { j = 1 } ^ { K } } { \mathrm { a r g m a x } } \hat { d } _ { c _ { j } } ( x _ { i } ) , } \\ { S _ { l } = \{ s _ { 1 } ^ { l } , s _ { 2 } ^ { l } , s _ { 3 } ^ { l } , . . . , s _ { B } ^ { l } \} , } \end{array}
$$

where $\mathbf { s } _ { i }$ represents a subset of top- $\mathbf { \nabla } \cdot \mathbf { K }$ task identities selected for $x _ { i }$ . For a batch of samples, we can obtain $\mathbf { K }$ sets $\{ S _ { 1 } , S _ { l } , \ldots , S _ { K } \}$ , each of which represents an identity set with the $l _ { t h }$ $\mathsf { \bar { \rho } } ( l \in [ 1 , K ] )$ highest confidence level of these samples. For example, $s _ { 2 } ^ { 3 }$ represents the identity of the second sample in a batch with the third highest confidence in $\mathbf { s } _ { 2 }$ . Then, we can obtain a set $\{ \dot { W } _ { S _ { 1 } } , W _ { S _ { 2 } } , \dots , W _ { S _ { K } } \}$ of similarity matrices recording instance relationships in different feature spaces. To ensure the consistency of shared knowledge across tasks, we compute the Kullback-Leibler (KL) divergence between the normalized instance relationship matrix $W _ { t }$ of the current task and others as a loss:

$$
\begin{array} { c } { { W _ { S _ { l } } ^ { i j } = e _ { s _ { i } ^ { l } } ( x _ { i } ) \cdot e _ { s _ { j } ^ { l } } ( x _ { j } ) , } } \\ { { \ } } \\ { { { \mathcal { L } } _ { \mathrm { C T I R D } } ( p _ { t } , \theta _ { g } ) = \displaystyle \sum _ { l = 1 } ^ { K } K L ( N o r m ( W _ { t } ) , N o r m ( W _ { S _ { l } } ) ) . } } \end{array}
$$

Consequently, the final loss function is:

$$
\mathcal { L } _ { \mathrm { W T P } } ( p _ { t } , \theta _ { g } ) = \mathcal { L } _ { \mathrm { C E } } ( p _ { t } , \theta _ { g } ) + \lambda _ { C T } \mathcal { L } _ { \mathrm { C T I R D } } ( p _ { t } , \theta _ { g } ) .
$$

$\lambda _ { C T }$ calibrates the trade-off between the acquisition of task-invariant and task-specific expertise.
