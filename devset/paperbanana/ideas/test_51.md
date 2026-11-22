# 3.4 DeepKD Framework

## Figure caption (what the figure must convey)

Figure 4: Detailed architecture of our DeepKD framework. Input images flow through teacher and student networks, producing target (yellow) and non-target (green) logits. The framework uses three independent gradient paths (task-oriented, target-class, and non-target-class) with separate momentum buffers. Dynamic Top-k Mask filters low-confidence non-target logits (gray cells).

## Method section

# 3.4 DeepKD Framework

Figure 4: Detailed architecture of our DeepKD framework. Input images flow through teacher and student networks, producing target (yellow) and non-target (green) logits. The framework uses three independent gradient paths (task-oriented, target-class, and non-target-class) with separate momentum buffers. Dynamic Top-k Mask filters low-confidence non-target logits (gray cells).

Building upon theoretical analysis of GSNR, we propose DeepKD, a comprehensive framework that introduces deeply decoupled optimization with adaptive denoising for knowledge distillation. As illustrated in Figure 4, DeepKD decomposes the knowledge transfer process into three parallel gradient flows: task-oriented gradient (TOG), target-class gradient (TCG), and non-target-class gradient (NCG). Each gradient flow is managed independently with its own momentum buffer and optimized based on their distinct GSNR properties. This decoupled architecture enables more effective knowledge transfer by allowing each component to be optimized independently. The complete loss function of DeepKD (see Algorithm 1 in the Appendix for detailed implementation):

$$
\begin{array} { r } { \mathcal { L } _ { D e e p K D } = \alpha \mathcal { L } _ { C E } ( { \bf p } ^ { S } , { \bf y } ) + \tau ^ { 2 } ( \beta _ { 1 } \mathcal { L } _ { T C K D } ( b p ( p _ { t } ^ { T } ) , b p ( p _ { t } ^ { S } ) ) + \beta _ { 2 } \mathcal { L } _ { D T M } ) } \end{array}
$$

where $\mathcal { L } _ { C E }$ represents the standard cross-entropy loss, $\alpha$ and $\beta _ { i }$ are fixed coefficients that balance the contribution of each loss component, $\mathcal { L } _ { T C K D }$ is the target class loss, and $\mathcal { L } _ { D T M }$ is the dynamic top- $\mathbf { \nabla } _ { \mathbf { k } }$ masking loss of the non-target classes. This formulation enables the framework to effectively combine task-specific learning with knowledge distillation while maintaining computational efficiency.
