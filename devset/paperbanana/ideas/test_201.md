# 3 Method

## Figure caption (what the figure must convey)

Figure 2: Overview of our RePIC framework: (a) training phase and (b) inference phase. An abbreviated example of the prompt template is shown; complete templates are provided in the Appendix.

## Method section

# 3 Method

In this section, we detail the GRPO [14] algorithm employed in our approach. To enhance both visual recognition and personalized generation capabilities, we introduce an RL-based post-training framework for MLLMs. Specifically, we outline the design of verifiable rewards and the structuring of instruction and data templates. Figure 2 provides an overview of our proposed RePIC framework during both training and inference stages.

# 3.1 Preliminary: Group Relative Policy Optimization (GRPO)

GRPO [46] is an improved RL algorithm of PPO [44] that exploits the rewards and introduces groupbased learning based on relative preferences. Specifically, as shown in Eq. (1), it optimizes a clipped surrogate objective, similar to PPO, while simultaneously minimizing the Kullback-Leibler (KL) Divergence between the current and reference policies. For each state, a task $q$ is sampled from the distribution $\mathcal { Q }$ , and the policy model $\pi _ { \theta _ { \mathrm { o l d } } }$ generates a set of $G$ responses, denoted as $\{ \stackrel { \bf { \bar { \sigma } } } { o } _ { i } \} _ { i = 1 } ^ { G }$ , which are referred to as rollouts. Then, each response is assigned with a corresponding reward $\{ r _ { i } \} _ { i = 1 } ^ { G }$ . This process can be formulated as follows:

$$
\begin{array} { l } { { \displaystyle \mathcal { L } _ { \mathrm { G R P O } } ( \theta ) = \mathbb { E } _ { q \sim Q , ~ \{ o _ { i } \} _ { i = 1 } ^ { G } \sim \pi ^ { _ { \theta _ { \mathrm { o d d } } } ( \cdot \vert \cdot \vert \cdot ) } } } } \\ { { \displaystyle ~ \left[ \frac { 1 } { G } \sum _ { i = 1 } ^ { G } \frac { 1 } { \vert o _ { i } \vert } \sum _ { t = 1 } ^ { \vert o _ { i } \vert } \mathrm { m i n } \left( r _ { t } ^ { i } ( \theta ) \hat { A } _ { t } ^ { i } , \mathrm { c l i p } \big ( r _ { t } ^ { i } ( \theta ) , 1 - \epsilon , 1 + \epsilon \big ) \hat { A } _ { t } ^ { i } \right) ~ - ~ \beta \mathbb { D } _ { \mathrm { K L } } ( \pi _ { \theta } \| \pi _ { \mathrm { r e f } } ) \right] } } \end{array}
$$

where the importance of sampling ratio = πθ(oi,t|q,oi,<t)πθold (oi,t|q,oi,<t) , Aˆit is the normalized advantage with $\mu$ and $\sigma$ being the mean and standard deviation of a group of rewards. Here, $\beta$ controls the strength of the KL-regularization.

We leverage a verifiable reward (VR) [14] with GRPO, enabling training without the need for an auxiliary reward model. In the context of personalization, the following sections discuss how the core capabilities—visual recognition and personalized generation—can be formulated using VRs.

# 3.2 Proposed Verifiable Rewards

Object Consistency Tuning (OCT) To improve the visual recognition capabilities of MLLMs by providing a VR, we construct positive-negative pairs. Positive pairs consist of images containing the same object, while negative pairs include images with different objects. We then use binary-response questions, such as “Is <name> present in the second image?”, and assign a VR of 1 if the model responds yes for a positive pair and no for a negative pair. Incorrect responses receive a VR of 0. Based on these pairs, we design a reward template called OCT, as defined in Eq. (2).

$$
r _ { \mathrm { O C T } } = \left\{ { 1 , \ } \right. { \mathrm { i f ~ c o r r e c t l y ~ a n s w e r ~ w i t h ~ y e s ~ o r ~ n o } }
$$

We use real datasets such as COCO [29], Objects365 [45], and CelebA [33], from which we crop object regions to serve as reference images. However, as real data often lacks sufficient variation in attributes such as pose and lighting, we additionally incorporate high-quality, visually diverse synthetic images from Subject $2 0 0 \mathrm { K } +$ [50]. These synthetic images, generated using diffusion models such as Flux [24], include variations in pose and background while preserving subject identity.

Visual Localization Tuning (VLT) To enhance MLLM by strengthening its localization capability, we adopt the IoU-based accuracy reward template introduced in VLM-R1 [47]. In this setup, the Intersection over Union (IoU) score serves as the reward criterion, where a VR is assigned as 1 if the predicted BBox aligns with the GT BBox at an IoU threshold greater than 0.5, as described in Eq.(3):

$$
r _ { \mathrm { V L T } } = \{ 1 , \quad \mathrm { i f ~ I o U \ge ~ 0 , 5 ~ }
$$

We refer to this reward template as VLT, and by reinforcing VLT, the model is enabled to localize the object within the image and can understand its relative location, such as right, left, or top. Specifically, we use Refcoco $\mathrel { + } / \mathrm { g }$ datasets [35, 59] commonly used for the general visual reasoning task of referring expression comprehension (REC). Notably, our empirical findings indicate that removing the REC task from the training set often leads to instability during RL-based post-training.

Identity Consistency Tuning (ICT) To force the model to consistently utilize the provided information from visual demonstrations in its responses, we consider a positive pair composed of a few reference images and a query image pair. For the reward template of using one reference image per query, we call Single-ICT, and for the reward template of using multiple reference images per query, we call Multi-ICT. In this setting, we assign a unique name to each reference image as <name> token. In detail, we prompt the model with response questions such as “Describe the query image while referencing the reference images.”, and assign a VR of 1 is only assigned when the model accurately describes the query image using all the given names. Note, in our experiments, we used a maximum of 3 reference images per query image. In detail, for single-ICT, we assign a VR as follows in Eq. (4):

$$
r _ { \mathrm { S i n g l e - I C T } } = { \left\{ \begin{array} { l l } { 1 , } & { { \mathrm { i f } } < { \mathrm { n a m e } } > \mathrm { a p p e a r s ~ i n ~ t h e ~ o u t p u t } } \\ { 0 , } & { { \mathrm { o t h e r w i s e } } } \end{array} \right. }
$$

We use the positive pair images used for OCT. Next, for multi-ICT, for a given set of $m ( \leq 3 )$ names and $n$ correctly mentioned names, we assign a VR for the response as described in Eq. (5):

$$
r _ { \mathrm { M u l t i - I C T } } = { \left\{ \begin{array} { l l } { n / m , } & { { \mathrm { i f ~ } } < \mathrm { n a m e ~ 1 > , < n a m e ~ 2 > , \cdots ~ , < n a m e ~ n > ~ a p p e a r s ~ i n ~ t h e ~ o u t p u t } } \\ { 0 , } & { { \mathrm { o t h e r w i s e } } } \end{array} \right. }
$$

To construct multiple reference images, we use real multi-object images from COCO [29] and Objects365 [45], and manually curate high-quality examples by cropping two or three distinct objects from a single query image. The data templates used for each component are provided in the Appendix.

Furthermore, we incorporate descriptive prompts (e.g., ‘describe this image in detail.’) that elicit richer language generation in the training dataset. Additionally, we apply output length regularization to ensure that captions exceed a minimum length, which helps avoid less preferable responses (e.g., ‘This is <name>.’).
