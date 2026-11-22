# 3 Method

## Figure caption (what the figure must convey)

Figure 2: The left shows our reasoning-bootstrapping based data collection pipeline, including the GUI operations collection and GUI critiques generation. Specifically, a progressive CoT paradigm and a reasoning-bootstrapping strategy are employed to ensure the quality of critiques. The right illustrates the training strategy for our GUI-Critic-R1 model. The process begins with a RFT cold-start on the GUI-Critic-Train dataset, and followed by the implementation of our proposed S-GRPO. Besides, a novel suggestion reward is employed to constrain the correctness of suggestions.

## Method section

# 3 Method

# 3.1 Problem Definition of Pre-Operative Critic

The GUI automation task can be formally characterized as a Markov Decision Process: $\mathcal { M } =$ $( \mathcal { E } , \mathcal { A } , \mathcal { P } , \pi _ { a g e n t } )$ . The state of the environment $\epsilon \in { \mathcal { E } }$ consists of a user instruction, historical interactions, and the current screenshot of the device. The action space $\mathcal { A }$ encompasses all available operations (actions) including click, long press, type, scroll, home, back, and done. At each step, the MLLM-based agent $\pi _ { a g e n t }$ observes the environment $\epsilon$ and selects an action $a$ . Upon executing $a$ , it receives a novel observation $\epsilon ^ { \prime }$ , with the probability given by the state transition function $\mathcal { P } ( \epsilon ^ { \prime } | \epsilon , a )$ The agent iterates this process until accomplishing the desired instruction or encountering a terminal state.

In this paper, we propose a pre-operative critic model $\pi _ { c r i t i c } ( \epsilon , a )$ to critique the decision-making process of $\pi _ { a g e n t }$ , before the action is actually executed. Specifically, taking state $\epsilon$ and action $a$ as inputs, the model produces a correctness score $l \in [ 0 , 1 ]$ that reflects the rightness of $a$ . Besides, it generates critique $c$ and corrective suggestion $s$ in natural language, with the former explaining the rationale behind the correctness judgment and the latter suggesting a better action if $a$ is incorrect.

# 3.2 Data Collection Pipeline with Reasoning Bootstrapping

In this section, we detail the data collection pipeline of our proposed GUI-Critic-Train and GUICritic-Test datasets. Each sample in the dataset includes the environmental state $\epsilon$ of the step, a operation candidate $a$ , as well as annotations for correctness score $l$ and suggestion $s$ . This section

commences by introducing the collection of operations in Section 3.2.1, followed by the presentation of our reasoning bootstrapping method for generating critique $c$ in Section 3.2.2.

# 3.2.1 GUI Operations Collection

To begin with, we collect successful automation trajectories from publicly accessible datasets, encompassing correct step-level operations across various GUI scenarios. The action in a specific state $\epsilon$ is considered as the operation candidate whose correctness score is positive $\mathit { l } = 1 \mathit { \Pi }$ ), and the corresponding action description is considered as the suggestion $s$ .

Negative Operations Sampling. Subsequently, we collect samples with negative score $( l = 0$ ) based on the states of the above correct operations. To be specific, given these states, open-source MLLM-based agents are first employed to predict a set of operations. Then, these operations are evaluated according to rule-based criteria, and we retain those deemed incorrect. In this way, the obtained negative operations are aligned as closely as possible with the real error distribution in GUI environments, thus ensuring the quality of the dataset. The corrective suggestions for these samples are the same as the corresponding positive samples.

Data Filtering. The data collected using the aforementioned methods may not be entirely reliable. This is because that public datasets could contain erroneous annotations, and the rule-based criteria are not entirely reliable, as they may also erroneously penalize some correct operations. Consequently, further data cleaning is necessary. Specifically, we adopt GPT-4o [13] as a pre-critic model to judge the rightness of the operations in the collected samples, and we retain the samples for which the annotated scores are consistent with the judgment by GPT-4o. Finally, we denote the collected samples as $\mathcal { D } _ { c _ { - } a c t i o n } = \{ ( \epsilon _ { n } , a _ { n } , l _ { n } , s _ { n } ) \} _ { n = 1 } ^ { \bar { N } }$ .

# 3.2.2 GUI Critiques Generation

The $\mathcal { D } _ { c \_ a c t i o n }$ collected in the above section still lacks the critique $c$ that elucidates why an action is considered as correct or incorrect. In this section, we resort to Chain-of-Thought (CoT) technique to enabling MLLMs to handle the challenging critique generation.

Progressive CoT Paradigm. We design a progressive CoT paradigm to helps MLLMs to perform deliberate, structured, and analytical thinking about the GUI operations. Specifically, our paradigm contains three parts <thinking>...</thinking> <score>...</score> <suggestion>...</suggestion>, which respectively corresponding to intermediate logical thought $t$ , correctness score $l$ , and suggestion s. The reasoning $t$ contains the content of critique c. In particular, the logical reasoning in the <thinking> field is composed of several essential components:

1. Observation: Analyze the screenshot’s state, ignoring user instructions.   
2. Possible Result: Speculate the most possible result of the action.   
3. Critique: Assess correctness of the action with reasoning.

Observation enhances the model’s perceptual acuity by demanding a comprehensive understanding of spatial and contextual elements present in GUI. Possible Result boosts foresight by prompting the model to predict outcomes from current observations. Finally, Critique involves a critical analysis of actions to verify their correctness.

Reasoning Bootstrapping. Following the above format, we leverage current MLLMs to generate CoT reasoning progress. However, performing reverse annotation of CoT conditioned on ground-truth score $l$ and suggestion $s$ is harmful. This is because that the MLLMs may overly depend on pre-known annotations, potentially biasing the thought process toward these outcomes rather than reflecting the actual critique reasoning sequence. Therefore, we propose a reasoning bootstrapping strategy to generate high-quality thoughts without prior knowledge of the ground-truth $l$ and $s$ . Specifically, merely provided with environmental states $\epsilon$ and action candidates $a$ , it forces the model to simulate a genuine critic reasoning process for max times as follows:

$$
\mathbb { E } _ { ( \epsilon , a , l , s ) \sim \mathcal { D } _ { c , a c t i o n } } \big ( \bar { t } _ { i } , \bar { l } _ { i } , \bar { s } _ { i } \big ) _ { i = 1 } ^ { \mathrm { m a x } } = \bar { \pi } \big ( \epsilon , a \big ) , ~ \mathrm { S e l e c t } \big ( \bar { t } _ { i } , \bar { l } _ { i } , \bar { s } _ { i } \big ) \mid ( \bar { l } _ { i } = l ) \wedge \big ( \bar { s } _ { i } = s \big ) ,
$$

where $\bar { \pi }$ is an excellent MLLM and $\bar { t }$ denotes the generated thought. We select reasoning outputs containing the correctness score and suggestion that match with annotations to compile $\{ ( \epsilon _ { m } , a _ { m } , \bar { l } _ { m } , s _ { m } , t _ { m } ) \} _ { m = 1 } ^ { M }$ . $\mathcal { D } _ { c _ { - } c o t } =$

Finally, the GUI-Critic-Train dataset is constructed by aggregating the collected datasets, which can be represented as $\mathcal { D } _ { c } = \mathcal { D } _ { c \_ a c t i o n } \cup \mathcal { D } _ { c \_ c o t }$ . For the GUI-Critic-Test dataset that does not require the annotation of reasoning process, we construct it with the pipeline introduced in Section 3.2.1.

# 3.3 GUI-Critic-R1

Constructing a pre-critic model for GUI automation is not easy since it requires a thorough understanding of GUI knowledge, multimodal processing, and logical reasoning abilities. In this section, to cultivate the deliberative analysis ability of the pre-critic model for complex GUI scenarios, we propose a Suggestion-aware Group Relative Policy Optimization (S-GRPO) strategy for our GUICritic-R1. Specifically, we first employ Reinforcement Fine-Tuning Initialization (RFT cold-start) to stabilize the model’s reasoning process. Then, the S-GRPO is adopted to further enhance the model’s ability for GUI pre-critic.

# 3.3.1 RFT Cold-Start

We initiate model training with Reinforced Fine-Tuning (RFT) on collected GUI-Critic dataset $\mathcal { D } _ { c }$

$$
\mathcal { L } _ { r f t } = \mathbb { E } _ { ( \epsilon , a , l , s ) \sim \mathcal { D } _ { c , a c t i o n } , \ ( \epsilon , \hat { a } , \hat { l } , \hat { s } , \hat { t } ) \sim \mathcal { D } _ { c , c o t } } - \log ( \pi _ { c r i t i c } ( l , s | \epsilon , a ) ) - \log \bigl ( \pi _ { c r i t i c } ( \hat { l } , \hat { s } , \hat { t } | \hat { \epsilon } , \hat { a } ) \bigr ) .
$$

The cold-start stage distills GUI knowledge from human annotations (i.e., correct operations in $\mathcal { D } _ { c \_ a c t i o n } )$ and distill reasoning experience from existing MLMs (i.e., progressive reasoning processes in $\mathcal { D } _ { c \_ c o t } )$ , thereby equipping the model with foundational capabilities needed for generating operation critiques and valid feedbacks.

# 3.3.2 Suggestion-aware Group Relative Policy Optimization

After the RFT cold-start, we enable the pre-critic model to self-improve its reasoning ability via online reinforcement learning. Standard GRPO [8] approach samples a group of generated outputs for each input from the policy model, where each output includes CoT thought and an answer. Subsequently, the model is encouraged to favor better answers with a high reward value within the group. Since the pre-critic model is required to output additional valuable critiques and suggestions of the operation, only employing the typical reward that focus on the correctness of format and answer is not enough. Therefore, we introduce a suggestion-aware GRPO method, incorporating a novel suggestion reward specifically designed for GUI pre-critic.

Suggestion Reward. Given the suggestion annotation $s ^ { \prime }$ , the suggestion reward $r _ { s }$ evaluates the model’s constructive outputs as follows:

$$
r _ { s } ( o ) = \mathbb { I } _ { s i m i l a r } ( s , s ^ { \prime } ) ,
$$

where $o = ( l , s , c )$ is the output of pre-critic model $\pi _ { c r i t i c }$ . $\mathbb { I } _ { s i m i l a r } ( \cdot )$ calculates the similarity between the inputs leveraging large language models, and output a binary judgment. Based on Eq. (3), $r _ { s }$ provides a quantitative and objective metric to assess the correctness of suggestions, thereby facilitating more precise evaluations of $\pi _ { c r i t i c }$ efficacy. Moreover, this direct feedback enables models to learn from their outputs iteratively, refining their progressive CoT reasoning process to produce more accurate action critique and corrective suggestions.

Format and Accuracy Reward. Additionally, we adopt the rewards introduced in DeepSeek-R1 [8]: format reward $r _ { f } ( o )$ and accuracy reward $r _ { a } ( o )$ . The former evaluates whether the outputs follow the structure described in Section 3.2.2. The latter evaluates whether the generated correctness score align with ground-truth. These rewards imposes constraints solely on the format and final answer, leaving the thought process unregulated, resulting in stimulating the model’s intrinsic ability to reason.

Optmization. The final reward function $r ( o )$ can be defined as: $\begin{array} { r } { r ( o ) = \lambda _ { f } \cdot r _ { f } ( o ) + \lambda _ { s } \cdot r _ { s } ( o ) + ( 1 - } \end{array}$ $\bar { \lambda _ { f } } - \lambda _ { s } ) \cdot r _ { a } ( o )$ , where $\lambda _ { f }$ and $\lambda _ { s }$ adjust the importance of the format and suggestion rewards. For each input $( \epsilon , a )$ , we first sample a group of generated outputs $G = \{ o _ { 1 } , o _ { 2 } , \cdot \cdot \cdot , o _ { G } \}$ from the frozen policy model $\pi _ { \theta _ { o l d } }$ , where each output $o = ( c , l , s )$ includes critique $c _ { \cdot }$ , score $l$ and the suggestion $s$ Then we maximize the following objective and optimizes the critic model $\pi _ { c r i t i c }$ :

$$
\mathcal { L } _ { \mathrm { G R P O } } = \frac { 1 } { \left| G \right| } \sum _ { i = 1 } ^ { G } \operatorname* { m i n } \Bigl ( \frac { \pi _ { c r i t i c } \left( \sigma _ { i } \mid \epsilon , a \right) } { \pi _ { \theta _ { \mathrm { o l d } } } \left( \sigma _ { i } \mid \epsilon , a \right) } A _ { i } , \mathrm { c l i p } \Bigl ( \frac { \pi _ { c r i t i c } \left( \sigma _ { i } \mid \epsilon , a \right) } { \pi _ { \theta _ { \mathrm { o l d } } } \left( \sigma _ { i } \mid \epsilon , a \right) } , 1 - \varepsilon , 1 + \varepsilon \Bigr ) A _ { i } \Bigr ) - \beta D \left( \pi _ { c r i t i c } \left\| \pi _ { \mathrm { r e f } } \right\| \epsilon , a \right) .
$$

where $\varepsilon$ and $\beta$ are the PPO clipping hyperparameters and the coefficient controlling the Kullback–Leibler (KL) penalty, respectively. $\begin{array} { r } { D \big ( \pi _ { c r i t i c } \big \| \pi _ { \mathrm { r e f } } \big ) = \frac { \pi _ { \mathrm { r e f } } ( o _ { i } | \epsilon , a ) } { \pi _ { c r i t i c } ( o _ { i } | \epsilon , a ) } - \log \\left( \frac { \pi _ { \mathrm { r e f } } ( o _ { i } | \epsilon , a ) } { \pi _ { c r i t i c } ( o _ { i } | \epsilon , a ) } \right) - 1 } \end{array}$ is the KL divergence. The relative advantage for the $i$ -th response is computed by normalizing the rewards across the group: Ai = r(oi)−mean({r(o1),...,r(oG)}) .
