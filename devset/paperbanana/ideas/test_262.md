# 3 Methodology

## Figure caption (what the figure must convey)

Figure 1: Overview of our reinforcement fine-tuning framework. Multimodal tokens are autoregressively generated and decoded into completions, with token probabilities used to compute KL divergence along a single trajectory. Hybrid rewards are assigned to each completion, and token-level group relative advantages are calculated to guide policy optimization along with KL regularization.

## Method section

# 3 Methodology

In this section, we first present the preliminary formulation of unified multimodal models in 3.1. We then introduce a warm-up training scheme to equip the model with the capability of generating interleaved text-image outputs while preserving its pretrained knowledge in Sec. 3.2. Next, in Sec. 3.3, we describe our proposed GRPO training framework based on hybrid reward signals tailored for multimodal generation. Finally, we outline the training details in Sec. 3.4.

# 3.1 Preliminary

Unified multimodal models seek to integrate vision and language by leveraging a shared architecture capable of jointly modeling textual and visual modalities in both understanding and generation tasks. Given a multimodal input sequence $X = \{ x _ { 1 } , x _ { 2 } , . . . , x _ { n } \}$ , where each token $x _ { i }$ can correspond to either a textual or visual token, the model learns to autoregressively generate an output sequence $Y = \{ y _ { 1 } , \dots , y _ { m } \}$ , which is also capable of comprising both modalities. The generation process in unified models is typically modeled as an autoregressive probability distribution over the output tokens:

$$
p ( \boldsymbol { Y } | \boldsymbol { X } ) = \prod _ { t = 1 } ^ { m } p ( y _ { t } | \boldsymbol { X } , y _ { < t } ; \boldsymbol { \theta } ) ,
$$

Figure 1: Overview of our reinforcement fine-tuning framework. Multimodal tokens are autoregressively generated and decoded into completions, with token probabilities used to compute KL divergence along a single trajectory. Hybrid rewards are assigned to each completion, and token-level group relative advantages are calculated to guide policy optimization along with KL regularization.

where $\theta$ denotes the model parameters, and the conditional generation at each step relies on both the input sequence $X$ and the previously generated tokens $y _ { < t }$ . The unified model is generally optimized using a standard language modeling objective covering multimodal sequences:

$$
\mathcal { L } = - ( \sum _ { t = 1 } ^ { T } \mathbb { I } _ { t x t } ( t ) l o g P ( y _ { t } | x , y _ { < t } ) + \sum _ { t = 1 } ^ { T } \mathbb { I } _ { i m g } ( t ) l o g P ( y _ { t } | x , y _ { < t } ) ) .
$$

This framework allows for flexible training across various tasks simultaneously, such as captioning, image generation, and more complex multimodal reasoning. However, due to the lack of high-quality training data that explicitly supervises interleaved text-image generation, current unified models often struggle to realize their potential for multimodal generation, leading to limited and inconsistent performance in such tasks.

# 3.2 Unlocking interleaved generation

To equip unified models with interleaved generation and multimodal reasoning capabilities, we propose a warm-up training scheme that activates new functionalities while preserving existing strengths. Unified models are pretrained on large-scale multimodal data comprising both text and images, theoretically equipping them for multimodal interleaved generation. However, they often struggle with smoothly transitioning between modalities and aligning context across text and image. Direct fine-tuning on novel tasks may substantially impair the model’s pretrained competencies and induce catastrophic forgetting. To address this, we introduce a hybrid data-based warm-up phase that bridges pretraining and task-specific fine-tuning. In this stage, we incorporate a large corpus of high-quality supervised fine-tuning (SFT) data, including either curated human-labeled samples or distilled outputs from strong multimodal LLMs. We further introduce interleaved text-image data to expose the model to multimodal generation patterns, while blending in purely textual data to preserve and reinforce its language understanding and generation capabilities. This strategy helps unlock interleaved generation abilities without compromising the model’s original strengths.

# 3.3 Reinforcement fine-tuning

Once the model is warmed up, we proceed to a GRPO-based optimization phase to further enhance generation quality and cross-modal alignment. During reinforcement fine-tuning, we apply the GRPO algorithm guided by a hybrid supervised signal comprising both rule-based metrics and model-based reward, as shown in Figure 1.

Unified policy for multimodal generation. To enhance interleaved text-image generation and multimodal reasoning, we adapt Group Relative Policy Optimization (GRPO) [21], an efficient reinforcement learning algorithm originally proposed for text-only LLMs. GRPO estimates tokenlevel advantages by conducting intra-group comparisons among generated responses conditioned on the same query. Given an input instance $X$ , a behavior agent $\phi _ { \theta _ { o l d } }$ samples a batch of $G$ candidate responses $\{ Y _ { i } \} _ { i = 1 } ^ { G }$ . However, previous applications of GRPO have been limited to optimizing textonly policies. To extend it to unified models capable of generating both text and images, we treat the multimodal generation as a single decision process: $Y _ { i } = \{ y _ { 1 } ^ { t x t } , \dots , y _ { k } ^ { t x t } , y _ { k + 1 } ^ { i m g } , \dots , y _ { m } ^ { i m g } \}$ , and adapt the GRPO framework accordingly. The GRPO optimization objective incorporates a clipped surrogate loss term augmented with a KL-penalty to ensure stable policy updates, formulated as:

$$
\mathcal { L } _ { G R P O } ( \theta ) = \frac { 1 } { G } \sum _ { i = 1 } ^ { G } \frac { 1 } { | Y _ { i } | } \sum _ { t = 1 } ^ { | Y _ { i } | } m i n [ \mathbb { D } _ { u n i } ( t ) \hat { A } _ { i , t } , c l i p ( \mathbb { D } _ { u n i } ( t ) , 1 - \epsilon , 1 + \epsilon ) \hat { A } _ { i , t } ] ,
$$

where $\mathbb { D } _ { u n i }$ represents the unified KL divergence computed per token across modalities:

$$
\mathbb { D } _ { u n i } ( t ) = \frac { \pi _ { \theta } ( y _ { i , t } ^ { t x t } | X _ { i } , y _ { i , \le t } ) } { \pi _ { \theta _ { o l d } } ( y _ { i , t } ^ { t x t } | X _ { i } , y _ { i , \le t } ) } \mathbb { I } _ { t \le k } ( t ) + \frac { \pi _ { \theta } ( y _ { i , t } ^ { i m g } | X _ { i } , y _ { i , \le t } ) } { \pi _ { \theta _ { o l d } } ( y _ { i , t } ^ { i m g } | X _ { i } , y _ { i , \le t } ) } \mathbb { I } _ { t > k } ( t ) .
$$

The advantage $\hat { A } _ { i , t }$ for the $i$ -th response at time step $t$ is determined by normalizing the rewards obtained across the response group, according to:

$$
\hat { A } _ { i , t } = \frac { r ( X , Y _ { i } ) - m e a n ( \{ r ( X , Y _ { 1 } ) , . . . , r ( X , Y _ { G } ) \} ) } { s t d ( \{ r ( X , Y _ { 1 } ) , . . . , r ( X , Y _ { G } ) \} ) } .
$$

The hyperparameter $\epsilon$ controls the permissible deviation from the reference policy. The clipping function constrains the policy ratio within a specified interval, preventing overly large updates. This regularization mechanism enhances training stability and reduces the risk of performance collapse due to aggressive policy shifts.

Hybrid reward signal. Formally, a group of reward models assign a scalar score to each response, producing a set of $G$ rewards $r = \{ r _ { 1 } , \ldots , r _ { G } \}$ corresponding to the $G$ candidates. To guide the optimization of the unified model, we design a hybrid reward signal that integrates multiple taskspecific objectives. The hybrid reward aims to jointly enhance the quality of both generated text and images, as well as ensure output format consistency.

To better model and optimize the interleaved multimodal outputs, we begin with a probabilistic decomposition of the joint distribution over input prompt $X$ , generated text $Y _ { t x t }$ , and generated image $Y _ { i m g }$ . We decompose the joint probability as:

$$
p ( Y _ { t x t } , Y _ { i m g } | X ) = p ( Y _ { t x t } | X ) p ( Y _ { i m g } | X , Y _ { t x t } ) .
$$

From this perspective, we design our hybrid reward to align with the two conditional components: The textual reward $r _ { t }$ evaluates $p ( Y _ { t x t } | X )$ , assessing the relevance and coherence of the generated text given the prompts. The visual rewards $r _ { v }$ targets $\bar { p } ( Y _ { i m g } | X , Y _ { t x t } )$ , measuring the image’s quality and its alignment with the text and prompt context. Furthermore, we incorporate a format reward $r _ { f }$ to regularize the structure of the generated content. Specifically, we leverage special tokens <think> and ${ \tt < v i s > }$ to explicitly separate different modalities in the content sequence, guiding the model to adhere to a consistent and interpretable format. This formatting strategy is illustrated in Figure 1. The textual relevance reward $r _ { t }$ is assessed by [35] and the visual reward is assessed by ImageReward [36]. To this end, our hybrid reward function is defined as follows:

Table 1: Comparison with existing methods on MMIE. The proposed method significantly improves the generation quality of unified models, producing interleaved text–image outputs that are both coherent and aligned with instructions.   
$$
r ( X , Y _ { i } ) = r _ { t } ( X , Y _ { i } ) + r _ { v } ( X , Y _ { i } ) + r _ { f } ( X , Y _ { i } ) .
$$

Process-level reward. While outcome supervision provides a single reward at the end of each output, this sparse feedback may be insufficient and inefficient for complex multimodal generation tasks. To address this, we additionally incorporate process-level supervision, which offers intermediate rewards at the end of each modality step. Formally, given a set of sampled outputs $\{ Y _ { i } \} _ { i = 1 } ^ { G }$ , a process reward model assigns a sequence of rewards to each output: R = {{rindex(1)1 , . $R = \{ \{ r _ { 1 } ^ { i n d e x ( 1 ) } , . . . , r _ { 1 } ^ { i n d e x ( K _ { 1 } ) } \} , . . . , \{ r _ { G } ^ { i n d e x ( 1 ) } , . . . , r _ { G } ^ { i n d e x ( K _ { G } ) } \} \} .$ , rindex(KG)G }}, where index(j) denotes the end token index of the $j$ -th step, and $K _ { i }$ is the total number of modality steps in the $i$ -th output. Each step reward is then normalized using the overall mean and standard deviation across all samples. To compute token-level advantages, we accumulate the normalized rewards from all subsequent steps: $\begin{array} { r } { \hat { A } _ { i , t } = \sum _ { i n d e x ( j ) \geq t } \hat { r } _ { i } ^ { i n d e x ( j ) } } \end{array}$ t rˆindex(j)i . The final policy is then optimized by maximizing the GRPO objective using these token-level advantages.

# 3.4 Training details

We implement VILA-U [32] as our foundation unified model. Thanks to its unified pretraining paradigm, which jointly learns multimodal comprehension and text-to-image generation, the model inherently possesses the potential for multimodal output. Our approach builds on this capability and unlocks interleaved generation with only minimal additional data. During the warm-up stage, we collect 0.3M text-image paired samples with interleaved outputs from ActivityNet [1], GenHowTo [23] and OpenStory $^ { + + }$ [37]. To preserve the model’s original multimodal understanding and generation abilities, we further incorporate 1M multimodal understanding samples from EMOVA [2] and 1M text-to-image generation samples from JourneyDB [25]. For the GRPO stage, we curate a dataset of 0.1M samples (from the same sources as in the warm-up stage) focusing on visual storytelling and multimodal interleaved reasoning to facilitate effective policy optimization.
