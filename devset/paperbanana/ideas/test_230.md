# 3.2 Framework Overview

## Figure caption (what the figure must convey)

Figure 2: The overall framework of our SERS method. In the Semantic-Guided Pseudo-Input Generation stage, a small set of real samples produces pseudo inputs $X _ { p } ^ { i }$ . Then, the Label SelfEvolution module refines these inputs by integrating knowledge from $L L M ^ { 0 }$ and $L L M ^ { i }$ , yielding rehearsal pseudo samples $D _ { p } ^ { i } ( X _ { p } ^ { i } , Y _ { p } ^ { i } )$ . Finally, in the Rehearsal with Similarity Regularization stage, the rehearsal samples and the new training data $D ^ { i + 1 }$ are combined for fine-tuning, with regularization applied based on task similarity.

## Method section

# 3.2 Framework Overview

In this paper, we propose a continual learning framework for LLMs that combines pseudo-sample rehearsal with regularization. As shown in Figure 2, our approach consists of three main components: semantic-guided pseudo-input generation, label self-evolution, and rehearsal with similarity regularization. In the following sections, we provide a detailed explanation of each module.

# 3.3 Semantic-Guided Pseudo-Input Generation

The self-synthesis approach proposed by Huang et al. (2024) effectively addresses the limitations discussed above, but still faces key challenges: the generated pseudo samples cannot well reflect the original knowledge structure and thus provide limited support for rehearsal. Additionally, appending task instructions and labels increases the model’s comprehension burden, while the generated labels lose meaning after further refinement. To address these problems, we propose a Semantic-Guided Pseudo-Input Generation module. As shown in Figure 3, real examples are masked in two roles: as Example Template that providing structure guidance, and as Semantic Guidance that offering semantic context. Experiments in Wang et al. (2024c) indicate that models not fine-tuned on a specific task have stronger contextual understanding, so that we use $L L M ^ { 0 }$ to fill in the masks to get pseudo inputs $X _ { p } ^ { i }$ without extra generating block. Varying mask ratios and example templates enhance diversity, while removing task instructions and labels reduces cognitive load. Figure 1 shows the clustering of pseudo samples from our method, the self-synthesis approach, and real data. Our pseudo

Figure 3: Detailed illustration of the core modules. (a) Semantic-Guided Pseudo-Input Generation: A real sample and its masked version serve as an example template, while an additional masked sample provides semantic guidance. These are combined and passed through $L L M ^ { 0 }$ to generate pseudo inputs. Varying combinations and mask ratios promote diversity. (b) Label Self-Evolution: (Top) In self-questioning stage, the top- $k \%$ pseudo inputs with high domain dependence are identified as over-specialized samples. In self-evolution stage, these are relabeled by blending knowledge from $L L M ^ { 0 }$ and $L L M ^ { i }$ ; others directly use the output of $L L M ^ { i }$ as labels. (Bottom) An example shows that an over-specialized input leads to poor output from $L L M ^ { 0 }$ and an overly detailed output from $L L M ^ { i }$ . After label self-evolution, the final label becomes more acceptable, with reduced reliance on domain-specific knowledge.

samples are more similar to real ones, preserving knowledge structure while maintaining diversity.   
Examples in real-task settings are shown in Appendix A.

# 3.4 Label Self-Evolution

Considering that randomness in pseudo-input generation can lead to over-specialized instances requiring excessive expertise, rehearsing with such samples may cause large parameter shifts and disrupt existing knowledge. We therefore introduce a label self-evolution method inspired by human review. As shown at the top of Figure 3, the process consists of two stages: self-questioning and self-evolution. In self-questioning, both the base model $L L M ^ { 0 }$ and fine-tuned model $\bar { L } L M ^ { i }$ generate labels. Samples with the top- $k \%$ output differences are treated as over-specialized. In the selfevolution stage, regular samples adopt $\bar { L } L M ^ { i }$ ’s outputs as labels, while over-specialized samples are relabeled by integrating the outputs from both models using a weighted combination. The coefficient $\alpha$ adjusts the contributions of $\bar { L } L M ^ { 0 }$ and $L L M ^ { i }$ to balance general and task-specific knowledge.

As shown in the lower part of Figure 3, over-specialized inputs produce vague outputs on $L L M ^ { 0 }$ and highly specific ones on $L L M ^ { i }$ . The label self-evolution module merges these to produce acceptable labels, mitigating overfitting during rehearsal. Examples in Figure 8 illustrate the effectiveness and reliability of this process on real tasks.

# 3.5 Rehearsal with Similarity Regularization

This section explores how task similarity, reflected through task order, influences training results. After generating pseudo samples avoiding over-specialization, pseudo samples are used for rehearsal training. At the training stage of $T ^ { i + 1 }$ , the model is updated using pseudo samples of old tasks $\underset {  } { D _ { p } ^ { 1 \dots i - \bar { 1 } } }$ , $D _ { \boldsymbol { p } } ^ { i }$ and new task training data $D ^ { i + 1 }$ . Previous works (Huang et al., 2024; Zhao et al., 2024) fine-tune using LoRA (Hu et al., 2022) without adapting to task characteristics, making the results highly sensitive to task order. Since the model already contains knowledge from earlier tasks, similar new tasks should allow more knowledge transfer, whereas dissimilar ones require stronger constraints to maintain prior knowledge. To achieve this, we design a regularization loss based on task similarity, which is incorporated into the original cross-entropy loss to adjust LoRA fine-tuning:

$$
L = L _ { c e } + \lambda \cdot L _ { \mathrm { r e g } } ,
$$

where $L _ { c e }$ is the standard cross-entropy loss, $\lambda$ controls regularization strength, and $L _ { r e g }$ is the regularization term, balancing knowledge sharing and parameter stability. Specifically, we impose the regularization constraint on all training target parameters during optimization, as formulated in Equation 2:

$$
L _ { \mathrm { r e g } } = \frac { 1 } { 2 } \sum _ { i } \mathbb { E } \left[ \| \theta _ { i } \| ^ { 2 } \right] .
$$

We modulate regularization strength $\lambda$ based on task similarity $W$ and rehearsal ratio $r _ { r e p l a y }$ . When $r _ { r e p l a y }$ is low or $W$ is large, indicating limited rehearsal or low task similarity, stronger constraints are applied to stabilize knowledge retention. In contrast, higher $r _ { r e p l a y }$ or smaller $W$ suggests task alignment, allowing more relaxed regularization to facilitate knowledge transfer. This dynamic adjustment enables SERS to maintain a balance between stability and plasticity, supporting more robust continual learning. Accordingly, $\lambda$ is formally defined in Equation 3:

$$
\lambda = [ \lambda _ { \operatorname* { m i n } } + \left( \lambda _ { \operatorname* { m a x } } - \lambda _ { \operatorname* { m i n } } \right) \left( 1 - e ^ { - \frac { W } { W _ { \mathrm { t h } } } } \right) ] * \left( 1 - r _ { \mathrm { r e p l a y } } \right) ,
$$

where $\lambda _ { \operatorname* { m i n } }$ and $\lambda _ { \mathrm { m a x } }$ control the range of regularization strength, and $W _ { \mathrm { t h } }$ adjusts the curvature of the scaling function. The Wasserstein Distance (Chen et al., 2022; Liu et al., 2025), a representative of the optimal transport framework (Alvarez-Melis and Fusi, 2020), provides a metric for assessing the similarity between the distributions of two datasets, which is defined as in Equation 4:

$$
W ( P , Q ) = \operatorname* { i n f } _ { \gamma \in \Pi ( P , Q ) } \mathbb { E } _ { ( X , Y ) \sim \gamma } \left[ \| X - Y \| \right] .
$$
