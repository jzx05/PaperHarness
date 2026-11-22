# 3 Method

## Figure caption (what the figure must convey)

Figure 2: Algorithm diagram of SWM-AP. The Social World Model (SWM) utilizes a Posterior Trait Tracker to infer latent agent traits from full trajectories, which subsequently aid in predicting the future states of background agents. Concurrently, the Mechanism Design Policy employs a Prior Trait Tracker for real-time inference of agent traits based on partial history, informing its mechanism design. Interactions between the policy and the learned SWM, leveraging imagined trajectories, enhance sample efficiency for policy learning.

## Method section

# 3 Method

In this paper, we propose a Social World Model-Augmented Mechanism Design Policy Learning (SWM-AP) approach, as illustrated in Figure 2 and Algorithm 1. In Subsection 3.1, we formally define the research problem through decision-making processes. Subsection 3.2 details the learning architecture of our SWM-AP approach, including the specifics of the Social World Model with its hidden trait inference tracker, and the training of the Mechanism Design Policy. Subsection 3.3 provides theoretical justification via ELBO derivation for our approach combining latent trait inference with world model learning, demonstrating the feasibility of jointly learning latent traits and system dynamics, thereby supporting our approach of using trait inference to enhance the state prediction accuracy.

# 3.1 Problem Formulation

We formalize AI-driven mechanism design as an episodic Markov game between an institutional planner (principal) and a population of background agents. The principal operates as an algorithmic policy designer that dynamically deploys incentive mechanisms to optimize social welfare(the sum of all the background agents’ returns). Each background agent maintains a fixed trait (such as skill or preference), which regulates the agent’s response to the mechanism and shapes its behavior during interactions with other agents. These traits are private and unobservable to the principal, constituting a central challenge for adaptive mechanism design.

This problem can be succinctly summarized by the tuple $\langle N , \{ \mathcal { M } _ { i } \} , S ^ { \mathrm { o b s } } , \mathcal { A } , P , R ^ { \mathrm { s o c } } , \gamma \rangle$ . Here, $N$ is the number of background agents, each agent $i$ with a latent trait $m ^ { i } \in { \mathcal { M } } _ { i }$ . $S ^ { \mathrm { { o b s } } }$ represents the principal’s comprehensive observation space, encompassing background agents’ states $( \hat { s } ^ { \hat { 1 } } , . . . s ^ { N } )$ that are visible to principal (like agents’ locations) and global environment state $s ^ { E }$ (like the distribution of resources). The principal acts by selecting a mechanism policy $\pi \sim \Pi ( \pi | s ^ { \mathrm { o b s } } )$ , while each background agent $i$ takes action following its policy $\phi _ { i } ( a ^ { i } | s ^ { \mathrm { o b s } } , \pi , \overline { { { m } } } ^ { i } )$ . The system transition function $P$ describes how observations evolve given current observations and the deployed mechanism policy. That is

$$
s _ { t + 1 } ^ { \mathrm { o b s } } \sim P ( s _ { t + 1 } ^ { \mathrm { o b s } } | s _ { t } ^ { \mathrm { o b s } } , \pi _ { t } ) .
$$

The principal infers the system transition function $P$ and learns a mechanism policy $\pi$ to maximize the expected cumulative social welfare

$$
\operatorname* { m a x } _ { \pi } \mathbb { E } \left[ \sum _ { t = 0 } ^ { \infty } \gamma ^ { t } r _ { t } ^ { s o c } \right] ,
$$

where $\textstyle r ^ { \mathrm { s o c } } = \sum _ { i } r ^ { i }$ is principal’s reward, named the social welfare, $r ^ { i } = R ^ { i } ( s ^ { \mathrm { o b s } } , a ^ { 1 } , . . . , a ^ { N } )$ is the reward of background agent $i$ , and $\gamma$ is the discount factor.

Thus, our formulation of AI-driven mechanism design presents two fundamental departures from classical mechanism design theory. 1) Principal has no prior knowledge of background agents’ behavior patterns, which adaptively respond to the policies of principal and other background agents. Principal needs to conduct online inference of these patterns through interactions with them. 2) Agents exhibit heterogeneity, possessing diverse and persistent latent traits that individually shape their behaviors. Consequently, the principal must infer these distinct agent-specific traits and behavioral patterns from interaction trajectories, rather than relying on aggregated or homogeneous population models.

# 3.2 Social World Model-Augmented Mechanism Design Policy Learning

Our approach to AI-driven mechanism design problems within heterogeneous and dynamic multiagent systems, termed Social World Model-Augmented Mechanism Design Policy Learning (SWMAP), leverages a model-based reinforcement learning framework. The core of our method consists of two primary, interconnected components: a Social World Model (SWM) that learns the complex dynamics of state transition, and a Mechanism Design Policy that learns to deploy optimal incentive mechanisms. This overall architecture is designed to address the challenge of unobservable agent traits and to maximize social welfare with a minimized sample.

Social World Model: SWM is tasked with learning a comprehensive model of the state transition function. Specifically, given the current observation $s _ { t } ^ { \mathrm { o b s } }$ , the deployed mechanism $\pi _ { t }$ , and an estimate of the agents’ latent traits $\hat { \mathbf { m } } = ( \hat { m } ^ { 1 } , . . . , \hat { m } ^ { N } )$ , SWM learns to predict the next observation $s _ { t + 1 } ^ { \mathrm { o b s } }$ and the immediate social welfare $\boldsymbol { r } _ { t } ^ { \mathrm { s o c } }$ .

An important component of SWM is the Posterior Trait Tracker. Since the background agents’ traits m are latent, accurate modeling of environment dynamics necessitates inferring these traits. The Posterior Trait Tracker is designed to infer these latent traits, $\hat { \bf m } _ { \mathrm { p o s t } }$ , by analyzing complete interaction trajectories $\tau = ( s _ { 0 } ^ { \mathrm { o b s } } , \pi _ { 0 } , r _ { 0 } ^ { \mathrm { s o c } } , \dots , s _ { T } ^ { \mathrm { o b s } } , \pi _ { T } , r _ { T } ^ { \mathrm { s o c } } )$ collected during training. This module processes entire trajectory segments to capture long-term behavioral patterns indicative of the underlying traits. SWM, including its state prediction component, is then trained by minimizing the discrepancy between its predicted future states and the actual observed states, utilizing these inferred traits $\hat { \bf { m } } _ { \mathrm { { p o s t } } }$ The objective function of SWM can be expressed as:

Figure 2: Algorithm diagram of SWM-AP. The Social World Model (SWM) utilizes a Posterior Trait Tracker to infer latent agent traits from full trajectories, which subsequently aid in predicting the future states of background agents. Concurrently, the Mechanism Design Policy employs a Prior Trait Tracker for real-time inference of agent traits based on partial history, informing its mechanism design. Interactions between the policy and the learned SWM, leveraging imagined trajectories, enhance sample efficiency for policy learning.

$$
J _ { \mathrm { S W M } } ( \psi , \phi ) = \mathbb { E } _ { \tau \sim D } \left[ \sum _ { t } \| \hat { s } _ { t + 1 } ^ { \mathrm { o b s } } ( s _ { t } ^ { \mathrm { o b s } } , \pi _ { t } , \hat { \mathbf { m } } _ { \mathrm { p o s t } } ) - s _ { t + 1 } ^ { \mathrm { o b s } } \| _ { 2 } ^ { 2 } + c D _ { K L } \left( p ( \hat { \mathbf { m } } _ { \mathrm { p o s t } } ) \| U \left( \mathbf { m } \right) \right) \right] .
$$

Here, $J _ { \mathrm { S W M } } ( \psi , \phi )$ represents the loss function for SWM with parameters $\psi$ and the Posterior Trait Tracker with parameters $D$ of past experiences. $\phi$ $\hat { s } _ { t + 1 } ^ { \mathrm { o b s } }$ . The expectation is the next state observation predicted by SWM, conditioned on the $\mathbb { E } _ { \tau \sim D }$ is taken over trajectories $\tau$ sampled from a dataset current state $s _ { t } ^ { \mathrm { o b s } }$ , mechanism $\pi _ { t }$ , and the traits $\hat { \bf m } _ { \mathrm { p o s t } }$ inferred by the Posterior Trait Tracker. $s _ { t + 1 } ^ { \mathrm { o b s } }$ is the actual observed next state. The term $\| \cdot \| _ { 2 } ^ { 2 }$ denotes the squared L2 norm (Euclidean distance), measuring the prediction error. $p ( \hat { \mathbf { m } } _ { \mathrm { p o s t } } )$ is the probability output by the Posterior Trait Tracker, while $U ( \mathbf { m } )$ is the uniform distribution for every element in m. $c$ is the regularization coefficient. This joint optimization allows SWM to learn environment dynamics that are conditioned on a rich understanding of agent traits.

Mechanism Design Policy: The Mechanism Design Policy, denoted as $\Pi ( \pi _ { t } | s _ { t } ^ { \mathrm { o b s } } , \hat { \mathbf { m } } _ { \mathrm { p r i o r } } )$ , is responsible for selecting and deploying incentive mechanisms $\pi _ { t }$ to maximize the expected cumulative discounted social welfare, as defined in Equation 2. This policy is trained using PPO [29], interacting with the environment (either real or simulated by SWM) to gather experiences. The social welfare $\boldsymbol { r } _ { t } ^ { \mathrm { s o c } }$ serves directly as the reward signal for policy updates.

A critical challenge during policy deployment is that complete future trajectories are unavailable for the Posterior Trait Tracker. To address this, the policy component incorporates a Prior Trait Tracker. This module is trained to perform real-time inference of background agents’ traits, $\hat { \mathbf { m } } _ { \mathrm { p r i o r } }$ , based on the historically observed partial trajectory up to timestep $t$ , i.e., $( s _ { 0 } ^ { \mathrm { o b s } } , \pi _ { 0 } , \ldots , s _ { t } ^ { \mathrm { o b s } } )$ . The Prior Trait Tracker is trained in a supervised fashion, typically by minimizing the discrepancy between its predictions $\hat { \mathbf { m } } _ { \mathrm { p r i o r } , t }$ and the "ground truth" traits $\hat { \mathbf { m } } _ { \mathrm { p o s t } }$ inferred by the Posterior Trait Tracker from complete trajectories during offline training. For example, a common objective is to minimize a cross-entropy loss if traits are categorical or a mean squared error if traits are continuous, at each

step:

$$
J _ { \mathrm { P r i o r } } ( \xi ) = \mathbb { E } _ { \tau \sim D } \left[ \sum _ { t } L ( \hat { \mathbf { m } } _ { \mathrm { p r i o r } , t } ( s _ { \leq t } ^ { \mathrm { o b s } } , \pi _ { < t } , \mathbf { a } _ { < t } ) , \hat { \mathbf { m } } _ { \mathrm { p o s t } } ) \right] .
$$

Here, $J _ { \mathrm { P r i o r } } ( \xi )$ is the loss for the Prior Trait Tracker with parameters $\xi$ . $L$ is loss function comparing the prior tracker’s estimate at time $t$ , $\hat { \mathbf { m } } _ { \mathrm { p r i o r } , t }$ , which is based on observations up to $t$ , with the more accurate posterior estimate $\hat { \mathbf { m } } _ { \mathrm { p o s t } }$ derived from the full trajectory.

During online interaction (policy execution), the inferred trait $\hat { \mathbf { m } } _ { \mathrm { p r i o r } }$ from the Prior Trait Tracker is fed as input to both the Mechanism Design Policy $\Pi$ (to inform its decision-making) and to SWM (when SWM is used for generating imagined trajectories). This allows the policy to adapt its mechanism design strategy dynamically based on its evolving understanding of the agents’ latent traits. Furthermore, the policy interacts with the learned SWM to enhance sample efficiency. For instance, SWM can generate simulated rollouts under different candidate mechanisms, allowing the policy to be refined with significantly more data than direct environment interaction alone would permit. The Prior Trait Tracker’s output can also be a probability distribution over possible traits, reflecting its prediction certainty, which the policy can leverage for more robust strategy learning [40]. This two-pronged approach, combining a world model that understands agent traits with a policy that leverages this understanding for real-time adaptation and efficient learning, forms the backbone of our method.

# 3.3 Theoretical Analysis

We derive the Evidence Lower Bound (ELBO) to provide a theoretical basis for unsupervised learning of latent agent traits from interaction data, within the episodic framework defined in subsection 3.1.

We denote the principal’s trajectory as $\tau = ( s _ { 0 } ^ { \mathrm { o b s } } , \pi _ { 0 } , s _ { 1 } ^ { \mathrm { o b s } } , \pi _ { 1 } , \cdot \cdot \cdot , s _ { T - 1 } ^ { \mathrm { o b s } } , \pi _ { T - 1 } , s _ { T } ^ { \mathrm { o b s } } )$ , the joint actions as ${ \bf a } _ { t } = ( a _ { t } ^ { 1 } , \cdots , a _ { t } ^ { N } )$ , and the joint traits as $\mathbf { m } = ( m ^ { 1 } , \cdots , m ^ { N } )$ . We assume the joint distribution of $\tau$ and $\mathbf { m }$ follows a generative process:

$$
\mathfrak { p } ( \tau , \mathbf { m } ) = \mathfrak { p } ( \mathbf { m } ) \mathfrak { p } ( s _ { 0 } ^ { \mathrm { o b s } } ) \prod _ { t = 0 } ^ { T - 1 } p ( \pi _ { t } | s _ { \leq t } ^ { \mathrm { o b s } } ) \int _ { \mathbf { a } _ { t } } \left( \mathfrak { p } ( s _ { t + 1 } ^ { \mathrm { o b s } } | s _ { t } ^ { \mathrm { o b s } } , \pi _ { t } , \mathbf { a } _ { t } , \mathbf { m } ) \left( \prod _ { i = 1 } ^ { N } \beta _ { i } ( a _ { t } ^ { i } | s _ { t } ^ { i } , \mathfrak { m } ^ { i } , \pi _ { t } ) \right) \right) d \mathbf { a } _ { t } ,
$$

where $p ( \mathbf { m } )$ is the prior of the joint traits, and $\beta _ { i } ( \cdot | s _ { t } ^ { i } , m ^ { i } , \pi _ { t } )$ is the agent’s fixed policy conditioned on its trait $\dot { m } ^ { i }$ the deployed mechanism $\pi _ { t }$ .

The world model $p _ { \psi } ( s _ { t + 1 } ^ { \mathrm { o b s } } | s _ { t } , \pi _ { t } , \mathbf { m } )$ approximates the dynamics $\begin{array} { r l } & { \int _ { \mathbf { a } _ { t } } \left( p ( s _ { t + 1 } ^ { \mathrm { o b s } } | s _ { t } ^ { \mathrm { o b s } } , \pi _ { t } , \mathbf { a } _ { t } , \mathbf { m } ) \left( \prod _ { i = 1 } ^ { N } \beta _ { i } ( a _ { t } ^ { i } | s _ { t } ^ { i } , \mathbf { m } , \pi _ { t } ) \right) \right) d \mathbf { a } _ { t } } \end{array}$ . The policy of the principal $\Pi _ { \theta } ( \pi _ { t } | s _ { \leq t } )$ provides $p ( \pi _ { t } | s _ { \leq t } )$ . Thus, the likelihood is estimated as

$$
p _ { \psi , \theta } ( \tau | \mathbf { m } ) = p ( s _ { 0 } ^ { \mathrm { o b s } } ) \prod _ { t = 0 } ^ { T - 1 } \Pi _ { \theta } ( \pi _ { t } | s _ { \le t } ^ { \mathrm { o b s } } ) p _ { \psi } ( s _ { t + 1 } ^ { \mathrm { o b s } } | s _ { t } ^ { \mathrm { o b s } } , \pi _ { t } , \mathbf { m } ) .
$$

To generate new trajectories, we need to sample $\mathbf { m }$ from the posterior $p ( \mathbf { m } | \tau )$ rather than the prior $p ( \mathbf { m } )$ . However, $p ( \mathbf { m } | \tau )$ is intractable, and we use the Posterior Trait Tracker $q _ { \phi } ( \mathbf { m } | \tau )$ to approximate it.

To maximize the log evidence $\log p ( \tau )$ , we need to maximize the ELBO:

$$
\mathcal { L } _ { \mathrm { E L B O } } ( \phi , \psi , \theta ; \tau ) = \sum _ { \ell = 0 } ^ { T - 1 } \mathbb { E } _ { q _ { \phi } ( \mathbf { m } | \tau ) } [ \log p _ { \psi } ( s _ { t + 1 } ^ { \mathrm { o b s } } | s _ { t } ^ { \mathrm { o b s } } , \pi _ { t } , \mathbf { m } ) ]
$$

$$
+ \underbrace { \sum _ { t = 0 } ^ { T - 1 } \mathbb { E } _ { q _ { \phi } ( \mathbf { m } | \tau ) } [ \log \Pi _ { \theta } ( \pi _ { t } | s _ { \le t } ) ] } _ { p r i n c i p a l \mathrm { p o l i c y l i k e l i h o o d } } - \underbrace { D _ { K L } \big ( q _ { \phi } ( \mathbf { m } | \tau ) | | p ( \mathbf { m } ) \big ) } _ { \mathrm { r e g u l a r i z a t i o n } } .
$$

As we use the same principal policy $\Pi _ { \theta }$ to collect real trajectories and generate simulated trajectories, the principal policy likelihood is always maximized for ELBO. We minimize Equation 3 to maximize

Equation 6 under assumptions that $p ( s _ { t + 1 } ^ { \mathrm { o b s } } | s _ { t } ^ { \mathrm { o b s } } , \pi _ { t } , \mathbf { m } )$ is Gaussian and each element of $p ( \mathbf { m } )$ is uniform. Please check the derivation details in Appendix A.

# Algorithm 1 SWM-AP Learning framework

1: Initialize: Mechanism Design Policy $\Pi _ { \theta } \big ( \pi _ { t } | s _ { t } ^ { \mathrm { o b s } } , \hat { \mathbf { m } } _ { \mathrm { p r i o r } , t } \big )$ , Dynamic Model $M _ { \phi } ( \hat { s } _ { t + 1 } ^ { \mathrm { o b s } } | s _ { t } ^ { \mathrm { o b s } } , \pi _ { t } , \hat { \mathbf { m } } _ { \mathrm { p o s t } } )$ sterior Trait Tracker , Environment, Mo $q _ { \varphi } ( \hat { \mathbf { m } } _ { \mathrm { p o s t } } | \tau )$ acker $p _ { \xi } ( \hat { \mathbf { m } } _ { \mathrm { p r i o r } , t } | H _ { t } )$ $H _ { t } = ( s _ { \leq t } ^ { \mathrm { o b s } } , \pi _ { < t } , \mathbf { a } _ { < t } )$ $D _ { e n v } , D _ { m o d e l }$   
2: for NEpochs do   
3: Collect real trajectories and Prior Trait Tracker $\tau = ( s _ { 0 } ^ { \mathrm { o b s } } , \pi _ { 0 } , r _ { 0 } ^ { \mathrm { s o c } } , \dots , s _ { T } ^ { \mathrm { o b s } } , \pi _ { T } , r _ { T } ^ { \mathrm { s o c } } )$ in Environment using policy $\Pi _ { \theta }$ $p _ { \xi }$ $D _ { e n v }$   
4: Jointly train Posterior Trait Tracker $q _ { \varphi }$ and Dynamic Model $M _ { \phi }$ on dataset $D _ { e n v }$ , using objective based on Equation 3, implicitly training $q _ { \varphi }$ to produce $\hat { \bf \ m } _ { \mathrm { p o s t } }$ .   
5: Train Prior Trait Tracker $p _ { \xi }$ on dataset $D _ { e n v }$ , using objective based on Equation 4 to align $p _ { \xi } ( \cdot | H _ { t } )$ with $q _ { \varphi } ( \cdot | \tau )$ .   
6: Generate imagined trajectories $\hat { \tau } = ( \hat { s } _ { 0 } ^ { \mathrm { { o b s } } } , \pi _ { 0 } , \hat { r } _ { 0 } ^ { \mathrm { { s o c } } } , \ldots )$ using Dynamic Model $M _ { \phi }$ , policy $\Pi _ { \theta }$ , and Posterior Trait Tracker $p _ { \xi }$ . Store in $D _ { m o d e l }$ .   
7: Optimize policy $\Pi _ { \theta }$ using data from $D _ { e n v }$ and $D _ { m o d e l }$ , maximizing objective Equation 2 using PPO on combined data.

9: Return: Policy $\Pi _ { \theta }$ , SWM $p _ { \psi }$
