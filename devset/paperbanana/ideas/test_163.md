# 4 Multimodal Tabular Reasoning with Bridged Information

## Figure caption (what the figure must convey)

Figure 3: Data generation pipeline and training flow of our TURBO framework. We first input the structured table, question, and answer into DeepSeek to generate a reasoning trace, and apply reject sampling to improve data quality. Then, supervised fine-tuning (SFT) is performed on the collected data for privileged information alignment. Finally, we generate a group of answers for each question and compute their relative advantages based on their reward to further reinforce the reasoning ability.

## Method section

# 4 Multimodal Tabular Reasoning with Bridged Information

In this section, we introduce our TURBO framework (as shown in Figure 3) of multimodal tabular reasoning with privileged structured information through a structure-aware reasoning trace generator. Then we sample and select the advantageous reasoning paths, further enhancing the reasoning ability.

# 4.1 Bridging Structured Tables and Images

A central challenge in multimodal tabular reasoning arises from the intrinsic modality gap between structured tables and table images. These two modalities, though semantically aligned, are processed very differently by MLLMs, leading to differences in their reasoning behavior.

Structured tables, such as those in Markdown or HTML, explicitly encode row-column relationships, enabling accurate and fine-grained access to cell contents [7, 52]. This makes them particularly suitable for tasks that require semantic-level reasoning. However, they often fail to capture complex layout nuances such as merged cells, multi-level headers, or visual hierarchies, which are common in real-world tables [15, 40]. In contrast, table images naturally preserve these structural cues through visual patterns like borders, spacing, and alignment. Yet, due to OCR errors, visual noise, or resolution limits, accurately extracting textual content from table images remains a significant challenge [44]. This inherent modality gap highlights the complementary nature of structured tables and table images—each captures essential but distinct aspects of tabular information.

Unified Reasoning across Modalities. However, despite their representational differences, both structured tables and table images ultimately convey the same underlying information relevant to reasoning tasks. From a reasoning perspective, the inference trajectory—i.e., the logical path leading from question to answer—would remain consistent across both modalities. A correct reasoning chain, once established, can guide models to identify the relevant content and apply appropriate reasoning steps, regardless of whether the input is a structured table or its visual counterpart. This highlights that the essence of tabular reasoning lies not in the input format but in the ability to extract and compose the necessary information into a coherent, accurate reasoning process.

Therefore, it is natural to leverage the strong reasoning capabilities of current large language models to extract high-quality reasoning chains for tabular data. These structured chains of thought are modality-independent and can serve as valuable supervision signals for improving multimodal tabular reasoning. To generate structure-aware reasoning traces, we leverage the available structured tables during training. Specifically, for each markdown-formatted table $T$ and its associated questionanswer pair $( Q , A )$ , we input $( T , Q , A )$ into DeepSeek-R1 [21], a state-of-the-art reasoning LLM. By providing the ground-truth answer $A$ alongside the question and table, we guide the model to produce a coherent and accurate reasoning process $R = \mathsf { \bar { \{ } }  r _ { 1 } , r _ { 2 } , . . . , r _ { n } \}$ that logically connects the question to the correct answer.

Reject Sampling over Reasoning. This approach produces high-quality supervision triplets $( Q , R , A )$ , where the reasoning trace $R$ captures the key logical steps, relevant table elements, and necessary operations to arrive at the correct answer. To further improve data quality, we apply additional reject sampling: overly verbose or contradictory reasoning traces—often caused by inconsistencies between DeepSeek’s generated answer and the provided ground-truth answer—are removed. We also employ an auxiliary strong LLM (e.g., Qwen2.5-72B-Instruct) to assess the coherence and correctness of each trace, ensuring that only faithful and focused reasoning chains are retained. After reject sampling, we obtain approximately 9k high-quality examples that serve as reliable supervision for enhancing multimodal tabular reasoning.

In summary, we introduce the bridged information that successfully aligns structured tables with table images through reasoning chains. Our structure-aware reasoning trace generator provides high-quality reasoning traces, facilitating the transfer of reasoning from structured inputs to images.

# 4.2 Enhancing MLLMs with Reasoning Capability

Preliminary Exploration of Reasoning Capability. The most straightforward way to enhance MLLMs with reasoning ability is to use supervised fine-tuning (SFT) on our high-quality reasoning data. We construct the following system prompt to guide the model’s learning process: You are a helpful assistant. For each question, first think through your reasoning, then provide an answer. Format your response as: <think>Your reasoning process</think><answer>Your final answer</answer>. Each training ground truth is formatted as follows: <think>R</think><answer>A</answer>. Through SFT, this process enables MLLMs to learn the “reasoning-first, answer-later” paradigm. Moreover, since the reasoning traces are modality-invariant, the reasoning ability can be preliminarily transferred from LLMs to MLLMs across modalities.

Reinforcing Multimodal Reasoning Capability in MLLMs. Inspired by [21], we adopt Group Relative Policy Optimization (GRPO) as the reinforcement learning algorithm to further enhance the reasoning capability. Unlike SFT, which minimizes token-level prediction errors, GRPO leverages policy gradients derived from reward signals. This enables the model to explore a broader range of possible solutions, encouraging more diverse and complex reasoning behaviors [21, 36].

Specifically, we define questions as $Q$ and the current policy as $\pi _ { \theta _ { o l d } }$ . For each question $q \in Q$ , a group of responses $\left\{ o _ { 1 } , o _ { 2 } , . . . , o _ { G } \right\}$ is generated from $\pi _ { \theta _ { o l d } }$ . A fixed reference policy $\pi _ { r e f }$ is also used to regularize training. The optimization objective for the updated policy $\pi _ { \theta }$ is defined as:

$$
\begin{array} { l } { \displaystyle { J ( \theta ) = \mathbb { E } _ { q \sim Q , \{ \sigma _ { i } \} _ { i = 1 } ^ { G } \sim \pi \sigma _ { \mathrm { o l d } } } } } \\ { \displaystyle \left[ \frac { 1 } { G } \sum _ { i = 1 } ^ { G } \operatorname* { m i n } \left( \frac { \pi _ { \theta } \left( \sigma _ { i } | q \right) } { \pi _ { \theta _ { \mathrm { o l d } } } \left( \sigma _ { i } | q \right) } A _ { i } , \mathrm { c l i p } \left( \frac { \pi _ { \theta } \left( \sigma _ { i } | q \right) } { \pi _ { \theta _ { \mathrm { o l d } } } \left( \sigma _ { i } | q \right) } , 1 - \epsilon , 1 + \epsilon \right) A _ { i } \right) - \beta D _ { \mathrm { K L } } \left( \pi _ { \theta } \| \pi _ { \mathrm { r e f } } \right) \right] }  \end{array}
$$

Here, $\epsilon$ is the clipping threshold, and $\beta$ is the weight for the KL divergence penalty. The advantage $A _ { i }$ for each response $o _ { i }$ is computed relative to the group as:

$$
A _ { i } = { \frac { r _ { i } - \operatorname * { m e a n } \left( \{ r _ { 1 } , r _ { 2 } , \ldots , r _ { G } \} \right) } { \operatorname * { s t d } \left( \{ r _ { 1 } , r _ { 2 } , \ldots , r _ { G } \} \right) } } .
$$

This approach normalizes the reward across the group to obtain a relative advantage signal. The KL divergence term is defined as:

$$
D _ { \mathrm { K L } } \left( \pi _ { \theta } \| \pi _ { \mathrm { r e f } } \right) = \frac { \pi _ { \mathrm { r e f } } \left( o _ { i } \mid q \right) } { \pi _ { \theta } \left( o _ { i } \mid q \right) } - \log \left( \frac { \pi _ { \mathrm { r e f } } \left( o _ { i } \mid q \right) } { \pi _ { \theta } \left( o _ { i } \mid q \right) } \right) - 1 .
$$

By leveraging relative advantage, the model is able to perform self-comparison across its own set of generated responses, identifying which responses or reasoning paths are relatively more effective. Meanwhile, the KL divergence term acts as a regularizer, ensuring that the updated policy does not deviate excessively from the reference model in a single optimization step. This constraint helps maintain training stability by preventing abrupt policy shifts, enabling the model to improve progressively in a controlled and stable manner.

Unlike standard PPO [60], GRPO removes the need for a critic network by estimating the relative advantage within each sampled group. This not only simplifies implementation but also significantly reduces computational overhead. In our tabular reasoning setting, the reward function is composed of two parts: format reward and accuracy reward.

The format reward encourages the model to adhere to a structured reasoning format by using <think></think> and <answer></answer> tags in its response. This design promotes a twostep process where the model first articulates a chain of reasoning based on its understanding of the table, and then explicitly states the final answer derived from that reasoning. By rewarding outputs that follow this format, we guide the model to develop more interpretable and systematic reasoning behavior. The accuracy reward is rule-based and evaluates whether the content in the <answer></answer> tags matches the ground truth labels. This component directly incentivizes correctness in the final answer, ensuring that the reasoning process ultimately leads to accurate outcomes.

In summary, reward-guided GRPO efficiently enhances the model’s reasoning ability in tabular tasks by selecting superior responses within a group, enabling self-improvement without the overhead of a value function. Through this two-stage learning framework, our model develops a strong tabular reasoning capability, effectively bridging structured and unstructured modalities while enabling robust, interpretable reasoning across table images.
