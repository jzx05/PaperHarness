# 4 Approaches for Incorporating Symmetry in Diffusion Policy

## Figure caption (what the figure must convey)

Figure 2: The difference comparing our method (middle) with the original Diffusion Policy (left) and the Equivariant Diffusion Policy (right). We use only an eye-in-hand image as the input, and use an equivariant encoder to acquire symmetry-aware features from the input image. In policy denoising, the noisy action and the noise-free action output are both in the gripper frame. Other components remain identical to the original Diffusion Policy. Compared with Equivariant Diffusion Policy (right), our approach is significantly simpler while maintaining a comparable experimental performance.

## Method section

# 4 Approaches for Incorporating Symmetry in Diffusion Policy

In this section, we introduce three practical approaches for incorporating symmetry into diffusion policies without requiring complex end-to-end equivariant architecture design. First, we examine how invariant action and perception representations naturally induce symmetric properties. Second, we explore integrating equivariant vision encoders that extract symmetry-aware features while maintaining standard diffusion heads. Finally, we present how to leverage pre-trained vision encoders in an equivariant way through Frame Averaging [48]. Together, these approaches offer a spectrum of options for balancing symmetry benefits with implementation simplicity. As shown in Figure 2, our proposed approach (middle) requires minimal architectural change compared with the original Diffusion Policy [5] (left), and is much simpler than the fully equivariant model [60] (right).

# 4.1 Representing Actions as Absolute, Relative, and Delta Trajectory

Choosing the right representation for actions and observations is crucial for sample-efficient policy learning in robotic manipulation. When a robotic task and environment exhibit rigid-body symmetries, incorporating an equivariant or invariant representation can significantly enhance generalization to unseen object configurations and poses. In this section, we explore three natural trajectory action representations: absolute, relative, and delta trajectories, highlighting their symmetry properties under global SE(3) transformations. Notice that although relative trajectories were introduced by Chi et al. [7], their symmetric advantages have not yet been explored.

Definition 1 (Absolute Trajectory Action). An absolute trajectory action specifies future gripper poses directly in the world frame as

$$
a = \{ A _ { t } , A _ { t + 1 } , \ldots , A _ { t + n - 1 } \} ,
$$

where each $A _ { t + i } \in \mathrm { S E } ( 3 )$ is the desired pose at time $t + i$ .

Definition 2 (Relative Trajectory Action). Let $T _ { t } \in \mathrm { S E } ( 3 )$ be the current gripper pose in the world frame. $A$ relative trajectory action is a sequence

$$
a ^ { r } = \bigl \{ A _ { t } ^ { r } , A _ { t + 1 } ^ { r } , \ldots , A _ { t + n - 1 } ^ { r } \bigr \} ,
$$

where each $A _ { t + i } ^ { r } \in \mathrm { S E } ( 3 )$ specifies the gripper’s pose relative to its initial frame at time $t$ . The corresponding absolute poses are recovered via

$$
A _ { t + i } = T _ { t } A _ { t + i } ^ { r } , \qquad i = 0 , \dots , n - 1 .
$$

Definition 3 (Delta Trajectory Action). A delta trajectory action is a sequence of incremental transforms expressed in a moving local frame:

$$
a ^ { d } = \bigl \{ A _ { t } ^ { d } , A _ { t + 1 } ^ { d } , \ldots , A _ { t + n - 1 } ^ { d } \bigr \} ,
$$

where $A _ { t + i } ^ { d } \in S E ( 3 )$ represents the incremental motion at time step $t + i$ expressed relative to the gripper’s frame at the previous time step $t + i - 1$ . The absolute poses are reconstructed as:

$$
A _ { t + i } = T _ { t } \Bigl ( \prod _ { j = 0 } ^ { i - 1 } A _ { t + j } ^ { d } \Bigr ) , \qquad i = 0 , \ldots , n - 1 .
$$

We now formalize the transformation properties of these action representations (see Appendix A for the proof):

Proposition 1 (Equivariance and Invariance under SE(3)). Consider a global transformation $g \in$ SE(3) applied to the world coordinate frame, which transforms the current gripper pose as $T _ { t } \mapsto g T _ { t }$ . Under this transformation:

1. The absolute trajectory action transforms equivariantly, i.e., $g \cdot a \ = \ \{ g A _ { t } , g A _ { t + 1 } , . . . \}$

2. The relative trajectory action is invariant, i.e., $g \cdot a ^ { r } = a ^ { r }$ .

3. The delta trajectory action is invariant, i.e., $\boldsymbol { g } \cdot \boldsymbol { a } ^ { d } = \boldsymbol { a } ^ { d }$ .

# 4.2 SE(3)-Invariant Policy Learning

A key advantage of using relative or delta trajectory action representations is that, if the policy being modeled is equivariant, i.e., $\pi ( g o ) =$ $g \pi ( o )$ , the learned function $\bar { \pi } : o \mapsto a ^ { r }$ or $\bar { \pi } :$ $o \mapsto a ^ { d }$ becomes invariant, i.e., $\bar { \pi } ( g o ) = \bar { \pi } ( o )$ . This makes the underlying denoising network $\epsilon _ { \theta }$ also invariant, significantly reducing the function space and potentially easing the training.

Moreover, when the relative or delta trajectory is combined with eye-in-hand perception, it naturally yields an $\operatorname { S E } ( 3 )$ -invariant canonicalization. Specifically, consider an agent equipped with a gripper-mounted camera, which captures an eyein-hand image $I _ { t }$ . When an arbitrary transformation $g \in \mathrm { S E } ( 3 )$ is applied to the world, the visual input from the eye-in-hand camera remains unchanged since the relative position and orientation between the camera and the world do not vary. For the input observation $o _ { t } = ( I _ { t } , T _ { t } , w _ { t } )$ consisting of the invariant image $I _ { t }$ , a gripper pose $T _ { t }$ , and gripper open-width $w _ { t }$ , applying the transformation $g$ to the world frame affects only the gripper pose $T _ { t }$ ,

Figure 3: The invariant property of an eye-inhand perception and action representation in policy learning. Top: an SE(3) transform applied to the world, the action should transform accordingly. Bottom: for the policy, both the input eye-in-hand image and the output relative trajectory (in the gripper frame) remain invariant.

$$
g \cdot o _ { t } = ( I _ { t } , g T _ { t } , w _ { t } ) .
$$

Let us first assume that the policy does not depend on the gripper pose $T _ { t }$ , then the policy $\pi \colon o \mapsto a$ is SE(3)-equivariant when using eye-in-hand perception and relative or delta action:

Proposition 2. Let ${ \bar { \pi } } : o \mapsto a ^ { r }$ or $\bar { \pi } : o \mapsto a ^ { d }$ be a function mapping from the observation o to the relative trajectory $a ^ { r }$ or the delta trajectory $a ^ { d }$ . Assume an eye-in-hand observation is used where Equation 4 is satisfied and $\bar { \pi }$ does not depend on $T _ { t }$ . If the policy $\pi : o \mapsto a$ reconstructs the absolute trajectory a using Equation 2 or 3, then $\pi$ is $\operatorname { S E } ( 3 )$ -equivariant, i.e., $\pi ( g o ) = g \pi ( o )$ .

See Appendix B for the proof. This equivariance property implies that once a policy is learned, it automatically generalizes across different poses in space without additional training data, thus enhancing sample efficiency and robustness. As shown in Figure 3, when an SE(3) transformation is applied to the world, both the perception and action remain invariant.

In practice, the assumption that $\bar { \pi }$ does not depend on $T _ { t }$ will not perfectly hold because the changing $T _ { t }$ will affect the network prediction, thus we will only have an approximate invariance property. Since $T _ { t }$ provides important information to the policy despite breaking the symmetry, we choose not to explicitly constrain the policy to be invariant to $T _ { t }$ . Still, our experiments demonstrate significant performance improvements when employing this approximate invariant property.

# 4.3 Equivariant Vision Encoders

While the invariant representations described in Section 4.2 theoretically achieve SE(3)-equivariant policy learning, we experimentally found that they do not fully match the performance of end-to-end equivariant policies [60]. This is because equivariant neural networks not only guarantee global symmetric transformations, but more importantly, they extract richer local features that can capture the underlying symmetries of the problem domain. Instead of falling back to a network architecture that is end-to-end equivariant, we propose a novel approach that incorporates an equivariant vision encoder to extract symmetry-aware features while preserving a standard non-equivariant diffusion backbone. This approach would preserve the benefits of symmetric feature extraction without the complexity of a full equivariant model.

Specifically, we can replace the standard CNN vision encoder in a Diffusion Policy with an equivariant CNN that operates on the group $C _ { u } \subset \mathrm { S O } ( 2 )$ . This encoder maps the input eye-in-hand image to a feature vector that transforms according to the regular representation of $C _ { u }$ , providing a richer representation to the diffusion head with explicit information about how features transform under rotations, significantly enhancing learning.

# 4.3.1 Incorporating Pretrained Vision Encoders with Frame Averaging

Although there exists a wide variety of equivariant neural network architectures [8, 62, 4], they typically require defining each layer to be equivariant by constraining the weights with specialized kernels [10]. This usually implies that the network is built specifically for a task and is trained from scratch. However, modern computer vision has seen tremendous progress through large-scale pretrained models, which provide powerful general-purpose representations. To bridge the gap between equivariance and pre-training, we employ Frame Averaging [48] for turning an arbitrary function $\Phi : X  Y$ into a $G$ -equivariant network by averaging over a Frame ${ \mathcal { F } } : { \dot { X _ { } } }  2 ^ { G } \setminus \{ \varnothing \bar { \} }$ that satisfies equivariance as a set $\mathcal { F } ( g x ) = \mathcal { F } ( x )$ :

$$
\Psi ( x ) = \frac { 1 } { | \mathcal { F } ( x ) | } \sum _ { g \in \mathcal { F } ( x ) } \rho _ { y } ( g ) \Phi ( \rho _ { x } ( g ) ^ { - 1 } x ) ,
$$

where $\Psi : X \to Y$ will have the equivariant property $\Psi ( \rho _ { x } ( g ) x ) = \rho _ { y } ( g ) \Psi ( x )$ . For a finite group $G$ , one can set the frame to be the whole group $\mathcal { F } ( x ) = G$ , and Equation 5 becomes symmetrization:

$$
\Psi ( x ) = \frac { 1 } { | G | } \sum _ { g \in G } \rho _ { y } ( g ) \Phi ( \rho _ { x } ( g ) ^ { - 1 } x ) .
$$

When using a pretrained encoder with Frame Averaging, we obtain the benefits of both powerful pretrained representations and explicit rotational equivariance, allowing us to leverage state-of-the-art vision backbones without sacrificing symmetry properties.
