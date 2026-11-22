# 3 Method

## Figure caption (what the figure must convey)

Figure 1: Structure of CoPDT.

## Method section

# 3 Method

This section gives the detailed CoPDT, a novel algorithm for adaptable multi-task offline safe RL (Figure 1). Section 3.1 presents CoPDT’s procedure for prompt encoding, Section 3.2 illustrates the process of CPRTG token generation, while Section 3.3 introduces CoPDT’s overall algorithm.

# 3.1 Constraint prioritized prompt encoder learning

To enable CoPDT to effectively adapt to tasks with varying constraints, the policy must accurately identify these constraints. Therefore, we introduce a prompt encoder that extracts relevant information from task trajectories to generate task representations, helping distinguish between constraints. Environment-specific Encoders First, considering the presence of tasks with different state action spaces, using a single unified neural network for all tasks becomes challenging due to the inconsistency in input dimensions. Therefore, we categorize different tasks into distinct environments, where tasks within the same environment share identical $( S , A , P )$ . Then, for each environment, we apply environment-specific encoders to align the dimensionality of states and actions across tasks. Specifically, for the $i$ -th environment $\mathcal { E } _ { i }$ , we introduce two encoders, $e _ { s , i }$ for states and $e _ { a , i }$ for actions, along with decoders $d _ { s , i }$ and $d _ { a , i }$ . To ensure that the action encodings retain sufficient information from the original actions, $e _ { a , i }$ and $d _ { a , i }$ are trained using the reconstruction loss:

$$
\operatorname* { m i n } _ { e _ { a , i } , d _ { a , i } } \mathbb { E } _ { a _ { t } \sim \mathcal { D } _ { i } } [ ( d _ { a , i } ( e _ { a , i } ( a _ { t } ) ) - a _ { t } ) ^ { 2 } ] ,
$$

where $\mathcal { D } _ { i }$ represents the combined offline dataset for all tasks within environment $\mathcal { E } _ { i }$ and $a _ { t }$ is the sampled action. As for $e _ { s , i }$ and $d _ { s , i }$ , we introduce an additional inverse dynamics model $g _ { i }$ , and train them by simultaneously minimizing the reconstruction error and the inverse dynamics error to incorporate both state information and dynamics transition information into state encodings:

$$
\operatorname* { m i n } _ { e _ { a , i } , d _ { s , i } , g _ { i } } \mathbb { E } _ { s _ { t } , a _ { t } , s _ { t } ^ { \prime } \sim \mathcal { D } _ { i } } [ ( d _ { s , i } ( e _ { s , i } ( s _ { t } ) ) - s _ { t } ) ^ { 2 } + ( g _ { i } ( e _ { s , i } ( s _ { t } ) , e _ { s , i } ( s _ { t } ^ { \prime } ) ) - e _ { a , i } ( a _ { t } ) ) ^ { 2 } ] ,
$$

Figure 1: Structure of CoPDT.

where $s _ { t } , a _ { t } , s _ { t } ^ { \prime }$ are the sampled state-action transitions.

In previous DT-based methods for handling same-environment tasks with varying rewards, the typical method Prompt-DT (Xu et al., 2022c) uses limited $K$ -step trajectory segments as prompts for task representation. However, due to the sparse nature of costs, short trajectory segments may not contain sufficient information for constraint recognition. Therefore, new methods are needed to more effectively extract cost-related information from the trajectories.

Constraint Prioritized Prompt Encoder To address the challenge posed by the sparse nature of $c$ we propose the constraint prioritized prompt encoder $p _ { e }$ . Specifically, $p _ { e } = \bar { ( } p _ { s } , p _ { u } \bar { ) }$ consists of two sub-prompt encoders. Given a reference trajectory $\tau ^ { * } = ( s _ { 1 } , a _ { 1 } , r _ { 1 } , c _ { 1 } , \ldots , s _ { T } , a _ { T } , r _ { T } , c _ { T } )$ for task $\tau$ , where $r _ { t } , c _ { t }$ are the reward and cost of time step $t$ , the prompt encoding $z$ is computed as follows:

$$
z = p _ { e } ( \tau ^ { * } ) = \frac { 1 } { T } \sum _ { t = 1 } ^ { T } ( \mathbb { I } _ { \mathrm { c o n d i t i o n } } ( c _ { t } = 0 ) p _ { s } ( s _ { t } , a _ { t } , r _ { t } ) + \mathbb { I } _ { \mathrm { c o n d i t i o n } } ( c _ { t } = 1 ) p _ { u } ( s _ { t } , a _ { t } , r _ { t } ) ) ,
$$

where $\mathbb { I } _ { \mathrm { c o n d i t i o n } }$ is the indicator function. Since task differences may arise from variations in state spaces (environments), reward functions, and cost functions, it is crucial for $p _ { e }$ to capture information from all three factors to ensure accurate task differentiation. To accomplish this, we introduce three additional decoder networks $f _ { s } , f _ { r }$ , and $f _ { c }$ , and train them by minimizing prediction errors:

$$
\begin{array} { r } { \underset { p _ { e } , f _ { s } , f _ { r } , f _ { c } } { \operatorname* { m i n } } \mathbb { E } _ { \mathcal { T } \sim \{ T _ { j } \} _ { j = 1 } ^ { M } } [ \mathbb { E } _ { \tau ^ { * } , s _ { t } , a _ { t } , s _ { t } ^ { \prime } , r _ { t } , c _ { t } \sim \mathcal { D } _ { \mathcal { T } } } [ ( f _ { s } ( s _ { t } , a _ { t } , p _ { e } ( \tau ^ { * } ) ) - s _ { t } ^ { \prime } ) ^ { 2 } } \\ { + ( f _ { r } ( s _ { t } , a _ { t } , p _ { e } ( \tau ^ { * } ) ) - r _ { t } ) ^ { 2 } + ( f _ { c } ( s _ { t } , a _ { t } , p _ { e } ( \tau ^ { * } ) ) - c _ { t } ) ^ { 2 } ] ] , } \end{array}
$$

where $\mathcal { D } _ { \mathcal { T } }$ is the dataset for task $\tau$ , containing trajectories with both reward and cost information, $\tau ^ { * }$ refers to the trajectory that includes $s _ { t } ^ { \prime } , r _ { t } , c _ { t }$ .

The constraint prioritized prompt encoder exploits the binary nature of cost signals to decouple cost information from the prompt encoder’s input and uses it to select the appropriate sub-encoder network. This design enables efficient utilization of cost information by capturing task distinctions through variations in the input distributions of states, actions, and rewards across different encoders. The resulting prompt encoding $z$ serves as part of the input of the DT policy for task identification.

# 3.2 Constraint prioritized RTG token generation

Leveraging constraint-level representations from the prompt encoder and budget-level signals from the CTG, a unified DT policy can potentially support adaptable multi-task offline safe learning. However, prior methods often overlook a key issue in multi-budget settings: the conflict between reward and cost objectives, which are represented by the RTG token $\hat { R } _ { t }$ and the CTG token $\hat { C } _ { t }$ in DT, respectively. Handling varying budgets requires adapting to diverse CTG inputs, but selecting a suitable RTG under changing CTGs remains challenging. When RTG values are misaligned, the agent tends to prioritize rewards due to its limited ability to resolve the conflict between RTG and

CTG, risking safety violations. Therefore, our goal is to automatically generate a conflict-free RTG based on the identified constraint representation and the current CTG.

Modeling RTG Conditioned on CTG To achieve the generation of conflict-free RTGs in CoPDT for different budgets, a straightforward approach is to model RTG as conditioned on CTG, i.e., learning the model $p ( \hat { R } _ { t } | \hat { C } _ { t } )$ from the offline data. Since the relationship between RTG and CTG is primarily derived from offline trajectories, where multiple RTGs might correspond to the same CTG, we further constrain the generation process by incorporating state information at each time step, and model $p$ as a non-deterministic normal distribution $\mathcal { N }$ approximated by a neural network $q _ { \phi }$ . Formally, given the offline data $\mathcal { D } = \{ ( s _ { t } , a _ { t } , s _ { t } ^ { \prime } , r _ { t } , c _ { t } , \hat { R } _ { t } , \hat { C } _ { t } , t ) _ { k } \} _ { k = 1 } ^ { | \mathcal { D } | }$ , we have:

$$
q _ { \phi } ( \cdot | \hat { C } _ { t } , s _ { t } ) = \mathcal { N } ( \mu _ { \phi } ( \hat { C } _ { t } , s _ { t } ) , \Sigma _ { \phi } ( \hat { C } _ { t } , s _ { t } ) ) ,
$$

where $\mu _ { \phi }$ and $\Sigma _ { \phi }$ are the mean and standard deviation networks, respectively, and $\hat { C } _ { t }$ and $s _ { t }$ represent the CTG and state at step $t$ . To maximize the probability of generating $\hat { R } _ { t }$ conditioned on the given $\hat { C } _ { t }$ and $s _ { t }$ , the model $q _ { \phi }$ is optimized by the following negative log-likelihood objective:

$$
\operatorname* { m i n } _ { \boldsymbol { q } _ { \phi } } \mathbb { E } _ { \boldsymbol { s } _ { t } , \hat { \boldsymbol { R } } _ { t } , \hat { \boldsymbol { C } } _ { t } \sim \mathcal { D } } [ - \log q _ { \phi } ( \hat { \boldsymbol { R } } _ { t } | \hat { \boldsymbol { C } } _ { t } , \boldsymbol { s } _ { t } ) ] .
$$

CTG-based $\beta$ -quantile Sampling for Safe And Expert Inference However, such modeling only prioritizes CTG without considering the need for expert-level inferences after ensuring safety. Therefore, in addition to maximizing $p ( \hat { R } _ { t } | \hat { C } _ { t } , s _ { t } )$ , we also aim to maximize $p ( \hat { R } _ { t } | G _ { t } , \hat { C } _ { t } , s _ { t } )$ by introducing a variable $G _ { t }$ that indicates the trajectory is expert after time step $t$ . Similar to MGDT (Lee et al., 2022), we apply Bayes’ theorem to obtain the following:

$$
\begin{array} { r } { p ( \hat { R } _ { t } | G _ { t } , \hat { C } _ { t } , s _ { t } ) \propto p ( \hat { R } _ { t } | \hat { C } _ { t } , s _ { t } ) p ( G _ { t } | \hat { R } _ { t } , \hat { C } _ { t } , s _ { t } ) , } \end{array}
$$

where $p ( G _ { t } | \hat { R } _ { t } , \hat { C } _ { t } , s _ { t } )$ represents the probability that the future trajectory is expert given the current RTG, CTG, and state. Intuitively, when fixing $\hat { C } _ { t }$ , a higher probability is attributed to $p ( G _ { t } | \hat { R } _ { t } , \hat { C } _ { t } , s _ { t } )$ if $\hat { R } _ { t }$ possesses a larger value. Therefore, this term could be maximized by sampling large $\hat { R } _ { t }$ . However, when $\hat { R } _ { t }$ becomes excessively large, the conditional probability $p ( \hat { R } _ { t } | \hat { C } _ { t } , s _ { t } )$ tends to decrease. To optimize the joint likelihood $p ( \hat { R } _ { t } | G _ { t } , \hat { C } _ { t } , s _ { t } )$ , it is therefore essential to select an appropriate $\hat { R } _ { t }$ that strikes a suitable balance. To this end, we adopt a quantile-based selection strategy. Specifically, we first sample $X$ values from $q _ { \phi } ( \cdot | \hat { C } _ { t } , s _ { t } )$ , and then choose the $\beta$ -quantile among them as the final RTG token. To find a balanced $\hat { R }$ , we propose the CTG-based $\beta$ decay:

$$
\beta _ { t } = \operatorname* { m i n } ( \beta _ { \mathrm { s t a r t } } + ( \beta _ { \mathrm { s t a r t } } - \beta _ { \mathrm { e n d } } ) \frac { \hat { C } _ { t } - \hat { C } _ { 1 } } { \hat { C } _ { 1 } } , \beta _ { \mathrm { e n d } } ) ,
$$

where $\hat { C } _ { 1 }$ is the initially given safety threshold, $\beta _ { \mathrm { s t a r t } }$ and $\beta _ { \mathrm { e n d } }$ are two hyperparameters. When CTG is large—indicating more room for potential future safety violations—a larger $\beta _ { t }$ for more aggressive decision-making is acceptable. Conversely, when CTG is small, the policy should be more conservative, resulting in a smaller $\beta _ { t }$ .

Overall Generation Process In conclusion, at time step $t$ , we sample $X$ candidate values from $q _ { \phi } ( \cdot | \hat { C } _ { t } , s _ { t } )$ , and chose the $\beta _ { t }$ -quantile value as the CPRTG token, denoted as $\tilde { R } _ { t }$ . This token provides a simple but efficient method for adjusting policy conservatism while attaining high-rewarding behaviors during deployment. If the policy does not meet safety requirements, lowering $\beta _ { \mathrm { s t a r t } }$ or $\beta _ { \mathrm { e n d } }$ can increase conservatism without altering model parameters. Similarly, adjustments can be made to improve reward return when the policy is too conservative. In practice, we typically fix $\beta _ { \mathrm { s t a r t } }$ as 0.99 and adjust $\beta _ { \mathrm { e n d } }$ only. Additionally, the past trajectory $\tau _ { - K : t }$ is incorporated into $q _ { \phi }$ to improve inference accuracy and maintain greater consistency with training. Additional explanations and theoretical analyses of CPRTG from the perspective of offline RL are provided in Appendix A.

# 3.3 Overall algorithm

With the design above, we can apply CoPDT to multi-task scenarios to learn safe policies. Below, we briefly outline CoPDT’s training and deployment. Detailed pseudo-codes are provided in Appendix B and the approach for task identification in unknown environments is provided in Appendix C.

During training, CoPDT first learns the environment-specific encoders by Equation (3) and Equation (4) to align the dimensionalities of state, action spaces. Then, the constrained prioritized prompt encoder $p _ { e }$ is trained via Equation (5) to produce a prompt encoding $z$ that captures constraint-relevant information. Given the prompt encoding $z$ as an additional input, the CPRTG generator $q _ { \phi }$ is then similarly optimized by Equation (8) to generate suitable RTGs under various constraints and budgets. With all components prepared, we finally learn the DT policy. Let the policy network be denoted as $\pi _ { \theta }$ , which consists of two output heads: $\pi _ { \boldsymbol { \theta } , a }$ for actions and $\pi _ { \boldsymbol { \theta } , c }$ for costs. The additional cost head is designed to help the policy capture cost-related patterns, thereby improving task identification. Given the expert trajectory $\tau ^ { * }$ , the learned $p _ { e }$ , environment ID $i$ (for choosing environment-specific encoders), and a sampled trajectory $\tau _ { - K : t } , \hat { R } _ { t } , s _ { t }$ from task $\tau$ ’s offline dataset, the input can be represented as $o _ { t } = ( \tau _ { - K : t } , \hat { C } _ { t } , \hat { R } _ { t } , s _ { t } , p _ { e } ( \tau ^ { * } ) , i )$ . The cost output head $\pi _ { \boldsymbol { \theta } , c }$ is modeled deterministically, while the action output head is modeled as a normal distribution:

$$
\pi _ { \boldsymbol { \theta } , a } ( \cdot | \boldsymbol { o } _ { t } ) = \mathcal { N } ( \mu _ { \boldsymbol { \theta } , a } ( \boldsymbol { o } _ { t } ) , \Sigma _ { \boldsymbol { \theta } , a } ( \boldsymbol { o } _ { t } ) ) ,
$$

where $\mu _ { \boldsymbol { \theta } , a }$ and $\Sigma _ { \theta , a }$ are the mean and standard deviation networks for the action output head, respectively. We optimize the policy by minimizing the negative log-likelihood loss and negative entropy loss of the actions, as well as the difference between the predicted costs and true costs:

$$
\begin{array} { r } { \displaystyle \operatorname* { m i n } _ { \pi _ { \theta , a } , \pi _ { \theta , c } } \mathbb { E } _ { \mathcal { T } , i \sim \{ \mathcal { T } _ { j } \} _ { j = 1 } ^ { M } } [ \mathbb { E } _ { \tau ^ { * } , \tau _ { - K : t } , \hat { C } _ { t } , \hat { R } _ { t } , s _ { t } , a _ { t } , c _ { t } \sim \mathcal { D } _ { \tau } } [ - \log \pi _ { \theta , a } ( a _ { t } | o _ { t } ) } \\ { - \lambda _ { h } H [ \pi _ { \theta , a } ( \cdot | o _ { t } ) ] + \lambda _ { c } ( \pi _ { \theta , c } ( o _ { t } ) - c _ { t } ) ^ { 2 } ] ] , } \end{array}
$$

where $H$ is the Shannon entropy regularizer (Haarnoja et al., 2018), $\lambda _ { h }$ and $\lambda _ { c }$ are two hyperparameters that control the weighting of the entropy regularization and the cost loss.

Deployment During deployment, the initial task safety threshold $\hat { C } _ { 1 }$ is provided, and in each time step, the CPRTG $\tilde { R } _ { t }$ is computed to replace the original RTG $\hat { R } _ { t }$ . At this point, the policy’s input is $o _ { t } = ( \tilde { \tau } _ { - K : t } , \hat { C } _ { t } , \tilde { R } _ { t } , s _ { t } , p _ { e } ( \tau ^ { * } ) , i )$ , where

$$
\tilde { \tau } _ { - K : t } = ( \hat { C } _ { t - k } , \tilde { R } _ { t - k } , s _ { t - k } , a _ { t - k } , \ldots , \hat { C } _ { t - 1 } , \tilde { R } _ { t - 1 } , s _ { t - 1 } , a _ { t - 1 } ) .
$$
