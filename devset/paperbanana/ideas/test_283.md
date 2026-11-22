# 2 VRAG-RL

## Figure caption (what the figure must convey)

Figure 1: Overall Framework of our Reinforcement Learning Framework. (a) demonstrates the interaction process between the model and the external environment, as well as the implementation of the GRPO algorithm. (b) shows the proposed visual perception action space which allows the model to extract information from a coarse-to-fine perspective. (c) is the specially designed reward for RAG, which combines outcome and retrieval performance across the entire sampling process.

## Method section

# VRAG-RL: Empower Vision-Perception-Based RAG for Visually Rich Information Understanding via Iterative Reasoning with Reinforcement Learning

Qiuchen Wang1, Ruixue Ding, $\mathbf { Y u Z e n g ^ { 1 } }$ , Zehui Chen1, Lin Chen1, Shihang Wang, Pengjun Xie, Fei Huang, Feng Zhao1∗ 1MoE Key Laboratory of Brain-inspired Intelligent Perception and Cognition, USTC qiuchenwang@mail.ustc.edu.cn, fzhao $9 5 6 @$ ustc.edu.cn

# Abstract

Effectively retrieving, reasoning and understanding visually rich information remains a challenge for traditional Retrieval-Augmented Generation (RAG) methods. On the one hand, traditional text-based methods cannot handle visual-related information. On the other hand, current vision-based RAG approaches are often limited by fixed pipelines and frequently struggle to reason effectively due to the insufficient activation of the fundamental capabilities of models. As reinforcement learning (RL) has been proven to be beneficial for model reasoning, we introduce VRAG-RL, a novel RL framework tailored for complex reasoning across visually rich information. With this framework, VLMs interact with search engines, autonomously sampling single-turn or multi-turn reasoning trajectories with the help of visual perception tokens and undergoing continual optimization based on these samples. Our approach highlights key limitations of RL in RAG domains: (i) Prior Multi-modal RAG approaches tend to merely incorporate images into the context, leading to insufficient reasoning token allocation and neglecting visual-specific perception; and (ii) When models interact with search engines, their queries often fail to retrieve relevant information due to the inability to articulate requirements, thereby leading to suboptimal performance. To address these challenges, we define an action space tailored for visually rich inputs, with actions including cropping and scaling, allowing the model to gather information from a coarse-to-fine perspective. Furthermore, to bridge the gap between users’ original inquiries and the retriever, we employ a simple yet effective reward that integrates query rewriting and retrieval performance with a model-based reward. Our VRAG-RL optimizes VLMs for RAG tasks using specially designed RL strategies, aligning the model with realworld applications. Extensive experiments on diverse and challenging benchmarks show that our VRAG-RL outperforms existing methods by $20 \%$ (Qwen2.5-VL-7B) and $30 \%$ (Qwen2.5-VL-3B), demonstrating the effectiveness of our approach. The code is available at https://github.com/Alibaba-NLP/VRAG.

# 2 VRAG-RL

In this section, drawing on insights and foundational ideas, we present a comprehensive description of our VRAG-RL framework. We start with the formulation of the problem $( \ S 2 . 1 )$ , then introduce the action space designed for visual perception $( \ S 2 . 2 )$ and the fine-grained reward specifically defined for the RAG task $( \ S 2 . 3 )$ . Finally, we illustrate the model interaction process in the rollout module and the reinforcement learning training implementation of our framework $( \ S 2 . 4 )$ .

# 2.1 Problem Formulation

Given a query denoted as $q$ , we have a huge collection of images $\mathcal { C } = \{ \mathbf { I } _ { 1 } , \mathbf { I } _ { 2 } , \ldots , \mathbf { I } _ { N } \}$ , consisting of $N$ images. Each image contains a variety of visually rich elements, such as flowcharts, charts, tables, and diverse layouts, derived from real-world documents across multiple domains, including slides and reports. Our goal is to efficiently reason, accurately retrieve the most relevant images, extract valuable information from the complex visual data, and generate the final answer $a$ to the query $q$ .

# 2.2 Visual Perception Action Integration for Understanding Information-Dense Regions

Previous works merely involved migrating textual RAG to the multi-modal domain, which simply meant inserting images into the context and then reasoning and responding. However, these efforts overlooked the characteristics of image data, where the efficiency of visual perception is closely related to image resolution, visual element layouts, information density, and other visually related factors. Motivated by these findings, we introduce a dynamic novel visual perception paradigm into VLMs that involves region selection and re-encoding at the token level, as illustrated in Figure 2.

Definition of Visual Perception Actions. We define the visual perception action space for VLMs by taking into account the specific characteristics of visual information. This enables the model to select regions with high information density or regions relevant to the query for a detailed view, acquiring information from a coarse to fine perspective. We integrate search queries, answer summaries, and visually specific actions into a unified action space to align with the model’s pre-training domain.

The policy model $\pi _ { \theta }$ interacts with the environment in the Thought-Action-Observation $( \mathcal { T } , A , \mathcal { O } )$ paradigm. In each interaction, the model generates the next action $\mathcal { A } _ { t } \sim \pi _ { \theta } ( \cdot \ | \ \mathcal { H } _ { t - 1 } )$ based on the trajectory $\mathcal { H } _ { t - 1 }$ from step $t - 1$ and earlier. A role-based function is used to extract visual perception tokens <region> and $< / \mathrm { r e g i o n } >$ , whose main purpose is to select, crop, and zoom in on the region of interest of the image that has already been retrieved in the context:

$$
\mathcal A _ { t } \times \mathcal O _ { k } \to \mathcal O _ { t } , k \in \{ 1 , 2 , \ldots , t - 1 \} ,
$$

Given a $w \times h$ image as an observation ${ \mathcal { O } } _ { k }$ , a bounding box $[ x _ { m i n } , y _ { m i n } , x _ { m a x } , y _ { m a x } ]$ within perception tokens can precisely delineate the position of region $\mathcal { R }$ , where $( x _ { m i n } , y _ { m i n } )$ and $( x _ { m a x } , y _ { m a x } )$

Figure 2: Comparison between our VRAG-RL and the traditional RAG in terms of perception methods. (a) Traditional methods lack effective perception, which easily leads to repetitive and ineffective retrieval calls and suboptimal outcomes. (b) Our VRAG-RL is efficient and accurate, enabling the model to perceive information-dense regions from a coarse-to-fine perspective.

represent the coordinates of the top-left and bottom-right pixels of region $\mathcal { R }$ . Some current models’ pre-training domains for grounding tasks normalize the coordinates to $[ 0 , \delta ]$ , resulting in actual coordinates of $\begin{array} { r } { ( x \times \frac { w } { \delta } , y \times \frac { h } { \delta } ) _ { . } } \end{array}$ , while other models, such as Qwen2.5VL, directly use the original coordinates without normalization. Then we will map the selected region $\mathcal { R }$ from the image tokens in context to the $w _ { r a w } \times h _ { r a w }$ raw image, and crop this raw image to obtain $\hat { \mathcal { R } }$ :

$$
\hat { \mathcal { R } } = C r o p ( \mathbf { I } _ { r a w } , [ x _ { m i n } \times \frac { w _ { r a w } } { w _ { e n c o d e r } } , y _ { m i n } \times \frac { h _ { r a w } } { h _ { e n c o d e r } } , x _ { m a x } \times \frac { w _ { r a w } } { w _ { e n c o d e r } } , y _ { m a x } \times \frac { h _ { r a w } } { h _ { e n c o d e r } } ] ) .
$$

where $( w _ { r a w } , h _ { r a w } )$ are the shape of the original image $\mathbf { I } _ {mathit { r a w } }$ , $( w _ { e n c o d e r } , h _ { e n c o d e r } )$ are determined by the vision encoder such that $w _ { e n c o d e r } \times h _ { e n c o d e r } = P i x e l s _ { m a x }$ . Finally, $\hat { \mathcal { R } }$ is integrated into the context as an observation: $\hat { \mathcal { R } }  \mathcal { O } _ { t }$ . Actually, the image token embedded in the context does not represent the original size of the image. The maximum pixel size $P i x e l s _ { m a x }$ for the vision encoder is often considerably smaller than the pixel of visually rich documents found in real-world applications. This is the reason why the region cropped from the original image and scaled within the vision encoder has a higher density of vision tokens. This simple yet effective "crop and re-input" strategy enhances visual perception performance by directly increasing perceptual resolution [50, 26, 37].

Trajectory Data Scaling-Up Based on Multi-Expert Sampling. To effectively train the model, especially smaller-scale models, to learn the utilization of Visual Perception Tokens while retaining their foundational capabilities, we need to train them with high-quality data through Supervised FineTuning before applying RL. We propose a multi-expert sampling strategy to scale up the trajectory data, aiming to sample diverse interactions within the same reasoning trajectory for each data.

The core idea is to utilize large-scale models $\pi _ { L M }$ to effectively guide the reasoning process and tool selections within a trajectory, while smaller expert models $\pi _ { E M }$ annotate coordinate under the guidance of large-scale models. At the $t _ { t h }$ interaction between the model and the environment:

$$
\mathcal { H } _ { t } = \{ \mathcal { T } _ { 1 } , \boldsymbol { \mathcal { A } } _ { 1 } , \boldsymbol { \mathcal { O } } _ { 1 } , \cdots , \boldsymbol { \mathcal { O } } _ { t - 1 } , \mathcal { T } _ { t } , \boldsymbol { \mathcal { A } } _ { t } , \boldsymbol { \mathcal { O } } _ { t } \} ,
$$

where $\mathcal { H } _ { t }$ is the trajectory, representing the sequence of past observations and actions leading up to the current step. The $\pi _ { L M }$ equipped with extensive capacities for understanding and processing complex multi-modal interactions, act as pioneers in determining the overarching reasoning pathway:

$$
\{ \mathcal { T } _ { t } , \mathcal { A } _ { t } \} = \pi _ { L M } ( \cdot \mid \mathcal { H } _ { t - 1 } ) ,
$$

We use a rule-based function to extract action and thought. If the action is search, the engine returns the original image as ${ \mathcal { O } } _ { t }$ . Otherwise, each time a visual perception token is output, we employ grounding-specific expert models to re-locate the coordinates of regions of interest:

$$
\hat { \mathcal { A } } _ { t } = \pi _ { E M } ( \cdot \mid \mathcal { H } _ { t - 1 } ; \mathcal { T } _ { t } ) ,
$$

where the expert models $\pi _ { E M }$ benefit from the guidance provided by the large model’s thought $\mathcal { T } _ { t }$ , leveraging these insights to enhance their precision in region localization. The newly generated

coordinates of the region of interest $\hat { \mathcal { A } } _ { t }$ will replace the old visual perception tokens $\boldsymbol { A } _ { t }$ generated by $\pi _ { L M }$ , and the re-encoded image serves as observation $\hat { \mathcal { O } } _ { t }$ :

$$
\hat { \mathcal { O } } _ { t } = \mathcal { P } _ { V } ( \mathcal { O } _ { t - 1 } , \hat { \mathcal { A } } _ { t } ) .
$$

where ${ \mathcal { P } } _ { V }$ represents the visual processing function, the selected region will undergo cropping, zooming in, and re-encoding before being inserted into the context.

# 2.3 Fine-Grained Reward Function Tailored for Enhancing RAG Framework

Unlike traditional RL methods that focus only on output results, VRAG-RL emphasizes optimizing retrieval in RAG, as retrieval quality directly affects overall performance. We designed a reward function with three components: pattern reward, retrieval efficiency reward, and modelbased outcome reward, guiding the model to efficiently retrieve information and generate high-quality answers.

Figure 3: Experiments on the impact of context length on model performance.

Retrieval Efficiency Reward. As shown in Figure 3, when the information is sufficient, an excessively long context can interfere with the model. Therefore, the earlier and more comprehensive the retrieval of relevant information, the better the model can construct a coherent and informative context for generating high-quality answers. Inspired by Normalized Discounted Cumulative Gain, and using our predefined relevance of the recalled images, we define:

$$
\mathrm { D C G } ( { \mathcal { D } } _ { t r j } ) = \sum _ { i = 1 } ^ { | { \mathcal { D } } _ { t r j } | } \frac { 2 ^ { s _ { i } } - 1 } { \log _ { 2 } ( i + 1 ) } , \quad s _ { i } = \left\{ 1 , \quad \mathrm { i f ~ } d _ { i } \in { \mathcal { D } } _ { r e l } \right. ,
$$

where $d _ { i } \in \mathcal { D } _ { t r j }$ represents stacked retrieved images within the trajectory, $\mathcal { D } _ { r e l }$ is the collection of relevant golden images, $s _ { i }$ is the predefined relevance score. We believe that the performance is optimal when all relevant documents are retrieved first, the Ideal-DCG is defined as:

$$
\mathrm { I D C G } ( { \mathcal D } _ { r e l } ) = \sum _ { i = 1 } ^ { | { \mathcal D } _ { r e l } | } \frac { 2 ^ { s _ { \mathrm { r e l } } } - 1 } { \log _ { 2 } ( i + 1 ) } + \sum _ { i = | { \mathcal D } _ { r e l } | + 1 } ^ { n } \frac { 2 ^ { s _ { \mathrm { u r e l } } } - 1 } { \log _ { 2 } ( i + 1 ) } = \sum _ { i = 1 } ^ { | { \mathcal D } _ { r e l } | } \frac { 1 } { \log _ { 2 } ( i + 1 ) } ,
$$

where $s _ { \mathrm { r e l } } = 1$ and $s _ { \mathrm { u n r e l } } = 0$ respectively represent the relevance scores of ideally relevant and irrelevant documents. Our Retrieval Efficiency Reward is defined as:

$$
r _ { R e t } = \frac { \mathrm { D C G } ( \mathcal { D } _ { t r j } , \mathcal { D } _ { r e l } ) } { \mathrm { I D C G } ( \mathcal { D } _ { r e l } ) } .
$$

where $r _ { R e t }$ , the modified NDCG, is directly used as the reward to reflect retrieval performance.

Pattern Consistency and Model-Based Outcome Rewards. The rule-based pattern reward is designed to encourage the model to follow the reasoning patterns during the interaction process:

$$
\begin{array} { r } { r _ { \mathrm { P a t } } \sim P a r s e ( \mathcal { H } ) , } \end{array}
$$

where $\mathcal { H }$ is the generated trajectory. $P a r s e ( \cdot )$ employ action tokens <search> and </search> to extract predefined actions in the action space. This is crucial for a reasoning agent with a predefined action space, as it helps effectively extract actions and thoughts. Regarding outcome reward, unlike rule-based methods that are prone to falling into local optima, we adopt a model-based reward:

$$
r _ { \mathrm { A n s } } \sim \pi _ { \mathrm { R M } } ( \cdot | \mathcal { Q } , \mathcal { A } _ { \mathrm { g o l d e n } } , \mathcal { A } _ { \mathrm { p r e d } } ) ,
$$

where $\mathcal { Q }$ represents the input query, $\mathcal { A } _ { \mathrm { g o l d e n } }$ is the reference golden answer, and $\mathcal { A } _ { \mathrm { p r e d } }$ is the answer generated by the VLMs. Based on these inputs, the evaluation model $\pi _ { \mathrm { R M } }$ assesses the correctness of the final answer. Please refer to Appendix A for the detailed prompt used in the model-based reward.

Integrated Reward Function. The final reward function is a weighted combination of the three components described above, with weights used to balance the contributions of each component:

$$
\displaystyle { r _ { \phi } = \alpha \cdot r _ { R e t } + \beta \cdot r _ { A n s } + \gamma \cdot r _ { P a t } } .
$$

where $\alpha + \beta + \gamma = 1$ . In practice, we usually set $\gamma = 0$ as the model can effectively learn the pattern after SFT. We set $\gamma = 0 . 1$ when performing RL with cold start to help the model learn the predefined pattern. By integrating these three components into the reward function, our VRAG-RL provides a comprehensive and fine-grained evaluation mechanism that guides the model in optimizing its reasoning and retrieval capabilities in a way that aligns closely with real-world applications.

# 2.4 Reinforcement Learning Framework with Iterative Reasoning

We apply RL to multimodal RAG agent tasks to enhance the capability of VLMs in retrieving and reasoning. Our RL framework is primarily divided into two parts for discussion: the rollout process for multimodal agent and the reinforcement learning training strategy for multi-turn interactions.

Multi-Round Generation with Search Engine and Visual Perception Actions. As shown in Algorithm 1, the model interacts with the external environment in multiple turns, where the observation, which is the image, is inserted into the trajectory in the role of the user. This is necessary to align with the model’s pre-training domain, where only the user token can insert image tokens.

# Algorithm 1 Interaction of VLM with the External Environment through Iterative Reasoning

Input: Input query $_ x$ , Policy model $\pi _ { \theta }$ , External environment $\nu$ , Maximum iterations $T$ .   
Output: Final trajectory $y$ .   
1: Initialize rollout sequence $y  \emptyset$ and action count $t \gets 0$   
2: while $t < T$ do   
3: Generate VLM response sequence $y _ { t } \sim \pi _ { \theta } ( \cdot \mid x , y )$   
4: Concatenate $y _ { t }$ to the $_ y$ sequence with the role of assistant: $y  y + y _ { t }$   
5: if <search> </search> detected in $y _ { t }$ then   
6: Extract search query $q \gets P a r s e ( y _ { t } )$ and Retrieve related image $I _ { t } = R e t ( q )$   
7: else if <region> </region> detected in $y _ { t }$ then   
8: Extract visual perception tokens $l o c \gets P a r s e ( y _ { t } )$ and Processing image $I _ { t } = P _ { V } ( l o c , y )$   
9: else if <answer> </answer> detected in $y _ { t }$ then   
10: return final generated trajectory $y$   
11: end if   
12: Concatenate vision tokens $I _ { t }$ to the sequence $_ y$ with the role of user: $y  y + I _ { t }$   
13: Increment action count $t \gets t + 1$   
14: end while   
15: return final generated trajectory $_ y$

Training Strategy for Reinforcement Learning in Multi-Step Interactions. We propose a RL framework that enables VLM to learn how to interact with search engines and gather visually rich information from a coarse-to-fine perspective. The optimization objective is formulated as:

$$
\displaystyle \operatorname* { m a x } _ { \pi _ { \theta } } \mathbb { E } _ { x \sim \mathcal { D } , y \sim \pi _ { \theta } ( \cdot | x ; \mathcal { V } ) } \left[ r _ { \phi } ( x , y ) \right] - \beta \mathbb { D } _ { \mathbf { K L } } \left[ \pi _ { \theta } ( y \mid x ; \mathcal { V } ) \mid \mid \pi _ { \mathrm { r e f } } ( y \mid x ; \mathcal { V } ) \right] ,
$$

where the $\pi _ { \theta }$ is the policy model, $\pi _ { r e f }$ is the reference model, $\mathbb { D } _ { \mathrm { K L } }$ is KL-divergence, and $y \sim$ $\pi _ { \theta } ( \cdot \mid x ; \mathcal { V } ) = \pi _ { \theta } ( \cdot \mid x ) \otimes \mathcal { V }$ is the rollout process. Our approach implements Group Relative Policy Optimization (GRPO) [13], which optimizes the model’s retrieval-augmented reasoning capability with group-sampled role-play trajectories. Please refer to Appendix C for more details.

# K.4 VRAG-RL Prompt

See Figure 9.

# K.5 Model-based Reward Prompt

See Figure 12.

Question: How many more Dugwells are there than Shallow Tubewells in the years of India's Energy Divide whose map was prepared by IWMI based on Minor Irrigation Census?

<think> To answer this question, I need to find the specific data related to Dugwells and Shallow Tubewells in India's Energy Divide map prepared by IWMI based on Minor Irrigation Census. This requires searching for the relevant information.

# </think>

<search> India's Energy Divide IWMI Minor Irrigation Census Dugwells Shallow Tubewells </search> <think>The image provided is a map showing the proportion of electric structures in India's Energy Divide. It indicates the proportion of electric structures using different color codes. However, it does not provide specific numbers for Dugwells and Shallow Tubewells. I need to search for more detailed data on Dugwells and Shallow Tubewells from the Minor Irrigation Census.

# </think>

<search> Detailed data on Dugwells and Shallow Tubewells data </search>

<think> The image contains a table with the number of structures, including Dugwells and Shallow Tubewells. I need to crop this part of the image to focus on the relevant data.

<region> [361, 366, 721, 517] </region>

Figure 7: Case 1 for VRAG-RL.

# Select & Crop & Zoom in

<think> The cropped image provides the specific numbers for Dugwells (9.20 million) and Shallow Tubewells (9.10 million). To find how many more Dugwells there are than Shallow Tubewells, I need to subtract the number of Shallow Tubewells from the number of Dugwells.

# </think>

<answer>There are 0.10 million (or 100,000) more Dugwells than Shallow Tubewells. </answer>

Question: Which H2 antagonist has a lower bioavailability: the drug that inhibits several CYP-450 isoenzymes and reduces hepatic blood flow or Famotidine?

<think> To answer this question, I need to identify the H2 antagonist that inhibits several CYP450 isoenzymes and reduces hepatic blood flow. Then, I will compare its bioavailability with that of Famotidine.

# </think>

<search> H2 antagonist that inhibits several CYP-450 isoenzymes</search> <think>The image provides information about drug interactions, specifically mentioning Cimetidine's effect on CYP-450 isoenzymes and hepatic blood flow. This aligns with the search query. I need to look at the lower right corner of the image to confirm this.

<region> [556, 337, 722, 505] </region>

Select & Crop & Zoom in

<think> The diagram confirms that Cimetidine inhibits the P-450 enzymes, leading to increased serum oncentrations of drugs metabolized by these enzymes. Now, I need to find information on the bioavailability of Cimetidine and Famotidine to determine which has lower bioavailability.

<search> bioavailability of Cimetidine and Famotidine </search> <think> Based on the provided table, Cimetidine has a bioavailability of $80 \%$ , while Famotidine has a bioavailability of $40 \%$ . Therefore, Famotidine has a lower bioavailability compared to Cimetidine. The drug that inhibits several CYP-450 isoenzymes and reduces hepatic blood flow is Cimetidine, as indicated in previous information.

Figure 8: Case 2 for VRAG-RL.

# </think>

<answer>Famotidine has a lower bioavailability $( 4 0 \% )$ compared to Cimetidine $( 8 0 \% )$ . Therefore, the H2 antagonist with lower bioavailability is Famotidine.</answer>

# VRAG-RL Prompt.

# System Prompt:

Answer the given question. You must conduct reasoning inside <think> and </think> first every time you get new information. After reasoning, if you find you lack some knowledge, you can call a search engine by <search> query </search> and user will return the searched results. Every time you retrieve an image, you have the option to crop it to obtain a clearer view, the format for coordinates is <bbox>[x1, y1, x2, y2]</bbox>. You can search as many times as your want. If you find no further external knowledge needed, you can directly provide the answer inside <answer> and </answer>, without detailed illustrations. For example, <answer> Beijing </answer>.

# User Prompt:

Query: {Query Description}

# Search-R1(-VL) Prompt.

# System Prompt:

Answer the given question. You must conduct reasoning inside <think> and </think> first every time you get new information. After reasoning, if you find you lack some knowledge, you can call a search engine by <search> query </search> and user will return the searched results. You can search as many times as your want. If you find no further external knowledge needed, you can directly provide the answer inside <answer> and </answer>, without detailed illustrations. For example, <answer> Beijing </answer>.

# User Prompt:

Query: {Query Description}

# Vanilla RAG Prompt.

# System Prompt:

Answer the given question. You must conduct reasoning inside <think> and </think> first every time you get new information. After reasoning, you should directly provide the answer inside <answer> and </answer>, without detailed illustrations. For example, <answer> Beijing </answer>.

# User Prompt:

Query: {Query Description} Reference: {Retrieved Images / Text Tokens}

# System Prompt:
