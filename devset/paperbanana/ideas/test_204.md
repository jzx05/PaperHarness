# 3.2 Perturbation Analysis and Dual Bias in Soft Labels

## Figure caption (what the figure must convey)

Figure 1: Overview of the experimental framework and modules. (a) The conventional dataset distillation pipeline utilizes a single model for both image and label generation. (b) The perturbation analysis framework employs two separate models: one for image synthesis and another for soft label generation. Three configurations indicate different combination of balanced/imbalanced dataset. We then perturb the imbalance levels to observe the resulting performance. (c) The proposed adaptive soft-label alignment module(ADSA). Symbols ${ \bar { y } } , \Delta y$ , and $\tilde { y }$ denote the average confidence, confidence adjustment by different levels, and the calibrated average confidence, respectively. We optimize $\Delta y$ to get the most uniform $\tilde { y }$ across classes, and use it to calibrate the soft labels. The operator $\oplus$ indicates addition in logit space; soft labels are shown here for visualization clarity.

## Method section

# 3.2 Perturbation Analysis and Dual Bias in Soft Labels

In this section, we first empirically validate that mismatches in soft labels (first term in Eq. 5) and distilled images (second term in Eq. 5) under long-tailed distributions lead to performance degradation. Motivated by Theorem 3.1, which underscores the importance of soft labels under imbalanced distributions, we further investigate the influence pathway from the original long-tailed data distribution to the resulting soft labels by identifying two key distortion factors. To investigate how imbalance affects predictions of the final evaluation model, we propose a perturbation analysis of distilled images and their corresponding soft labels, as illustrated in Figure 1. Unlike conventional dataset distillation pipelines where synthetic images and soft labels are jointly derived from the same distillation model, we decompose the process into two separate pipelines. This design enables controlled perturbation of either modality (distilled images or soft labels) by leveraging original datasets with varying degrees of class imbalance. By doing so, we can analyze the individual contribution of each modality to the downstream model’s performance under long-tailed settings.

We employ an inversion-like objective [28]

$$
\underset { \ b { D _ { d d } } } { \arg \operatorname* { m i n } } \sum _ { ( \tilde { \boldsymbol { x } } _ { d d } , \boldsymbol { y } ) \in \boldsymbol { D _ { d d } } } L ( f _ { \boldsymbol { \theta _ { t r } } } ( \tilde { \boldsymbol { x } } _ { d d } ) , \boldsymbol { y } ) + R _ { r e g } ( \tilde { \boldsymbol { x } } _ { d d } ) ,
$$

to distill images, where $( \tilde { x } _ { d d } , y ) \in D _ { d d }$ , denotes a synthetic image-label pair, with $y$ as the predefined class label for each $\tilde { x } _ { d d }$ , and $R _ { r e g } ( \tilde { x } _ { d d } )$ as the distribution matching regularization term such as feature distribution constraints $\lVert \bar { g ( x _ { d d } ) } - g ( x _ { o r i } ) \rVert _ { 2 }$ where $g$ denotes the network backbone of $f$ Soft labels are generated using the pretrained model. This follows the mainstream pipeline in recent large-scale dataset distillation frameworks [14, 16, 29, 30].

The original dataset, illustrated in the corresponding region of Figure 1, can be either balanced or imbalanced. The model trained on it is accordingly referred to as a balanced or imbalanced distillation model. We analyze four configurations2 (referred to as configs for brevity) that differ in the composition of distillation models used to generate distilled images and assign soft labels: config (1) images distilled from an imbalanced model and labeled by a balanced model; config (2) images distilled from a balanced model and labeled by an imbalanced model; config (3) images both distilled and labeled by an imbalanced model; and config (4) images both distilled and labeled by a balanced model. Using the CIFAR-100 dataset [52], we designate 20 classes as tail classes and the remaining 80 as head classes. The number of images in tail classes is varied to simulate different levels of imbalance. The experimental details are provided in Appendix A.3. Figure 2 reports the confidence value (the predicted probabilities for the ground-truth class) for head and tail classes, the classification accuracy on tail classes, and the entropy of the softmax outputs. The x-axis represents the average number of samples across all tail classes or head classes. These metrics reflect the informativeness and reliability of the soft labels, both of which influence the evaluation model’s performance, as discussed in [33].

As shown in Figure 2 (a), config (1) (using only imbalanced images), config (2) (using only an imbalanced distillation model for labeling), and config (3) (both imbalanced) all experienced a performance drop compared to config (4) (both balanced). This validates the theory presented in Section 3.1, which states that both biased distilled images and soft labels lead to performance degradation. Furthermore, we observed that config (2), which used an imbalanced model for labeling, showed a greater performance decrease than config (1). Figure 2 (b) illustrates the entropy of the soft labels, showing that a more imbalanced dataset leads to higher entropy, which indicates a lack of class-discriminative information in the soft labels [33].

Figure 2: Effect of the number of images across head and tail classes on confidence, accuracy, and entropy. (a): Accuracy trend on tail classes. (b): Entropy of soft labels for tail classes. (c) and (d): Confidence scores for tail and head classes with increasing tail samples.

To further analyze the respective contributions of imbalanced distilled images and imbalanced distillation models to the final soft labels, we visualize the per-class confidence. We use the term labeling model to refer to the distillation model used to generate soft labels for the distilled images. Panels (c) and (d) show that both

imbalanced synthetic images and imbalanced labeling models lead to soft labels that are overconfident for head classes and underconfident for tail classes. Notably, even in config (1) where a balanced distillation model is used, its predictions are biased due to the imbalanced distilled images, and we refer to this as bias from distilled images. In contrast, the bias observed in config (2) stems from the prediction bias within the labeling model itself, which we term bias from the labeling model. As a result, the evaluation model trained on such biased soft labels from these two sources learns incorrect class probabilities, thereby inheriting this bias.

We can approximate the total bias in the soft labels using the following decomposition:

$$
p _ { D D } ^ { \mathrm { o b s } } ( y \mid x ) = p _ { D D } ^ { \mathrm { t a r g e t } } ( y \mid x ) + \epsilon _ { T } ( y \mid x ) + \epsilon _ { I } ( y \mid x ) ,
$$

where $p _ { D D } ^ { \mathrm { o b s } } ( y | x )$ denotes the observed soft label posterior, and $p _ { D D } ^ { \mathrm { t a r g e t } } ( y | x )$ represents the desired (unbiased) target posterior. The terms $\epsilon _ { T } ( y | x )$ and $\epsilon _ { I } ( y | x )$ correspond to the bias introduced by the labeling model and the synthetic images, respectively.

The above observation reveals the entangled sources of bias in soft labels and underscores the necessity of their calibration. In practice, however, the additive decomposition assumption may not hold, as evidenced in panel (a) of Figure 2, where the presence of both biases does not result in the worst performance. To address the entangled bias, we propose an effective lightweight calibration module that adaptively debiases the soft-label by utilizing the distilled images in next section.

# 3.3 Adaptive Soft Label Alignment Module

The calibrated soft labels must satisfy three key properties. First, they should eliminate entangled biases to approximate the true posterior distribution on the test set, thereby tightening the generalization upper bound. Second, they should preserve the semantic relationships among classes to maintain the informative structure of the original soft labels, which is a key factor in enhancing the informational richness of the distilled dataset [33]. Third, the module should be adaptive across different datasets, image-per-class (IPC) regimes, and imbalance factor (IF) conditions to ensure robust generalization across varying scenarios.

The proposed module is illustrated in Figure 1(c). The main idea to address entangled biases is direct and unified: we adaptively calibrate the model’s predictive outputs for each distilled image to obtain refined soft labels. To better illustrate the concept of ADSA, we present soft labels in Figure 1(c), although the calibration is actually applied to the logits.

First, to preserve semantic relationships among classes while smoothly adjusting each logit component, we adopt the logit calibration method proposed in [49]. The adjustment is defined as $\mathrm { a r g m a x } _ { y \in [ K ] } f _ { y } ( x ) - \tau \cdot \log \pi _ { y }$ , where $\pi _ { y }$ denotes the empirical frequency of class $y$ in the training set, $\tau$ is a calibration hyperparameter, $[ K ]$ is the label set, $f$ denotes the neural network, and $f _ { y } ( x )$ is the $y$ -th logit output. While such methods are typically applied during inference to select the class with the highest logit and thus make a confident prediction, our focus lies in the relationship preserving property of soft labels. We obtain preliminary prediction probability for a given image:

$$
p ( y | x ; \tau ) = \frac { \exp ( f _ { y } ( x ) - \tau \log \pi _ { y } ) } { \sum _ { y ^ { \prime } \in [ K ] } \exp ( f _ { y ^ { \prime } } ( x ) - \tau \log \pi _ { y ^ { \prime } } ) } .
$$

We refer to $p ( y | x )$ as the soft label without loss of generality.

We observe that the distilled images exhibit a distribution shift relative to the original training dataset. Consequently, the distilled set can serve as a hold-out validation set to diagnose class-wise output imbalance from the model trained on the original data. To quantify this, we compute the class-wise average soft label across all distilled images as $p ( \bar { y } = i | x ; \tau ) = \mathbb { E } _ { x \sim \mathcal { D } _ { i } } [ p ( y = i \mid x ; \tau ) ]$ , where $\mathcal { D } _ { i }$ denotes the set of distilled images labeled as class $i$ . In Figure 1(c), the symbols $\bar { \mathbf { y } }$ and $\tilde { \mathbf { y } }$ correspond to $p ( \bar { y } | x ; 0 )$ and $p ( \bar { y } | x ; \tau )$ respectively. To achieve balanced confidence across all classes, we optimize the calibration strength $\tau$ such that the class-wise confidence variance is minimized. The optimal $\tau ^ { * }$ is defined as

$$
\tau ^ { * } = \underset { \tau } { \mathrm { a r g m i n } } \sqrt { \frac { 1 } { K } \sum _ { i = 0 } ^ { K - 1 } \left( p ( \bar { y } = i | x ; \tau ) - \frac { 1 } { K } \sum _ { j = 0 } ^ { K - 1 } p ( \bar { y } = j | x ; \tau ) \right) ^ { 2 } } .
$$

The soft labels are then calibrated as $p ( y | x ; \tau ^ { * } )$ and integrated into the final distilled dataset.
