# 3 Shortcut-Rerouted Adapter Training

## Figure caption (what the figure must convey)

Figure 3: Method. The Shortcut-Rerouting (SR)-Module serves as a generic shortcut adapter that can take various forms—such as a ControlNet, LoRA, or IP-Adapter—depending on the confounding factor being addressed (e.g., pose, distribution, or style). Illustrated here is the case of SR with ControlNet, where pose and expression cues are explicitly rerouted via the ControlNet during adapter training. At inference time, the ControlNet is removed, restoring independent pose and expression control from the text prompt alone.

## Method section

# 3 Shortcut-Rerouted Adapter Training

# 3.1 Mathematical Formalism

We formalize adapter training within a probabilistic framework to clarify the core challenge of disentanglement. Let $X$ denote the observed image, which depends on two underlying factors: the target factor $T$ (e.g., identity, style) and the confounding factors $C$ (e.g., pose, distribution shift, expression). Formally, we assume:

$$
X \sim p ( X \mid T , C ) ,
$$

where $T$ is the factor we wish to faithfully capture via adapter training, and $C$ represents incidental attributes that are not of primary interest.

The adapter $\mathcal { A }$ is a function that takes $X$ as input and produces a representation ${ \mathcal { A } } ( X )$ , which is used to steer the generative model $G$ . Ideally, we seek:

$$
G ( { \mathcal { A } } ( X ) ) \approx p ( \cdot \mid T ) ,
$$

meaning that the adapter should extract and inject only the information relevant to $T$ , regardless of the confounds $C$ .

However, in typical single-image reconstruction training (Fig. 2), the objective is to minimize:

$$
\mathbb { E } _ { ( X ) } \big [ \mathcal { L } \big ( G ( \mathcal { A } ( X ) ) , X \big ) \big ] ,
$$

which implicitly encourages ${ \cal A } ( X )$ to encode both $T$ and $C$ , since $X$ embodies all these factors. As a result, the adapter becomes entangled: instead of isolating the target factor $T$ , it captures spurious correlations mediated by $C$ . These shortcuts, by minimizing the objective through confounding factors, inadvertently become reinforced and impair generalization to test prompts.

We propose Shortcut-Rerouted (SR) Adapter Training. As demonstrated in Fig. 3, our key insight is to reroute the shortcuts, i.e. the influence of $C$ , through an auxiliary module $\mathit { S } _ { \mathit { C } }$ , which explicitly utilizes the confounding factors. The generative process is modified to:

$$
\hat { X } = G ( A ( X ) , S _ { C } ( C ) ) ,
$$

Figure 3: Method. The Shortcut-Rerouting (SR)-Module serves as a generic shortcut adapter that can take various forms—such as a ControlNet, LoRA, or IP-Adapter—depending on the confounding factor being addressed (e.g., pose, distribution, or style). Illustrated here is the case of SR with ControlNet, where pose and expression cues are explicitly rerouted via the ControlNet during adapter training. At inference time, the ControlNet is removed, restoring independent pose and expression control from the text prompt alone.

where $\mathit { S } _ { \mathit { C } }$ is a pre-trained and frozen module that directly provides $C$ to the generator, i.e. establishes the shortcuts. The revised training objective becomes:

$$
\mathbb { E } _ { X } { \big [ } { \mathcal { L } } { \big ( } G ( A ( X ) , S _ { C } ( C ) ) , X { \big ) } { \big ] } ,
$$

which ensures that the confounding factors are explained away by $\mathit { S } _ { \mathit { C } }$ , leaving ${ \mathcal { A } } ( X )$ with no incentive to encode them. In effect, we turn the entanglement problem into a modular decomposition: $\mathcal { A }$ is pressured to specialize in $T$ , while $\mathit { S } _ { \mathit { C } }$ accounts for $C$ during training.

Finally, the shortcut module $\mathit { S } _ { \mathit { C } }$ is removed during inference, recovering the original model, but equipped with a disentangled adapter. Now, the generative process in inference, $\hat { X } = G ( \mathcal { A } ( X ) )$ , is less likely be impacted by the confounding factors from $X$ .

This formulation reflects a general principle: by explicitly modeling nuisance factors during training, we prevent the adapter from internalizing them, yielding cleaner and more robust representations.

# 3.2 Personalized Generation via Shortcut-Rerouted(SR) T2I Adapter Training

Adapter training aims to steer a frozen text-to-image model by injecting additional signals—typically derived from a reference image—into its generation process. In the setting of personalized generation, adapters are lightweight modules that encode the input subject’s identity and modulate the diffusion model to personalize its output accordingly.

# 3.2.1 Instantiations of SR Module

Figure 4: Distribution shift between model and finetuning dataset. Due to the distribution shift, directly training a personalization adapter on the finetuning dataset leads to degraded quality.

A central challenge in conventional adapter training is that the adapter often encodes confounding factors—such as distribution biases in the fine-tuning dataset or pose and lighting leakage from the input images—thereby entangling the target identity with spurious features. The SR module $\scriptstyle { S _ { C } }$ in Eq. (4) is versatile, and can be realized by many different modules capable of absorbing specific confounders. While in principle multiple such modules can be composed to form a single unified SR module, in this work we focus on two primary instantiations: SR-LoRA, which addresses dataset-level distribution shifts, and SR-CN, which handles pose and expression leakage.

# 3.2.2 SR-LoRA: Addressing distribution shift

The first application of Shortcut-Rerouted Adapter Training addresses the issue of distribution shift between the model distribution and the data distribution used during adapter finetuning. In many real-world scenarios—particularly with proprietary models such as Flux—the training distribution of the backbone model is unknown or opaque. Meanwhile, personalization pipelines often finetune on curated datasets with specific styles, subjects, or domains. This mismatch introduces a latent confounding factor: the domain gap between the foundation model and the finetuning data.

To absorb this domain-induced shortcut, we instantiate $\scriptstyle { S _ { C } }$ as a light-weight LoRA module, trained specifically to capture this distributional gap. Concretely, we pretrain this LoRA on the finetuning dataset (e.g., studio-lit identity images), allowing it to absorb the dataset-specific style, lighting, and low-level features that differ from the base model’s prior. During adapter training, we then freeze the LoRA and train the identity encoder $\mathcal { A }$ as the only active module, allowing it to focus solely on identity, independent of the dataset domain:

$$
\hat { X } = G ( A ( X ) , S _ { C } ( C ) ) ,
$$

where $\mathit { S } _ { \mathit { C } }$ provides the latent adjustment required to bridge the domain gap, rerouting the shortcut through a controlled path. As in our general formulation, this ensures that ${ \mathcal { A } } ( X )$ is no longer incentivized to account for the domain discrepancy, and instead focuses on learning a representation faithful to $T$ .

At inference time, we remove $\scriptstyle { S _ { C } }$ , resulting in a generation pipeline governed solely by ${ \mathcal { A } } ( X )$ . This yields identity adapters that generalize beyond the specific visual domain of the training data and respond more reliably to test-time prompts across domains. In effect, this use case demonstrates that even abstract or latent confounders—such as dataset shift—can be systematically absorbed via shortcut modules, extending our methodology beyond structured confounds like pose or expression.

# 3.2.3 SR-CN: Addressing Pose and Expression Leakage

Going beyond absorbing distribution shift, we aim to address the challenge of absorbing the shortcuts of expression and pose from the input image during inference. The target factor $T$ is facial identity, while the target confounding factors $C _ { C N }$ for this SR module include head pose and facial expression. To absorb $C _ { C N }$ , we employ a pre-trained ControlNet [Zhang et al., 2023] module $ { \boldsymbol { S } } _ { C N }$ that conditions generation on pose and expression maps derived from the training images.

During adapter training, we augment the generative pipeline as follows: given a training image $X$ and its corresponding identity $T$ and pose/expression $C _ { C N }$ , we generate pose/expression maps (e.g., via pose estimation and landmark detection) and feed these to $\mathcal { S } _ { C N }$ . The adapter $\mathcal { A }$ is then trained to inject identity alone, while $\mathcal { S } _ { C N }$ accounts for the pose and expression. The overall objective in adapter training stage becomes:

$$
\mathcal { L } \big ( G ( \boldsymbol { A } ( T ) , \boldsymbol { S } _ { C N } ( C _ { C N } ) ) , \boldsymbol { X } \big )
$$

which, as shown in Fig. 1, leads to adapters that are robust across a wide range of poses and expressions. See Fig. 3 for an illustration.

This approach highlights the generality and modularity of our method: by providing a controlled pathway for spurious factors, we relieve the adapter from modeling them, resulting in cleaner and more generalizable representations.
