# 3 Method

## Figure caption (what the figure must convey)

Figure 3: Overall dataset generation pipeline. The whole construction process combining LLM reasoning (GPT-4o) and geometric grounding (Molmo-7B). The pipeline ensures spatial-textual consistency through cross-validation, producing our Point-CoT dataset.

## Method section

# 3 Method

Our core hypothesis is that reinforcement finetuning with grounded chain-of-thought (CoT) reasoning enhances visual-language reasoning capabilities. To investigate this, we propose a two-stage training framework: (1) supervised fine-tuning (SFT) with format-finetuning dataset, to support grounded CoT, followed by (2) GRPO-based RL optimization with outcome reward signals. Section 3.1 introduces the format fintuning data collection pipeline, and Section 3.2 details the model training approach.

Table 1: Statistics of dataset. The final dataset comprises 71K images with diverse question type. This mixture ensures coverage of both free-form and structured visual reasoning scenarios.   
# 3.1 Point-CoT: Format-Finetune Dataset

To enable models to explicitly understand and interact with content in images during multimodal reasoning, we propose the Point-CoT dataset. As shown in Figure 2, the Point-CoT dataset integrates the reasoning process of answering questions with point grounding, creating a novel form of multimodal chain-of-thought (CoT).

Our data generation pipeline addresses two critical challenges in visual-language reasoning: 1) synthesizing logically coherent reasoning chains with explicit visual grounding and 2) ensuring consistency between textual rationales and spatial referring. We design a hybrid pipeline that combines GPT-4o and Molmo-7B, leveraging their complementary strengths: GPT-4o excels at generating human-like reasoning patterns, while Molmo-7B specializes in fine-grained visual localization due to its pretraining on large-scaled geometric annotation tasks. Figure 3 illustrates the overall dataset generation pipeline.

Step 1: CoT Generation with GPT-4o. For each image-question-answer triplet from Mammoth-VL datasets, GPT-4o generates comprehensive, step-by-step reasoning traces with text tokens only. Each step may explicitly reference visual elements (e.g., chart components) crucial for deriving the correct and convincing answer. For the referenced visual elements, the model will be required to generate their descriptions, i.e., <point>...</point> and the number of objects, <point_result>...</point_result>.

Step 2: Points Grounding Generation with Molmo-7B. We then use Molmo-7B to annotate coordinates of points $\left\{ x _ { 0 } , y _ { 0 } , x _ { 1 } , y _ { 1 } , x _ { 2 } , y _ { 2 } , . . . \right\}$ for visual elements mentioned in each reasoning step. Coordinates follow raw image resolution rather than normalized scales, and points are formatted as <points $\mathbf { x } 0 { = } "$ ..." $y 0 = "$ ..." ...>description</points> preceding each reasoning step. After point generation, cross-validation on counts of points between GPT-4o rationales, i.e., number in <point_result>...</point_result> and Molmo-7B annotations will be conducted, and we will discard points with mismatches after eight retries.

The validation process improves the integrity and accuracy of the data, enhancing the quality of the Chain-of-Thought (CoT) reasoning from two perspectives. First, by using Molmo-7B for visual grounding, hallucinated elements in GPT-4o’s reasoning are filtered out because they will fail the grounding process. Second, if Molmo-7B fails to ground or provides incorrect annotations, the number of visual elements mentioned in GPT-4o’s text (e.g., “three bars in the chart”) will not match the number of instances grounded by Molmo-7B. Thus, if a model’s visual perception is accurate, the resulting CoT reasoning will also be accurate. This rigorous process reduces annotation errors compared to single-model approaches.

The final dataset comprises 71K images with diverse question types (counting, comparison, arithmetic) from the subset of Mammoth-VL. This mixture ensures coverage of both free-form and structured visual reasoning scenarios.

Figure 3: Overall dataset generation pipeline. The whole construction process combining LLM reasoning (GPT-4o) and geometric grounding (Molmo-7B). The pipeline ensures spatial-textual consistency through cross-validation, producing our Point-CoT dataset.

# 3.2 Model Training

Supervised Format Finetuning (SFT) with Point-CoT. We fine-tune a Qwen2.5-VL as the base model using our format finetuning dataset. Each training instance adheres to the following format:

<think>   
<points ...>...</points>... <points ...>...</points>... ...   
</think>   
<answer>...</answer>

The template design serves three purposes: 1) explicitly separating visual grounding from textual reasoning, 2) enabling deterministic parsing of coordinate references during evaluation, and 3) forcing the model to attend to spatial features before generating answers. Our ablation studies indicate that interleaving point annotations with textual content significantly enhance answer accuracy, suggesting that the model benefits from the alignment between spatial referring and thinking in grounded CoT.

Let $\theta$ be model’s parameter and $T$ be the length of the text. The loss function is:

$$
\mathcal { L } ( \theta ) : = - \mathbb { E } _ { ( x , y ) \sim \mathcal { D } _ { \mathrm { P o i n t - C o T } } } \sum _ { t = 1 } ^ { T } \log P ( y _ { t } | x , y _ { < t } ; \theta ) ,
$$

where $( x , y )$ is the query and target response with thinking in dataset $\mathcal { D } _ { \mathrm { P o i n t - C o T } }$

Reinforcement Finetuning (RFT) with GRPO. Despite obtaining point-grounded reasoning capability, initial SFT may cause performance drops in OOD domains, suggesting overfitting to synthetic reasoning patterns. To address this, we apply Reinforcement Learning (RL) to further optimize it.

We use the Group-wise Relative Policy Optimization (GRPO) algorithm (Shao et al., 2024) as the optimization method, which extends PPO by introducing task-specific advantage normalization. We implement GRPO with dual rewards to tackle the tension between structural and semantic correctness:

• Format Reward $( R _ { f } )$ measures structural adherence to the <think> </think> <answer> ... </answer> template via regex matching. It employs the grammar-level regex parser that checks 1) thinking process integrity and 2) whether the answer can be extracted from the answer tag.

• Accuracy Reward $\left( R _ { a } \right)$ computes answer correctness against ground-truth answer using

$$
R _ { a } : = \mathbb { I } ( \hat { y } = y ) .
$$

The combined reward $\hat { R } : = R _ { f } + R _ { a }$ is optimized on 15K ChartQA vanilla training data by:

$$
\mathcal { I } ( \theta ) : = \mathbb { E } _ { ( x , y ) \sim \mathcal { D } _ { \mathrm { C h a r t Q A } } } \frac { \pi _ { \theta } } { \pi _ { \theta ^ { \prime } } } \hat { R } - \beta \cdot D _ { \mathrm { K L } } ( \pi _ { \theta } \| \pi _ { \mathrm { S F T } } ) ,
$$

where $\beta$ is a hyper-parameter of $\mathrm { K L }$ divergence, and $\pi _ { \mathrm { S F T } }$ , $\pi _ { \theta }$ , and $\pi _ { \theta ^ { \prime } }$ is the model after SFT, the optimized model and the model before GRPO optimization.
