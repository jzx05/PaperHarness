# 4 Method

## Figure caption (what the figure must convey)

Figure 3: The overall architecture of the Fact-R1 is illustrated, with the upper part showing the FakeVV dataset construction process and the lower part presenting the training pipeline of Fact-R1.

## Method section

# 4 Method

As illustrated in Figure 3, the training pipeline of Fact-R1 consists of three sequential stages designed to progressively endow the model with the ability to handle complex misinformation detection tasks.

# 4.1 Long-CoT Instruction Tuning

Existing open-source MLLMs exhibit limited reasoning capabilities in the misinformation domain. To address this, we construct a misinformation long-Chain-of-Thought (long-CoT) instruction tuning dataset from the FakeVV corpus and fine-tune an open-source MLLM to inject domain-specific reasoning knowledge and long-CoT capability, providing a foundation for subsequent high-level reasoning tasks. As shown in Figure 3, the long-CoT dataset is built using previously generated news-domain video captions and audio transcripts as textual proxies for video inputs, aligning with the text-only optimization of current deep reasoning models such as DeepSeek-R1. For each instance, the video title, caption, and audio are provided to DeepSeek-R1, which assesses the veracity and generates a multi-step reasoning trace enclosed within <think> tags. We filter the generated responses by retaining only samples that meet two criteria: (1) the model correctly predicts the real/fake label, and (2) the reasoning trace explicitly and accurately identifies the manipulated entity. This process yields approximately 85,000 high-quality long-CoT instances for the first-stage instruction tuning.

# 4.2 Preference Alignment via DPO

To further align the model’s outputs with human expectations, as shown in Figure 3, we fine-tune Fact-R1 using Direct Preference Optimization (DPO) on a curated set of 5k human-annotated preference pairs. These samples specifically target common failure cases, such as inaccurate answers, hallucinated fake entity descriptions, and commonsense inconsistencies. Each pair consists of a human-preferred output $y _ { \mathrm { l a b e l } }$ and a suboptimal model-generated response $y _ { \mathrm { p r e d } }$ , where the preferred output demonstrates superior factual accuracy, reasoning coherence, and output formatting. Following the DPO objective [28], the model is optimized to assign higher likelihood to $y _ { \mathrm { l a b e l } }$ without requiring an explicit reward model. The loss is defined as:

$$
\mathcal { L } _ { \mathrm { D P O } } = - \log \frac { \exp \left( \beta \cdot r ( y _ { \mathrm { l a b e l } } ) \right) } { \exp \left( \beta \cdot r ( y _ { \mathrm { l a b e l } } ) \right) + \exp \left( \beta \cdot r ( y _ { \mathrm { p r e d } } ) \right) } ,
$$

Figure 3: The overall architecture of the Fact-R1 is illustrated, with the upper part showing the FakeVV dataset construction process and the lower part presenting the training pipeline of Fact-R1.

Figure 4: Fact-R1 incorporates News Video Caption and News Image OCR as auxiliary tasks to enhance its misinformation detection capability.

where $r ( y )$ denotes the reward computed from the log-ratio of likelihoods under the current policy and a frozen reference policy. This preference-based alignment encourages Fact-R1 to generate outputs that better match human expectations in reasoning accuracy and response structure, while maintaining stable training.

# 4.3 GRPO with Verifiable Reward Function

Inspired by recent advances in purely reinforcement-based training [14], we explore the potential of MLLMs to acquire sophisticated reasoning abilities through self-evolution driven solely by rewardguided optimization, without reliance on supervised instruction.

Table 2: Performance comparison on three real-world datasets. The best results are in red bold.   
Table 3: Ablation study on the contribution of key components in Fact-R1.   
Table 4: Evaluating the Impact of the Reward Function in Fact-R1.   
Figure 5: The interpretability accuracy of the outputs from the six models.

Figure 6: Interpretability score distribution across forgery types.

Group Relative Policy Optimization (GRPO). We adopt GRPO [32] to fine-tune the policy network without requiring an explicit value function or critic model. GRPO estimates relative output quality by comparing a group of candidate responses generated under the current policy. Given an input, the model samples a set of responses $\left\{ y _ { 1 } , y _ { 2 } , \ldots , y _ { G } \right\}$ , each assigned a reward based on correctness and alignment with human preferences. The normalized advantage for each response $y _ { i }$ is computed as:

$$
A _ { i } = { \frac { r _ { i } - \operatorname* { m e a n } ( \{ r _ { 1 } , \dots , r _ { G } \} ) } { \operatorname { s t d } ( \{ r _ { 1 } , \dots , r _ { G } \} ) } } .
$$

This normalization mitigates reward variance and stabilizes training. The policy is optimized to maximize the importance-weighted advantage while regularizing deviation from a reference model:

$$
\mathcal { L } _ { \mathrm { G R P O } } = \frac { 1 } { G } \sum _ { i = 1 } ^ { G } \left( \operatorname* { m i n } \left( \frac { \pi _ { \theta } ( y _ { i } ) } { \pi _ { \mathrm { o l d } } ( y _ { i } ) } A _ { i } , \ \mathrm { c l i p } \left( \frac { \pi _ { \theta } ( y _ { i } ) } { \pi _ { \mathrm { o l d } } ( y _ { i } ) } , 1 - \epsilon , 1 + \epsilon \right) A _ { i } \right) - \beta \mathbb { D } _ { \mathrm { K L } } ( \pi _ { \theta } \parallel \pi _ { \mathrm { r e f } } ) \right) .
$$

Here, $\pi _ { \theta }$ is the current policy, $\pi _ { \mathrm { o l d } }$ the sampling policy, and $\pi _ { \mathrm { r e f } }$ a fixed reference model.

Verifiable Reward Modeling for Misinformation Detection To effectively adapt Reinforcement Learning (RL) to the misinformation domain, we design a rule-based verifiable reward function for video misinformation detection. The total reward $R$ is composed of four components:

1. Accuracy Reward $( R _ { \mathrm { a c c } } )$ : Measures whether the model’s predicted class matches the ground truth. 2. Format Reward $R _ { \mathrm { f o r m a t } } )$ : Encourages proper formatting of reasoning content within the <think> and </think> tags, and the final answer within the <answer> and </answer> tags. 3. Reasoning Keywords Reward $( R _ { \mathrm { w o r d } } )$ : Rewards reasoning traces that contain key reflective terms such as “First”, “However”, or “In conclusion”. 4. Entity Grounding Reward $( R _ { \mathrm { e n t i t y } } )$ : Ensures the model correctly identifies manipulated entities in the reasoning trace. A judge model $J$ is prompted to verify whether the predicted reasoning (within the <think $>$ tag) contains a correct reference to the ground-truth fake entity $e ^ { * }$ :

$$
R _ { \mathrm { e n t i t y } } ( q , y ) = { \left\{ \begin{array} { l l } { 1 , } & { { \mathrm { i f ~ } } J ( y _ { \mathrm { < t h i n k > } } , e ^ { * } ) = { \mathrm { T r u e } } } \\ { 0 , } & { { \mathrm { o t h e r w i s e } } } \end{array} \right. }
$$

Finally, the overall verifiable reward function $R$ is defined as:

$$
R = \left\{ \begin{array} { l l } { 0 . 8 \cdot R _ { \mathrm { a c c } } + 0 . 1 \cdot R _ { \mathrm { f o r m a t } } + 0 . 1 \cdot R _ { \mathrm { w o r d } } , } & { \mathrm { i f ~ } y _ { \mathrm { l a b e l } } = \mathrm { r e a l } } \\ { 0 . 7 \cdot R _ { \mathrm { a c c } } + 0 . 1 \cdot R _ { \mathrm { f o r m a t } } + 0 . 1 \cdot R _ { \mathrm { w o r d } } + 0 . 1 \cdot R _ { \mathrm { e n t i t y } } , } & { \mathrm { i f ~ } y _ { \mathrm { l a b e l } } = \mathrm { f a k e } } \end{array} \right.
$$

As illustrated in Figure 4, we introduce News Video Caption and News Image OCR as auxiliary tasks for misinformation detection, jointly trained to enhance the visual reasoning capability of Fact-R1. These auxiliary tasks explicitly guide the model to learn fine-grained visual-textual alignment, thereby improving its perception and understanding of manipulated content. The reward function for each auxiliary task consists of two components: Accuracy Reward and Format Reward, weighted at 0.9 and 0.1, respectively. The accuracy reward $R _ { \mathrm { a c c } }$ is computed using task-specific evaluation metrics:

$$
R _ { \mathrm { a c c } } ( q , y ) = \left\{ { \begin{array} { l l } { 1 - { \frac { \mathrm { E d i t D i s t a n c e } ( q , y ) } { \mathrm { m a x } ( | q | , | y | ) } } , } & { { \mathrm { i f ~ t a s k } } = \mathrm { O C R } , } \\ { \mathrm { R O U G E - L } ( q , y ) , } & { { \mathrm { i f ~ t a s k } } = \mathrm { C a p t i o n } . } \end{array} } \right.
$$

where $q$ denotes the predicted sequence and $y$ is the ground truth. For the OCR task, we adopt normalized edit distance to measure character-level accuracy, while for the caption task, we use the ROUGE- $\mathrm { . L }$ score normalized to the [0, 1] range to evaluate sequence similarity. By incorporating these auxiliary reward functions into the reinforcement learning process, Fact-R1 achieves more stable training and effectively integrates OCR and caption-based reasoning, thereby enhancing its ability to detect and interpret video-based misinformation through stronger visual-textual alignment.

# (1) Single-modal detection methods:

• BERT [10]: A widely used pre-trained language model designed for natural language understanding tasks, employed here for text-based misinformation detection using video titles and descriptions.

# (2) Multimodal detection methods:

• TikTec [30]: A multimodal misinformation detection framework that leverages subtitles extracted from audio tracks and visual frames to effectively capture key information across modalities and improve detection performance.

• FANVM [9]: A topic-agnostic fake news video detection model based on adversarial learning and topic modeling. It dynamically adjusts the weight of comment features using stance estimation between titles/descriptions and comments through Gibbs sampling-based LDA.

• SV-FEND [24]: A multimodal approach for short video fake news detection that selects informative features via cross-modal correlation analysis and integrates social context using co-attention and self-attention mechanisms. It captures inconsistencies between text, visual, and audio modalities to improve detection accuracy.

Figure 9: The candidate news sample retrieval pipeline based on Visual-to-Textual Retrieval matching employed in the FakeVV dataset.

Figure 10: The candidate news sample retrieval pipeline based on Textual-to-Visual Retrieval matching employed in the FakeVV dataset.

Figure 11: The candidate news sample retrieval pipeline based on Textual-to-Textual Retrieval matching employed in the FakeVV dataset.

• FakingRec [6]: A short video misinformation detection method focusing on the "creative process" behind fake content. It employs a dual-branch network to model both material selection (emotional and semantic preferences) and editing behavior (spatial and temporal features).

# (3) Closed-source MLLMs:

• GPT-4o [1]: A state-of-the-art closed-source multimodal large language model from OpenAI, supporting visual and text inputs, known for its strong reasoning and generation capabilities.   
Gemini2-thinking [35]: A multimodal large language model developed by Google DeepMind, designed for advanced reasoning tasks across text and vision modalities.   
• GPT-o1-mini [16]: A smaller-scale version of GPT-o1, optimized for reasoning and generation tasks with strong performance on text-based evaluations.   
DeepSeek-R1 [14]: A powerful open-source multilingual large language model developed by DeepSeek, optimized for both natural language understanding and generation across diverse tasks.

# (4) Open-source MLLMs:

• Qwen2.5-VL [3]: An open-source multimodal large language model supporting image and text inputs, with competitive performance on vision-language understanding benchmarks.   
• QVQ-72B-preview [36]: A large-scale open-source vision-language model designed for visual reasoning tasks, preview version with 72 billion parameters.   
InternVL2.5 [8]: A vision-language model optimized for cross-modal understanding, supporting fine-grained visual reasoning tasks.   
InternVL2.5-78B-MPO [39]: A scaled-up version of InternVL2.5 with 78 billion parameters, incorporating multimodal pre-training and optimization strategies for enhanced reasoning.

# A.3 Implementation Details

All experiments are conducted using PyTorch on $8 \times$ NVIDIA A100 GPUs, with Qwen2.5-VL as the base multimodal large language model (MLLM) and the default 8-frame sampling strategy for video inputs.

Stage 1 (Long-CoT Tuning). We apply LoRA for efficient fine-tuning and the LoRA hyperparameters are set as lora_ $\scriptstyle x = 1 2 8$ and lora_alpha $= 2 5 6$ , with the learning rate for the mm_projector set to $2 \times 1 0 ^ { - 6 }$ . The visual encoder remains frozen throughout this stage. LoRA fine-tuning is performed with a learning rate of $2 \times 1 0 ^ { - 5 }$ and a batch size of 2. The model is trained for two epochs using the AdamW optimizer with a cosine annealing learning rate scheduler. This stage uses 85k highquality instances generated from the Misinformation Long-CoT Generation process, derived from the FakeVV training set, with an equal split between fake and real samples.

Stage 2 (DPO). We train for one epoch on $5 \mathrm { k }$ human preference pairs from the FakeVV training set, using a batch size of 4 and a learning rate of $2 \times 1 0 ^ { - 5 }$ . The reference model is kept frozen, and gradient clipping is applied with a maximum norm of 1.0. We adopt the AdamW optimizer with a linear learning rate scheduler and warm-up over the first 500 steps. The DPO scaling factor $\beta$ is set to 0.1. Training is conducted with mixed precision (fp16) for improved efficiency.

Stage 3 (GRPO). We train for 172 steps using the verifiable reward function, sampling four candidate responses per input. The learning rate is set to $\mathrm { \bar { 1 } } \times 1 0 ^ { - 6 }$ . Following the GRPO framework [32], rewards are computed based on reasoning correctness, entity-level alignment, and formatting consistency. Within each candidate group, rewards are normalized to estimate the relative quality of responses, which are then used to compute the importance-weighted advantages. Policy updates are performed with clipped advantage weighting and KL regularization against a frozen reference model to ensure training stability.

This stage utilizes $1 5 \mathrm { k }$ news samples for the main task, including training data from the FakeTT and FakeSV datasets. Additionally, we incorporate $3 \mathrm { k }$ News Image OCR and 3k News Video Caption samples as auxiliary tasks to enhance visual-textual reasoning. The rewards from auxiliary tasks are integrated with the main task rewards through a weighted sum to jointly guide the optimization.

Russia's ambassador to UK appears to laugh and dismiss Nord Stream inquiry.

Kim Kardashian joins Roy Wood Jr. and his panel to play 'Lie-curious.

Figure 12: Examples of Event-type and Person-type Manipulated Cases.

(b) Person-type manipulation.

In Algorithm 1, we outline the GRPO training procedure. During training, the policy samples a group of responses for every input and assigns task-specific, verifiable rewards—accuracy-centred for OCR and captioning, and multi-component for misinformation detection (accuracy, format, key-word usage, and entity grounding). The rewards are z-normalized within each group to obtain advantages, which are then optimized with a clipped GRPO objective regularized by a KL term to the reference model.

# B Analysis of News-domain Video Caption Generation

We introduce News-domain Video Caption as an enhanced description for news videos, which plays a critical role in both the Misinformation Long-CoT Generation and the GRPO with Verifiable Reward Function stages. Unlike conventional video captions, these captions incorporate specific news-related entities, enabling large language models to better understand multimodal video news.

We utilize the GPT-4o model to generate instruction-based, news-domain descriptions for video keyframes, guided by auxiliary information such as the original news title and associated entity names. Through carefully designed prompts in Figure 23, the generated captions are aligned with the factual content of each news image. Post-generation, we perform rigorous post-processing and validation to ensure the accuracy of the captions, confirming that the descriptions faithfully reflect the visual content and support effective learning of news-related semantics.

Figure 7 illustrates the data construction process and demonstrates how our approach produces accurate, fact-grounded video descriptions.

Officials call Russia's cyberattack 'worst telecom hack' in US history.

# (c) Location-type manipulation.

Trump is planning to use the FBI to address personal grievances.

Figure 13: Examples of Location-type and Organization-type Manipulated Cases.

(d) Organization-type manipulation.

# C Analysis of FakeVV dataset

# C.1 Analysis of Misinformation Data Construction

To generate fine-grained manipulated news samples, we propose a challenging non-random entity replacement strategy to construct semantically inconsistent fake data. The overall workflow is described as follows: each news sample is represented as a pair (Img, Title), where Img denotes the first frame of the news video and Title refers to the corresponding news headline. We first extract visual and textual embeddings of each sample using the CLIP model to build a semantic news database. For any given query sample, we retrieve the top three most similar candidates from this database based on cosine similarity, providing entity references for subsequent manipulation.

The retrieval strategy randomly selects one of the following five methods:

• Visual-to-Visual Retrieval: As shown in Figure 8, the query image is used to retrieve the top three most similar images, along with their associated news titles. The query title “Three found alive and four bodies recovered after tourist boat capsizes in Red Sea” and the retrieved titles are then fed into GPT-4o with the designed prompt (Figure 25) to generate a fluent fake news title, such as “Three found alive and four bodies recovered after tourist boat capsizes in Mediterranean Sea.”

• Visual-to-Textual Retrieval: As illustrated in Figure 9, the query image is used to retrieve the top three most similar text embeddings and their corresponding news titles. For example, given the query title “Biden waits in line and votes in Delaware,” GPT-4o generates a fake title like “Biden waits in line and votes in California.”

• Textual-to-Visual Retrieval: As illustrated in Figure 10, the query text (news title) is used to retrieve the top three most similar image embeddings and their associated titles. For example, the query title “Honig explains why Jack Smith made move to dismiss Trump’s case” leads to the generated fake title “Honig explains why Jack Smith made move to dismiss Putin’s case.”

Figure 14: Reward Curve Over Training Steps.

Figure 15: Response Length Curve Over Training Steps.

Figure 16: Consistency between MLLMs and human evaluation on explainability-correct samples from the FakeVV test set.

Figure 17: Consistency between MLLMs and human evaluation on explainability-error samples from the FakeVV test set.

• Textual-to-Textual Retrieval: As illustrated in Figure 11, the query title is used to retrieve the top three most similar textual samples. For instance, the query title “Prosecutor drops federal criminal cases against Trump” results in the fake title “Prosecutor drops federal criminal cases against Biden.”

• Random Selection: Three random video-text pairs are selected from the database and used as reference inputs to GPT-4o for editing the query news title.

Based on the retrieved candidates, the query sample and the selected samples are input to GPT-4o, which replaces one randomly selected target entity in the query title using a carefully designed prompt, thereby generating manipulated news titles with semantic inconsistency.

# C.2 Additional Dataset Details

In this study, we show four types of manipulated news samples by replacing different categories of entities drawn from semantically similar samples: Person, Location, Event, and Organization. Figure 12 and Figure 13 present example cases for each manipulation type. Notably, the manipulated news titles exhibit minimal detectable artifacts and maintain fluent semantic coherence, making the detection task challenging. This design requires models to perform robust reasoning to accurately identify the inconsistencies.

# D Prompt Analysis

(1) Prompt for News-domain Video Caption Generation. Figure 23 illustrates the prompt we designed for guiding GPT-4o to generate news-domain video captions. This prompt helps enrich visual information, enhancing the model’s understanding of news content.

(2) Prompt for Explainability Evaluation (Judge Model). Figure 24 shows the prompt used to instruct GPT-4o to assess whether the model’s reasoning process accurately identifies and describes the fake entity. This unified evaluation framework is used to obtain the interpretability metric for models on the FakeVV test set.

Figure 18: In two illustrative cases, Fact-R1 exhibits impressive deep reasoning abilities. Its longform reasoning traces reveal not only a high degree of logical rigor and depth, but also precise identification of the manipulated (fake) entity.

(3) Prompt for Misinformation Data Construction. Figure 25 presents the prompt we use to guide GPT-4o in generating fluent fake news titles. The generation process leverages information from three reference titles to modify the original title, ensuring semantic plausibility while introducing manipulation.
