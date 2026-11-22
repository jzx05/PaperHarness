# 3 Methodology

## Figure caption (what the figure must convey)

Figure 2: The upper half of the image presents an overview of the model, where Fig (a) and (b) respectively showcase the details of the DM module (Multi-agent Collaboration) and VG module.

## Method section

# 3 Methodology

In this section, we systematically introduce our framework IG-MC (See Fig 2). Initially, we elucidate the methods about incremental generation for multi-scale temporal consistency (Sec 3.2). Subse

Figure 2: The upper half of the image presents an overview of the model,where Fig (a) and (b) respectively showcase the details of the DM module (Multi-agent Collaboration) and VG module.

quently, we further engage in decision-driven multi-agent collaboration for hierarchical status updates (Sec 3.3). Below, we will present the preliminaries and elaborate on the contributions of each part towards achieving model scalability and SOTA performances.

# 3.1 Preliminaries

Temporal Scale We begin by formalizing the temporal prediction problem. Consider a temporal event with total duration $T$ divided into discrete time steps with the temporal scale time interval $\hat { \tau }$ , yielding $\hat { N } = \lceil T / \hat { \tau } \rceil$ output points. To improve the effects of predictions, we further consider incremental scale time interval, $\tau$ , which is a divisor of $\hat { \tau }$ . So there are $N = \lceil T / \tau \rceil$ predicting time points. However, the results will only be presented when the time reaches an output point. At each predicting time point $t$ , the system must simultaneously predict both the future state $\mathbf { s } _ { t + \tau }$ and generate corresponding visual guidance $\mathscr { T } _ { t + \tau }$ for multiple prediction horizons $t \in \{ t _ { 1 } , \ldots , t _ { N } \}$ .

State Scale The state space $s$ exhibits a hierarchical structure with multiple states. At the coarsest level, $S _ { t } ^ { 1 }$ captures high-level phases such as "Preparation", while finer levels $S _ { t } ^ { 2 }$ through $S _ { t } ^ { L }$ describe progressively more granular steps and actions. This hierarchy induces a natural dependency between levels, where fine-grained steps are semantically constrained by their encompassing phases. Formally, we represent the complete state as $\mathbf { s } _ { t } = ( s _ { t } ^ { 1 } , \ldots , s _ { t } ^ { L } ) \in S _ { 1 } \times \mathbf { \bar { \dots } } \times S _ { L }$ , where $s _ { t } ^ { \ell }$ denotes the state at level $\ell$ and time $t$ . Each discrete time point $t _ { k }$ corresponds to a specific operation with environments $C _ { k } \in \mathcal { C }$ , where $\mathcal { C } = \{ C _ { 1 } , . . . , C _ { m } \}$ represents the complete set of $\mathbf { m }$ possible actions.

# 3.2 Incremental Generation

Our incremental generation framework operates through an alternating prediction process that interleaves state forecasting and visual guidance synthesis. At each time step $t _ { k }$ , the system first predicts the subsequent state $S _ { k + 1 }$ by jointly considering both the current state $\scriptstyle { S _ { k } }$ and the corresponding visual guidance $\mathcal { T } _ { k }$ . This decision-making process is formally expressed as:

$$
\boldsymbol { S _ { k + 1 } } = \mathbf { D M } ( \boldsymbol { S _ { k } } , \boldsymbol { \mathcal { T } _ { k } } ; \boldsymbol { \theta _ { \mathrm { D M } } } )
$$

where DM represents our decision-making module (Sec 3.3) with learnable parameters $\theta _ { \mathrm { D M } }$ , which encodes the temporal evolution patterns of workflows while maintaining consistency with images.

Following state prediction, the system generates the corresponding visual guidance $\mathcal { T } _ { k + 1 }$ for time $t _ { k + 1 }$ through a conditioned diffusion process:

$$
\mathcal { T } _ { k + 1 } = \nabla \mathbf { G } ( S _ { k + 1 } , \mathcal { T } _ { k } ; \boldsymbol { \theta } _ { \mathrm { V G } } )
$$

where VG denotes our adapted Stable Diffusion module with parameters $\theta _ {  { \mathrm { V G } } }$ , specifically optimized for corresponding scenarios. This alternating update scheme creates a tight feedback loop between state prediction and visual synthesis, ensuring that: (1) state predictions remain grounded in visual evidence, and (2) generated guidance images accurately reflect the anticipated progress. The iterative nature of this process allows for error correction across time steps, as both state and visual representations are continuously refined based on each other’s outputs.

predicted states For a certain procedure of duration $\{ S _ { k } \} _ { k = 1 } ^ { N }$ and guidance images $T$ with discrete time intervals $\{ \mathcal { T } _ { k } \} _ { k = 1 } ^ { N }$ (where $N = \lceil T / \tau \rceil .$ $\tau$ , the complete sequence of ) is generated through the following recurrent process:

$$
\left\{ \begin{array} { l l } { \displaystyle S _ { k + 1 } = \mathbf { D M } \big ( S _ { k } , \mathcal { T } _ { k } ; \theta _ { \mathrm { D M } } \big ) } & { \mathrm { f o r } \ k = 0 , \dots , N - 1 } \\ { \mathcal { T } _ { k + 1 } = \operatorname { V G } \big ( S _ { k + 1 } , \mathcal { T } _ { k } ; \theta _ { \mathrm { V G } } \big ) } & { \mathrm { f o r } \ k = 0 , \dots , N - 1 } \end{array} \right.
$$

with initial conditions $S _ { 0 }$ and $\mathcal { T } _ { 0 }$ representing the observed state and image at procedure onset. The complete solution can be expressed as the composition of these operations across all time steps:

$$
( \{ S _ { k } \} , \{ \mathcal { T } _ { k } \} ) = \underbrace { \mathbf { D M } \circ \mathbf { V } \mathbf { G } \circ \dots \circ \mathbf { D M } \circ \mathbf { V } \mathbf { G } } _ { 2 N \mathrm { \ o p e r a t i o n s } } ( S _ { 0 } , \mathcal { T } _ { 0 } )
$$

where $\circ$ denotes function composition.

# 3.3 Multi-agent Collaboration

$\diamond$ Prediction The decision-making process for state prediction from $t _ { k }$ to $t _ { k + 1 }$ is implemented through a specialized multi-agent collaboration framework. At the core of this system resides a State Transition Controller (STC) agent that determines whether the current acting phase requires advancement. The STC receives the current state $\boldsymbol { S _ { k } }$ and visual guidance $\mathcal { T } _ { k }$ as input, producing either a continuation signal (maintaining the current state) or identifying the specific hierarchical level $l \in \{ 1 , . . . , L \}$ where state transition should initiate.

When state transition is required, the system activates a sequence of $L$ LLM-based State Prediction agents, where each agent $v _ { l }$ specializes in predicting transitions at level $l$ of the operation hierarchy. These agents are organized such that $v _ { 1 }$ handles the coarsest-grained phases, while $v _ { L }$ manages the finest-grained steps. Formally, the agent collection $V = \{ v _ { l } | v _ { l } \in \mathcal { M } , 1 \le l \le L \}$ forms a workflow sequence where the prediction domain of each $v _ { l }$ corresponds to a specific state subspace $s _ { t } \subset S$ .

The prediction process proceeds through iterative refinement: the STC agent first identifies the starting level $l$ for state changes, after which $v _ { l }$ generates an initial prediction. This output then propagates through subsequent agents $v _ { l + 1 }$ to $v _ { L }$ in a chain, with each agent refining the prediction using both the previous agent’s output and the original visual context $\mathcal { T } _ { k }$ . This can be expressed as:

$$
\mathcal { S } _ { k + 1 } = \sum _ { i = 1 } ^ { N } \left[ \boldsymbol { s } _ { k } ^ { i } \cdot \mathbb { I } ( i < l ) + v _ { i } ( \boldsymbol { s } _ { k + 1 } ^ { i - 1 } , \mathbb { Z } _ { k } ) \cdot \mathbb { I } ( i \geq l ) \right] \cdot \boldsymbol { e } _ { i }
$$

where $S _ { k + 1 }$ denotes the complete predicted state vector, which is assembled by combining components from all hierarchical levels. Specifically, each component $s _ { k + 1 } ^ { i }$ of $S _ { k + 1 }$ follows different update rules based on the level index $i$ relative to the threshold $l$ . For indices $i < l$ , the component inherits directly from the previous time step’s state $s _ { k } ^ { i }$ , preserving stability in coarse-grained information. For $i \geq l$ , the component is computed via the function $v _ { i }$ , which generates fine-grained details using the previously assembled lower-level states $S _ { k + 1 } ^ { i - 1 }$ and input information $\mathcal { T } _ { k }$ . This hierarchical update mechanism is integrated into a unified vector expression through the summation operator. The indicator functions $\mathbb { I } ( i < l )$ and $\mathbb { I } ( i \geq l )$ ensure the appropriate update rule is applied for each level, returning 1 when the condition is satisfied and 0 otherwise. $^ +$ means adding. And the standard basis vector $e _ { i }$ maps scalar values to their corresponding positions in the state vector, enabling seamless assembly of the complete state from hierarchical predictions.

$\diamond$ Fine-tuning The State Transition Controller agent requires supervised fine-tuning to accurately identify state transition points. In practice, the workflows exhibit significant temporal sparsity in state changes—the ratio between total time steps $\lceil T / \tau \rceil$ and the numbers of state transition points $\epsilon$ often exceeds 100:1. To address this severe class imbalance, we implement a targeted data augmentation strategy that synthetically increases the proportion of state transition samples. Specifically, we adjust the original imbalanced ratio $\lceil T / \tau \rceil : \epsilon$ applying a multiplicative factor $\alpha$ to $\epsilon$ , effectively rebalancing the data set to a 1:1 ratio during training. This augmentation is achieved through temporal window sampling around actual transition points, where each genuine state transition $\epsilon _ { i }$ generates $\alpha$ synthetic variants by perturbing both the input states $S _ { k }$ and visual contexts $\mathcal { P } _ { k }$ within clinically plausible bounds. The perturbation space covers $\pm \Delta \tau$ timestamp shifts and $\epsilon$ -intensity image modifications, preserving the semantic validity of operation transitions while diversifying the training distribution.

# 3.4 Visual Generation

The visual guidance generation module employs a modified Stable Diffusion architecture (VG) to synthesize medically meaningful previews conditioned on both predicted states and prior visual context, as illustrated as Equation 2. The VG module specifically utilizes a latent diffusion paradigm, first encoding the input state $S _ { k + 1 }$ into a hierarchical embedding space that aligns with the text encoder’s semantic structure.

The denoising process is guided by three key conditioning mechanisms: $\textcircled{1}$ the state embedding provides procedural constraints through cross-attention layers, $\textcircled{2}$ the previous guidance image $\mathcal { T } _ { k }$ is injected via residual connections to maintain temporal coherence, and $\textcircled{3}$ a specific latent space projection ensures anatomical plausibility. This tripartite conditioning yields:

$$
\epsilon _ { \theta } ( z _ { t } , t , \tau ( S _ { k + 1 } ) , \phi ( \mathcal { T } _ { k } ) )  \hat { \epsilon } _ { 0 }
$$

where $\epsilon _ { \theta }$ represents the denoising network, $z _ { t }$ the latent noisy image at timestep $t , \tau ( \cdot )$ the state embedding projector, and $\phi ( \cdot )$ the image feature extractor. The output $\boldsymbol { \hat { \epsilon } } _ { 0 }$ denotes the predicted noise used for iterative latent space refinement.

The diffusion process is optimized using a scenarios-domain constrained objective:

$$
\mathcal { L } _ { \mathrm { V G } } = \mathbb { E } _ { z _ { 0 } , \epsilon , t } \left[ | | \epsilon - \epsilon _ { \theta } ( z _ { t } , t , \tau ( \mathcal { S } ) , \phi ( \mathcal { T } ) ) | | _ { 2 } ^ { 2 } \right] + \lambda R ( \mathcal { T } _ { \mathrm { o u t } } )
$$

where $R ( \cdot )$ represents a regularization term enforcing tool-tissue interaction realism, and $\lambda$ controls its relative weight. This formulation ensures the generated guidance images maintain both procedural accuracy and visual continuity across temporal predictions.

# 3.5 Integrated IG-MC Framework

The complete IG-MC pipeline operates on certain task ensembles $Q$ , where each task $q \in Q$ represents a distinct procedure. Our framework features a decoupled architecture where the DM module and VG module undergo separate training phases. This design enables flexible combination during inference while maintaining modularity. For each sampled task $q$ , the DM module generates predicted state trajectories $\{ S _ { k } \} _ { k = 1 } ^ { \tilde { N } }$ through iterative application of Equation 1, while the VG module independently produces visual guidance $\{ \mathcal { T } _ { k } \} _ { k = 1 } ^ { N }$ via Equation 2, with $N = \lceil T / \tau \rceil$ time steps.

The learning objective maximizes the average accuracy between predicted and ground-truth actions:

$$
\mathcal { L } _ { \mathrm { I G - M C } } = \operatorname* { m a x } _ { \theta _ { \mathrm { D M } } , \theta _ { \mathrm { V G } } } \mathbb { E } _ { q \sim Q } \left[ \frac { 1 } { N } \sum _ { k = 1 } ^ { N } P ( \mathcal { S } _ { k } = \hat { \mathcal { S } } _ { k } ) \mathbb { I } ( \frac { k } { \hat { \tau } } \in \mathbb { Z } ^ { + } ) \right]
$$

where $\theta _ { \mathrm { D M } }$ and $\theta _ {  { \mathrm { V G } } }$ collect all trainable parameters of the DM and VG modules respectively, $\hat { S _ { k } }$ denotes the ground-truth action at time $t _ { k }$ and $\mathbb { Z } ^ { + }$ means the set of positive integers. The expectation is approximated via Monte Carlo sampling over the task distribution $Q$ . We provide more detailed derivation and explanation in Appendix J. This objective enforces two crucial properties: (1) differentiability through the state-action mapping, and (2) temporal coherence by equally weighting all time steps. The action accuracy serves as a surrogate metric for overall workflow prediction quality, as the actions directly correspond to related meaningful events. Additionally, other similar metrics are mentioned in the experiments.
