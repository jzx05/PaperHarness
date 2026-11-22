# 3 Methodology

## Figure caption (what the figure must convey)

Figure 1: Framework of MAT-Agent: a multi-agent system that dynamically selects training strategies (augmentation, optimizer, scheduler, loss) based on current and historical training states to optimize multi-label classification.

## Method section

# 3 Methodology

# 3.1 Sequential Decision Formulation for MLIC Training Optimization

We formulate the training of a multi-label image classification (MLIC) model with parameters $\Theta _ { M }$ as a sequential decision-making process. At each decision step $t$ (e.g., per training epoch or fixed iteration interval), the system resides in a training state $s _ { t } \in S$ , which encapsulates key information regarding model learning progress, data characteristics, and training dynamics at time $t$ .

Based on $s _ { t }$ , MAT-Agent selects a composite action $\mathbf { C } _ { t } \in \mathcal { C }$ that defines the training configuration to pplied in the next stage. T, learning rate scheduler configuration inclu, and loss function data augmentation policy . $\mathcal { T } _ { a u g } ^ { ( t ) }$ , optimizer ${ \mathcal { O } } ^ { ( t ) }$ $S _ { l r } ^ { ( t ) }$ $\mathcal { L } _ { l o s s } ^ { ( t ) }$

After executing one training step under $\mathbf { C } _ { t }$ , the system transitions to a new state $s _ { t + 1 }$ and receives a scalar reward $R _ { t + 1 } = R ( s _ { t } , { \bf C } _ { t } , s _ { t + 1 } )$ , which measures the immediate contribution of the chosen configuration to model improvement and training stability. The goal of MAT-Agent is to learn an optimal joint policy $\{ \pi _ { k } ^ { * } \} _ { k = 1 } ^ { N }$ , where $N = 4$ corresponds to the number of training components (each managed by an individual agent $k$ ), in order to maximize the expected cumulative discounted reward:

$$
J ( \{ \theta _ { k } \} _ { k = 1 } ^ { N } ) = \mathbb { E } _ { \{ \pi _ { k } ( \cdot | s _ { t } ; \theta _ { k } ) \} _ { k = 1 } ^ { N } , p ( s _ { t + 1 } | s _ { t } , \mathbf { C } _ { t } ) } \left[ \sum _ { t = 0 } ^ { T } \gamma ^ { t } R _ { t + 1 } \right]
$$

Here, $\{ \theta _ { k } \} _ { k = 1 } ^ { N }$ denotes the set of learnable parameters of all agent policies. The expectation $\mathbb { E }$ is taken over both the policy-induced action distributions $\pi _ { k } ( \cdot | s _ { t } ; \theta _ { k } )$ and the environment’s state transition probabilities $p ( s _ { t + 1 } | s _ { t } , \mathbf { C } _ { t } )$ . The discount factor $\gamma \in [ 0 , 1 ]$ controls the trade-off between immediate and future rewards, and $T$ is the total number of decision steps. This objective formally defines the learning target of MAT-Agent: to iteratively adapt the agent policies $\{ \pi _ { k } \}$ such that the induced configuration sequence $\{ \mathbf { C } _ { t } \}$ maximizes the cumulative expected return over the training horizon.

# 3.2 MAT-Agent: Framework, Actions, and State Representation

As shown in Figure 3.1, our MAT-Agent is designed as a Multi-Agent System (MAS) that performs decentralized control and coordinated learning to dynamically orchestrate the multi-label image classification (MLIC) training process. The system targets $N = 4$ critical training components known to significantly influence model performance and require adaptive control. We formalize these components as a set $\boldsymbol { \mathcal { K } } = \{ k _ { i } \} _ { i = 1 } ^ { N }$ , where $k _ { 1 } = \mathrm { A U G }$ (data augmentation), $k _ { 2 } = \mathrm { O P T }$ (optimizer selection), $k _ { 3 } = \mathrm { L R S }$ (learning rate scheduling), and $k _ { 4 } = \mathrm { L O S S }$ (loss function design).

Figure 1: Framework of MAT-Agent: a multi-agent system that dynamically selects training strategies (augmentation, optimizer, scheduler, loss) based on current and historical training states to optimize multi-label classification.

Correspondingly, MAT-Agent maintains $N$ autonomous and adaptive agents, denoted as $\{ { \mathrm { A g e n t } } _ { k } \} _ { k \in \mathcal { K } }$ . At each decision step $t$ , each agent $\mathrm { A g e n t } _ { k }$ selects an action $a _ { t } ^ { k }$ from its discrete action space Ak = {a(1)k , a(2)k , $\ddot { \mathcal { A } } _ { k } = \{ a _ { k } ^ { ( 1 ) } , a _ { k } ^ { ( 2 ) } , \ldots , a _ { k } ^ { ( M _ { k } ) } \}$ a(Mk)k }, which contains Mk = |Ak| predefined candidate strategies(The complete list of candidate strategies for each agent is provided in Supp. A.1). The joint actions of all agents collectively form the training configuration at step $t$ :

$$
\mathbf { C } _ { t } = ( a _ { t } ^ { \mathrm { A U G } } , a _ { t } ^ { \mathrm { O P T } } , a _ { t } ^ { \mathrm { L R S } } , a _ { t } ^ { \mathrm { L O S S } } )
$$

As a result, the global configuration space $\mathcal { C }$ explored by the system is the Cartesian product of the individual action spaces:

$$
\mathcal { C } = \mathcal { A } _ { \mathrm { A U G } } \times \mathcal { A } _ { \mathrm { O P T } } \times \mathcal { A } _ { \mathrm { L R S } } \times \mathcal { A } _ { \mathrm { L O S S } } , \quad \vert \mathcal { C } \vert = \prod _ { k \in \mathcal { K } } \vert \mathcal { A } _ { k } \vert
$$

To enable effective and adaptive decision-making, MAT-Agent constructs a comprehensive state representation. At each step $t$ , the instantaneous state of the system is represented by a $D$ -dimensional real-valued vector $s _ { t } \in \dot { S } \subseteq \mathbb { R } ^ { D }$ , encapsulating both the performance of the MLIC model (with parameters $\Theta _ { M } .$ ) and dynamic characteristics of the training process. The state vector is structured as: aver $s _ { t } ~ = ~ [ s _ { t } ^ { \mathrm { p e r f } } ; s _ { t } ^ { \mathrm { d y n } } ; s _ { t } ^ { \mathrm { d a t a } } ]$ re, inc $s _ { t } ^ { \mathrm { p e r f } }$ captures performance indicators such as validas training dynamics such as training/validation loss , $m A P _ { t } ^ { \mathrm { v a l } }$ $s _ { t } ^ { \mathrm { d y n } }$ $L _ { t } ^ { \mathrm { t r a i n } } , L _ { t } ^ { \mathrm { v a l } }$ loss change $\Delta L _ { t } ^ { \mathrm { v a l } }$ , and gradient statistics of the training loss with respect to model parameters $g _ { t } = \nabla _ { \Theta _ { M } } L _ { t } ^ { \mathrm { t r a i n } }$ (e.g., $L _ { 2 }$ norm $| | g _ { t } | | _ { 2 } )$ , as well as relative update magnitudes; $s _ { t } ^ { \mathrm { d a t a } }$ includes datasetspecific descriptors such as average texture richness of current samples.

To support temporal reasoning, the actual agent input is an extended state representation $\mathcal { T } _ { t }$ , formed by aggregating both current and historical observations(Details on the construction of $\mathcal { T } _ { t }$ and the full feature set for $s _ { t }$ can be found in Supp. A.2).

# 3.3 Decision-Making and Learning of Decentralized Adaptive Agents

Each agent $\mathrm { A g e n t } _ { k }$ $( k \in \mathcal { K } )$ ) in MAT-Agent independently learns a parameterized decision policy $\pi _ { k } \big ( a ^ { k } | \mathcal { T } _ { t } ; \theta _ { k } \big )$ that maps the extended state representation $\mathcal { T } _ { t }$ to an optimal action $a _ { t } ^ { k } \in \mathcal A _ { k }$ . We adopt a value-based reinforcement learning framework, specifically building upon Deep Q-Networks (DQN) and its variants. The core objective is to train each agent to approximate a state-action value function $Q _ { k } ( \mathcal { T } _ { t } , a ; \theta _ { k } )$ , estimating the expected cumulative reward of taking action $a$ in state $\mathcal { T } _ { t }$ . This function is realized by a deep neural network parameterized by $\theta _ { k }$ , taking $\mathcal { T } _ { t }$ as input and outputting $\mathrm { Q }$ -values for all discrete actions $a \in \mathcal A _ { k }$ (The specific architectures of these Q-networks are described in Supp. A.3).

To balance exploration and exploitation, agents employ an $\epsilon$ -greedy strategy: with probability $1 - \epsilon _ { t }$ , the agent selects the action with the highest $\mathrm { Q }$ -value, $a _ { t } ^ { k } = \operatorname { a r g m a x } _ { a \in \bar { \mathcal { A } } _ { k } } Q _ { k } ( \mathcal { T } _ { t } , \bar { a } ; \theta _ { k } )$ ; with probability $\epsilon _ { t }$ , it samples an action randomly from $\mathcal { A } _ { k }$ . The exploration rate $\epsilon _ { t }$ decays over time to promote early exploration and later convergence. To further improve exploration, a curiosity-driven intrinsic reward mechanism is introduced based on prediction error of state transitions.

For stable and efficient training, we integrate experience replay and target Q-networks. The agent’s experiences, represented as tuples $( \mathbb { Z } _ { j } , a _ { j } ^ { \bar { k } } , R _ { j + 1 } , \mathbb { Z } _ { j + 1 } )$ , are stored in a shared (or individual) replay buffer $\mathcal { D }$ . Mini-batches are sampled from $\mathcal { D }$ to update the Q-network parameters $\theta _ { k }$ . The update minimizes the temporal difference (TD) error with the following loss:

$$
L _ { j } ( \theta _ { k } ) = \left( y _ { j } - Q _ { k } ( \mathcal { T } _ { j } , a _ { j } ^ { k } ; \theta _ { k } ) \right) ^ { 2 }
$$

The TD target $y _ { j }$ is computed as:

$$
y _ { j } = R _ { j + 1 } + \gamma \operatorname* { m a x } _ { a ^ { \prime } \in \mathcal { A } _ { k } } Q _ { k } ( \mathbb { Z } _ { j + 1 } , a ^ { \prime } ; \theta _ { k } ^ { - } )
$$

where $R _ { j + 1 }$ is the global reward obtained from executing the joint action $\mathbf { C } _ { j }$ (which includes $a _ { j } ^ { k }$ ), $\gamma$ is the discount factor, and $Q _ { k } ( \mathbb { Z } _ { j + 1 } , a ^ { \prime } ; \theta _ { k } ^ { - } )$ is the target Q-network estimate.

The Q-network is optimized by minimizing the expected TD loss $\mathbb { E } [ L _ { j } ( \theta _ { k } ) ]$ using optimizers such as Adam. The shared reward signal $R _ { t + 1 }$ evaluates the overall effectiveness of a joint training configuration after each epoch. We define a composite reward function:

$$
R _ { t + 1 } = w _ { \mathrm { m a p } } \cdot f ( \Delta \mathrm { m A P } _ { t } ) + w _ { \mathrm { s t a b } } \cdot \mathrm { S t a b i l i t y } _ { t } + w _ { \mathrm { c o n v } } \cdot \mathrm { C o n v e r g e n c e } _ { t } - w _ { \mathrm { p e n } } \cdot \mathrm { P e n a l t y } _ { t }
$$

Here, $\Delta \mathrm { m A P } _ { t }$ measures change in validation accuracy, with $f ( \cdot )$ shaping the reward to boost significant improvements. Stability $\mathbf { \Psi } _ { t }$ inversely relates to loss fluctuation; Convergence $\dot { \boldsymbol { \mathbf { \ell } } } _ { t }$ tracks convergence speed (e.g., loss reduction rate); and Penaltyt penalizes unstable or computationally expensive configurations. The weights $w _ { \mathrm { m A P } } , w _ { \mathrm { s t a b } } , w _ { \mathrm { c o n v } } , w _ { \mathrm { p e n } }$ are used to balance optimization objectives, ensuring that all agents align toward maximizing overall training efficiency(The precise mathematical definitions for each component of $R _ { t + 1 }$ and the specific values used for the weights are detailed in Supp. A.4).

# 3.4 Dynamic Training Configuration Generation and MLIC Model Update

MAT-Agent operates as an iterative closed-loop learning and control framework designed to dynamically optimize the training process of multi-label image classification (MLIC). At each decision step $t$ , this loop proceeds through the following key stages:

First, the system performs comprehensive perception of the current training environment to extract and construct an informative extended state representation $\mathcal { T } _ { t }$ , which serves as critical contextual input for downstream intelligent decisions. Conditioned on this shared and dynamically updated state $\mathcal { T } _ { t }$ , each autonomous agent $\mathbf { A g e n t } _ { k }$ $( k \in \mathcal { K } )$ activates its online-learned, parameterized policy $\pi _ { k } ( \cdot | \mathcal { T } _ { t } ; \theta _ { k } )$ to independently select an optimal training action $a _ { t } ^ { k } \in \mathcal A _ { k }$ . These distributed decisions are then efficiently integrated to form the global training configuration for the current step:

$$
\mathbf { C } _ { t } = ( a _ { t } ^ { \mathrm { A U G } } , a _ { t } ^ { \mathrm { O P T } } , a _ { t } ^ { \mathrm { L R S } } , a _ { t } ^ { \mathrm { L O S S } } ) .
$$

This dynamically assembled configuration $\mathbf { C } _ { t }$ serves as the "execution plan" for the next training cycle and is immediately applied to guide the optimization of the main MLIC model (parameterized by $\Theta _ { M }$ ). The resulting training step updates $\Theta _ { M }$ accordingly.

After completing the training iteration, the system evaluates the observed outcomes and environmental shifts, thereby calculating the next system state $s _ { t + 1 }$ (and corresponding extended state $\mathcal { T } _ { t + 1 }$ ) and computing a global reward signal $R _ { t + 1 }$ . This scalar reward quantitatively measures the effectiveness and impact of the executed configuration $\mathbf { C } _ { t }$ .

Each agent $\mathbf { A g e n t } _ { k }$ then uses the full interaction tuple $( \mathcal { T } _ { t } , a _ { t } ^ { k } , R _ { t + 1 } , \mathcal { T } _ { t + 1 } )$ to update its internal policy network parameters $\theta _ { k }$ via the learning algorithm detailed in Section 3.3. This adaptive cycle of perceptio $\iota  d e c i s i o n  e x e c u t i o n  e \nu a l u a t i o n  l e$ earning repeats iteratively, enabling MAT-Agent to capture and respond to the non-stationary nature of the training landscape.

It is worth noting that MAT-Agent does not alter the low-level parameter update rule (e.g., gradient descent mechanics) of the main model $\Theta _ { M }$ . Instead, it improves the overall quality and effectiveness of this optimization process by dynamically selecting high-level training configurations $\mathbf { C } _ { t }$ , thereby steering the MLIC model toward better generalization and higher stability $L _ { \mathrm { m e m } }$ (see Supp. A.2 for layer selection criteria).
