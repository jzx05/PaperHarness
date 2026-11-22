# 4 Dual-Level Reinforcement Learning Framework

## Figure caption (what the figure must convey)

Figure 2: Architecture of Perturbation-Driven Image Quality Optimization and Multi-Agent System.

## Method section

# 4 Dual-Level Reinforcement Learning Framework

In this work, we present a dual-level reinforcement learning framework for real-world adverse weather image restoration, integrating both Perturbation-Driven Image Quality Optimization (PIQO) and a Multi-Agent System to continuously refine restoration models through real-world feedback.

Figure 2: Architecture of Perturbation-Driven Image Quality Optimization and Multi-Agent System.

Figure 2 illustrates our framework, where PIQO applies Gaussian perturbations to model parameters, generating multiple restored images that are evaluated using quality assessment models to guide learning and improve adaptation to various weather conditions. The Multi-Agent System uses a meta-controller to generate weather descriptions and dynamically select the most suitable restoration model based on historical success rates, thereby enhancing performance across diverse weathers.

# 4.1 Perturbation-driven Image Quality Optimization

While reinforcement learning has advanced LLM alignment through techniques like Group Relative Policy Optimization (GRPO) [42], its application to image restoration is less explored. Unlike text generation, which naturally supports one-to-many outputs, image restoration typically follows a one-to-one mapping from degraded inputs to plausible outputs, limiting diversity and complicating reward design, especially without paired ground truth. Rule-based rewards, effective in deterministic settings [43], often underperform in such underconstrained scenarios.

To address this, we present Perturbation-driven Image Quality Optimization (PIQO), a GRPO-inspired framework tailored for image restoration. PIQO injects small Gaussian perturbations into model parameters during inference to produce diverse outputs for the same input. Let $\theta$ be the current model parameters and the $i$ -th perturbed version $\begin{array} { r } { \theta _ { i } ^ { \prime } = \theta + \Delta } \end{array}$ . For each degraded input image, we generate multiple outputs $\hat { I } _ { i }$ using perturbed models $f ( \theta _ { i } ^ { \prime } )$ .

To evaluate output quality without paired supervision, we define a composite no-reference reward function combining four metrics: LIQE [66], CLIP-IQA [47], and Q-Align [52]. The reward for the $i$ -th output is:

$$
\begin{array} { r } { r _ { i } = w _ { 1 } \times \mathrm { L I Q E } ( \hat { I } _ { i } ) + w _ { 2 } \times \mathrm { C L I P - I Q A } ( \hat { I } _ { i } ) + w _ { 3 } \times \mathrm { Q - A l i g n } ( \hat { I } _ { i } ) , } \end{array}
$$

where $w _ { * }$ are the weights for each metric. This reward function produces a scalar score $r _ { i }$ for each candidate output, reflecting its predicted perceptual quality. By design, higher indicates better overall visual quality as judged by the ensemble of metrics.

Not all perturbed outputs are beneficial for learning, and some may produce degraded images with low rewards, introducing high variance or even harmful gradients. To mitigate this, we apply a reward filtering step that discards outputs whose rewards fall below that of the unperturbed model, ensuring the optimization focuses only on advantageous directions. Let $I _ { p }$ denote the output from the current model and MUSIQ [23] be the filtering criterion; we retain only the indices with:

$$
\mathcal { S } = i \mid \mathbf { M U S I Q } ( \hat { I } _ { i } ) > \mathbf { M U S I Q } ( I _ { p } ) .
$$

Next, we compute the normalized advantage $A _ { i }$ for each retained sample $i \in S$ , which reflects how much its reward deviates from the group mean:

$$
A _ { i } = \frac { r _ { i } - \bar { r } } { \sigma _ { r } + \varepsilon } , \quad \bar { r } = \frac { 1 } { N } \sum _ { j = 1 } ^ { N } r _ { j } , \quad \sigma _ { r } = \sqrt { \frac { 1 } { N } \sum _ { j = 1 } ^ { N } ( r _ { j } - \bar { r } ) ^ { 2 } } ,
$$

where $\bar { r }$ and $\sigma _ { r }$ denote the mean and standard deviation of the rewards $\{ r _ { j } \} _ { j = 1 } ^ { N }$ within the retained group $s$ . This relative advantage indicates the quality of a perturbed output compared to the group average: positive $A _ { i }$ suggests a beneficial perturbation, while negative $A _ { i }$ implies a less favorable one (note that low-quality samples have mostly been filtered out by the $r _ { \mathrm { p } }$ baseline). Normalizing the advantages reduces variance in the gradient estimate and serves as a built-in baseline, akin to standard policy gradient methods.

Given the filtered set of perturbations and their advantages, PIQO updates the model parameters in the direction that increases expected image quality. We estimate the cumulative policy gradient $g$ over the filtered subset $s$ :

$$
g = - \frac { 1 } { | S | } \sum _ { i \in S } A _ { i } ( \theta _ { i } ^ { \prime } - \theta ) ,
$$

where the negative sign reflects gradient ascent on reward.

To stabilize updates, we apply implicit KL regularization by approximating divergence in parameter space. This is analogous to the trust-region constraint in PPO, which limits how much the policy can change in a single step.

$$
\mathrm { K L } _ { \mathrm { a p p r o x } } = \frac { 1 } { | S | } \sum _ { i \in S } \frac { 1 } { | \theta | } \sum _ { j = 1 } ^ { | \theta | } \big ( \theta _ { i , j } ^ { \prime } - \theta _ { j } \big ) ^ { 2 } ,
$$

where $| \theta |$ is the number of parameters and $\theta _ { i , j } ^ { \prime }$ the $j$ -th parameter of the $i$ -th perturbed model.

We compute a scaling factor based on a KL threshold $\tau$ :

$$
\mathrm { s c a l e } = { \left\{ \begin{array} { l l } { \sqrt { \tau / { K L _ { \mathrm { a p p r o x } } } } , } & { { \mathrm { i f } } \mathrm { K L _ { \mathrm { a p p r o x } } } > \tau } \\ { 1 , } & { { \mathrm { o t h e r w i s e } } } \end{array} \right. }
$$

The final parameter update is:

$$
\theta  \theta + \eta \cdot \mathrm { s c a l e } \cdot g ,
$$

where $\eta$ is the learning rate. This update ensures stability by preventing large shifts when parameter divergence is high.

PIQO extends GRPO to image restoration by enabling learning from unlabeled real-world data through perturbation-induced diversity, reward-based filtering, and variance-reduced gradient updates.

# 4.2 Muti-Agent System

To further deal with the complex adverse weather conditions in real world, we present a multi-agent system for image restoration that can handle one or multiple adverse weather types by learning from real data. After training individual restoration models for specific weather conditions, the system utilizes specialized agents, each focusing on a particular type of degradation. These agents collaborate autonomously through a bidding mechanism driven by perceptual analysis.

As shown in Figure 2, the process begins by analyzing the input image using a meta-controller (CLIP [39]), which identifies the dominant weather-related degradation and generates a corresponding “weather description.” This semantic description guides the selection of agents for subsequent restoration stages. The system broadcasts this weather description to all registered agents, who assess the compatibility of their specialization with the identified degradation. Each agent decides whether to participate in the bidding process based on its historical success rate with similar degradations.

Table 2: Performance comparison in real-world scenarios, evaluated by IQA metrics.   
Table 3: Performance comparison in real-world scenarios, evaluated by GPT-4o.   
Only agents with a high likelihood of success, based on past performance, submit bids. The system ranks the bidding agents by their historical success rates and selects the top-ranked agent to handle the restoration task. Once the restoration is completed, the system evaluates the result through a two-step process: (i) The CLIP model re-analyzes the restored image to check for the targeted degradation. (ii) An objective Image Quality Assessment (IQA) score is calculated to assess the quality improvement. Specifically, we adhere to the PIQO reward configuration; see Eq. (1).

If the IQA score decreases compared to the previous round, the restoration is considered a failure. In this case, the system reverts the image to its previous state, removes the failed agent from the candidate list, and selects the next highest-ranked agent for another attempt. This process continues until a successful restoration is achieved or three consecutive failures occur, at which point the image with the highest IQA score is returned.

If the restoration does not result in a decrease in IQA score, the system checks whether further degradation is present using the CLIP model. If degradation is still detected, the restoration is considered partially successful, and the system enters the next round. The bidding process is reinitiated, excluding the agent from the previous round to avoid redundancy. If no further degradation is detected, the restoration is considered complete, and the image is returned as the final output.

To avoid computational overload, the system limits the number of agents involved in a single restoration to three. If three consecutive restoration attempts result in failure (i.e., successive IQA drops), the process terminates, and the image with the highest IQA score is returned.

# 4.3 Training Strategy

We adopt the dual-level reinforcement learning strategy to train a DSANet [12]-based multi-agent system for real-world weather adaptation, utilizing eight NVIDIA RTX 4090 GPUs. The training process begins with a cold start on the HFLS-Weather dataset, using the Adam optimizer with a batch size of eight and a learning rate of 0.0001 for up to 100 epochs. Early stopping is applied based on the validation loss. At this stage, we also fine-tune the rain sub-model on the $\mathrm { { S P A + } }$ dataset[69]to further improve rain removal. At the local level, task-specific restoration agents (e.g., deraining, dehazing, desnowing) are enhanced via Perturbation-driven Image Quality Optimization (PIQO), guided by weighted image quality assessment (IQA) rewards with weights $w _ { 1 } = 0 . 2$ , $w _ { 2 } = 1$ , and $w _ { 3 } = 0 . 2$ The training leverages real-world data, including 2,318 hazy images from the URHI dataset [25], and 2,433 rainy images and 2,018 snowy images from the WReal dataset [56], with a learning rate of 0.0001 and a batch size of 16. At the global level, the multi-agent system is further optimized using a batch size of 16 and a learning rate of 0.0001.

Figure 3: Visual comparisons of real images under haze, snow, and rain, with [11, 18, 33, 37, 69].
