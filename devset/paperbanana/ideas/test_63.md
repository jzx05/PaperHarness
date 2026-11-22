# 4 Methodology

## Figure caption (what the figure must convey)

Figure 2: Overview of our proposed framework. (a) Training framework: We generate adversarial perturbations of the empirical human distribution and optimize the hybrid loss. (b) Motivation: Illustrates the relationship between the empirical, perturbed, and true underlying distributions. Robust alignment mitigates the deviation problem in the empirical human distribution.

## Method section

# 4 Methodology

# 4.1 Overview

To overcome the limitations of single-point judgments and better reflect the inherent diversity and uncertainty in human evaluations, we propose a novel training framework that explicitly aligns model-generated probability distributions with real-world human evaluation distributions. Given an input, we extract logits corresponding to the judgment token to obtain the predicted distribution. Our training involves two main steps, as demonstrated in Figure 2(a). First of all, we generate a worst-case perturbation around the empirical distribution to enhance robustness. Then, we compute the hybrid loss between the model prediction and the perturbed distribution, and update the model parameters accordingly. This approach mitigates the inherent limitation of empirical human distributions, which serve only as imperfect estimates of the true underlying distributions, as illustrated in Figure 2(b). By aligning model predictions with all plausible distributions within the perturbation set, our method promotes more robust and faithful distributional alignment.

# 4.2 Human Distribution Alignment via Hybrid Loss

To achieve effective alignment between the model’s output distribution and the human judgment distribution, we propose a hybrid loss function. This loss function combines KL divergence for distribution alignment with an auxiliary cross-entropy objective for training stability. First, to explicitly encourage distributional alignment, we introduce the KL divergence loss:

$$
\mathcal { L } _ { \mathrm { K L } } ( \theta ) = \frac { 1 } { | D | } \sum _ { x \in D } D _ { \mathrm { K L } } \left( \mathbf { p } ( x ) \parallel \mathbf { q } _ { \theta } ( x ) \right) ,
$$

where $D _ { \mathrm { K L } } ( \cdot \parallel \cdot )$ denotes the KL divergence. This objective promotes a fine-grained alignment between the model’s predicted distribution and the human evaluation distribution. Second, to improve training stability and guide learning with more direct supervision, we also include the cross-entropy loss as an auxiliary regularizer:

$$
\mathcal { L } _ { \mathrm { C E } } ( \theta ) = \frac { 1 } { | D | } \sum _ { x \in D } \mathrm { C E } ( \mathbf { q } _ { \theta } ( x ) , \mathbf { r } ( x ) ) ,
$$

where $\mathbf { r } ( x )$ is the reference label for sample $x$ , determined by majority-vote among the human annotators. This hybrid design mirrors the philosophy of knowledge distillation [37], where student models are trained using both soft targets (through KL divergence from a teacher model) and hard labels (via cross-entropy with ground truth). This approach leverages the rich informational content provided by the teacher’s outputs and the direct guidance of true labels, improving both learning fidelity and convergence stability. Embracing this principle, our hybrid loss function blends these two objectives via a weighting factor $\alpha \in [ 0 , 1 ]$ :

$$
{ \mathcal { L } } _ { \mathrm { H y b r i d } } ( \theta ) = \alpha \cdot { \mathcal { L } } _ { \mathrm { K L } } ( \theta ) + ( 1 - \alpha ) \cdot { \mathcal { L } } _ { \mathrm { C E } } ( \theta ) .
$$

This hybrid approach ensures stable training using cross-entropy while also achieving nuanced distributional alignment through KL divergence. As a result, it effectively captures both consensus and diversity in human annotations.

# 4.3 Robust Alignment via Adversarial Training

In practice, due to the limited number of human annotations, we only have empirical approximations of the human judgment distribution, as illustrated in Figure 2(b). Directly aligning the model output $\mathbf { q } _ { \theta } ( x )$ with these empirical approximations $\mathbf { p } ( x )$ results in the model overfitting to sampling noise or artifacts, reducing the robustness of alignment with the true underlying distribution.

To address this challenge, we introduce adversarial training into our distribution alignment framework. Specifically, we define a perturbation set $\mathcal { E }$ around the empirical annotation distribution $\mathbf { p } ( x )$ and identify the worst-case perturbed distribution $\mathbf { p } ^ { \prime } ( x )$ within this set. Aligning our model with this worstcase distribution ensures robustness against any plausible perturbation within $\mathcal { E }$ , thereby improving alignment with the human judgment distribution. This transformation converts our objective into a min-max optimization problem as follows:

$$
\theta ^ { * } = \arg \operatorname* { m i n } _ { \theta } \operatorname* { m a x } _ { \mathbf { p } ^ { \prime } ( x ) \in \mathcal { E } } \left[ \alpha \cdot D _ { \mathrm { K L } } ( \mathbf { p } ^ { \prime } ( x ) \parallel \mathbf { q } _ { \theta } ( x ) ) + ( 1 - \alpha ) \cdot \mathrm { C E } ( \mathbf { q } _ { \theta } ( x ) , \mathbf { r } ( x ) ) \right] .
$$

This min-max formulation is structurally similar to adversarial training methods like TRADES [38]. However, the two frameworks are conceptually distinct in several key aspects. TRADES perturbs model inputs for attack robustness, with the KL term serving as an auxiliary regularizer for output smoothness. In contrast, we perturb the target label distribution, making KL divergence the primary objective for achieving a more robust and faithful alignment with human judgments.

This adversarial training process consists of two alternating steps:

1. Adversarial Distribution Generation: For a fixed model parameter $\theta$ and each sample $x$ in the batch, find the worst-case distribution $\mathbf { p } ^ { \prime } ( x )$ within the perturbation set $\mathcal { E }$ that maximizes the loss. 2. Model Update: Update model parameters $\theta$ to minimize the adversarially perturbed loss.

Through this adversarial training procedure, we explicitly model the worst-case scenarios of the true underlying human judgment distribution, thereby ensuring robust and stable alignment. By accounting for potential annotation noise and sampling artifacts, the model becomes less sensitive to empirical inaccuracies, thus enhancing its generalization performance and practical applicability.

# 4.4 Implementing Adversarial Training via Projected Gradient Descent

To solve the inner maximization equation in Equation (7), we adopt Projected Gradient Descent (PGD) to iteratively search for the worst-case perturbation within a constrained space.. Specifically, we seek an adversarial distribution $\mathbf { p } ^ { \prime } ( x )$ that maximizes the KL divergence from the model prediction $\mathbf { q } _ { \theta } ( x )$ , while remaining close to the original human distribution $\mathbf { p } ( x )$ and preserving the properties of a valid probability distribution.

th, wnd $\mathcal { E }$ f two is the  origin nvex sets as -dimensionahuman distri $\mathcal { E } = \Delta ^ { C } \cap$ $B _ { \epsilon ^ { * } } ( \mathbf { p } ( x ) )$ $\Delta ^ { C } \stackrel { - } { = } \{ \mathbf { p } ^ { \prime } \in \mathbb { R } ^ { C } \ | \ \sum _ { i = 1 } ^ { C } p _ { i } ^ { \prime } = 1 , \ p _ { i } ^ { \prime } \geq 0 \}$ $C$ $B _ { \epsilon ^ { * } } ( \mathbf { p } ( x ) )$ $\ell _ { 2 }$ $\epsilon ^ { * }$ $\mathbf { p } ( x )$ Based on the feasible perturbation set, we design the optimization procedure as follows. First of all, we initialize the unperturbed distribution as $\mathbf { p } ^ { ( 0 ) } = \mathbf { p } ( x )$ . Then, we conduct the gradient ascent by updating the current iterate in the direction of the gradient of the KL divergence as:

$$
\mathbf { y } ^ { ( t + 1 ) } = \mathbf { p } ^ { ( t ) } + \eta \cdot \nabla _ { \mathbf { p } ^ { ( t ) } } \left[ D _ { \mathrm { K L } } ( \mathbf { p } ^ { ( t ) } \parallel \mathbf { q } _ { \theta } ( x ) ) \right] ,
$$

where $\eta$ denotes the step size controlling the gradient ascent magnitude. After that, we project the updated distribution back onto the feasible set $\mathcal { E }$ with the equation:

$$
\mathbf { p } ^ { ( t + 1 ) } = \Pi _ { \mathcal { E } } ( \mathbf { y } ^ { ( t + 1 ) } ) = \arg \operatorname* { m i n } _ { \mathbf { p } ^ { \prime } \in \mathcal { E } } \| \mathbf { p } ^ { \prime } - \mathbf { y } ^ { ( t + 1 ) } \| _ { 2 } ^ { 2 } .
$$

This projection step is a convex Quadratically Constrained Quadratic Program (QCQP) [39], as it minimizes a convex quadratic objective over the intersection of two convex sets: the simplex and the $\ell _ { 2 }$ ball. Notably, the intersection $\mathcal { E }$ is guaranteed to be non-empty since the original distribution $\mathbf { p } ( x ) \in \mathcal { E }$ by definition. Consequently, this projection problem is well-posed and can be efficiently solved using off-the-shelf convex optimization solvers such as CVXPY [40].
