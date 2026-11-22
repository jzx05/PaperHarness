# 3 Methodology

## Figure caption (what the figure must convey)

Figure 3: Overall structure of the proposed method.

## Method section

# 3 Methodology

Overview As shown in Fig. 3, the proposed method is built upon three core components: 1) Calibrated pseudo label generation (CPG), which generates two types of pseudo labels (soft and hard) for target domain samples whose predictions from the target model and CLIP agree. 2) Dynamic entropy-guided vision optimization (DVO), in which the soft pseudo labels produced by CPG are used within the proposed Tsallis mutual information (TMI) to optimize CLIP’s vision encoder for the target domain. 3) Pseudo label matching (PLMatch) framework, which trains the target model by incorporating hard pseudo labels.

These core components are then devided into two hierarchical processes, a cycle-level process and an iteration-level process in consideration of computational cost and training stability. In the cycle-level process, components with high computational cost, such as CPG and DVO are executed, enabling the generation of reliable pseudo labels and the adaptation of CLIP’s vision encoder. In contrast, the iteration-level process consists of PLMatch framework, which repeatedly trains the target model with fixed hard pseudo labels from the current cycle. Specifically, our training framework is organized into multiple cycles, each consisting of several iteration-level processes. Each cycle first generates pseudo labels and optimizes the CLIP vision encoder, followed by several iteration-level processes that train the target model with the fixed hard pseudo labels.

Figure 3: Overall structure of the proposed method.

# 3.1 Cycle-level process

# 3.1.1 Calibrated pseudo label generation (CPG)

In the cycle-level process, CPG generates pseudo labels for training both the CLIP vision encoder and the target model (pre-trained source model) by combining their prediction probabilities. Note that we obtain two types of pseudo label $( \hat { p } , \hat { y } )$ in CPG, performing prediction mixture (soft label, $\hat { p } ,$ ) and dual-perspective pseudo labeling (hard label, $\hat { y } .$ ). Soft pseudo label obtained from prediction mixture will be used in DVO for performing vision optimization of CLIP. Hard pseudo label acquired from dual-perspective pseudo labeling will be employed in PLMatch which is represented in Fig. 3 for training the target model.

Prediction mixture To obtain the prediction mixture $( \hat { p } )$ which will be utilized in DVO as a target label, the prediction probabilities for a target domain sample from CLIP $( p ^ { c l i p } )$ and the target model $( p ^ { t } )$ can be obtained as follows:

$$
p _ { i } ^ { c l i p } = \phi \bigg ( \frac { s i m ( f ^ { V } ( \alpha ( x _ { i } ) ) , \theta ^ { T } ) } { \tau } \bigg ) , p _ { i } ^ { t } = \phi ( g ^ { t } ( f ^ { t } ( \alpha ( x _ { i } ) ) ) ,
$$

where $f ^ { V } ( \alpha ( x _ { i } ) )$ and $\theta ^ { T }$ $( \in \mathbb { R } ^ { ( K \times D ) } )$ represent the weak augmented image feature which is the output of CLIP vision encoder $f ^ { V } ( \cdot )$ and the text feature which is the output of CLIP’s text encoder with a sentence in the format of “a photo of [class]”[23], respectively. $f ^ { t } ( \cdot )$ and $g ^ { t } ( \cdot )$ are the feature encoder and classifier of the target model, respectively. $\phi ( \cdot )$ and $s i m ( \cdot , \cdot )$ denote the softmax function and the cosine similarity function, respectively. $\tau$ is a pre-trained temperature parameter[23]. $p _ { i } ^ { c l i p }$ and $p _ { i } ^ { t }$ denote the prediction vector $( \in \mathbb { R } ^ { K } )$ for the $i$ -th weakly augmented target sample $\alpha ( x _ { i } )$ from CLIP and target model, respectively. $K$ is the number of classes and $D$ is the latent dimension. Subsequently, the mixed prediction for a target domain sample is obtained by averaging the predictions as follows:

$$
\begin{array} { r } { \hat { p } _ { i } = ( p _ { i } ^ { c l i p } + p _ { i } ^ { t } ) / 2 , } \end{array}
$$

where $\hat { p } _ { i } \in \mathbb { R } ^ { K }$ represents a soft pseudo label. Note that the soft pseudo label $\hat { p } _ { i }$ is utilized in DVO, which is the cycle-level process.

Dual-perspective pseudo labeling To ensure high-confidence pseudo labels and mitigate the risk of noisy supervision, we employ a dual-perspective pseudo labeling strategy that selectively assigns pseudo labels only to samples where the predictions of CLIP $( p ^ { c l i p } )$ and the target model $( p ^ { t } )$ are aligned. Formally, we implement this selection mechanism using a binary mask $m _ { i }$ , where samples meeting the alignment criteria are assigned to pseudo labels, while others remain unlabeled:

$$
\hat { y } _ { i } = \delta ( \hat { p } _ { i } ) , m _ { i } = \mathbf { 1 } \left[ \underset { c } { \mathrm { a r g m a x } } ( p _ { i } ^ { c l i p } ) = \underset { c } { \mathrm { a r g m a x } } ( p _ { i } ^ { t } ) \right] .
$$

Here, $\delta ( \cdot )$ and $\mathbf { 1 } [ \cdot ]$ are a one-hot encoding function and indicator function, respectively. $m _ { i } = 1$ if the predictions of both models are identical, and $m _ { i } = 0$ otherwise. Note that the hard pseudo label $\hat { y } _ { i }$ is utilized in PLMatch which is the iteration-level process.

# 3.1.2 Dynamic entropy-guided vision optimization (DVO)

Uncertainty-based adaptation index We define the uncertainty-based adaptation index $\psi$ to dynamically control the entropy behavior of TMI in response to the model’s adaptation uncertainty. The $\psi$ allows balancing flexibility $( \psi > 1 ) ,$ ) and convergence $( \psi < 1 )$ ) throughout training, and is directly incorporated into the computation of Tsallis mutual information. Specifically, likely with the entropy index $q$ in Eq. 1, when the model exhibits high adaptation uncertainty, the adaptation index $\psi$ is adjusted above one, resulting in a flatter curvature of the entropy function and encouraging learning from low-confidence samples (exploration process). Conversely, as the model’s uncertainty decreases, the adaptation index $\psi$ is reduced below one, which sharpens the curvature of the entropy function and promotes stable learning centered on high-confidence samples (exploitation process). For this, to comprehensively reflect the model’s uncertainty, the batch-wise normalized entropy $\tilde { H } ( \tilde { p } ^ { c l i p } )$ is firstly computed as follows:

$$
\tilde { p } ^ { c l i p } = \frac { 1 } { N } \sum _ { i = 1 } ^ { N } p _ { i } ^ { c l i p } , \tilde { H } ( \tilde { p } ^ { c l i p } ) = \bigg ( - \sum _ { j = 1 } ^ { K } \tilde { p } _ { j } ^ { c l i p } \log { ( \tilde { p } _ { j } ^ { c l i p } ) } \bigg ) / \log { K } ,
$$

where $\tilde { p } ^ { c l i p }$ denotes the averaged prediction vector of CLIP across a batch of size $N$ . $\tilde { p } _ { j } ^ { c l i p }$ denotes the $j$ -th class probability of the averaged prediction vector $\tilde { p } ^ { c l i p }$ , and $K$ is the number of classes. By quantifying the model’s predictive uncertainty through this approach, we utilize EMA to dynamically adjust the adaptation index $\psi$ . During the early training phase, when a higher learning rate is beneficial, $\psi$ is set to be greater than one to encourage exploration. As training progresses, the model requires more stable optimization, leading adaptation index $\psi$ to gradually decrease below one, with its variations being smoothly regulated:

$$
\psi = \mu \psi + ( 1 - \mu ) \tilde { H } ( \tilde { p } ^ { c l i p } ) ,
$$

where $\mu$ acts as a momentum parameter that combines the previously computed $\psi$ with the current $\tilde { H } ( \tilde { p } ^ { c l i p } )$ .

Tsallis mutual information (TMI) Subsequently, the standard MI loss[7] is replaced with Tsallis mutual information (TMI), where the adaptation index $\psi$ dynamically adjusts the entropy behavior based on the model’s uncertainty. To optimize the CLIP vision encoder, the TMI $I _ { \psi } ( p ^ { c l i p } , \hat { p } )$ between the CLIP prediction $\boldsymbol { p } ^ { c l i p }$ and the soft pseudo label $\hat { p }$ is defined as follows:

$$
\ln _ { \psi } ( x ) = { \frac { x ^ { 1 - \psi } - 1 } { 1 - \psi } } , I _ { \psi } ( p ^ { c l i p } , \hat { p } ) = \sum _ { k = 1 } ^ { K } \sum _ { k ^ { \prime } = 1 } ^ { K } P _ { k k ^ { \prime } } \cdot \ln _ { \psi } \left( { \frac { P _ { k k ^ { \prime } } } { P _ { k } P _ { k ^ { \prime } } } } \right) ,
$$

where $P _ { k k ^ { \prime } }$ denotes the joint probability of the $k$ -th class probability from CLIP prediction $\boldsymbol { p } ^ { c l i p }$ , and the $k ^ { \prime }$ -th class from the soft pseudo label $\hat { p }$ . $P _ { k }$ and $P _ { k ^ { \prime } }$ are the marginal probabilities, representing the probability vectors of $\boldsymbol { p } ^ { c l i p }$ and $\hat { p }$ , respectively. For details on how the joint and marginal probabilities are computed for TMI, please refer to Appendix C.

CLIP vision encoder optimization Tsallis mutual information (negative term) is used as a loss function to optimize the CLIP vision encoder, encouraging the model to maximize the mutual information between the CLIP prediction $( p ^ { c l i p } )$ and the soft pseudo label $( \hat { p } )$ . This is formulated as:

$$
\mathcal { L } _ { T M I } = - \operatorname* { m i n } _ { f _ { V } } I _ { \psi } ( p ^ { c l i p } , \hat { p } ) .
$$

By minimizing $\mathcal { L } _ { T M I }$ , the CLIP vision encoder is trained to enhance the alignment between the CLIP prediction $p ^ { c l i p }$ and the soft pseudo label $\hat { p }$ , while simultaneously adapting the adaptation index $\psi$ to regulate the balance between exploration and exploitation during training.

# 3.2 Iteration-level process

# 3.2.1 Pseudo label matching framework (PLMatch)

PLMatch, which belongs to the iteration level process effectively (1) performs supervised learning using hard pseudo labels, (2) leverages unlabeled samples through consistency training, and (3) conducts CLIP-guided knowledge distillation.

Pseudo supervision The target model is trained by minimizing the cross-entropy loss over the unlabeled set, using the hard pseudo label $\hat { y } _ { i }$ and the mask $m _ { i }$ obtained from dual-perspective pseudo labeling in CPG (Eq. 4). The corresponding formulation is as follows:

$$
\begin{array} { r } { z _ { i } ^ { t } = g ^ { t } \big ( f ^ { t } ( \alpha ( x _ { i } ) ) \big ) , \quad p _ { i } ^ { t } = \phi ( z _ { i } ^ { t } ) , } \\ { \mathcal { L } _ { s u p } = - \displaystyle \frac { 1 } { N _ { l } } \sum _ { i = 1 } ^ { N } \sum _ { j = 1 } ^ { K } \hat { y } _ { i , j } \log ( p _ { i , j } ^ { t } ) \cdot m _ { i } , } \end{array}
$$

where $z _ { i } ^ { t }$ is the logit output of the target model for $\alpha ( x _ { i } )$ . $N _ { l }$ is the number of pseudo labeled samples.

Consistency training In addition to pseudo supervision, we apply consistency training to all target domain samples encouraging the target model to learn more robust feature representations rather than being overly confident in misclassifying samples that have not been assigned pseudo labels. As illustrated in Fig. 3, consistency training leverages both weakly augmented $( \alpha ( x _ { i } ) )$ and strongly augmented $( \boldsymbol { \mathcal { A } } ( \boldsymbol { x } _ { i } ) )$ versions of the same image $( x _ { i } )$ . The training process is formulated as follows:

$$
\mathcal { L } _ { c o n } = - \frac { 1 } { N } \sum _ { i = 1 } ^ { N } K L \big ( p ^ { t } ( \alpha ( x _ { i } ) ) \big | \big | p ^ { t } ( \boldsymbol { A } ( \boldsymbol { x } _ { i } ) ) \big ) ,
$$

where $p ^ { t } ( \alpha ( x _ { i } ) )$ and $p ^ { t } ( \mathcal { A } ( x _ { i } ) )$ represent the prediction vectors of $\alpha ( x _ { i } )$ and $\mathcal { A } ( x _ { i } )$ through the target model. $K L ( \cdot | | \cdot )$ denotes the Kullback-Leibler (KL) divergence between the two input distributions.

CLIP-guided knowledge distillation We further perform consistency training by minimizing the KL divergence between the prediction vectors from CLIP $( p ^ { c l i p } )$ and the target model $( p ^ { t } )$ . The loss function for aligning the predictions of both models is formulated as follows:

$$
\mathcal { L } _ { K L } = - \frac { 1 } { N } \sum _ { i = 1 } ^ { N } K L \big ( p ^ { t } ( \alpha ( x _ { i } ) ) \big | \big | p ^ { c l i p } ( \alpha ( x _ { i } ) ) \big ) ,
$$

This alignment stabilizes the target model’s feature representation, leading to more reliable predictions and improved generalization in the target domain.

Target model training The three previously described loss functions are utilized for training the target model. These loss functions are combined with different weighting factors to formulate the final loss function, as defined below:

$$
\begin{array} { r } { \mathcal { L } _ { t a r g e t } = \alpha \mathcal { L } _ { s u p } + \beta \mathcal { L } _ { c o n } + \gamma \mathcal { L } _ { K L } . } \end{array}
$$

Here, $\alpha , \beta$ , and $\gamma$ control the balance between losses, as further described in the experiments.
