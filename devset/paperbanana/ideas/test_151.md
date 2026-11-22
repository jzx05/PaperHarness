# 4 Methodology

## Figure caption (what the figure must convey)

Figure 3: The overall architecture of MAFS. Each forecasting agent employs a pluggable encoder-based time series model, and their representation are aggregated to produce the final forecast.

## Method section

# 4 Methodology

Figure 2: Overview of the two-stage learning in Multi-Agent Forecasting System.

As illustrated in Figure 2, the Multi-Agent Forecasting System (MAFS) is structured around a twostage learning paradigm. Stage 1: Specialization Pretraining. Each agent is assigned a distinct sub-task (e.g., different signal characteristics) and exchanges hidden states at every layer using a fixed communication graph with uniform weights. Only agent-specific parameters $\Theta _ { A }$ are optimized in this stage, enabling each agent to specialize independently. Stage 2: Collaborative Forecasting. Agent parameters are frozen. Edge weights in communication is now learnable by Topology-aware Weight Adjuster with $\Theta _ { T }$ . An Agent-rated Voting Aggregator (AVA) with parameters $\Theta _ { P }$ aggregates the communicated features to produce the final prediction.

# 4.1 Forecasting Agent Architecture

In the Multi-Agent Forecasting System (MAFS), as shown in Figure 3, each forecasting agent adopts a pluggable encoder-based time series model as its backbone, enabling flexible integration with various architectures. Given an input sequence $\mathbf { X } \in \mathbb { R } ^ { T \times M }$ , the encoding process is formulated as:

$$
\mathbf { H } ^ { ( 0 ) } = \mathrm { E m b e d } ( \mathbf { X } ^ { \top } ) , \quad \mathbf { H } ^ { ( l + 1 ) } = \mathrm { E n c o d e r L a y e r } ( \mathbf { H } ^ { ( l ) } ) , \quad \hat { \mathbf { O } } = \mathrm { H e a d } ( \mathbf { H } ^ { ( L ) } )
$$

Here, $\mathbf { H } ^ { ( l ) }$ represents the hidden state at the $l$ -th encoder layer. The EncoderLayer $( \cdot )$ can follow any standard design, making MAFS extensible to a wide range of forecasting backbones. $\hat { \bf O }$ is the agent output of specialized forecasting sub-task.

Figure 3: The overall architecture of MAFS. Each forecasting agent employs a pluggable encoderbased time series model, and their representation are aggregated to produce the final forecast.

# 4.2 Agent Communication

Each agent is assigned with a dedicated forecasting sub-task. While such specialization facilitates inductive bias and modeling diversity, it inevitably leads to data bias. To mitigate this limitation and enable agents to form coherent and globally consistent predictions, we introduce an explicit communication mechanism. This communication can be formally expressed as, $\{ { \bf H } { \bf C } _ { 1 } ^ { l } , { \bf H } \bar { { \bf C } } _ { 2 } ^ { l } , . . . , { \bf H } { \bf C } _ { N } ^ { l } = \mathrm { C o m m } ( { \bf H } _ { 1 } ^ { l } , { \bf H } _ { 2 } ^ { l } , . . . , { \bf H } _ { N } ^ { l } ; { \bf G } ) ; { \bf H } _ { i } ^ { l + 1 } = \mathrm { E n c o d e r L a y e r } _ { i } ( { \bf H } \bar { { \bf C } } _ { i } ^ { l } ) \} .$ Here, $\mathbf { H } _ { i } ^ { l }$ denotes the output of the $l$ -th encoder layer of agent $i$ , and $\mathbf { H } \mathbf { C } _ { i } ^ { l }$ represents the updated representation after communication. The communication function $\operatorname { C o m m } ( \cdot )$ is instantiated as a graph convolution operation, enabling structured message passing across agents connected via G. Specifically, we implement the communication via a Graph Convolutional Network [19],

$$
\mathbf { H } \mathbf { C } _ { i } ^ { l } = \sigma \left( \sum _ { j \in \mathcal { N } ( i ) } \mathbf { A } _ { i j } \cdot \mathbf { W } \cdot \mathbf { H } _ { j } ^ { l } \right)
$$

where $\mathcal { N } ( i )$ is the set of connected agents of $\mathbf { A g e n t } _ { i }$ , $\mathbf { A } _ { i j }$ is the normalized adjacency matrix indicating communication strength between agents $i$ and $j$ , $\mathbf { W } \in \mathbb { R } ^ { d _ { \mathrm { m o d e l } } \times d _ { \mathrm { m o d e l } } }$ is a learnable projection matrix, and $\sigma ( \cdot )$ is a non-linear activation function. This formulation enables each agent to refine its hidden representation by aggregating contextual information from others, thereby overcoming the limitations of isolated modeling and improving coordination among agents.

# 4.3 Agent Specialization via Sub-task Decomposition

To promote diversity and specialization among agents, we design two sub-task decomposition strategies: (1) Multi-scale temporal forecasting (homogeneous setting): Each agent focuses on predicting a different portion of the future horizon at increasing lengths, e.g., the $\mathbf { A g e n t } _ { i }$ predicts the first ${ \frac { i } { N } } \times L$ steps. This encourages specialization across temporal scales, from short-term to long-term forecasting. (2) Multi-aspect signal forecasting (heterogeneous setting): Agents are assigned complementary signal analysis tasks, including trend extraction, seasonality modeling, spectral energy estimation, and statistical summary prediction. Each sub-task targets a distinct property of the future signal, fostering diverse and orthogonal representations. These decompositions enable the agent ensemble to capture rich temporal dynamics from multiple perspectives, improving overall forecasting accuracy. More details are availavle at Appendix A.

# 4.4 Topology-aware Weight Adjuster

In the second stage of training, we freeze the parameters of each forecasting agent and make the inter-agent communication weights learnable. Specifically, the fixed edge weight matrix $\mathbf { E }$ is replaced by a parameterized matrix $\mathbf { E } _ { \Theta _ { D } } \in \mathbb { R } ^ { N \times N }$ , where each entry denotes the learnable communication strength between a pair of agents.

To retain the prior topology, we keep a fixed binary adjacency mask ${ \bf A } \in 0 , 1 ^ { N \times N }$ , which encodes the initial traffic-aware structure. The learnable edge weights are modulated by this mask to obtain the soft communication graph, $\mathbf { A } ^ { \prime } = \sigma ( \mathbf { E } _ { \ominus _ { D } } ) \odot \mathbf { A }$ , where $\sigma ( \cdot )$ is the sigmoid function and $\odot$ denotes element-wise multiplication. To ensure symmetric communication [19], we construct the normalized adjacency matrix as,

$$
\mathbf { A } _ { \mathrm { n o r m } } = \mathbf { D } ^ { - 1 / 2 } ( \hat { \mathbf { A } } ) \mathbf { D } ^ { - 1 / 2 } , \quad \mathrm { w h e r e } \quad \hat { \mathbf { A } } = \frac { 1 } { 2 } ( \mathbf { A } ^ { \prime } + \mathbf { A } ^ { \prime \top } ) + \mathbf { I } , \quad \mathbf { D } = \mathrm { d i a g } \left( \sum _ { j } \hat { A } _ { i j } \right) .
$$

This topology-aware normalization allows information exchange to be dynamically adjusted while preserving structural priors. Crucially, $\mathbf { E } _ { \Theta _ { D } }$ is optimized jointly with the forecasting objective via backpropagation, enabling the system to learn an adaptive, task-specific communication topology that enhances coordination among agents and improves overall prediction performance.

# 4.5 Agent-rated Voting Aggregator

During forecasting phase, we aggregate the final embedding from all agents to complete forecasting. To dynamically make decision-making process adaptive to each agent, we design a two-stage voting aggregator (AVA), which include an Agent Confidence Estimator and a Global Voter.

Agent Confidence Estimator Let $\{ \mathbf { H } _ { 1 } ^ { L } , \mathbf { H } _ { 2 } ^ { L } , \dots , \mathbf { H } _ { N } ^ { L } \}$ denote the final output representations of all forecasting agents. The Agent Confidence Estimator evaluates the confidence of each agent through a self-assessment mechanism. Each $\mathbf { H } _ { i } ^ { L }$ is paired with a shared contextual embedding $\mathbf { C } _ { i }$ , and passed through a learnable gating network to produce an element-wise gate coefficient:

$$
\alpha _ { i } = \sigma ( \operatorname { G a t e } ( [ \mathbf { C } _ { 1 } , \mathbf { C } _ { 2 } , \ldots , \mathbf { C } _ { N } ] ) )
$$

The final gated representation is computed as:

$$
\tilde { \mathbf { H } } _ { i } = \alpha _ { i } \odot \mathbf { H } _ { i } ^ { L } + ( 1 - \alpha _ { i } ) \odot \mathbf { C } _ { i }
$$

Here, $\odot$ denotes element-wise multiplication, $\sigma ( \cdot )$ is the sigmoid activation function, and $\mathrm { G a t e } ( \cdot )$ is a shared learnable network. This formulation enables each agent to adjust its output by blending its own prediction with the global context, based on estimated confidence.

Global Voter To further integrate the confidence-adjusted outputs from all agents, we introduce a Global Voter that computes agent-wise collaboration weights $\mathbf { \bar { C } } \mathbf { W } \in \mathbb { R } ^ { N }$ based on the encoded input $\mathbf { X } _ { \mathrm { e n c } }$ with MLP. These weights indicate the relative importance or contribution of each agent to final prediction. Each weight in CW is then broadcast to match the shape of its corresponding agent representation and used to perform a weighted sum over $\{ \tilde { \mathbf { H } } _ { 1 } ^ { L } , \tilde { \mathbf { H } } _ { 2 } ^ { L } , \ldots , \tilde { \mathbf { H } } _ { N } ^ { L } \}$ . This results in a unified latent representation $\mathbf { Z }$ , which captures the aggregated knowledge across all agents.

Finally, $\mathbf { Z }$ is projected through a linear layer to produce the final multivariate time series forecast $\hat { \mathbf { Y } } \in \bar { \mathbb { R } } ^ { M \times L }$ , where $L$ denotes the forecast horizon.

# 4 Methodology 4

4.1 Forecasting Agent Architecture 4   
4.2 Agent Communication 5   
4.3 Agent Specialization via Sub-task Decomposition 5   
4.4 Topology-aware Weight Adjuster 5   
4.5 Agent-rated Voting Aggregator 6
