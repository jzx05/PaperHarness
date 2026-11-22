# 4 Robust Learning with Communication-Constrained Priors

## Figure caption (what the figure must convey)

Figure 1: The overall framework for communication-constrained MARL. It can be divided into three main steps: $\textcircled{1}$ Distinguishing between lossy and lossless messages by constructing communication link priors; $\textcircled{2}$ Shaping the global reward through learning Du-MIE for constrained communication; $\textcircled{3}$ Stably optimizing multi-agent policies based on MARL algorithms.

## Method section

# 4 Robust Learning with Communication-Constrained Priors

To overcome two challenges of multi-agent collaborative policy learning with lossy communication, this section will introduce our algorithmic framework, which specifically includes: (1) modeling communication-constrained priors to capture the dynamics of communication links; (2) estimating messages’ behavioral impacts to characterize the correlation between different communication messages and agent behaviors; and (3) proposing a communication-constrained MARL approach to optimize and enhance the robustness of policy learning across diverse communication environments.

# 4.1 Communication-Constrained Priors Modeling

In communication-constrained MARL, modeling constrainted communication in unknown scenarios is crucial and challenging. It is necessary not only to abstract the common problems that affect multi-agent policy learning as much as possible, but also to generalize them in different real-world scenarios. Therefore, we first propose a binary communication link parameter $\iota$ to characterize message reliability. In addition, for different scenarios, the communication link can be further formalized as follows,

$$
{ \iota } ^ { i j } = f _ { \theta _ { e } } ( s ^ { i j } ) ,
$$

where $\theta _ { e }$ is the parameter determined by the environment, and $s ^ { i j }$ is the part of the state most relevant to agents $i$ and $j$ . For different environments, $f _ { \theta _ { e } }$ can be defined manually or obtained through pretraining of binary classification tasks. In the context of specific learning, there are several approaches: (1) When addressing specific and stable communication-constrained environments, one can estimate the priors of communication links through sampling or empirical data, enabling policy learning to adapt as closely as possible to these specific conditions. (2) In the face of diverse and non-stable communication-constrained environments, designing more diverse priors for communication links can allow policy learning to cover multiple exceptional scenarios. Specifically, message-dropout [13] is considered a case of this prior modeling, where messages are randomly masked with a certain probability to adapt to communication constraints. Therefore, incorporating such priors helps distinguish more effectively between lossy and lossless messages.

# 4.2 Messages’ Behavioral Impacts Estimating

Building on the previous section, a natural goal is to maximize the utilization of lossless messages while minimizing the adverse effects of lossy messages. It is critical to measure the correlation between messages and agent behaviors, where we will specifically characterize via mutual information.

# 4.2.1 MI between Messages and Behaviors

MI is often used to improve multi-agent collaboration in MARL [22, 15]. It is a theory that measures the correlation between different variables. When extended to communication-constrained MARL, a basic requirement is to measure the correlation between messages and agent behaviors. So we have

$$
I ( m ^ { j i } , a ^ { i } ) = H ( a ^ { i } ) - H ( a ^ { i } | m ^ { j i } ) , j \neq i
$$

where $H ( \cdot )$ and $H ( \cdot | \cdot )$ denote the entropy and conditional entropy respectively, and $m ^ { j i }$ denote the message transmissed from agent $j$ to agent $i$ . $H ( a ^ { i } )$ describes the ability to explore various behaviors of agent $i$ , which could help generate diverse trajectories and avoid policy collapse when maximized. $H ( a ^ { i } | m ^ { j i } )$ measures the behavioral uncertainty of agent $i$ , which encourages agent $i$ to behave deterministically given message $m ^ { j i }$ when minimized.

# 4.2.2 Du-MIE for Constrained Communication

Note that the basic definitions of communication-constrained prior and MI, we thus formulate a natural objective propose for communication-constrained MARL: maximize the MI between lossless messages and agent behaviors (to enhance their positive correlations) while minimizing the MI between lossy messages and agent behaviors (to mitigate their negative correlations). However, exact computation of MI is highly challenging, as it necessitates simultaneously determining both the joint probability distribution and the marginal distributions of the variables involved [2]. Inspired by the Dual Mutual Information Estimatior (Du-MIE) [15], we construct a Du-MIE for constrained communication to estimate the above objective. The Jensen-Shannon MI estimator based on Jensen-Shannon divergence (JSD) [8] estimates the lower bound of $I ( m ^ { j i } ; a ^ { i } )$ for maximization and the Contrastive Log-ratio Upper Bound (CLUB) [5] estimates the upper bound of $I ( m ^ { j i } ; a ^ { i } )$ for minimization, based on replay buffer $D$ with lossless messages $\mathcal { M } ^ { + }$ and lossy messages $\mathcal { M } ^ { - }$ respectively. Specifically, JSD can be defined as

$$
I _ { \mathrm { J S D } } ( m ^ { j i } ; a ^ { i } ) = \underbrace { \mathbb { E } _ { \mathbb { P } _ { M , A ^ { i } } } \left[ - \mathrm { s p } \left( - T _ { \theta _ { 1 } } ( m _ { t } ^ { j i } , a _ { t } ^ { i } ) \right) \right] - \mathbb { E } _ { \mathbb { P } _ { M ^ { i } } \otimes \mathbb { P } _ { A ^ { i } } } \left[ \mathrm { s p } \left( T _ { \theta _ { 1 } } ( m _ { t } ^ { j i } , a _ { k } ^ { i } ) \right) \right] } _ { - \mathcal { L } ^ { j i } ( \theta _ { 1 } ) } ,
$$

where $\mathbb { P } _ { \mathcal { M A } ^ { i } }$ is message-action joint distribution for agent $i$ , $\mathbb { P } _ { \mathcal { M } ^ { i } } \otimes \mathbb { P } _ { \mathcal { A } ^ { i } }$ is the product of the marginals. $\ \stackrel { \cdot \cdot } { \operatorname { s p } } ( z ) = \log \bar { ( } 1 + e ^ { z } )$ is the softplus function. $T _ { \theta _ { 1 } }$ is a discriminator function modeled by a neural network with parameters $\theta _ { 1 } \in \Theta$ . $m _ { t } ^ { j i }$ and $a _ { t } ^ { i }$ are obtained by joint sampling from the replay buffer $\mathcal { D }$ with lossless messages $\mathcal { M } ^ { + }$ , while $a _ { k } ^ { i }$ is sampled independently from the same buffer. By minimizing the loss ${ \mathcal { L } } ^ { j i } ( \theta _ { 1 } )$ , we can make $I _ { \mathrm { J S D } } ( m ^ { j i } ; a ^ { i } )$ closely approximate the lower bound of $I ( m ^ { j i } ; a ^ { i } )$ [8]. On the contrary, CLUB can be defined as

Figure 1: The overall framework for communication-constrained MARL. It can be divided into three main steps: $\textcircled{1}$ Distinguishing between lossy and lossless messages by constructing communication link priors; $\textcircled{2}$ Shaping the global reward through learning Du-MIE for constrained communication; $\textcircled{3}$ Stably optimizing multi-agent policies based on MARL algorithms.

$$
\begin{array} { r l } & { I _ { \mathrm { C L U B } } ( \boldsymbol { m } ^ { j i } ; \boldsymbol { a } ^ { i } ) = \underbrace { \mathbb { E } _ { \mathbb { P } _ { \boldsymbol { M } , \boldsymbol { A } ^ { i } } } \left[ \log T _ { \theta _ { 2 } } ( a _ { t } ^ { i } | \boldsymbol { m } _ { t } ^ { j i } ) \right] } _ { - \mathcal { L } ^ { j i } ( \theta _ { 2 } ) } - \mathbb { E } _ { \mathbb { P } _ { \boldsymbol { M } ^ { i } } \otimes \mathbb { P } _ { \boldsymbol { A } ^ { i } } } \left[ \log T _ { \theta _ { 2 } } ( a _ { k } ^ { i } | \boldsymbol { m } _ { t } ^ { j i } ) \right] , } \end{array}
$$

where $T _ { \theta _ { 2 } }$ is a variational approximation modeled by a neural network with parameters $\theta _ { 2 } \in \Theta$ . The samples are sampled in the same way as JSD, but are based on the replay buffer $\mathcal { D }$ with lossy messages $\mathcal { M } ^ { - }$ . Similarly, by minimizing the loss ${ \mathcal { L } } ^ { j i } ( \theta _ { 2 } )$ , we can make $\dot { I _ { \mathrm { C L U B } } } ( m ^ { j i } ; a ^ { i } )$ closely approximate the upper bound of $I ( m ^ { j i } ; a ^ { i } )$ .

Note that the training losses of the JSD and CLUB estimators are ${ \mathcal { L } } ^ { j i } ( \theta _ { 1 } )$ and ${ \mathcal { L } } ^ { j i } ( \theta _ { 2 } )$ respectively, then, the overall training loss of Du-MIE for constrained communication is defined as

$$
\mathcal { L } _ { \mathrm { C C } } ( \theta _ { 1 } , \theta _ { 2 } ) = \sum _ { i } \sum _ { j \neq i } \iota ^ { j i } \mathcal { L } ^ { j i } ( \theta _ { 1 } ) + ( 1 - \iota ^ { j i } ) \mathcal { L } ^ { j i } ( \theta _ { 2 } ) .
$$

The architecture of Du-MIE for constrained communication are illustrated in 1. After training, the JSD and CLUB can be used as learning signals to guide the behavior of the agent towards lossless communication and away from lossy communication, which will be introduced in the next subsection.

# 4.3 Communication-Constrained MARL

In order to characterize the impact of the upper and lower bounds of mutual information on multi-agent policy learning, inspired by reward shaping [15], we reshape the global reward as follows:

$$
\tilde { r } _ { t } = r _ { t } + \sum _ { i } \sum _ { j \neq i } \alpha \iota ^ { j i } I _ { \mathrm { J S D } } ( m ^ { j i } ; a ^ { i } ) - \beta ( 1 - \iota ^ { j i } ) I _ { \mathrm { C L U B } } ( m ^ { j i } ; a ^ { i } )
$$

where $\alpha , \beta$ are weight coefficients. Then, a new goal in the communication-constrained MALR is to maximize the expected discounted return $\begin{array} { r } { \tilde { J } ( \pi ) \stackrel { - } { = } \mathbb { E } _ { \pi } \left[ \sum _ { t = 0 } ^ { \infty } \gamma ^ { t } \tilde { r } _ { t } \right] } \end{array}$ .

This reward shaping can be combined with different MARL algorithms. Taking CTDE-based MARL algorithms as an example, the results of the combination are presented in Algorithm 1. Both policybased [17] and value-based [20] methods can derive a global temporal difference (TD) loss, which is

presented as follows:

$$
\mathcal { L } _ { \mathrm { M A R L } } ( \theta _ { Q } ) = \mathbb { E } _ { s _ { t } , a _ { t } , r _ { t } , s _ { t + 1 } \sim \mathcal { D } } \left[ \Big ( Q _ { \theta _ { Q } } ( s _ { t } , a _ { t } ) - \Big ( \tilde { r } _ { t } + \gamma Q _ { \theta _ { Q } ^ { - } } ( s _ { t + 1 } , a _ { t + 1 } ) \Big ) \Big ) ^ { 2 } \right] ,
$$

where $Q _ { \theta _ { Q } }$ is the parameters of the global $\mathrm { Q }$ -value network and $Q _ { \theta _ { Q } ^ { - } }$ is the parameters of the greedy policies at+1 = arg maxat+1 Qθ−Q ( corresponding target network. For value-based MARL, the joint actions . For policy-based MARL, the joint actions $a _ { t + 1 }$ are obtained via $a _ { t + 1 } = \{ a _ { t + 1 } ^ { i } \} _ { i = 1 } ^ { N }$ are obtained via target policies $a _ { t + 1 } ^ { i } \sim \pi _ { \theta _ { \pi ^ { i } } ^ { - } } ( \cdot | o _ { t + 1 } ^ { i } , M _ { t + 1 } ^ { i } )$ , and an additional policy loss (in actor network) must be incorporated, as follows:

$$
\begin{array} { r } { \mathcal { L } _ { \mathrm { M A R L } } ( \theta _ { \pi } ) = \mathbb { E } _ { s _ { t } , a _ { t } \sim \mathcal { D } } \left[ - Q _ { \theta _ { Q } } ( s _ { t } , a _ { t } ) \right] . } \end{array}
$$

Lines 5–13 present the sampling process of trajectories. Compared to traditional MARL, the samples here not only include additional communication messages and the communication links but also reshape the global reward. Line 14 shows the Du-MIE training according to the equation (5). Finally, in line 15, to adapt to different MARL algorithms, the loss function should be correspondingly adjusted, as described in equations (7) and (8).

# Algorithm 1 Communication-Constrained MARL

1: Input: maximum episode length $T$ , hyperparameters $\alpha$ and $\beta$ to balance the effects of MI, update frequency $k$ for Du-MIE, communication-constrained priors $f _ { \theta _ { e } }$ .   
2: Initialize: main network parameters in MARL $\theta _ { Q } , \theta _ { \pi }$ , corresponding target networks $\theta _ { Q } ^ { - }$ and $\theta _ { \pi } ^ { - }$ , JSD parameters $\theta _ { 1 }$ , CLUB parameters $\theta _ { 2 }$ . 3: Initialize: experience replay buffer $\mathcal { D }$ .   
4: repeat   
5: 6: for $t = 1$ to tial $T$ dobservation . $o _ { t } = \{ o _ { t } ^ { i } \} _ { i = 1 } ^ { N }$   
7: Get message $M _ { t } = \{ M _ { t } ^ { i } \} _ { i = 1 } ^ { N }$   
8: Predict communication link status $\mathbb { I } _ { t } = \{ \iota _ { t } ^ { i } \} _ { i = 1 } ^ { N }$ , $\iota _ { t } ^ { i } = \{ \iota ^ { j i } \} _ { j \neq i }$ .   
9: Execute joint actions $a _ { t } = \{ a _ { t } ^ { i } \} _ { i = 1 } ^ { N }$ via sampling $a _ { t } ^ { i } \sim \pi ^ { i } ( \cdot | o _ { t } ^ { i } , M _ { t } ^ { i } )$ .   
10: Receive $o _ { t + 1 } = \{ o _ { t + 1 } ^ { i } \} _ { i = 1 } ^ { N }$ , $M _ { t + 1 } = \{ M _ { t + 1 } ^ { i } \} _ { i = 1 } ^ { N }$ and team reward $r _ { t }$ .   
11: Calculate the shaping reward $\tilde { r } _ { t }$ , according to the equation (6).   
12: end for   
13: Store $\upsilon = \{ o _ { t } , M _ { t } , \mathbb { I } _ { t } , o _ { t + 1 } , M _ { t + 1 } , a _ { t } , \tilde { r } _ { t } \} _ { t = 1 } ^ { T }$ to $\mathcal { D }$ .   
14: Update Du-MIE with replay buffer $\mathcal { D }$ every $k$ steps, according to the equation (5).   
15: Update network parameters in MARL, $\theta _ { Q } , \theta _ { \pi }$ , according to the equations (7) and (8).   
16: until reaching maximum training steps
