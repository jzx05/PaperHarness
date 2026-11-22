# 3 Method

## Figure caption (what the figure must convey)

Figure 3: HoliGS Pipeline. Left—Warping network initialization: We jointly optimize poses, articulation, soft deformation, and in a neural SDF proxy to obtain a fast converging deformation field that provides a strong starting point for Gaussian splatting. Right—after initialization, the objective is switched to dynamic Gaussian splatting, and the deformed foreground is composited with the static background to yield the final 4D scene.

## Method section

# 3 Method

In this section, we introduce HoliGS, a hierarchical 4D representation that models dynamic scenes as the union of a static background and time-varying deformable objects. Our framework leverages Gaussian Splatting to represent both the static and dynamic components and employs a series of invertible warping operations to capture articulated and non-rigid deformations. The final scene at time $t$ is given by ${ \mathcal { S } } ( t ) { = } { \mathcal { G } } ( t ) \cup { \mathcal { H } }$ , where $\mathcal { H }$ is the set of static background Gaussians and $\mathcal { G } ( t )$ contains the dynamic, time-varying Gaussians splitting articulated foreground objects.

# 3.1 Hierarchical Dynamic Warping

To robustly model motion ranging from whole-body translations to fabric flutter, we use a two-stage warping strategy. At a glance, large articulated displacements are first explained by a skeleton-driven transform, after which a soft, flow-based deformation field refines any residual non-rigid detail. All derivations and exact matrix expressions are deferred to the supplementary material.

Figure 3: HoliGS Pipeline. Left—Warping network initialization: We jointly optimize poses, articulation, soft deformation, and in a neural SDF proxy to obtain a fast converging deformation field that provides a strong starting point for Gaussian splitting. Right—after initialization, the objective is switched to dynamic Gaussian splatting, and the deformed foreground is composited with the static background to yield the final 4D scene.

Global movements. Every video frame is aligned to the camera via two rigid SE(3) transforms: the background-to-camera map $G _ { b }$ and the object-root-to-camera map $G _ { o }$ . Both transforms are regressed by lightweight Fourier MLPs that output six twist parameters per frame, giving us frame-specific poses without needing an external tracker.

Skeleton-driven warping. The core articulated motion is handled by a bone hierarchy with $B$ bones. Each bone $b$ has a static reference pose $\left( c _ { b } ^ { * } , V _ { b } ^ { * } , \Lambda _ { b } ^ { * } \right)$ encoding center, rotation, and scale, respectively. At time $t$ , a learned twist vector $\hat { \eta } _ { b } ( t ) \in \mathrm { S E } ( 3 )$ is exponentiated to produce the bone pose $J _ { b } ( t )$ . We measure how much a 3-D point $P _ { k } ^ { * }$ belongs to each bone by a Mahalanobis distance in the bone’s scaled–rotated frame; a softmax over these distances yields skinning weights $w ( t )$ . Dual-quaternion blend skinning (DQB) [77] fuses the individual bone transforms into a single SE(3) map $J ( t )$ , which is then applied to every Gaussian center, rotation, and scale. Conceptually, this step captures all “rigid-but-articulated” effects such as limbs, torsos, or tails.

Soft deformation field. After skeletal warping, many objects still exhibit subtle surface changes—loose clothing, hair swaying, muscle bulges—that cannot be explained by rigid bones. We address this with a soft deformation field $S ( \cdot , \omega _ { d } )$ implemented as an invertible RealNVP flow [78]. Given a canonical point $X$ and a per-frame latent code $\omega _ { d }$ , the field outputs a refined position $X ^ { \prime } = S ( X , \omega _ { d } )$ . Invertibility guarantees that $S ^ { - 1 }$ exists; we therefore impose a 3-D cycle-consistency loss: $\mathcal { L } _ { \mathrm { c y c } } = \| S ^ { - 1 } ( S ( X , \omega _ { d } ) , \mathbf { \bar { \omega } } _ { d } ) - X \| _ { 2 } ^ { 2 }$ , which forces the forward and reverse mappings to cancel out and stabilizes training. Because the flow operates in a fixed canonical space, it never has to chase a moving target, allowing it to converge quickly even when the deformations are highly nonlinear.

Why hierarchy matters. Articulated bones give the model an inductive bias toward plausible largescale motion, while the soft field soaks up the remaining fine detail. Each module solves a simpler task and therefore converges faster than a single, monolithic deformation network. Empirically, the skeletal stage explains $\approx 9 0 \%$ of visible motion energy, leaving only low-amplitude corrections to the RealNVP field. Full mathematical details—the Lie-algebra twist representation, the exact Mahalanobis weighting, and the DQB formulation—are provided in the supplementary materials.

Combined warping pipeline. Integrating the above components, a point $X ^ { * }$ in canonical space is warped to its dynamic position at time $t$ according to:

$$
X ^ { t } = { G _ { \mathrm { o } } ^ { t } } ^ { - 1 } \cdot { J ^ { t } } ^ { - 1 } \cdot S ^ { - 1 } \Big ( X ^ { * } , \omega _ { d } ^ { t } \Big ) .
$$

Inspired by Omnimotion [79], HoliGS also enables a forward warp

$$
X ^ { * } ~ = ~ S \cdot J ^ { t } \cdot G _ { \mathrm { o } } ^ { t } \Big ( X ^ { t } , \omega _ { d } ^ { t } \Big ) .
$$

This unified warping function seamlessly integrates global, skeletal articulation, and fine-scale deformations, enabling our framework to render high-quality 4D scenes with complex dynamics.

# 3.2 Deformation Network Initialization

For our dynamic scene representation, we establish initial transformation parameters by pre-training a neural SDF that warps sampled points on camera rays from the static state to the warped states, similar to [68]. We apply Posenet [80] to obtain the rigid-body transformations $T ^ { d }$ and time-dependent skeletons for each deformable object in the scene. This network provides robust pose estimates even under challenging viewing conditions. Concurrently, we initialize the background component transformations $T ^ { s }$ using camera pose information extracted from the capture device’s motion sensors. This hybrid initialization strategy ensures stable convergence during subsequent optimization stages while accommodating both foreground dynamic objects and static background elements within our unified representation. Then, we initialize the foreground Gaussian point cloud from the pre-trained neural SDF by sampling points on its surface, with objective function:

$$
{ \mathcal { L } } = \underbrace { { \mathcal { L } } _ { \mathrm { { p h o t o } } } } _ { \mathrm { \ p h o t o m e t r i c } } + \underbrace { \lambda _ { \mathrm { d e p t h } } { \mathcal { L } } _ { \mathrm { d e p t h } } + \lambda _ { \mathrm { S D F } } { \mathcal { L } } _ { \mathrm { S D F } } } _ { \mathrm { \ g o m e t r i c } } + \underbrace { \lambda _ { \mathrm { { f l o w } } } { \mathcal { L } } _ { \mathrm { { f l o w } } } + \lambda _ { \mathrm { c y c l e } } { \mathcal { L } } _ { \mathrm { c y c l e } } } _ { \mathrm { \ c o n s i s t e n c y } } + \underbrace { { \mathcal { L } } _ { \mathrm { s e g } } } _ { \mathrm { \ s u p e r s i o n } } .
$$

Here, the photometric loss $\mathcal { L } _ { \mathrm { p h o t o } }$ enforces appearance consistency. For geometry constraints: the depth term $\begin{array} { r } { \mathcal { L } _ { \mathrm { d e p t h } } { = { \sum _ { p ^ { t } } } \| D ( p ^ { t } ) - { \hat { D } } ( p ^ { t } ) \| _ { 2 } ^ { 2 } } } \end{array}$ aligns our predicted depth $\hat { D }$ with an off-theshelf monocular depth estimator $D$ [81], promoting correct scene scale, and the SDF term $\begin{array} { r } { \mathcal { L } _ { \mathrm { S D F } } { = } \sum _ { \boldsymbol { X } _ { i } ^ { t } } ( \| \nabla _ { X _ { i } ^ { t } } \mathbf { \hat { \Phi } } _ { \mathrm { S D F } } ( X _ { i } ^ { t } ) \| _ { 2 } { - } 1 ) ^ { 2 } } \end{array}$ enforces the signed distance field $\Phi _ { \mathrm { S D F } }$ to behave like a true distance function by constraining its gradient norm to one. Motion consistency is imposed by flow loss $\begin{array} { r } { \mathcal { L } _ { \mathrm { f l o w } } = \sum _ { p ^ { t } } \| V ( p ^ { t } ) - \hat { V } ( p ^ { t } ) \| _ { 2 } ^ { 2 } } \end{array}$ and cycle loss where

$$
\mathcal { L } _ { \mathrm { c y c l e } } { = } \sum _ { i , j } \lambda _ { j } \beta _ { i , j } \| \mathcal { F } _ { \mathrm { f w d } , j } ^ { t ^ { \prime } } ( \mathcal { F } _ { \mathrm { b w d } , j } ^ { t } ( X _ { i } ^ { t } ) ) - X _ { i } ^ { t } \| _ { 2 } ^ { 2 }
$$

weighted by importance factors $\lambda _ { j }$ and $\beta _ { i , j }$ , aligning RAFT optical flow [82] and satisfying forward–backward cycle consistency. Finally, segmentation supervision is given by $\begin{array} { r } { \dot { \mathcal { L } } _ { \mathrm { s e g } } = \sum _ { p ^ { t } } \| M _ { \mathrm { p r e d } } ( p ^ { t } ) - M _ { \mathrm { g t } } ( p ^ { t } ) \| _ { 2 } ^ { 2 } } \end{array}$ , with $M _ { \mathrm { { g t } } }$ obtained from SAM [83]. $\boldsymbol { p } ^ { \bar { t } } \in \mathbb { R } ^ { 2 }$ represents pixel coordinates at time $t$ , $X _ { i } ^ { t } \in \mathbb { R } ^ { 3 }$ denotes the $i$ -th sample point in world space corresponding to $X _ { i } ^ { t } \in \mathbb { R } ^ { 3 }$ in camera space. Weights $\{ \lambda _ { \mathrm { d e p t h } } , \lambda _ { \mathrm { S D F } } , \lambda _ { \mathrm { f l o w } } , \lambda _ { \mathrm { c y c l e } } \}$ are tuned to balance these complementary constraints.

# 3.3 Deformable Gaussian Splatting Optimization Objectives

Our composition matrices $ { T _ { t } } ^ { i }$ Gaussian Splatting representation inc, and bidirectional deformation fields $F _ { \mathrm { f o r w a r d } } ^ { \bar { i } }$ es a $N$ $F _ { \mathrm { b a c k w a r d } } ^ { i }$ ements, global transforma-. The optimization process integrates multiple objectives to ensure high-quality reconstruction and temporal consistency:

$$
\mathcal { L } = \mathcal { L } _ { \mathrm { p h o t o } } + \mathcal { L } _ { \mathrm { d e p t h } } + \mathcal { L } _ { \mathrm { s e g } } + \mathcal { L } _ { \mathrm { n o r m a l } } .
$$

Besides the loss terms we explained in initialization, $\mathcal { L } _ { \mathrm { p h o t o } } , \mathcal { L } _ { \mathrm { d e p t h } }$ , and $\mathcal { L } _ { \mathrm { s e g } }$ , we incorporate additional normal supervision to align the estimated entire scene surface normals with observed ones ${ \mathcal { L } } _ { \mathrm { n o r m a l } } =$ $\begin{array} { r l } { \sum _ { p ^ { t } } \| N ( p ^ { t } ) - \hat { N } ( p ^ { t } ) \| ^ { 2 } } \end{array}$ . This comprehensive optimization framework ensures geometric accuracy, appearance fidelity, and temporal consistency in our dynamic scene representation.

# 3.4 Embodied View Synthesis

To effectively perform EVS, HoliGS transforms dynamic 3D Gaussian primitives into consistent, egocentric viewpoints that naturally follow the motion of articulated objects, such as humans and animals. Specifically, for each Gaussian primitive, we apply a forward warping function $W _ { t  j } :$ $X ^ { * }  X _ { t }$ , which maps points from a canonical space $X ^ { * }$ to the deformed configuration at time $t$ . This deformation accounts explicitly for non-rigid articulated transformations, ensuring accurate representation of complex motions such as limb articulations or interactions among multiple entities.

Subsequently, to achieve embodied viewpoints, we employ a rigid-body transformation $G _ { t } ^ { 0 }$ , positioning the virtual egocentric camera within the world coordinate system. It aligns the viewer’s perspective with the foreground, enabling realistic rendering of scenarios such as first-person views or third-person perspectives following actors in motion (illustrated in Figure 4).

Figure 4: Foreground Embodied Trajectory. For two challenging sequences, HumanCat and HumanDog, we show: (i) the joint bird’s-eye-view (BEV) trajectory of a foreground actor, (ii) the articulated animal trajectory, (iii) the articulated human trajectory, and (iv) both objects’ embodied camera pose. Our method recovers smooth, collision-free paths that faithfully follow each actor while remaining mutually consistent, enabling stable first-person or over-the-shoulder replays for complex multi-agent interactions.

By integrating the deformation network, our method reliably synthesizes novel embodied viewpoints that remain coherent across complex motions. Our unified Gaussian-based deformation and viewpoint adjustment strategy significantly simplifies optimization and achieves near real-time performance. This enables practical usage in interactive AR/VR applications, immersive gaming experiences, and robotics, where rapid viewpoint changes and accurate motion tracking are essential.
