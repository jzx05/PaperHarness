# 4 Method

## Figure caption (what the figure must convey)

Figure 2: The overview of T2MIR. (a) Overall pipeline: we substitute the feedforward layer in causal transformer blocks with two parallel MoE layers and concatenate their outputs to feed into the next layer. (b) Token-wise MoE: it automatically captures distinct semantic features within the multi-modal $( s , a , r )$ inputs, and uses $\mathcal { L } _ { \mathrm { b a l a n c e } }$ as regularization loss to avoid tokens from all modalities collapsing onto minority experts. (c) Task-wise MoE: it assigns diverse tasks to specialized experts, and includes a contrastive learning loss $\mathcal { L } _ { \mathrm { c o n t r a s t i v e } }$ to enhance task-wise routing via more precise capture of task-relevant information, where $\tau _ { i }$ is the query and $\tau _ { i ^ { * } } / \tau _ { i ^ { \prime } }$ are positive/negative keys.

## Method section

# 4 Method

In this section, we present T2MIR (Token- and Task-wise MoE for In-context RL), an innovative framework that harnesses architectural advancements of MoE to tackle ICRL challenges of the multi-modality and diversified task distribution. Figure 2 illustrates the method overview, followed by detailed implementations. Algorithm pseudocodes are presented in Appendix A.

# 4.1 Token-wise MoE

By interacting with the outer environment, we gather the data represented as a sequence of stateaction-reward transitions in the form of $\tau = ( s _ { 0 } , a _ { 0 } , r _ { 0 } , . . . , s _ { T } , a _ { T } , r _ { T } )$ , which often serves as the prompt input to ICRL models. The state is usually continuous in nature, which can contain physical quantities of the agent (e.g., position, velocity, and acceleration) or an image in visual RL [32]. The action tends to be more high-frequency and less smooth, such as joint torques or discrete commands. The reward is a simple scalar that is often sparse over long horizons. In language or vision communities, the inputs to transformers are atomic words or pixels with consistent semantics in the representation space [21]. In contrast, ICRL encounters a new challenge of processing the prompt data that encompasses three modalities with significant semantic discrepancies.

Inspired by the surprising discoveries that the MoE structures can effectively capture distinct semantic features of input tokens [50, 33], we introduce a token-wise MoE layer to tackle the multiple modalities within the state-action-reward sequence. As shown in Figure 2-(b), each element in the multi-modal sequence corresponds to a token. The MoE consists of $K _ { 1 }$ experts $E _ { \mathrm { t o k } }$ and a router $G _ { \mathrm { t o k } }$ and the router learns to assign each token to specific experts with noisy top- $k$ gating. Let $h$ denote the hidden state of a given token after self-attention calculation. The token router $G _ { \mathrm { t o k } }$ computes a distribution of logits $\{ G _ { \mathrm { t o k } } ( i | h ) \} _ { i = 1 } ^ { K _ { 1 } }$ for expert selection. The top- $k$ experts will be selected to process this token, and their outputs will be weighted to produce the final output $y _ { \mathrm { { t o k } } }$ as

$$
w _ { \mathrm { t o k } } ( i ; h ) = \mathrm { s o f t m a x } \left( \mathrm { t o p k } ( G _ { \mathrm { t o k } } ( i | h ) ) \right) [ i ] , \qquad y _ { \mathrm { t o k } } = \sum _ { i = 1 } ^ { K _ { 1 } } w _ { \mathrm { t o k } } ( i ; h ) \cdot E _ { \mathrm { t o k } } ( i | h ) .
$$

The router tends to converge on producing large weights for the same few experts, as the favored experts are trained more rapidly and thus are selected even more by the router. In order to avoid

tokens from all modalities collapsing onto minority experts, we incorporate a regularization term to balance expert utilization that consists of an importance loss and a load-balancing loss [25] as

$$
\begin{array} { r } { \mathcal { L } _ { \mathrm { b a l a n c e } } = w _ { \mathrm { i m p } } \cdot C V ( \mathrm { I m p } ( h ) ) ^ { 2 } + w _ { \mathrm { l o a d } } \cdot C V ( \mathrm { L o a d } ( h ) ) ^ { 2 } , } \end{array}
$$

where $C V ( \cdot )$ denotes the coefficient of variation, and $w _ { \mathrm { i m p } }$ and $w _ { \mathrm { l o a d } }$ are hand-tuned scaling factors.   
The first item encourages all experts to have equal importance as defined by $\begin{array} { r } { \mathrm { I m p } ( h ) = \sum _ { h } \breve { G } _ { \mathrm { t o k } } ( \cdot | h ) } \end{array}$ .   
The second item encourages experts to receive roughly equal numbers of training examples, where Load $( \cdot )$ is a smooth estimator of the number of examples assigned to each expert for a batch of inputs.   
A more detailed description of the balance loss can be found in Appendix B.

# 4.2 Task-wise MoE

In typical ICRL settings, a single policy model is trained across multiple tasks. The learning efficiency can be impeded by intrinsic gradient conflicts in challenging scenarios with significant task variation. For instance, given two navigation tasks where the goals are in adverse directions, the policy ought to make contrary decisions under the same states. Given the same state-action trajectories, the two tasks can produce exactly opposite policy gradients, leading to a sum of zero gradient during training.

The MoE structure was originally proposed to use different parts of a model, called experts, to specialize in different tasks or different aspects of a task [48, 49]. Drawing from this natural inspiration, we introduce a task-wise MoE layer to handle a broad task distribution with significant diversity and heterogeneous complexity, leveraging modular expert learning to alleviate gradient conflicts. As shown in Figure 2-(c), the MoE consists of $K _ { 2 }$ experts $E _ { \mathrm { t a s k } }$ and a router $G _ { \mathrm { t a s k } }$ , and the router learns to assign a sequence of tokens to specialized experts at the task level. Given a trajectory $\tau = ( s _ { 0 } , a _ { 0 } , r _ { 0 } , . . . , s _ { T } , a _ { T } , r _ { T } )$ from some task $M$ , we use $\bar { h }$ to denote the average hidden state of all three-modality tokens after self-attention calculation. The task router $G _ { \mathrm { t a s k } }$ computes a distribution of logits $\{ G _ { \mathrm { t a s k } } ( \dot { i } | \bar { h } ) \} _ { i = 1 } ^ { K _ { 2 } }$ for expert selection. The top- $k$ experts will be selected to process these tokens, and their outputs will be weighted to produce the final output $y _ { \mathrm { t a s k } }$ as

$$
w _ { \mathrm { t a s k } } ( i ; \bar { h } ) = \mathrm { s o f t m a x } \left( \mathrm { t o p k } ( G _ { \mathrm { t a s k } } ( i | \bar { h } ) ) \right) [ i ] , \qquad y _ { \mathrm { t a s k } } = \sum _ { i = 1 } ^ { K _ { 2 } } w _ { \mathrm { t a s k } } ( i ; \bar { h } ) \cdot E _ { \mathrm { t a s k } } ( i | \bar { h } ) .
$$

Task-wise Routing via Contrastive Learning. The task-wise router can be viewed as an encoder for extracting task representations from input tokens, based on the intuition that similar tasks are preferred to the same expert and tasks with notable differences are allocated to disparate experts. An ideally discriminative task representation should accurately capture task-relevant information from offline datasets, while remaining invariant to behavior policies or other unrelated factors. To achieve this goal, we propose to maximize the mutual information between the task and its router representation, enhancing task-wise routing that minimally preserves task-irrelevant information.

Formally, the mutual information $I ( \cdot )$ aims to quantify the uncertainty reduction of one random variable when the other is observed, measuring their mutual dependency. Mathematically, we formalize the router $G _ { \mathrm { t a s k } }$ as a probabilistic encoder $\breve { z } \sim G _ { \mathrm { t a s k } } ( \cdot | \bar { h } )$ , where $z$ denotes the task representation. The $\bar { h }$ distribution is determined by its task $M$ , where $\dot { M } { \sim } P ( M )$ . The objective for the router is:

$$
\operatorname* { m a x } I ( z ; M ) = \mathbb { E } _ { z , M } \left[ \log \frac { p ( M | z ) } { p ( M ) } \right] .
$$

Drawing inspiration from noise contrastive estimation (InfoNCE) [52] in the contrastive learning literature [53, 54], we derive a lower bound of Eq. (5) using the following theorem.

Theorem 1. Let $\mathcal { M }$ denote a set of tasks following the task distribution $P ( M )$ , and $| { \mathcal { M } } | = N$ . $M \in \mathcal { M }$ is a given task. Let $\bar { h } = f ( \tau )$ , $z \sim G _ { t a s k } ( \cdot | \bar { h } )$ , and $\begin{array} { r } { e ( \bar { h } , z ) = \frac { p ( z | \bar { h } ) } { p ( z ) } } \end{array}$ , where $\tau$ is a trajectory from task $M$ and $\bar { h }$ is average hidden state of all tokens after the self-attention calculation function $f ( \cdot )$ . Let $\bar { h } ^ { \prime }$ denote the average hidden state generated by any task $M ^ { \prime } \in \mathcal { M }$ , then we have

$$
I ( z ; M ) \geq \log N + \mathbb { E } _ { \mathcal { M } , z , \bar { h } } \left[ \log \frac { e ( \bar { h } , z ) } { \sum _ { M ^ { \prime } \in \mathcal { M } } e ( \bar { h } ^ { \prime } , z ) } \right] .
$$

Appendix $\textrm { C }$ presents the complete proof. Since direct evaluation of $p ( z )$ or $p ( z | \bar { h } )$ is intractable, we employ NCE and importance sampling techniques that compare the target value with randomly sampled negative ones. Consequently, we approximate $e$ using the exponential of a score function, a similarity metric between the latent codes of two examples. Given a batch of $m$ trajectories $\left( \tau _ { 1 } , . . . , \tau _ { m } \right)$ , we denote router representation $z _ { i }$ from $\tau _ { i }$ as the query $q$ , and representations of other trajectories as the keys $\mathbb { K } { = } \{ z _ { 1 } , . . . , z _ { m } \} \backslash z _ { i }$ . Points from the same task with the query, $i \in M _ { j }$ , are set as positive key $\{ k _ { + } \}$ and those from different tasks are set as negative $\{ k _ { - } \} = \mathrm { \bar { K } } \backslash \{ k _ { + } \}$ . We adopt bilinear products [53] as the score function, with similarities between the query and keys computed as $q ^ { \top } W ^ { \grave { k } }$ , where $W$ is a learnable parameter matrix. Then, we formulate a sampling-based version of the tractable lower bound as the InfoNCE loss for the contrastive router as

$$
{ \mathcal { L } } _ { \mathrm { c o n t r a s i t w e } } = - \log { \frac { \exp ( q ^ { \top } W k _ { + } ) } { \exp ( q ^ { \top } W k _ { + } ) + \exp ( q ^ { \top } W k _ { - } ) } } = - \log { \frac { \sum _ { i ^ { * } \in M _ { j } } \exp ( z _ { i } ^ { \top } W z _ { i ^ { * } } ) } { \sum _ { i ^ { * } \in M _ { j } } ( z _ { i } ^ { \top } W z _ { i ^ { * } } ) + \sum _ { i ^ { \prime } \notin M _ { j } } ( z _ { i } ^ { \top } W z _ { i ^ { \prime } } ) } }
$$

It optimizes an $N$ -way classification loss to classify the positive pair among all pairs, equivalent to maximizing a lower bound on mutual information in Eq. (6), with this bound tightening as $N$ gets larger. Following MoCo [55], we maintain a query router $G _ { \mathrm { t a s k } } ^ { q }$ and a key router $G _ { \mathrm { t a s k } } ^ { k }$ , and use a momentum update with coefficient $\beta \in [ 0 , 1 )$ to ensure the consistency of the key representations as

$$
G _ { \mathrm { t a s k } } ^ { k }  \beta G _ { \mathrm { t a s k } } ^ { k } + ( 1 - \beta ) G _ { \mathrm { t a s k } } ^ { q } ,
$$

where only query parameters $G _ { \mathrm { t a s k } } ^ { q }$ are updated through backpropagation.

# 4.3 Scalable Implementations

We develop scalable implementations of T2MIR using two mainstream ICRL backbones that offer promising simplicity and generality: AD [11] and DPT [12], yielding two T2MIR variants as follows.

T2MIR-AD. It trains an MoE-augmented causal transformer policy $\pi _ { \theta }$ to autoregressively predict actions given preceding learning histories $h i s _ { t }$ as the prompt:

$$
h i s _ { t } : = ( s _ { 0 } , a _ { 0 } , r _ { 0 } , . . . , s _ { t - 1 } , a _ { t - 1 } , r _ { t - 1 } , s _ { t } , a _ { t } , r _ { t } ) = ( s _ { \leq t } , a _ { \leq t } , r _ { \leq t } ) .
$$

During training, we minimize a negative log-likelihood loss over $N$ individual tasks as

$$
\begin{array} { r } { \mathcal { L } ( \boldsymbol { \theta } ) = - \sum _ { n = 1 } ^ { N } \sum _ { t = 0 } ^ { T - 1 } \log \pi _ { \boldsymbol { \theta } } \left( a = a _ { t } ^ { n } \mid \boldsymbol { s } _ { t } ^ { n } ; \boldsymbol { \tau } _ { \mathtt { p r o } } ^ { n } \right) , \quad \mathrm { w h e r e ~ } \boldsymbol { \tau } _ { \mathtt { p r o } } ^ { n } : = h i s _ { t - 1 } ^ { n } , } \end{array}
$$

which can be derived as a cross-entropy loss for discrete actions, and a mean-square error (MSE) loss when the action space is continuous. Akin to AMAGO [45], we adopt Flash Attention [56] to enable long context lengths on a single GPU. For the context, we use the same position embedding for $s _ { t }$ , $a _ { t }$ , and $r _ { t }$ to maintain semantics of temporal consistency.

T2MIR-DPT. It trains a transformer policy to predict an optimal action given a query state and a prompt of interaction transitions. In practice, we randomly sample a trajectory $\tau _ { \mathrm { p r o } }$ from the dataset $\mathcal { D }$ as the task prompt for each query-label pair $( s _ { t } , a _ { t } ^ { * } )$ , and train the policy to minimize the loss as

$$
\mathcal { L } ( \boldsymbol { \theta } ) = - \sum _ { n = 1 } ^ { N } \sum _ { t = 0 } ^ { T } \log \pi _ { \boldsymbol { \theta } } \left( \boldsymbol { a } = \boldsymbol { a } _ { t } ^ { n * } \mid \boldsymbol { s } _ { t } ^ { n } ; \boldsymbol { \tau } _ { \mathrm { p r o } } ^ { n } \right) , \quad \mathrm { w h e r e ~ } \boldsymbol { \tau } _ { \mathrm { p r o } } ^ { n } \sim \mathcal { D } ^ { n } ,
$$

Different from AD in Eq. (10), DPT requires labeling optimal actions for query states to construct the offline dataset $\begin{array} { r } { \sum _ { n } \sum _ { t } ( \bar { s } _ { t } ^ { n } , a _ { t } ^ { n * } ) } \end{array}$ , inheriting principles from pure imitation learning.

# E Baseline Methods

This section gives the details of the five representative baselines, including four ICRL approaches and one context-based offline meta-RL method. These baselines are thoughtfully selected as they are representative in distinctive categories. Furthermore, since our proposed T2MIR method belongs to the ICRL category, we incorporate more methods from this class as baselines for a comprehensive comparison. The detailed descriptions of these baselines are as follows:

• AD [11], is the first method to achieve ICRL through sequential modeling of offline historical data using an imitation loss. By employing a causal transformer with sufficiently large across-episodic contexts to imitate gradient-based RL algorithms, AD learns improved policies for new tasks entirely in context without requiring external parameters updating.   
• DPT [12], is an ICRL method that models contextual trajectories via supervised learning to predict optimal actions. After pretraining on offline datasets, DPT provides contextual learning capabilities for new tasks, enabling online exploration and offline decision-making given query states and contextual prompts.   
IDT [13], is an ICRL method that simulates high-level trial-and-error processes. It introduces an innovative architecture comprising three modules: Making Decisions, Decisions to Go, and Reviewing Decisions. These modules generate high-level decisions in an autoregressive manner to guide low-level action selection. Built upon transformer models, IDT can address complex decision-making in long-horizon tasks while reducing computational costs.   
• DICP [15], combines model-based reinforcement learning with previous ICRL algorithms like AD and IDT. By jointly learning environment dynamics and policy improvements in context, DICP employs a transformer architecture to perform model-based planning and decision-making without updating model parameters Furthermore, DICP generates actions by simulating potential future states and predicting long-term returns.   
• UNICORN [42], is a context-based offline meta-RL algorithm grounded in information theory. It proposes a unified information-theoretic framework, which focuses on optimizing different approximation bounds of the mutual information objective between task variables and their latent representations. Leveraging the information bottleneck principle, it derives a novel general and unified task representation learning objective, enabling the acquisition of robust task representations.

To ensure a fair comparison, all baselines are adjusted to an aligned setting, where test datasets are not available for policy evaluation. We also standardize the size and quality of the offline datasets for all baselines.

In our experimental setup, AD faces difficulties in distilling effective policy improvement operators due to the scarcity of available offline historical data. Thus, we use an enhanced version of AD that incorporates a trajectory-ranking mechanism based on cumulative rewards, inspired by AT [65].

# F Network Architecture and Hyperparameters of T2MIR

This section gives details of the architecture and hyperparameters of T2MIR implementations as follows.

Router Network. We implement the router network using a multi-layer perceptron (MLP) architecture without bias. Specifically, the router contains two linear layers with Tanh as the activation function between them. The first linear maps hidden state $h$ to a n_experts-dim vector along with the Tanh activation, and the second linear maps the n_experts-dim vector to another n_experts-dim vector as the output of router.

Architecture of T2MIR. We implement the T2MIR-AD based on causal transformer akin to AMAGO [45] with Flash Attention [56]. For T2MIR-DPT, we build our T2MIR framework upon the transformer architecture in DPT [12], flatten the trajectories into state-action-reward sequence as input. Specifically, we employ separate embeddings for states, action, and rewards, adding a learnable positional embedding based on timesteps. Each block employs a multi-head self-attention module followed by a feedforward network or a MoE layer with GELU activation [66]. For action prediction, we employ a linear to map the output of transformer blocks to an action vector with a Tanh activation.

Table 6: Hyperparameters in training process of T2MIR-AD using Mixed datasets.   
Table 7: Hyperparameters in training process of T2MIR-DPT using Mixed datasets.   
Table 6 and Table 7 show the detailed hyperparameters used for T2MIR-AD and T2MIR-DPT using Mixed datasets, respectively.

Compute. We train our models on one Nvidia RTX4080 GPU with the Intel Core i9-10900X CPU and 256G RAM. The training process takes about 0.5-3 hours, depending on the complexity of the environments. Compared with T2MIR-free backbones, T2MIR takes a lightly higher computational cost during the training process, but it requires less computational resources during task inference.

# G Analysis of Hyperparameters and T2MIR Architecture

# G.1 Hyperparameter Analysis

Analysis of Expert Configurations on T2MIR-DPT. We also investigate different expert configurations on T2MIR-DPT, as shown in Figure 7. Table 8 and Table 9 give the numerical results of T2MIR with different expert configurations in token- and task-wise MoE, respectively. For token-wise MoE, as same as T2MIR-AD, the results show that moderate configuration (2/6) outperforms both smaller (1/3) and larger (4/12) settings. For task-wise MoE, the performance improves with the increase number of total experts, and tends to be stable.

Weight of InfoNCE Loss. We investigate the influence of the loss weight of InfoNCE loss in task-wise MoE, the results are shown in Figure 9 and Table 10. The performance of T2MIR is not sensitive to small weights. But when the InfoNCE loss weight is set to 0.1, it gains an obvious decrease. We suppose this is because the final loss of $\mathcal { L } _ { \mathrm { c o n t r a s t i v e } }$ in Eq. (7) has same magnitude with imitation loss $\mathcal { L } ( \boldsymbol { \theta } )$ in Eq. (10) and Eq. (11), and it disturbs the overall learning process.

# G.2 Architecture Analysis

Position of MoE Layer. Further more, we explore how the placement of the MoE layer affects performance. We substitute the feedforward network in one transformer block with MoE layer and study three settings of different positions: bottom, middle and top, where the MoE layer is used in the first, $\begin{array} { l } { { \frac { L } { 2 } } } \end{array}$ -th and last transformer block, respectively. Figure 10 and Table 11 present the results, where substituting the feedforward network in the last transformer block with MoE layer (top) gets more stable performance.

Table 8: Numerical results of T2MIR with varying expert numbers in token-wise MoE. Best in bold.   
Table 9: Numerical results of T2MIR with varying expert numbers in task-wise MoE. Best in bold.   
Figure 9: Test return curves of T2MIR with different contrastive loss weights.

Table 10: Numerical results of T2MIR with different loss weights of InfoNCE loss, i.e., numerical results of best performance from Figure 9. Best result in bold.   
Importance of Balance and InfoNCE Loss. We conduct further ablation studies to investigate the respective impacts of additional losses used to balance the experts. We compare T2MIR-AD to three ablations: 1) $\mathtt { w } / \mathtt { o }$ balance_loss, omitting balance loss (Eq. (3)) in token-wise MoE, while retaining InfoNCE loss in task-wise MoE; 2) $\mathtt { w } / \mathtt { o }$ infonce_loss, omitting InfoNCE loss (Eq. (7)) in task-wise MoE, while retaining balance loss in token-wise MoE; and 3) w/o aux_loss, omitting both balance loss and InfoNCE loss. For the ablation studies, we just omit the additional losses while keeping the token- and task-wise MoE architectures. The numerical results in Table 12 show that both balance loss and InfoNCE loss play significant roles in T2MIR’s superior performance. Ablating the balance loss will cause a bit more performance degradation than ablating the InfoNCE loss.

Architecture of Token-wise MoE. To quantify the challenge incurred by the semantic discrepancy among states, actions, and rewards, we completely isolate the multi-modality issue and manually design a MoE structure where state-action-reward tokens are routed to three experts by a heuristic gating scheme, i.e., one expert for one modality. The results in Table 13 show that the heuristic gating mechanism contributes to performance improvement, while T2MIR achieves a more pronounced enhancement by automatically routing state-action-reward tokens. The enhancement achieved by transitioning from heuristic routing to automatic routing may stem from a more flexible approach to processing the integrated information generated after the attention mechanism. The results again demonstrate the significant challenge induced by the semantic discrepancy across multi-modal tokens in the state-action-reward sequence, and the significant superiority of token-wise MoE architecture.

Figure 10: Test return curves of T2MIR with different positions of MoE layer.

Table 11: Numerical results of T2MIR with different positions of MoE layer, i.e., numerical results of best performance from Figure 10. Best result in bold.

Table 12: Numerical results of ablation study on the importance of balance and InfoNCE loss on T2MIR-AD using Mixed datasets. Best result in bold.   
Table 13: Numerical results of different architectures of token-wise MoE on T2MIR-AD using Mixed datasets. Best result in bold.   
# H Robustness to OOD Setups

# H.1 Robustness to OOD test tasks

We conduct new experiments to evaluate T2MIR’s capability to handle OOD test tasks on Cheetah-Vel against baselines. The goal velocities of training tasks are uniformly sampled from $U [ 0 . 0 7 5 , 3 ]$ , but during testing we sample OOD tasks from $U [ 3 . 1 , 3 . 3 ]$ . The results in Table 14 demonstrate T2MIR’s consistent superiority even when dealing with OOD test tasks.

# H.2 Robustness to OOD Offline Prompt Data

In our main experiments in Sec. 5.1, we evaluate T2MIR and baselines via direct online interaction with the test environment, without access to any offline data. That is, the prompts or contexts are generated from online environment interactions to infer task beliefs during testing. In this section, we have conducted new experiments to evaluate T2MIR-DPT’s robustness to OOD offline data as the test prompt. Specifically, we employ a random behavior policy to interact with the environment and collect one trajectory as the offline prompt. The results in Table 15 demonstrate T2MIR’s consistent superiority even when prompted with OOD offline data.
