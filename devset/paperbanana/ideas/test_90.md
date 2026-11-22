# 3 Method

## Figure caption (what the figure must convey)

Figure 2: Overall pipeline of our proposed distribution-driven cross-image/prompt attack.

## Method section

# 3 Method

# 3.1 Preliminary

MLLMs. An MLLM is designed to generate reasonable textual answers $y$ given the multimodal input consisting of an image $v$ and a text prompt $t$ as $y = M L L M ( v , t )$ .

Threat model. In this paper, we investigate adversarial attacks on MLLMs, focusing on the white-box setting where target model architectures and their parameter settings are known to attackers. We propose a cross-image/prompt adversarial attack method that compromises MLLMs even under complex scenarios with unknown user inputs, while maintaining strong applicability to various MLLMs and downstream tasks like VQA, image captioning, and image classification.

Attacker’s goal. The attacker attempts to utilize a common adversarial perturbation $\delta$ that is constrained by a small norm bound (e.g., $\lVert \delta \rVert \le \eta )$ to ensure that the noisy modifications remain imperceptible to human observers while achieving the adversarial condition. The attack objective is to quantify the error in the answer generated with the perturbed inputs, which can be represented by:

$$
\delta ^ { * } = \left\{ \begin{array} { l l } { \mathrm { a r g } \operatorname* { m a x } _ { \| \delta \| \leq \eta } \mathcal { D } \Big ( M L L M ( v + \delta , t ) , y _ { \mathrm { g t } } \Big ) , } & { \mathrm { i f } \mathrm { U n t a r g e t e d ~ A t t a c k } , } \\ { \mathrm { a r g } \operatorname* { m i n } _ { \| \delta \| \leq \eta } \mathcal { D } \Big ( M L L M ( v + \delta , t ) , y _ { \mathrm { t a r } } \Big ) , } & { \mathrm { i f } \mathrm { T a r g e t e d ~ A t t a c k } , } \end{array} \right.
$$

where $\mathcal { D } ( \cdot )$ is the cross-entropy loss function that describes the difference between the two inputs of the function, $y _ { g t }$ and $y _ { t a r }$ are the ground-truth answer and attacker’s target answer, respectively. In this section, we utilize the challenging targeted adversarial attacks as an example for illustration.

# 3.2 Overview of Our Attack

Our motivation. Existing adversarial attacks on MLLMs primarily optimize perturbations based on fixed image-prompt pairs, resulting in significant overfitting to certain image/prompt and limited cross-sample transferability. This inherently limits their effectiveness in real-world scenarios, where models encounter diverse and previously unseen multimodal inputs. Instead of laboriously enumerating image-prompt pairs, we model the image and prompt spaces as probabilistic distributions—specifically leveraging the Laplace approximation to construct Gaussian latent spaces (see the theoretical justification in Appendix A.1). By using Monte Carlo sampling from these distributions and minimizing the adversarial loss between the model response and the attacker’s target answer over the entire distribution (rather than individual samples), our method explicitly optimizes the perturbation to fit on such distributions and implicitly disrupts the shared semantic patterns of all possible seen and unseen images and prompts, achieving strong generalization-ability and transferability. Our approach tackles the limitations of prior works, providing a principled and scalable solution for generating universal attacks for MLLMs.

Figure 2: Overall pipeline of our proposed distribution-driven cross-image/prompt attack.

Overall pipeline. As shown in Figure 2, our attack pipeline is mainly divided into three steps. 1. Image distribution approximation: We first utilize the Laplace approximation to model the diverse images as a Gaussian distribution. To estimate the distribution parameters, we compute the mean parameter by averaging the sampled images and calculate its covariance by applying the Hessian matrix. 2. Prompt distribution approximation: Similarly, we approximate the distribution over prompts as a Gaussian using the Laplace approximation. We identify a representative prompt—such as one that best describes a given image or specifies a relevant task—as the mean parameter. Starting from a randomly initialized prompt, we calculate the variance of the Gaussian distribution with the Hessian matrix. 3. Distribution-driven perturbation optimization: To obtain the image/promptagnostic perturbation, we employ the Monte Carlo mechanism to sample over the image and prompt distributions obtained in the previous steps, and then optimize the perturbation on them to achieve the adversarial effects. Ultimately, we can obtain a universal perturbation for both seen and unseen images and prompts fitting the distribution.

# 3.3 Modeling Multimodal Input Distribution using Laplace Approximation

Investigating the modalities’ characteristics is crucial for determining their potential distributions. Specifically, as for prompt inputs, they are usually classified into two categories based on their semantic contents: image-irrelevant prompts for captioning or classification tasks, and image-relevant prompts for VQA tasks. The prompts of captioning and classification are usually applicable to most images, while the prompts of VQA are usually questions for a specific image. Therefore, we model the prompt distribution either on a task-aware semantic prior for captioning/classification tasks or on an image-related semantic guidance for VQA tasks, to effectively cover all prompt types and thus be more universal. As for image inputs, they are usually independent of the prompts, thus we can directly model their distribution from datasets. Based on the above observations, since the Laplacian approximation typically yields a Gaussian distribution suitable for large sample sizes and aligns well with our ideal distribution concentrated around the extreme prior, we intend to model the distributions of prompts and images through Laplacian approximation.

# 3.3.1 How to Represent Image-Prompt Distribution of the MLLMs’ Input?

Given an image and a prompt input to the MLLM, we first describe how we model their separate distributions. Since the real-world distributions of images and prompts are highly complex and intractable for direct computation, we employ the Laplace approximation [27] to provide a promising solution to approximate them as Gaussian distributions, which is especially effective for large amounts of observed data and problems applicable to the central limit theorem [29]. In particular, both image-irrelevant and image-relevant prompts are centered around the extreme points aligned with task-specific semantic prior and image-guided semantic content, respectively. Meanwhile, images’ pixel intensities also often exhibit central tendency around a mean value with symmetric deviations, especially after normalization or transformation. This assumption enables efficient probabilistic modeling for images and prompts, yielding a Gaussian distribution. Therefore, for the prompt distribution, a large number of different prompts $t$ approaches a Gaussian distribution as:

$$
t \sim \mathcal { N } ( \mu _ { t } , \frac { \Sigma _ { t } } { N } ) , \quad p ( t ) = \frac { N ^ { d / 2 } } { ( 2 \pi ) ^ { d / 2 } | \Sigma _ { t } | ^ { 1 / 2 } } \exp \left( - \frac { N } { 2 } ( t - \mu _ { t } ) ^ { T } \Sigma _ { t } ^ { - 1 } ( t - \mu _ { t } ) \right) ,
$$

where $\mu _ { t }$ represents the mean parameter of the prompt distribution, $N$ is the number of samples, $\Sigma _ { t } = \operatorname { C o v } ( t )$ represents the covariance matrix, $p ( t )$ is probability density function of $t$ . Similarly, for the image distribution, the image sample $v$ converges to a Gaussian distribution $\begin{array} { r } { v \sim \mathcal N ( \mu _ { v } , \frac { \Sigma _ { v } } { N } ) } \end{array}$ with the mean parameter and covariance matrix . Here, both parameters $\mu _ { t } , \mu _ { v }$ and $\Sigma _ { t } , \Sigma _ { v }$ need to be calculated for distribution approximation.

# 3.3.2 Approximating Image-Prompt Distribution of the MLLMs’ Input

Next, we detail the approximation of the Gaussian distribution’s mean parameter and covariance by estimating the mode and Hessian matrix for both the image and prompt distributions. Specifically, we obtain the mode through the probability estimation and compute the Hessian matrix via second-order differentiation of the log-posterior at the mode.

Prompt distribution approximation. As for image-irrelevant and -relevant prompt distribution approximation, we can separately model their individual distribution and then exploit a Gaussian distribution merging mechanism [75] to combine them into a joint distribution (as in Appendix A.3). Here, we take the complicated image-relevant prompt distribution approximation as illustration (other illustrations are in Appendix A.2). According to Bayes’ theorem [76], the posterior distribution about prompts given input $v$ and an initial prompt prior $t _ { 0 }$ is $\begin{array} { r } { p ( t | v , t _ { 0 } ) = \frac { p ( v | \bar { t } , t _ { 0 } ) \ p ( t | t _ { 0 } ) } { p ( v | t _ { 0 } ) } } \end{array}$ . We define the most probable prompt as $t _ { v }$ which can be derived via Maximum A Posteriori (MAP) [77] estimation: $t _ { v } = \mathrm { a r g } \operatorname* { m a x } _ { t }$ $p ( t | v , t _ { 0 } )$ where $t _ { v }$ is considered as mode—i.e., the point at which the posterior probability density function reaches its maximum value according to the MAP. According to [78], for a symmetrical unimodal distribution, the mean, mode and median coincide. Since the Gaussian distribution satisfies this condition, therefore, we adopt $\mu _ { t } = t _ { v }$ as the mean parameter of approximated prompt distribution. Then, we can approximate the log probability $\log p ( t | \boldsymbol { v } , t _ { 0 } )$ via a second-order Taylor expansion as:

$$
\log p ( t | v , t _ { 0 } ) \approx \log p ( t _ { v } | v , t _ { 0 } ) - \frac { 1 } { 2 } ( t - t _ { v } ) ^ { T } H _ { t } ( t - t _ { v } ) ,
$$

where the first-order term vanishes because the gradient $\nabla _ { t } \log p ( t | v , t _ { 0 } ) \big | _ { t = t _ { v } }$ equals zero at the extremum point $t _ { v }$ . The second-order term is governed by the Hessian matrix $\bar { H _ { t } }$ , defined as:

$$
H _ { t } = - \nabla \nabla _ { t } \log p ( t | v , t _ { 0 } ) \Big | _ { t = t _ { v } } .
$$

Therefore, we can neglect higher-order terms and yield the Gaussian approximation:

$$
p ( t | v , t _ { 0 } ) \propto \exp \left( - \frac { 1 } { 2 } ( t - t _ { v } ) ^ { T } H _ { t } ( t - t _ { v } ) \right) .
$$

Comparing Equation 2 and 5, this aligns the asymptotic covariance with the inverse Hessian of the log-posterior $H _ { t } ^ { - 1 }$ , thereby embedding both statistical convergence and local curvature properties into the prompt distribution. When the dataset is large, we can approximate that the valid prompt $t$ follows a Gaussian distribution:

$$
t \sim \mathcal { N } ( t _ { v } , H _ { t } ^ { - 1 } ) .
$$

Image distribution approximation. Based on the same principle as the above prompt distribution, we can also approximate the distribution of the image input into the MLLM as:

$$
v \sim \mathcal { N } ( \hat { v } , H _ { v } ^ { - 1 } ) ,
$$

where $\hat { v }$ is the mean value of the image distribution in the dataset (The proof is the same as in Appendix A.2 ). The image generation process is characterized by the log-posterior probability: $\begin{array} { r } { \mathrm { l o } \dot { \mathrm { g } } p ( v ) = - \frac { 1 } { 2 } ( v - \hat { v } ) ^ { \top } H _ { v } \bar { ( v - \hat { v } ) } + C O \bar { N } S T } \end{array}$ . The Hessian matrix is obtained through second-order differentiation: $H _ { v } = - \left. \nabla _ { v } \nabla _ { v } ^ { \top } \log p ( v ) \right| _ { v = \hat { v } }$ , where $\nabla _ { v }$ denotes the gradient operator. For Gaussian probability models, this yields $H _ { v } = N \cdot \Sigma _ { v } ^ { - 1 }$ , with $\Sigma _ { v }$ being the covariance matrix of image features. The constant property of $H _ { v }$ in Gaussian models significantly simplifies subsequent computations.

# 3.3.3 Parameter Calculation of Image/Prompt Distribution in MLLM

As for prompt distribution calculation, we also take the complicated image-relevant prompt distribution as illustration (other illustrations are in Appendix A.4). Specifically, the most probable prompt $t _ { v }$ is the input prompt that maximizes the probability of MLLM outputting an expected response $y _ { e x p }$ that contains the main information of the input image $x$ (explanations are in Appendix A.5). Since directly maximizing the posterior probability is untrackable, we convert the posterior probability maximization problem into an expectation minimization problem with a proper approximation (more details are in Appendix A.6), which can be written as:

$$
\begin{array} { r } { L ( v , t ) = \lVert M L L M ( v , t ) - y _ { e x p } \rVert _ { 2 } ^ { 2 } , } \\ { \qquad t _ { v } = \arg \underset { t } { \operatorname* { m i n } } L ( v , t ) . \qquad } \end{array}
$$

To calculate the $t _ { v }$ in Equation 8, we compute the loss $L ( t , v )$ on the MLLM model and perform backpropagation to calculate the gradients. Subsequently, we update the parameter $t _ { v }$ using the Momentum Gradient Descent method [79] to avoid being trapped in local minima. This momentumbased iterative update can be formulated as:

$$
\begin{array} { r l } & { m _ { i } = \beta m _ { i - 1 } + \left( 1 - \beta \right) \nabla _ { t } L ( t , \boldsymbol { v } ) , } \\ & { t _ { v , i } = t _ { v , i - 1 } - \boldsymbol { r } \cdot \boldsymbol { m } _ { i } , } \end{array}
$$

where $m _ { i }$ represents the momentum term at iteration $i$ , $\nabla _ { t } L ( v , t )$ denotes the gradient of the loss function. $\beta , r$ are the momentum coefficient and learning rate, respectively. The inverse Hessian $H ^ { - 1 }$ is then computed by a simplified covariance estimate (details are in Appendix A.7) as:

$$
H _ { t } ^ { - 1 } = \frac { \lVert t _ { 0 } - t _ { v } \rVert _ { 2 } ^ { 2 } } { 2 \cdot ( L ( v , t _ { 0 } ) - L ( v , t _ { v } ) ) } .
$$

As for image distribution calculation, unlike the mean parameter of image-relevant prompts, we adopt sampling a series of images and calculating their mean $\hat { v } = \Sigma _ { i = 1 } ^ { N } v / N$ as the mean parameter of the image distribution where $N$ is the number of $v$ samples. As for variance, we estimate it as:

$$
H _ { v } ^ { - 1 } = \frac { 1 } { N } \Sigma _ { v } , \quad \mathrm { w h e r e } \Sigma _ { v } = \frac { 1 } { N } \sum _ { i = 1 } ^ { N } ( v _ { i } - \hat { v } ) ( v _ { i } - \hat { v } ) ^ { \top } .
$$

# Algorithm 1 Cross-Image/Prompt Adversarial Attack against MLLMs

Require: images $v$ , prompt $t$ , epoch numbers $M , N$ , hyperparameters $\alpha , r , \beta$ , budget $\eta$ , perturbation $\delta$ , loss function $\boldsymbol { L } ( \boldsymbol { v } , t )$ for $t$ in Eq.(8), loss function $\mathcal { D } ( v , t )$ for $v$ in Eq.(1).

Ensure: Perturbation $\delta$ . Initialize $t _ { 0 } = t$ , $v _ { 0 } = v$ , $m _ { 0 } = 0$ ; for $i = 0$ to $M - 1$ do Compute $\hat { v } , H _ { v } ^ { - 1 }$ , sample $v _ { i } \sim \mathcal { N } ( \hat { v } , H _ { v } ^ { - 1 } )$ ; for $j = 0$ to $N - 1$ do Compute gradient $g _ { t } = \nabla _ { t } L ( v _ { i } , t _ { j } )$ ; Compute momentum $m _ { j + 1 } = \beta m _ { j } + ( 1 - \beta ) g _ { t }$ ; Update $t _ { j + 1 } = t _ { j } - r \cdot m _ { j }$ , and obtain $t _ { v }$ ; Compute H −1t = ∥t0−tv∥ 22·(L(v,t0)−L(v,tv)) ; end for Sample $t _ { i } \sim \mathcal { N } ( t _ { v _ { i } } , H _ { t _ { i } } ^ { - 1 } )$ ; Compute gradient $g _ { \delta _ { i } } \stackrel { - } { = } \nabla _ { \delta } \mathcal { D } ( M L L M ( v _ { i } + \delta _ { i } , t _ { i } ) , y _ { t a r } ) ;$ ; Update $\delta _ { i + 1 } ^ { a d v } = \mathrm { c l i p } _ { \eta } \Big ( \delta _ { i } ^ { a d v } - \alpha \cdot \mathrm { s i g n } g _ { \delta _ { i } } \Big )$ ; end for

Table 1: Attack performances (↑) across images/prompts on MS-COCO and DALLE-3 datasets. “Value" denotes the best performance, "Value" denotes the second-best performance.   
# 3.4 Distribution-Driven Perturbation Optimization via Monte Carlo Sampling

After obtaining the approximate image-prompt distribution, we utilize Monte Carlo mechanism [80] to sample possible image-prompt pairs to optimize Equation 1 for generating perturbation $\delta$ fitting the distribution with strong generalization capabilities. To be specific, at each iteration $i$ , image samples $v _ { i } \sim \mathcal { N } ( \hat { v } , H _ { v } ^ { - 1 } )$ are drawn, then we randomly sampled prompts from the distribution $t _ { i } \sim \mathcal { N } ( c _ { v _ { i } } , H _ { t _ { i } } ^ { - 1 } )$ . The perturbation is then updated using a sign gradient update as:

$$
\begin{array} { r } { \delta _ { i + 1 } ^ { a d v } = \mathrm { c l i p } _ { \eta } \Big ( \delta _ { i } ^ { a d v } - \alpha \cdot \mathrm { s i g n } \big ( \nabla _ { \delta } \mathcal { D } ( M L L M ( v _ { i } + \delta _ { i } , t _ { i } ) , y _ { t a r } ) \big ) \Big ) , } \end{array}
$$

where $\mathrm { c l i p } _ { \eta } ( \cdot )$ bounds the perturbation by $\eta$ . Our whole attack process is detailed in Algorithm 1.
