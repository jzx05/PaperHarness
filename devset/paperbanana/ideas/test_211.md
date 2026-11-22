# 3 Proposed Method

## Figure caption (what the figure must convey)

Figure 2: Overview of the whole training of RrED. According to the BUDA setting, (a) the source model is initially trained with standard procedures and transferred to a black-box predictor; (b) the black-box predictor then exposes a restricted API, allowing external clients to query only batches of hard target predictions through iterative requests. In our RrED, (c) DTR guides the target model’s learning by correcting reasoning errors from the diffusion model and leveraging its semantic knowledge; (d) SRM corrects the reasoning error of the target model by leveraging the model’s reasoning from predictive differences across versions.

## Method section

# 3 Proposed Method

We first define an unlabeled target domain $D _ { t } = \{ ( x _ { i } ) \} _ { i = 1 } ^ { N _ { t } }$ , where $N _ { t }$ represents the number of unlabeled target domain data. In the BUDA setting, $D _ { t }$ is uploaded to a black-box predictor (i.e., cloud API service), which provides the hard predictions $P _ { s }$ using a source model trained on the source domain $D _ { s }$ . $D _ { t }$ and $D _ { s }$ share an identical label distribution over $b$ classes, with a common label set $L = \{ 1 , 2 , \cdots , b \}$ . Our goal is to enable the target model $\mathcal { M } _ { \theta }$ to adapt in the target domain, parameterized by $\theta$ and composed of a feature extractor $f _ { \theta }$ and a prediction classifier $c _ { \theta }$ . The feature extractor is defined as $f _ { \theta } : x _ { i } \to z _ { i } \in \mathbb { R } ^ { d }$ , where $d$ is the feature space dimension and $z _ { i }$ is the $d$ -dimensional transitional output. The prediction classifier is defined as $c _ { \theta } : z _ { i } \to y _ { i } \in \mathbb { R } ^ { b }$ , where $y _ { i }$ is the prediction output of the target samples. The complete training process is shown in Figure 2.

# 3.1 Black-box Learning and Diffusion Process

Task-specific Black-box Learning. Before the training period, the black-box predictor exposes only an open API, allowing external clients to request predictions by uploading data. The source model and source samples remain inaccessible throughout the process, effectively preventing potential data leakage. Additionally, batching requests through a queue-based mechanism can improve response efficiency. Previous BUDA methods [15, 16, 40] stored the predicted labels of target samples returned by the open API into a smooth label repository and employed adaptive label smoothing (ALS) [15] to filter out some redundant and noisy information. The ALS updating $S ( x _ { i } )$ can be expressed as:

Figure 2: Overview of the whole training of RrED. According to the BUDA setting, (a) the source model is initially trained with standard procedures and transferred to a black-box predictor; (b) the black-box predictor then exposes a restricted API, allowing external clients to query only batches of hard target predictions through iterative requests. In our RrED, (c) DTR guides the target model’s learning by correcting reasoning errors from the diffusion model and leveraging its semantic knowledge; (d) SRM corrects the reasoning error of the target model by leveraging the model’s reasoning from predictive differences across versions.

$$
\begin{array} { r } { S ( x _ { i } ) = \left\{ \begin{array} { l l } { \displaystyle \frac { 1 } { N _ { t } } \sum _ { j = 1 } ^ { N _ { t } } A d a L S ( P _ { s } ^ { i } ) , } & { \quad b e g i n n i n g } \\ { \mu S ( x _ { i } ) + ( 1 - \mu ) y _ { i } , } & { \quad o t h e r w i s e } \end{array} \right. , } \end{array}
$$

where $A d a L S ( P _ { s } ^ { i } )$ is a function for initializing the smooth label repository in ALS [15]; $P _ { s } ^ { i }$ represents the hard prediction of the $i$ -th sample, obtained from the black-box predictor prior to training; and $\mu$ is set to 0.6 following [15, 16, 40], representing the static coefficient to stabilize the ALS updating.

During the learning process, the task-specific loss stably transfers knowledge from $S ( x _ { i } )$ to the target model to accomplish the BUDA task, ensuring efficient learning of target domain knowledge without forgetting source domain knowledge. The task-specific loss can be expressed as:

$$
\mathcal { L } _ { t a s k } = - \underset { \mathcal { M } _ { \theta } } { m i n } \mathbb { E } _ { \boldsymbol { x } _ { i } \in D _ { t } } [ D _ { K L } ( \mathcal { M } _ { \theta } ( \boldsymbol { x } _ { i } ) | | S ( \boldsymbol { x } _ { i } ) ) ] ,
$$

where $D _ { K L } ( \cdot )$ is the Kullback-Leibler divergence.

Diffusion model for RrED. In this work, we introduce an image encoder with fixed weights from CLIP [20] and leverage the predictor along with the image encoder during the diffusion-target model rectification to fine-tune the text encoder. Moreover, before the SRM period, the fine-tuned text encoder is fed back to the diffusion model to enable more controllable image generation and adapt the target model to the BUDA task. The diffusion process and how the diffusion model is applied to RrED are described in detail in Appendix A.

# 3.2 Diffusion-Target model Rectification

Feature-Sensitive Generation (FSG). During the first-stage training, the target model stably learns from the images generated by the diffusion model under the control of FSG. Despite the constraints imposed by the text encoder on the diffusion model, the image-generation process remains uncontrollable. To prevent the negative impacts of this uncontrollable factor, FSG needs to determine which regions should be composed of synthetic images, enhancing generalization without sacrificing discriminative ability. Specifically, FSG first evaluates the feature-sensitive regions of the model by evaluating the global image and comparing it with each local region, leveraging the local regions and their adjacent contextual information. The weight evaluation of each local area can be expressed as:

$$
w e i g h t _ { i , j , k } = m a x \{ T a n h ( \sum _ { n = 1 } ^ { b } \sum _ { l = 1 } ^ { d } \frac { z _ { i , ( j , k ) } ^ { l } } { z _ { i } } \cdot \frac { \partial y _ { i } ^ { n } } { \partial z _ { i , ( j , k ) } ^ { l } } ) , 0 \} ,
$$

where $i$ is the index of the $i$ -th sample; $\textstyle j \in [ 1 , 2 , . . . , h = { \frac { H } { u } } ]$ , $h$ is the number obtained through dividing the image height $H$ by the local block height $u$ ; $\begin{array} { r } { k \in [ 1 , 2 , . . . , w = \frac { W } { u } ] } \end{array}$ , $w$ is the number obtained through dividing the image width $W$ by the local block width $u$ ; the patch size $u$ of square block is set to $\operatorname* { m a x } \left( \operatorname* { m i n } \left( H , W \right) / 3 2 , 8 \right)$ ; $l$ is the index of the feature space dimension $d , z ^ { l }$ is the $l$ -th dimensional feature of the transitional output $z _ { i }$ ; $n$ is the class index and $y ^ { n }$ is the classification prediction for the $n$ -th class. $\frac { \partial y _ { i } ^ { n } } { \partial z _ { i , ( j , k ) } ^ { l } }$ is the gradient information obtained by backpropagation of $n$ -th class on the $l$ -th dimensional feature. The operation of $m a x \{ T a n h ( \cdot ) \}$ is employed to suppress the negative pixels belonging to other categories that the model does not focus on. In the absence of $m a x \{ T a n h ( \cdot ) \}$ , the weight values sometimes do not effectively highlight the target class alone, leading to worse performance in feature localization. Next, FSG retains the areas with modelinterested features and replaces the areas that the model is not interested in with images generated by the diffusion model. By image fusion, target data with feature differences can be expressed as:

$$
\widetilde { x } _ { i } = x _ { i } [ w e i g h t _ { i , j , k } > r _ { i } ] \odot x _ { i , ( g ) } [ w e i g h t _ { i , j , k } < r _ { i } ] ,
$$

where $r _ { i }$ is controlled by hyperparameter $r$ is to determine the ratio between areas of model interest and non-interest, $\begin{array} { r } { r _ { i } = \frac { \bar { \mathbf { \Gamma } } ^ { r } } { \bar { h } \times w } \sum _ { j = 1 } ^ { \bar { h } } \sum _ { k = 1 } ^ { w } w e i g h t _ { i , j , k } } \end{array}$ ; $\odot$ is the element-wise multiplication symbol. $x _ { i , ( g ) }$ represents the $i$ -th generated data output by the diffusion model; the generated fusion domain is defined as Det = {(xi)}Nti=1.

Fine-tuning Multi-modal Model. To better align the diffusion model with the target domain style, RrED fine-tunes the text encoder from the diffusion model to rectify reasoning errors that arise during the inference process. Before fine-tuning, we introduce the diffusion-based predictor to leverage reliable semantic information from the diffusion model. Meanwhile, we introduce a matching image encoder from [20] to fine-tune the text encoder. In fine-tuning, we introduce the prompt learning to adapt BUDA by inserting learnable continuous vectors into the original text input, as follows:

$$
\mathit { P r o m p t } \ T e x t = \{ [ v _ { 1 } ] , . . . , [ v _ { \frac { m } { 2 } } ] , [ C L S ] , [ v _ { \frac { m } { 2 } + 1 } ] , . . . , [ v _ { m } ] \} ,
$$

where $[ v _ { 1 } ] , . . . , [ v _ { m } ]$ denote prompt word embeddings of the same dimensionality, $m$ is the number of context tokens, and $[ C L S ]$ is the class name. Then, we propose a task-specific prompt learning loss to accomplish the fine-tuning of multi-modal model, which can be expressed as:

$$
\mathcal { L } _ { \mathcal { V } _ { \theta } } = - \underset { \mathcal { V } _ { \theta } } { m i n } \mathbb { E } _ { \boldsymbol { x } _ { i } , \widetilde { \boldsymbol { x } } _ { i } \in D _ { t } , \widetilde { D } _ { t } } \big ( S ( \boldsymbol { x } _ { i } ) ~ o r ~ \boldsymbol { p } _ { \theta } ( \boldsymbol { x } _ { i } ) \big ) ^ { T } \log \mathcal { V } _ { \boldsymbol { \theta } } ( \widetilde { \boldsymbol { x } } _ { i } ) ,
$$

where $\nu _ { \theta }$ is defined as the multi-modal model; during the training period, only prompt word embeddings $[ v _ { 1 } ] , . . . , [ v _ { m } ]$ are unlocked, while all other parameters are fixed; $p _ { \theta } ( x _ { i } )$ is diffusion model prediction from the diffusion-based predictor; $S ( x _ { i } )$ is the ALS prediction for the $i$ -th sample used as input from the smooth label repository and used for the initialization of the multi-modal model. As shown in Appendix $G$ , when only source domain knowledge is available, domain discrepancy causes the model to fail in adapting well to the target domain. The diffusion model has more reliable semantic knowledge than the black-box predictor. Therefore, after initialization, $S ( x _ { i } )$ in the fine-tuning process is replaced by $p _ { \theta } ( x _ { i } )$ .

Adaptation Loss in DTR. During the early and middle stages of training, domain discrepancies often result in noisy and unreliable pseudo-labels for the target domain. Such discrepancies amplify erroneous gradients throughout the training process, thereby heightening the probability of compromised feature learning and detrimental knowledge transfer [19]. Therefore, we propose a guidance correction to use the diffusion model rich in semantic knowledge to guide the learning of the target model, which can be expressed as:

$$
\mathcal { L } _ { G C } = - \mathop { m i n } ^ { \phantom { \smash { - } m } } \mathbb { E } _ { \boldsymbol { x } _ { i } , \widetilde { \boldsymbol { x } } _ { i } \in D _ { t } , \widetilde { D } _ { t } } p _ { \theta } ( \boldsymbol { x } _ { i } ) ^ { T } \log \mathcal { M } _ { \theta } ( \widetilde { \boldsymbol { x } } _ { i } ) ,
$$

where $\mathcal { L } _ { G C }$ is a standard cross-entropy function. The entropy minimization process defined in $\mathcal { L } _ { G C }$ inherently biases predictions toward sample-dense areas in the feature distribution, consequently diminishing model generalization ability [46]. To mitigate this effect, we introduce a conditional constraint loss to limit this impact while maintaining robust feature space consolidation:

$$
\mathcal { L } _ { C C } = - \underset { \mathcal { M } _ { \theta } } { m i n } \sum _ { i = 1 } ^ { N _ { t } } \sum _ { j = 1 } ^ { N _ { t } } ( \mathbf { I } - \frac { t r \{ \mathcal { M } _ { \theta } ( \widetilde { x } _ { i } ) ^ { T } \mathcal { M } _ { \theta } ( \widetilde { x } _ { j } ) \} } { \Vert \mathcal { M } _ { \theta } ( \widetilde { x } _ { i } ) \Vert \Vert \mathcal { M } _ { \theta } ( \widetilde { x } _ { j } ) \Vert } ) \cdot \mathcal { M } _ { \theta } ( \widetilde { x } _ { i } ) ^ { T } \mathcal { M } _ { \theta } ( \widetilde { x } _ { j } ) ,
$$

Table 2: Accuracies $( \% )$ on the Office-Home using ResNet-50 and the VisDA-17 using ResNet-101. The setting of U, SF, and BP corresponds to UDA, SFDA, and BUDA, respectively. $\mathbf { P }$ and $\mathbf { D }$ indicate whether external prompts and diffusion model are utilized $( \checkmark )$ or not $( \times )$ . “Source-only” refers to using the black-box predictor to evaluate the predicted target samples. The top-performing BUDA methods are highlighted in bold. The complete results on VisDA-17 are in Appendix B.   
where $t r \{ \cdot \}$ is the trace of a matrix. The prediction discriminability within a mini-batch reaches its peak when the lower bound of ${ \mathcal { L } } _ { C C }$ and the minimum of $\mathcal { L } _ { G C }$ are attained simultaneously, yielding fully determined prediction matrices. In DTR, the objective loss for the target model can be expressed as:

$$
\mathcal { L } _ { \mathcal { M } _ { \theta } ( D T R ) } = \mathcal { L } _ { t a s k } + \mathcal { L } _ { G C } + \gamma \mathcal { L } _ { C C } ,
$$

where $\gamma$ is a hyperparameter to control the role of the conditional constraint loss ${ \mathcal { L } } _ { C C }$ .

# 3.3 Self-Rectifying Reasoning Model

Sample-Version Interaction (SVI). Before the second phase begins, we substitute the original text encoder in the diffusion model for the fine-tuned text encoder with prompt word embeddings. In this regard, diffusion can generate images with more stable target domain styles. Then, we generate differentiated synthetic images according to the process of FSG, and perform interactive learning between the synthetic images and the target images in SVI. For this, our proposed interactive learning can be divided into two parts: (1) the former term corrects model reasoning errors by measuring similarity between different versions of predictions, enforcing scattered data distribution boundaries to stabilize around the nearest feature cluster centers; (2) the latter term strengthens feature discrepancies between different versions of predictions to enhance model generalization and prevent overfitting. The interactive optimization can be expressed as:

$$
\begin{array} { r } { \hat { \mathsf { \Sigma } } _ { S V I } = - \underset { M _ { \theta } } { m i n } \mathbb { E } _ { \boldsymbol { x } _ { i } , \tilde { \boldsymbol { x } } _ { i } \in D _ { t } , \tilde { D } _ { t } } \underset { \mathbb { V } \mathrm { R } \mathrm { e c t i f y ~ r e a s o i n g ~ e r o r s } } { \underbrace { w \{ s i m \left( \mathcal { M } _ { \theta } ( \boldsymbol { x } _ { i } ) , \mathcal { M } _ { \theta } ( \tilde { \boldsymbol { x } } _ { i } ) \right) \} } } - \underset { \mathrm { S t e n g t h e n ~ f e a u r e ~ d i s c r e p a r c i e s } } { \underbrace { \log \{ 1 - s i m \left( \mathcal { M } _ { \theta } ( \boldsymbol { x } _ { i } ) , \mathcal { M } _ { \theta } ( \tilde { \boldsymbol { x } } _ { i } ) \right) \} } } , } \end{array}
$$

where $s i m ( \cdot )$ denotes the operation of calculating cosine similarity; $w$ is employed to assign different weights according to the similarities between the features in the target data predictions $\mathcal { M } _ { \theta } ( x _ { i } )$ and the synthesized data predictions $\mathcal { M } _ { \theta } ( \widetilde { x } _ { i } )$ . The similarity weight $w$ can be formulated as:

$$
w = e x p ( - s o r t ( - \log \{ s i m \left( { \mathcal { M } } _ { \theta } ( x _ { i } ) , { \mathcal { M } } _ { \theta } ( \widetilde { x } _ { i } ) \right) \} ) ,
$$

where $s o r t ( \cdot )$ denotes sorting in descending order and returning the corresponding indices of the samples.

Adaptation Loss in SRM. In the SRM stage, our goal is to enable self-rectification of the target model by contrasting the reasoning discrepancies among different versions of the same sample, thereby enhancing its reasoning ability for better adaptation to the target domain. In SRM, the objective loss for the target model can be expressed as:

$$
\mathcal { L } _ { \mathcal { M } _ { \theta } ( S R M ) } = \mathcal { L } _ { t a s k } + \mathcal { L } _ { S V I } .
$$

Figure 3: Qualitative and quantitative ablation studies on VisDA-17 using Grad-CAM [45]. Each result is reported when the best accuracy is achieved. Zooming for a clearer view. The complete quantitative results of ablation are reported in Appendix E.

To explain why our algorithm RrED works effectively and why it contributes to BUDA, we derive an error bound through theoretical analysis in Appendix C. Moreover, the whole training process of RrED is shown in Appendix $D$ .
