# 3 Methodology

## Figure caption (what the figure must convey)

Figure 1: Pipeline overview. Step 1: Finetune LLM for general flow generation (SFT, 500K promptflow pairs). Step 2.1: Train reward model (100K prompt-flow-score triplets). Step 2.2: Optimize for quality using GRPO. $\fire =$ learning, $\snow =$ frozen.

## Method section

# 3 Methodology

Our goal is to enable efficient training of a human-preference based, prompt-to-workflow prediction system. Ideally, this system should be able to innovate and produce novel, unseen flows. Prior work struggled with this aspect, primarily due to their reliance on scoring images generated with a large set of fixed flows, whose parameters were sampled uniformly from a predefined set of options. To overcome this hurdle, we propose a two-phase training strategy. In the first, we pre-train on a large set of un-scored flows. This avoids the need to generate and score images, allowing us to use a much larger set to teach the LLM the structure of flows and the available components. Then, we perform a second tuning stage, where we leverage human-preference predictor models jointly with recent reinforcement-learning ideas (GRPO [48]) to drive the model towards better-performing subsets of the flow space. As training progresses, more samples are drawn from these regions, and hence, less computation is wasted on inefficient exploration.

However, generating and scoring images during LLM training is itself a costly process, which requires an order of a minute for every training step. Hence, we draw on ideas from the autonomous driving literature, where costly simulations are often replaced by faster predictors trained to replicate simulation outputs [2, 25, 26]. Here, we apply this idea by learning surrogate reward models that predict the final image score directly from the prompt and workflow pair. Notably, prior work has observed that such surrogates are susceptible to reward-hacking solutions [17, 50, 58]. Motivated by findings that ensembles can mitigate reward hacking [7, 65], we train an ensemble of such models and use their variance as a measure of uncertainty, allowing us to filter out samples that optimize for any individual surrogate reward model. Below we present these core components in greater detail and provide an overview of additional design choices or components that allow us to increase efficiency further or refine our results. An overview of our training pipeline is shown in Figure 1.

# 3.1 Training Data

To train our model we use the flow and prompt dataset of ComfyGen [16]. This set contains 33 human-created flows that define an overall graph structure, further augmented by randomly sampling novel parameter choices for existing blocks such as different base models, differnet LoRAs, diffusion samplers or even the number of steps and guidance scale. Since we do not need to score images for our first stage, we can apply more extensive augmentations and create 2, 000 variants from each baseline flow structure (compared with ComfyGen’s 100). The set also contains 10000 prompts taken from the generation sharing website CivitAI.com. We keep the 500 prompts used to test ComfyGen as a holdout, and train using the rest.

# 3.2 Stage 1: Supervised Fine-Tuning on Flow Dataset

The first stage involves supervised fine-tuning (SFT) an LLM on a dataset of prompt-flow pairs without explicit score labels. At this stage, our goal is to teach the LLM the appropriate vocabulary and flow structure while maintaining output diversity. Our flow dataset $D _ { S F T }$ consists of pairs $( p _ { i } , f _ { i } )$ where $p _ { i }$ represents a randomly sampled prompt and $f _ { i }$ represents a randomly sampled flow. We tune the model to take the sampled prompt $p _ { i }$ and return its matching flow $f _ { i }$ . The full LLM query is shown in the supplementary. After fine-tuning, we evaluate the model’s perplexity on $D _ { S F T }$ achieving a score of 1.9, which reflects strong alignment with the encoded workflows structural patterns.

Efficient Flow Representation Scheme While prior work [16] directly predicts ComfyUI JSON representations, we note that these JSONs typically contain thousands of tokens, leading to long generation times and increasing memory requirements. An inspection of the tokenized JSONs shows that many tokens are wasted on maintaining the JSON format (e.g., on brackets or quotation marks) or on breaking down model or component names. Hence, to improve training efficiency and reduce token usage, we propose to modify the encoding scheme, using a novel structured representation that captures essential components while reducing token count. Additionally, we introduce specialized tokens to represent key elements of the flow. (e.g. tokens for ComfyUI node names or for model choices). An example of the difference between the two tokenization methods is outlined in Figure 2.

This new encoding scheme yields significant practical advantages resulting in substantial improvements in both computational efficiency and memory utilization. Quantitatively, the $8 6 . 7 \%$ reduction in the average token length $1 5 0 0  2 0 0$ tokens per workflow) enabled a $1 6 \times$ batch size increase $2  3 2$ samples/batch) during the first-stage training. Ultimately reaching a $3 \times$ time improvement over the original tokenization. These enhancements make it feasible to train complex models and apply memory-intensive algorithms, such as GRPO.

Figure 2: An example of a single ComfyUI node tokenized. (a) displays the original JSON input as tokenized by the standard Llama tokenizer. (b) shows our custom encoding, with introducing additional tokens to explicitly represent relevant components within workflow. Colored segment corresponds to a different token. (c) histogram of flows length (in token) of all training-set

# 3.3 Stage 2: Reward-based policy-optimization

In the second stage, our goal is to tune the workflow-prediction LLM to better align it with flows that produce high quality outputs for a given prompt. To do so, we propose to leverage the recently introduced Group Relative Policy Optimization (GRPO) approach, which estimates advantages by comparing responses within groups of similar prompts, rather than relying on a separate value function. Using GRPO has two main benefits: (1) it eliminates the need to learn a separate value function, enabling better memory utilization during training and (2) its group-based reward normalization encourages greater exploration and diversity in generated workflows. However, the use of this approach requires us to score and rank the different candidate flows generated for each input prompt at training time. Naively, we could simply generate images with each such flow and score them using the human-preference predictors used by ComfyGen [16]. However, for complex flows, creating the images might take an order of a minute, greatly limiting the speed of training. Hence, we propose to avoid this lengthy generation step and instead train a surrogate reward model that will directly estimate the final reward from a pair of prompt and flow inputs.

Surrogate Reward Model Training We implement the surrogate reward model $R _ { \phi }$ on top of a ModernBert [57] backbone, with a novel output head trained to map the CLS token into a score. To tune the model, we feed it with strings containing a prompt and flow pair, and task it to predict the human-preference score for the image produced by this pair. For data, we use the ComfyGen dataset $D _ { R }$ , which contains triplets of prompt $p _ { i }$ , flow $f _ { i }$ and score $s _ { i }$ . The surrogate’s loss is then:

$$
L _ { R } ( \phi ) = \sum _ { ( p _ { i } , f _ { i } , s _ { i } ) \in D _ { R } } M S E ( R _ { \phi } ( p _ { i } , f _ { i } ) , s _ { i } ) .
$$

Although the construction of the original ComfyGen dataset still required generating images and scoring them, we find that the surrogate reward is much more sample efficient, performing well with just the 330 post-augmentation flows of ComfyGen (compared with our own $8 0 k$ unscored flows).

# 3.3.1 Component-Aware Hybrid Reward Formulation

Since downstream flow performance can be heavily influenced by relatively few tokens (model choices, existence of specific blocks), we propose to further refine our surrogate model with a prefixprediction score that is better able to assign credit to specific components. Specifically, we tune an additional reward model $R _ { \phi } ^ { p r e f i x }$ to predict the generated image score even when presented only with

randomly sampled prefixes of the flow:

$$
L _ { R ^ { p r e } } ( \phi ) = \sum _ { ( p _ { i } , f _ { i } [ 1 : j ] , s _ { i } ) \in D _ { R } } M S E ( R _ { \phi } ^ { p r e } ( p _ { i } , f _ { i } [ 1 : j ] ) , s _ { i } ) .
$$

Our final reward design combines these two complementary signals to assign a different reward to each token $t$ , depending on both the expected performance of the full flow, as well as a prefix ending with its component:

$$
R ( t ) = R _ { \phi } ( p , f ) + \sum _ { j = 1 } ^ { J } \mathbb { 1 } _ { t \in T _ { j } } \cdot R _ { \phi } ^ { p r e } ( p , f _ { 1 : j } ) ,
$$

where $T$ are the tokens comprising the same flow component as $t$ , and we sum over the contribution of the entire component.

# 3.3.2 Uncertainty-Aware Reinforcement Learning

Finally, prior work [17, 50, 58] observed that the use of surrogate reward models can lead to reward hacking. To avoid this pitfall, we train an ensemble of $N$ surrogate models $\{ R _ { \phi _ { 1 } } , R _ { \phi _ { 2 } } , . . . , R _ { \phi _ { N } } \}$ each using a different split of our training data. The ensemble provides us with both a more robust mean prediction, as well as with an uncertainty estimate:

$$
\mu ( p , f ) = \frac { 1 } { N } \sum _ { i = 1 } ^ { N } R _ { \phi _ { i } } ( p , f ) ; \quad \sigma ( p , f ) = \sqrt { \frac { 1 } { N } \sum _ { i = 1 } ^ { N } ( R _ { \phi _ { i } } ( p , f ) - \mu ( p , f ) ) ^ { 2 } } .
$$

We can then define an uncertainty-aware reward function:

$$
R ( p , f ) = \left\{ \begin{array} { l l } { \mu ( p , f ) \quad } & { \sigma ( p , f ) \leq \tau } \\ { 0 } & { \sigma ( p , f ) > 0 } \end{array} \right.
$$

where $\tau$ is a threshold parameter. This pessimistic approach assigns zero reward to prompt-flow pairs with high uncertainty, preventing the model from optimizing specific subsets of the reward ensemble, or from drifting to regions where the surrogate’s predictions are unreliable.

# 3.4 Dual model guidance

As an additional step, we propose that results may be further improved through the use of a novel inference mechanism inspired by classifier-free guidance (CFG, [20]). Specifically, we draw on recent work on image generation [27] which demonstrate that diffusion models can be guided by extrapolating the predicted scores along the direction from an under-trained version of the model, and the fully trained one. We propose to apply a similar idea here, where we consider both our policy-optimized model $\mathcal { M } _ { G R P O }$ , stage 2) and its “undertrained" SFT version ${ ( \mathcal { M } _ { S F T } }$ , stage 1). At inference time, generations are sampled by interpolating the logits of of both models:

$\log p _ { C F G } ( f _ { j } | f _ { < j } , p ) = \log p _ { S F T } ( f _ { j } | f _ { < j } , p ) + \gamma \big ( \log p _ { G R P O } ( f _ { j } | f _ { < j } , p ) - \log p _ { S F T } ( f _ { j } | f _ { < j } , p ) \big ) .$ (5 where $p _ { C F G }$ represent the sampling distribution, $p _ { S F T }$ is the next-token distribution of stage 1 model and $p _ { G R P O }$ is the next-token distribution of stage 2 model. Finally, $\gamma \geq 0$ controls the guidance strength. Unless otherwise noted, we use $\gamma = 1 . 5$ .
