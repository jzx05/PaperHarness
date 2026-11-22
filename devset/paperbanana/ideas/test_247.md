# 4 Method

## Figure caption (what the figure must convey)

Figure 1: Simplified visual illustration of the proposed SplitFlow. Purple, Blue, Orange line indicates independent sub-target flow. The aggregation is done on a certain timestep. After the aggregation, we use a single, unified flow. The notation in this figure follows the paper.

## Method section

# 4 Method

Long target prompts often contain multiple attributes and complex semantics, resulting in a large semantic gap between the source and target in the latent space. This gap makes direct editing challenging, as entangled gradients can degrade edit quality. Providing simultaneous guidance for all attributes may lead to conflicting flows, which can cause semantic drift or even failure in the editing process. To address this challenge, we propose SplitFlow, an editing framework that progressively approximates the target latent through flow decomposition (Sec. 4.1) followed by flow composition (Sec. 4.2). Specifically, we first decompose the semantic complexity of the target prompt into a set of sub-target prompts and compute an independent flow for each, enabling latent directional components to be isolated and manipulated separately. These sub-flows are then aggregated into a unified flow that semantically aligns with the original target prompt. The editing process proceeds along this unified trajectory, resulting in more stable, diverse edits.

# 4.1 Progressive Target Approximation with Flow Decomposition

In image editing tasks, the semantic gap between a source prompt $\varphi ^ { s r c }$ and a target prompt $\varphi ^ { t g t }$ is often complex and high-dimensional. Direct transformation from source to target may lead to unstable or imprecise editing results. To address this, we propose to decompose the overall semantic transition into a sequence of intermediate sub-target prompts $\{ \varphi ^ { t g t ( i ) } \} _ { i = 1 } ^ { N }$ , where $N$ is the number of sub-target prompts. This decomposition simplifies the editing task into semantically controllable and progressively guided transformations.

To perform the decomposition, we leverage a Large Language Model (LLM) as a prompt reasoning engine, represented as a function $f _ { \mathrm { L L M } }$ . We construct a composite input sequence by concatenating an instruction prompt $\psi$ , the source prompt $\varphi ^ { s r c }$ , and the target prompt $\varphi ^ { t g t }$ . Then we feed the input to $f _ { \mathrm { L L M } }$ to generate a sequence of sub-target prompts that represent incremental semantic transitions:

$$
\{ \varphi ^ { t g t ( i ) } \} _ { i = 1 } ^ { N } = f _ { \mathrm { L L M } } ( \Phi ) , \quad \Phi = \mathrm { c o n c a t } [ \psi , \varphi ^ { s r c } , \varphi ^ { t g t } ] .
$$

Each sub-target prompt $\varphi ^ { t g t ( i ) }$ captures a localized semantic component that contributes to the overall transformation from $\varphi ^ { s r c }$ to $\varphi ^ { t g t }$ . For example, as shown in Fig. 1, given a source prompt $\varphi ^ { s r c } = { } ^ { \cdots } A$ german shepherd dog stands on the grass with mouth closed” and a target prompt $\varphi ^ { t g t } = { } ^ { \ast } A$ german shepherd dog with black sunglasses jumping on the grass with mouth opened”, and instruction prompt $\psi = { } ^ { \ast } W r$ ite semantic captions that split the target caption.”, the resulting sub-target prompts may be: $\{ \varphi ^ { t g t ( i ) } \} _ { i = 1 } ^ { N } = \left\{ \begin{array} { l l } { \begin{array} { r l r } \end{array} } \end{array} \right.$ { “A black sunglasses dog jumps grass”, “A dog with open mouth jump grass”, “A german shepherd with black sunglasses” $\}$ . The number of sub-target prompts $N$ is adaptively determined by $f _ { \mathrm { L L M } }$ based on the degree and complexity of the semantic difference. In most cases, $N \leq 3$ , which yields a compact yet effective semantic trajectory for guided editing.

Following the formulation of the baseline (Eq. (4)–(5)), we extend the framework to handle each sub-target prompt individually. For each sub-target prompt $\varphi ^ { t g t ( i ) }$ , we define a corresponding flow $\boldsymbol { x } _ { t } ^ { \mathrm { F E } ( i ) }$ governed by an independent velocity field. Specifically, the sub-target flow is expressed as follows:

$$
\boldsymbol { x } _ { t } ^ { \mathrm { F E } ( i ) } = \boldsymbol { x } _ { 0 } ^ { s r c } + \boldsymbol { x } _ { t } ^ { t g t ( i ) } - \boldsymbol { x } _ { t } ^ { s r c } ,
$$

where $x _ { 0 } ^ { s r c }$ denotes the initial latent of the source image, $\boldsymbol { x } _ { t } ^ { s r c }$ is the interpolated latents at timestep $t$ between the source image and a Gaussian noise. Accordingly, the ODE governing each decomposed sub-target flow is given by the sub-target relative velocity field $v _ { t } ^ { \Delta } ( x _ { t } ^ { t g t ( i ) } , x _ { t } ^ { s r c } )$ :

$$
d x _ { t } ^ { \mathrm { F E } ( i ) } = v _ { t } ^ { \Delta } \big ( x _ { t } ^ { t g t ( i ) } , x _ { t } ^ { s r c } \big ) \cdot d t , \quad v _ { t } ^ { \Delta } \big ( x _ { t } ^ { t g t ( i ) } , x _ { t } ^ { s r c } \big ) = v _ { \theta } \big ( x _ { t } ^ { t g t ( i ) } , t , \varphi ^ { t g t ( i ) } \big ) - v _ { \theta } \big ( x _ { t } ^ { s r c } , t , \varphi ^ { s r c } \big ) .
$$

Since xtgt $x _ { t } ^ { t g t ( i ) }$ is not directly observable during inference, we approximate it based on the previously updated latent in Eq. (7) as: $\boldsymbol { x } _ { t } ^ { t g t ( i ) } \approx \boldsymbol { x } _ { t - 1 } ^ { \mathrm { F E } ( i ) } + \boldsymbol { x } _ { t } ^ { s r c } - \boldsymbol { x } _ { 0 } ^ { s r c } .$ . The decomposition phase starts from $\eta _ { m a x }$ and proceeds until $\eta _ { d e c }$ .

# 4.2 Flow Composition

While decomposing the flow, as described in Sec. 4.1, allows us to disentangle the gradients and achieve independent transformations, the ultimate objective in the image editing task is to perform editing aligned with the target prompt faithfully. Therefore, we devise a method to compose the previously generated sub-target flows into a unified flow that adheres to the full semantics of the target prompt. Considering the formulation of the ODE as shown in Eq. 1, the velocity field computed for each sub-target prompt can be interpreted as a gradient-like vector in latent space that guides the latent representation toward the target state. In multi-task learning (MTL), it is well known that gradients from different tasks can conflict, leading to unstable optimization or degraded performance on each tasks. To address this issue, various strategies such as gradient projection and orthogonality constraints have been proposed. Inspired by gradient conflict resolution methods [17, 14] in MTL, we propose a method that mitigates interference between sub-target velocity fields while effectively achieving the desired image editing objectives.

# 4.2.1 Latent Trajectory Projection (LTP).

To enforce global semantic consistency with the target flow while maintaining the diversity of each subtarget flow, we project each sub-target latent (conditioned on $\varphi ^ { t g t ( i ) } .$ ) onto the target latent (conditioned on $\varphi ^ { t g t }$ ): $x _ { t } ^ { \mathrm { F E } }$ . To perform this projection, we normalize the target latent as $\widehat { x } _ { t } ^ { \mathrm { F E } } = x _ { t } ^ { \mathrm { F E } } / \Vert x _ { t } ^ { \mathrm { F E } } \Vert _ { 2 }$ . Here, the projection of each sub-target latent $\{ x _ { t } ^ { \mathrm { F E } ( i ) } \} _ { i = 1 } ^ { N }$ onto $\hat { x } _ { t } ^ { \mathrm { F E } }$ is computed as follows:

$$
\boldsymbol { x } _ { t } ^ { \mathrm { p r o j } ( i ) } = \left( \langle \boldsymbol { x } _ { t } ^ { \mathrm { F E } ( i ) } , \hat { \boldsymbol { x } } _ { t } ^ { \mathrm { F E } } \rangle \right) \hat { x } _ { t } ^ { \mathrm { F E } } ,
$$

where the inner product $( \langle \cdot , \cdot \rangle )$ is computed along the channel dimension of the latent. By projecting the sub-target latent onto the target latent, we ensure that the overall editing process remains consistent with the intended semantic shift. We then aggregate the projected sub-target latent to form the projected latent:

$$
x _ { t } ^ { \mathrm { p r o j } } = \frac { 1 } { N } \sum _ { i = 1 } ^ { N } x _ { t } ^ { \mathrm { p r o j } ( i ) } .
$$

While both the target latent $x _ { t } ^ { t g t }$ and the projected sub-target latents $\{ x _ { t } ^ { \mathrm { p r o j ( i ) } } \} _ { i = 1 } ^ { N }$ are aligned along the same semantic direction, their origins differ fundamentally: the former stems from a unified trajectory conditioned on the full target prompt, whereas the latter are partial trajectories derived from sub-prompts and aligned through projection. This approach retains the global coherence of the target trajectory while preserving localized variations introduced by sub-target prompts, enhancing both semantic consistency and editing diversity.

# 4.2.2 Velocity Field Aggregation (VFA).

After projection, to further enhance flow diversity, we introduce Velocity Field Aggregation (VFA), which combines the velocity fields of sub-target flows. To quantify the directional consistency among sub-target flows, we compute the cosine similarity between their relative velocity fields with respect to the source latent. Specifically, we first compute the relative velocity vector between $x _ { t } ^ { \mathrm { p r o j } ( i ) }$ and xsrct a s follows:

$$
\mathbf { g } _ { i } : = v _ { t } ^ { \Delta } ( x _ { t } ^ { \mathrm { p r o j } ( i ) } , x _ { t } ^ { s r c } ) = v _ { \theta } ( x _ { t } ^ { \mathrm { p r o j } ( i ) } , t , \varphi ^ { t g t ( i ) } ) - v _ { \theta } ( x _ { t } ^ { s r c } , t , \varphi ^ { s r c } )
$$

The cosine similarity $\mathrm { S } _ { i j }$ between the $i$ -th and $j$ -th sub-target prompt is defined as:

$$
{ \bf S } _ { i j } = \left. \hat { v } _ { t } ^ { \Delta ( i ) } , \hat { v } _ { t } ^ { \Delta ( j ) } \right. , \quad \hat { v } _ { t } ^ { \Delta ( i ) } = \frac { v _ { t } ^ { \Delta } ( x _ { t } ^ { \mathrm { p r o j } ( i ) } , x _ { t } ^ { s r c } ) } { \| v _ { t } ^ { \Delta } ( x _ { t } ^ { \mathrm { p r o j } ( i ) } , x _ { t } ^ { s r c } ) \| } .
$$

Here, vˆ∆t $\hat { v } _ { t } ^ { \Delta ( i ) }$ (i) is the normalized from v∆t (xproj(i)t , xsrct ) to compute cosine similarity. This metric captures the angular agreement between projected velocity directions, thereby reflecting the consistency of semantic changes introduced by each sub-target prompt. By applying the softmax operation to the cosine similarity map $S \in \mathbb { R } ^ { N \times N \times H \times W }$ , we obtain a weight map $w \in \mathbb { R } ^ { N \times H \times W }$ that determines the relative contribution of each velocity field at every spatial location $( h , w )$ in the latent grid:

$$
\bar { v } _ { t } ^ { \Delta } ( h , w ) = \sum _ { i = 1 } ^ { N } w _ { i } ( h , w ) \cdot v _ { t } ^ { \Delta ( i ) } ( h , w ) , \quad w _ { i } ( h , w ) = \frac { \exp \left( \sum _ { j \neq i } \mathsf { S } _ { i j } ( h , w ) \right) } { \sum _ { k } \exp \left( \sum _ { j \neq k } \mathsf { S } _ { k j } ( h , w ) \right) } .
$$

Combining the projected latent from Eq. (9) with the aggregated velocity field $\bar { v } _ { \theta } ^ { \Delta }$ , the latent after aggregation can be updated as follows:

$$
x _ { t } ^ { \mathrm { F E } }  x _ { t } ^ { \mathrm { p r o j } } + \bar { v } _ { t } ^ { \Delta } \cdot d t .
$$

Since the proposed VFA adaptively weights the sub-target velocity fields based on their semantic alignment, it not only suppresses the influence of redundant flows but also emphasizes those with distinct semantic directions. This enables the model to preserve editing diversity while maintaining coherent alignment with the target prompt. Also, note that the LTP and VFA are applied at the end of the decomposition phase $( \eta _ { d e c } )$ .

Mathematical Justification of VFA. Here, we mathematically verify why VFA improves both fidelity and editability over mere averaging by showing:

$$
\begin{array} { r } { \langle \bar { \bf g } , { \bf g } _ { a v g } \rangle \geq | | { \bf g } _ { \mathrm { a v g } } | | ^ { 2 } , } \end{array}
$$

where $\begin{array} { r } { \bar { \bf g } = \sum _ { i = 1 } ^ { K } w _ { i } { \bf g } _ { i } } \end{array}$ and $\begin{array} { r } { \mathbf { g } _ { \mathrm { a v g } } = \frac { 1 } { K } \sum _ { i = 1 } ^ { K } \mathbf { g } _ { i } } \end{array}$ . Here, $S _ { k j }$ is denoted as $\langle \hat { \bf g } _ { k } , \hat { \bf g } _ { j } \rangle$ and $a _ { k } = \textstyle \sum _ { j } S _ { k j }$ We first reformulate Eq. (14) in terms of the scores , where the LHS is $\begin{array} { r } { \langle \bar { g } , g _ { \mathrm { a v g } } \rangle = \frac { 1 } { K } \sum _ { i = 1 } ^ { K } w _ { i } a _ { i } } \end{array}$ and the RHS is $\begin{array} { r } { \| g _ { \mathrm { a v g } } \| ^ { 2 } = \frac { 1 } { K ^ { 2 } } \sum _ { i = 1 } ^ { K } a _ { i } } \end{array}$ K. Thus, the proposition is equivalent to proving $\sum _ { i } w _ { i } a _ { i } \geq$ $\textstyle { \frac { 1 } { K } } \sum _ { i } a _ { i }$ . The proof combines two standard results. First, from Gibbs’ inequality, the KL-divergence which implies: between the softmax distribution $\textstyle \sum _ { i = 1 } ^ { K } w _ { i } a _ { i } \geq \log ( Z / K )$ $w = \{ w _ { i } \}$ (14-1), where and the uniform distribution $\begin{array} { r } { Z = \sum _ { i } e ^ { a _ { i } } } \end{array}$ . Second, applying Jensen’s $\grave { u } = \grave { \{ 1 / K \} }$ is non-negative, inequality to the convex function $f ( x ) = e ^ { x }$ gives $\log ( E [ e ^ { a } ] ) \geq { \overline { { E } } } [ a ]$ , which in our context is:

$$
\log ( Z / K ) = \log \left( \frac { 1 } { K } \sum _ { i = 1 } ^ { K } e ^ { a _ { i } } \right) \geq \frac { 1 } { K } \sum _ { i = 1 } ^ { K } a _ { i }
$$

Table 1: Quantitative comparison results on PIE benchmark. For each model group (diffusion-based and flow-based), the best and second-best values are indicated in bold and underlined, respectively. Ours† is the result with a fidelity-enhanced setting.   
Chaining inequalities Eq. (14-1) and Eq. (14-2) directly yields the required result:

$$
\sum _ { i = 1 } ^ { K } w _ { i } a _ { i } \geq \log ( Z / K ) \geq \frac { 1 } { K } \sum _ { i = 1 } ^ { K } a _ { i }
$$

This proof formalises why VFA improves both fidelity and editability: It suppresses conflicts, steering the update toward high-consensus attributes. Empirically, this manifests as higher background preservation and better CLIP similarity in Table 1-2.

When the decomposition phase is ended, the aggregated latent now follows the ODE formulation of the target prompt as described in Sec. 3.2. The decomposed flow stages facilitate fine-grained attribute manipulation without gradient entanglement, while the final unified flow phase ensures alignment with the holistic editing intent. This hybrid strategy improves editing stability and fidelity by integrating diversity-aware adjustments with prompt-level consistency. A detailed algorithmic description of SplitFlow is included in the supplementary material.
