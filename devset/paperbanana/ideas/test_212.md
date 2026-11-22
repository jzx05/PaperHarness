# 2 Method

## Figure caption (what the figure must convey)

Figure 2: The framework of S-GRPO. The complete answer inducer is omitted in the figure and is represented by </think> instead. The complete answer inducer is "Time is limited, stop thinking and start answering.\n</think>\n\n"

## Method section

# 2 Method

The proposed Serial-Group Decaying-Reward Policy Optimization (S-GRPO) is a novel reinforcement learning mechanism that innovatively leverages rule-based outcome rewards to regulate intermediate reasoning processes and improve reasoning efficiency. During S-GRPO training, the LLM exits early and generates answers at different positions within a complete CoT, forming a serial group. Rewards for correct answers are assigned based on position, with earlier thinking exits receiving relatively higher rewards. This strategy encourages the model to produce high-quality reasoning earlier and terminate once sufficient reasoning is achieved. In particular, the framework is divided into three stages: Serial-Group Generation, Decaying Reward Strategy, and Advantage Computation and Parameter Update.

Figure 2: The framework of S-GRPO. The complete answer inducer is omitted in the figure and is represented by </think> instead. The complete answer inducer is "Time is limited, stop thinking and start answering.\n</think>\n\n"

# 2.1 Serial-Group Generation

GRPO is originally designed to enable reasoning models to achieve their pass $@ \mathbf { k }$ potential under pass $@ 1$ settings. To achieve this, GRPO generates multiple CoTs in parallel for each query, forming a parallel group, and rewards only those with correct answers. In contrast, S-GRPO aims to achieve efficient reasoning through sufficient-reasoning early exit. Specifically, we perform early-exit interventions at different positions within a single CoT to construct a serial group, thereby allowing the RL training to compare the thought sufficiency in different positions along the reasoning path. It consists of two stages: Full Thought Rollout and Early-exit Thought Rollout.

# 2.1.1 Full Thought Rollout

In the Full Thought Rollout stage, the model generates a complete reasoning path sequentially for each query, represented as $\{ O ^ { 0 } \stackrel { - } { = } T _ { 1 } , T _ { 2 } , \ldots , \bar { T } _ { n } , < / t h i n k > , C _ { 0 } \}$ . To expose the model to diverse reasoning sufficiency scenarios and enhance its ability to handle early exits effectively, we adopt random-length truncation during training. Specifically, the reasoning sequence is truncated at $m$ randomly selected temporal positions $P _ { i }$ , where $P _ { i } = T _ { i }$ and $i \sim \bar { \mathrm { U n i f } \mathrm { o r m } } ( 1 , n )$ , ensuring that the truncation points are uniformly distributed across the reasoning path. This randomness allows the model to implicitly evaluate reasoning sufficiency across varying depths and prevents overfitting to specific reasoning path lengths.

# 2.1.2 Early-exit Thought Rollout

In the Early-exit Thought Rollout stage, the policy model extracts several early-exit reasoning paths $\{ C o T ^ { 1 } , C o T ^ { 2 } , . . . , C o \bar { T } ^ { m } \} = \{ { \cal O } ^ { 0 } [ : \bar { P } _ { 1 } ] , { \cal O } ^ { \bar { 0 } } [ : P _ { 2 } ] . . . , { \cal O } ^ { 0 } [ : P _ { m } ] \}$ , representing truncated segments of the full reasoning path at different positions. For each early-exit path, the model generates corresponding answers $C _ { 1 } , C _ { 2 } , \dots , C _ { m }$ .

In particular, we insert the prompt "Time is limited, stop thinking and start answering. \n</think>\n\n" at each truncated position $P _ { i }$ . This prompt explicitly instructs the model to halt further reasoning and produce answers $C ^ { i }$ . Details of this process are illustrated in Figure 5.

To ensure that the serial group contains early exit samples with correct answers (obtained by Early-exit Thought Rollout), we sample more queries than the training batch required (over-sampling) for data filtering, such as DAPO [22].

# 2.2 Decaying Reward Strategy

To encourage models to produce adequate and correct reasoning steps at earlier stages of CoT generation for accurate problem-solving, we propose a Decaying Reward Strategy. This mechanism assigns rewards based on the correctness of answers generated during the two-time rollouts ( $C _ { 1 } , C _ { 2 } , \ldots , C _ { m } , a n d C _ { 0 } \ )$ , while decaying rewards according to their order of early exits. For the answer $C ^ { i }$ of each response $O ^ { i }$ , the reward $r ^ { i }$ is defined as follows:

$$
r ^ { i } = { \left\{ \begin{array} { l l } { { \frac { 1 } { 2 ^ { N _ { \mathrm { r i g h t } } - 1 } } } , } & { { \mathrm { i f } } \ C ^ { i } { \mathrm { i s ~ c o r r e c t } } , } \\ { 0 , } & { { \mathrm { i f } } \ C ^ { i } { \mathrm { i s ~ i n c o r r e c t } } . } \end{array} \right. }
$$

Where $N _ { \mathrm { r i g h t } }$ refers to the accumulated number of correct answers up to and including the current position. The Decaying Reward Strategy is designed with dual objectives: (1) Exponential decay for correct answers: The strategy applies exponentially diminishing rewards to enhance the quality of earlier reasoning steps, which is overlooked by binary $_ { 0 / 1 }$ outcome rewards. (2) Zero reward for incorrect answers: The strategy enforces a correctness-first optimization strategy, ensuring the model maintains robust core reasoning capabilities.

This dual-objective design strikes a balance between reasoning sufficiency and efficiency, guiding the model to produce reasoning sequences that are both accurate and concise.

# 2.3 Advantage Computation and Parameter Update

After computing the decaying rewards, S-GRPO calculates the advantage for each response in the serial group. Specifically, the advantage is calculated by subtracting the mean reward of the group from its corresponding reward, as defined by the formula: ${ \hat { A } } _ { i } = r _ { i } - \operatorname* { m e a n } ( r _ { i } )$ . Here, for training stability, the standard deviation is removed from the advantage computation compared to the GRPO. Subsequently, the computed advantage for each sample is broadcast to all corresponding response tokens. Finally, parameter updates are performed based on the advantage values of each sample (Algorithm 1). The optimization objective is as follows:

$$
\begin{array} { r l } & { \mathcal { T } _ { \mathrm { S \cdot G R P O } } ( \theta ) = \mathbb { E } _ { [ q \sim P ( Q ) , \{ \sigma _ { i } \} _ { i = 1 } ^ { G } \sim \pi _ { \theta \circ \mathbf { d } } ( O | q ) ] } } \\ & { \qquad [ \displaystyle \frac { 1 } { G } \sum _ { i = 1 } ^ { G } \frac { 1 } { | \omega _ { i } | } \sum _ { t = 1 } ^ { | \omega _ { i } | } \{ \operatorname* { m i n } \{ \frac { \pi _ { \theta } ^ { i , t } } { \pi _ { \theta \circ \mathbf { d } } ^ { i , t } } \hat { A } _ { i , t } , \ \mathrm { c l i p } ( \frac { \pi _ { \theta } ^ { i , t } } { \pi _ { \theta \circ \mathbf { d } } ^ { i , t } } , 1 - \epsilon , 1 + \epsilon ) \hat { A } _ { i , t } \} \} ] } \end{array}
$$

where $\pi ^ { i , t } = \pi ( o _ { i , t } \mid q , o _ { i , < t } )$ denotes the conditional probability of the token at position $t$ . The models $\pi _ { \theta _ { d } }$ , $\pi _ { \theta _ { d _ { \mathrm { o l d } } } }$ correspond to the training model and sampling model, respectively. $q$ represents the input query, and $\{ o _ { i } \} _ { i = 1 } ^ { G }$ are the full and early-exit thought rollout responses generated by the model. The advantage ${ \hat { A } } _ { i }$ for each response is computed as ${ \hat { A } } _ { i } = r _ { i } - \mathrm { m e a n } ( r _ { i } )$ , where $r _ { i }$ is the decaying reward assigned to the response. For token-level advantage $\hat { A } _ { i , t }$ , it is defined to be equal to the corresponding sequence-level advantage ${ \hat { A } } _ { i }$ . The hyperparameter $\epsilon$ is used to bound the importance sampling ratio.
