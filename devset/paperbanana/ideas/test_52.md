# 3.3 Difficulty-aware data augmentation

## Figure caption (what the figure must convey)

Figure 2: Overview of the difficulty-aware data augmentation. First, we assess the difficulty of responses given the input video and question using Eq. (9). For hard samples, it augments the input prompts with the reasoning cues extracted from successful reasoning paths (Difficulty decreasement augmentation), while the easy samples are perturbed with the noise (Difficulty increasement augmentation). The scale of the guidance level or noise level is adaptively determined based on the difficulty of the current sample.

## Method section

# 3.3 Difficulty-aware data augmentation

In this section, we present a difficulty-aware data augmentation framework, which addresses the vanishing advantage problem in GRPO. This issue arises when training samples are either too easy or too difficult, leading to uniform rewards across multiple responses. As a result, the advantage values become zero, erasing the learning signal. Our augmentation strategy mitigates this issue by modulating the difficulty of inputs to increase variance in predicted rewards, thereby preserving informative gradients for effective model optimization.

Specifically, given an input sample we first generate multiple respons ${ \pmb x } = ( { \pmb v } , { \pmb q } )$ , where calcula ${ \boldsymbol { v } } , { \boldsymbol { q } }$ ine cate a video aneraged reward ely, of $\begin{array} { r } { \frac { 1 } { G } \sum _ { i = 1 } ^ { G } \mathcal { R } \left( \pmb { x } , \pmb { y } ^ { ( i ) } \right) } \end{array}$ $_ { \textbf { \em x } }$   
it with the average reward of samples in a replay buffer $\mathbb { B } ^ { W }$ consisting of samples $\scriptstyle { \pmb { x } } _ { \mathrm { r e p } }$ and their   
corresponding outputs $\left\{ \boldsymbol { y } _ { \mathrm { r e p } } ^ { ( i ) } \right\} _ { i = 1 } ^ { G }$ in batches of recent $W$ steps. Formally, the difficulty $\Delta \boldsymbol { \mathscr { R } } \left( \pmb { x } \right)$ of   
the input sample $_ { \textbf { \em x } }$ is calculated as:

$$
\Delta _ { \mathcal { R } } \left( \pmb { x } \right) = \mathbb { E } _ { \left( \pmb { x } _ { \mathrm { r e p } } , \left\{ \pmb { y } _ { \mathrm { r e p } } ^ { ( i ) } \right\} _ { i = 1 } ^ { G } \right) \in \mathbb { B } ^ { W } } \left[ \frac { 1 } { G } \sum _ { i = 1 } ^ { G } \mathcal { R } \left( \pmb { x } _ { \mathrm { r e p } } , \pmb { y } _ { \mathrm { r e p } } ^ { ( i ) } \right) \right] - \frac { 1 } { G } \sum _ { j = 1 } ^ { G } \mathcal { R } \left( \pmb { x } , \pmb { y } ^ { ( j ) } \right) .
$$

Instead of only using the sample reward $\mathcal { R } \left( \pmb { x } , \pmb { y } \right)$ , we use the average reward samples in a replay buffer as a standard value to consider the evolution of the model.

Figure 2: Overview of the difficulty-aware data augmentation. First, we assess the difficulty of responses given the input video and question using Eq. (9). For hard samples, it augments the input prompts with the reasoning cues extracted from successful reasoning paths (Difficulty decreasement augmentation), while the easy samples are perturbed with the noise (Difficulty increasement augmentation). The scale of the guidance level or noise level is adaptively determined based on the difficulty of the current sample.

Building on the difficulty metric in Eq. (9), we adaptively adjust each training sample to balance the learning signal. For samples identified as too easy (i.e., high reward and low difficulty), we increase task complexity by perturbing the input—such as masking visual frames, shuffling temporal order, or rephrasing the question—to encourage the model to attend to more informative cues. Conversely, for too difficult samples (i.e., low reward and high difficulty), we inject auxiliary reasoning hints or visual cues that simplify the temporal context, helping the model focus on core reasoning paths instead of failing due to overwhelming difficulty. This dynamic modulation leads to an appropriate difficulty distribution across training, preventing the collapse of advantage values while ensuring that each update provides a meaningful gradient signal.

Difficulty decreasement augmentation. For difficult samples $( \Delta _ { \mathcal { R } } \left( \pmb { x } \right) > 0 )$ ), we ease the difficulty of the sample by providing auxiliary reasoning cues that guide the model toward generating correct reasoning. Concretely, we first augment the input prompt $\pmb q$ with the ground-truth answer and generate multiple reasoning trajectories using the VideoLLM. Among these reasoning trajectories, we select the response ${ \bf { y } } _ { \mathrm { { g t } } }$ with the highest reward and extract a partial reasoning trace of it. This trace is then incorporated into the original prompt to form a modified prompt $\tilde { \pmb q }$ containing structured hints that guide the model’s reasoning toward the correct solution. To maintain adaptive control, the guidance level is scaled according to the sample’s difficulty magnitude. Harder samples receive stronger reasoning cues, while moderately difficult samples are given lighter guidance. By adaptively providing the guidance given the challenging inputs, this augmentation mitigates vanishing gradients in difficult cases and facilitates more stable convergence through progressively refined reasoning.

Difficulty increasement augmentation. Conversely, for easy samples $( \Delta _ { \mathcal { R } } \left( \pmb { x } \right) < 0 )$ , we employ a difficulty-increasing augmentation to enhance task complexity and encourage the model to explore more diverse reasoning trajectories. we perturb the visual input $\pmb { v }$ to make a harder input $\tilde { v }$ by introducing frame-level Gaussian noise, thereby slightly degrading perceptual fidelity while preserving overall semantic structure. The intensity of the noise is proportionally scaled by the difficulty magnitude, ensuring that easier samples receive stronger perturbations and moderately easy samples remain stable. This adaptive corruption expands the diversity of generated reasoning trajectories. By inducing distributed rewards, the augmentation ensures that even trivial samples provide informative gradients, avoiding zero learning signals throughout the optimization process.

Table 1: Performance on SEED-Bench-R1 validation split and LongVideoBench. In-Dist. means in-distribution dataset.   
![](images/1698da8dd0795a76db994d3a71a51bfce6cc43618810e503acd9e2d6fd2ab9df.jpg)
