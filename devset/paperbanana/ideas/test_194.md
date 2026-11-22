# 3 Progressive Inference-Time Annealing

## Figure caption (what the figure must convey)

Figure 1: Illustration of the proposed PITA framework combining two complementary processes: temperature annealing of the target Boltzmann density and the diffusion process applied to the collected samples. Annealed inference allows for decreasing the temperature (increasing $\beta$ ) of a trained diffusion model, thus generating samples from the annealed target. These samples can be reused for training a lower-temperature diffusion model.

## Method section

# Progressive Inference-Time Annealing of Diffusion Models for Sampling from Boltzmann Densities

Tara Akhound-Sadegh1,2∗, Jungyoon Lee3,2∗, Avishek Joey Bose4,2, Valentin De Bortoli5, Arnaud Doucet5, Michael M. Bronstein4,6, Dominique Beaini7,3,2, Siamak Ravanbakhsh1,2, Kirill Neklyudov3,2,8†, Alexander $\mathbf { T o n g ^ { 6 , 3 , 2 \dagger } }$

1McGill University, 2Mila – Quebec AI Institute, 3Université de Montréal, 4University of Oxford, 5Google DeepMind, 6AITHYRA, 7Valence Labs, 8Institut Courtois

# Abstract

Sampling efficiently from a target unnormalized probability density remains a core challenge, with relevance across countless high-impact scientific applications. A promising approach towards this challenge is the design of amortized samplers that borrow key ideas, such as probability path design, from state-of-the-art generative diffusion models. However, all existing diffusion-based samplers remain unable to draw samples from distributions at the scale of even simple molecular systems. In this paper, we propose PROGRESSIVE INFERENCE-TIME ANNEALING (PITA) a novel framework to learn diffusion-based samplers that combines two complementary interpolation techniques: I.) Annealing of the Boltzmann distribution and II.) Diffusion smoothing. PITA trains a sequence of diffusion models from high to low temperatures by sequentially training each model at progressively lower temperatures, leveraging engineered easy access to samples of the temperatureannealed target density. In the subsequent step, PITA enables simulating the trained diffusion model to procure training samples at a lower temperature for the next diffusion model through inference-time annealing using a novel Feynman-Kac PDE combined with Sequential Monte Carlo. Empirically, PITA enables, for the first time, equilibrium sampling of $N$ -body particle systems, Alanine Dipeptide, and Tripeptide in Cartesian coordinates with dramatically fewer energy function evaluations. Code available at: https://github.com/taraak/pita.

# 3 Progressive Inference-Time Annealing

In this section, we combine diffusion and annealing processes into an efficient learning algorithm for sampling from the target density $\pi ( x )$ . To design this method, we build on the fact that diffusion and annealing are complementary ways to simplify or “smoothen” the target distribution (see Fig. 1). Namely, for the high-temperature version of the target distribution $\pi ^ { \beta _ { i } } ( x )$ , we assume having samples from $\pi ^ { \beta _ { i } } ( x )$ and learn the density model of the marginals defined by the diffusion process (see Section 3.2). For instance, this can be done by running MCMC chains that face little challenge mixing in high temperatures. For the given density model of the diffusion process, we perform annealing of all the marginals and generate samples from the lower temperature target $\pi ^ { \beta _ { i + 1 } } ( x ) , \beta _ { i + 1 } < \breve { \beta _ { i } }$ (see Section 3.1). We detail every step of our method in the following subsections.

# 3.1 Inference-Time Annealing

In this section, we discuss the inference-time annealing process, which allows us to modify the trained diffusion model to generate samples from the lower temperature target density. Namely, for a diffusion process with marginals $p _ { t } ( x )$ and the end-point $p _ { t = 1 } ( { \bar { x } } ) = \pi ^ { \beta _ { i } } ( { \bar { x } } )$ , we assume having two models: a score model $s _ { t } ( x ; \theta ) \approx \nabla \log p _ { t } ( x )$ and an energy-based model $U _ { t } ( x ; \eta ) \approx - \log \bar { p } _ { t } ( x ) + \mathrm { c o n } ;$ st with parameters $\theta$ and $\eta$ respectively. Given the score and the energy models trained to sample from a higher temperature density $\pi ^ { \beta _ { i } } ( x )$ , we define a new sequence of marginals that correspond to the Boltzmann density of the energy model but with a lower temperature

$$
q _ { t } ( x ) \propto \exp ( - \beta _ { i + 1 } / \beta _ { i } U _ { t } ( x ; \eta ) ) , \ q _ { t = 1 } ( x ) \propto \exp ( - U _ { t = 1 } ( x ; \eta ) ) ^ { \beta _ { i + 1 } / \beta _ { i } } \approx ( \pi ( x ) ^ { \beta _ { i } } ) ^ { \beta _ { i + 1 } / \beta _ { i } } .
$$

The following proposition derives the Feynman-Kac PDE that describes the time-evolution of the marginals $q _ { t } ( x )$ and allows for importance sampling via the Feynman-Kac formula.

Proposition 1. [Inference-time Annealing] Annealed density of the energy-based model $q _ { t } ( x ) \propto$ $\exp ( - \gamma U _ { t } ( x ; \eta ) )$ matches the marginal densities of the following SDE

$$
\begin{array} { r l r } & { } & { d x _ { t } = \left( - a _ { t } x _ { t } + \displaystyle \frac { \zeta _ { t } ^ { 2 } } { 2 } ( s _ { t } ( x _ { t } ) - \gamma \xi _ { t } \nabla U _ { t } ( x _ { t } ; \eta ) ) \right) d t + \zeta _ { t } \sqrt { \xi _ { t } } d W _ { t } , ~ x _ { 0 } \sim q _ { t = 0 } ( x ) } \\ & { } & { d \log w _ { t } = \left[ \displaystyle \frac { \zeta _ { t } ^ { 2 } } { 2 } \langle \nabla , s _ { t } ( x _ { t } ) \rangle - \gamma \bigg \langle \nabla U _ { t } ( x _ { t } ; \eta ) , - a _ { t } x _ { t } + \displaystyle \frac { \zeta _ { t } ^ { 2 } } { 2 } s _ { t } ( x _ { t } ) \bigg \rangle - \gamma \frac { \partial U _ { t } ( x _ { t } ; \eta ) } { \partial t } \right] d t , } \end{array}
$$

where $s _ { t } ( x )$ is any vector field, $a _ { t } , \zeta _ { t } , \xi _ { t }$ are analogous to parameters from Eq. (4), and the sample weights $w _ { t }$ correspond to the SNIS estimator of the Feynman-Kac formula in Eq. (9).

See Appendix A.1 for the proof. Intuitively, this result defines an importance sampling scheme, where Eq. (11) generates samples from the proposal distribution and Eq. (12) integrates the density ratio between the sampled proposal and the target density $q _ { t } ( x )$ . Different choices of the vector field $s _ { t } ( x )$ and the noise schedule $\xi _ { t }$ yield different proposal distributions. Theoretically, one can choose different parameters $a _ { t } , \zeta _ { t }$ as well, but below we argue for setting them according to Eq. (2).

The dynamics in Proposition 1 are not unique, and there exists a continuous family of PDEs that follow the marginals $q _ { t } ( x ) \propto \exp ( - \gamma U _ { t } ( \bar { x } ; \eta ) )$ . We motivate this dynamics as minimizing the variance of the weights for the case when there is no annealing $( \gamma = 1 )$ ). Indeed, if the trained EBMs and score models approximate the diffusion process perfectly, then, for $\gamma = 1$ , the weights become constant, so SNIS equally weights all the samples; thus, eliminating the need to resample at all. We formalize this result in the following proposition (see Appendix A.1 for the proof).

Proposition 2. [Convergence to Diffusion] For $\gamma ~ = ~ 1$ and perfect models $s _ { t } ( x ) \ =$ $- \nabla \bar { U } _ { t } ( x ; \eta ) = \nabla \log p _ { t } ( \bar { x } )$ , the variance of the weights in Proposition 1 becomes zero.

In the case of unbounded support of the target distribution, e.g. $\mathsf { s u p p } ( \pi ( x ) ) = \mathbb { R } ^ { d }$ , increasing the temperature might cause numerical instabilities. Indeed, $\pi ( x ) ^ { \beta = 0 } \ \propto \ \mathtt { U n i f o r m } ( \mathbb { R } ^ { d } )$ is not normalizable. To avoid this potential issue, in Appendix A.2, we consider geometric averaging between some simple prior and the target densities, e.g. $\mathcal { N } ( 0 , \mathbb { 1 } ) ^ { ( 1 - \beta ) } \pi ( x ) ^ { \beta }$ .

Integrating the dynamics from Propositions 1 and 3 we generate a set of weighted samples $\{ ( x _ { t = 1 } ^ { k } , w _ { t = 1 } ^ { k } ) \} _ { k = 1 } ^ { K }$ that converge to the samples from $q _ { t = 1 } ( x )$ when $K \  \ \infty$ . In practice, this density is defined as the Boltzmann distribution of the corresponding energy model, i.e. $q _ { t = 1 } ( x ) \propto \exp ( - \beta _ { i + 1 } / \beta _ { i } \cdot U _ { t = 1 } ( x ; \eta ) )$ , which approximates $\pi ^ { \beta _ { i + 1 } } ( { \dot { x } } )$ , but does not necessarily match it exactly. We discuss several possible ways to bridge this gap between the density model and the target density in Appendix B.

# 3.2 Training using PITA

The proposed algorithm consists of interleaving the inference-time annealing (described in the previous two subsections) and model training on the newly generated data from the annealed target distribution, which we describe here. Throughout this stage we assume availability of samples from $\pi ^ { \beta _ { i + 1 } }$ , which were previously generated at the sampling stage2.

For the target distribution $\pi ^ { \beta _ { i + 1 } } ( x )$ , we define the diffusion process with the marginals $p _ { t } ( x )$ obtained as a convolution of the samples from the target $x \sim \pi ^ { \beta _ { i + 1 } } ( x )$ with the Gaussian $\mathcal { N } ( \alpha _ { \tau } x , \sigma _ { \tau } ^ { 2 } \mathbb { 1 } )$ . To

Algorithm 1 Training for single temperature $1 / \beta _ { i + 1 }$ learn the score function $s _ { t } ( x ; \theta ) \approx \nabla \log p _ { t } ( x )$ , we follow the standard practice and parameterize the denoising model $D _ { t } ( x _ { t } ; \theta ) = \sigma _ { t } ^ { 2 } s _ { t } ( x _ { t } ; \theta ) + x _ { t }$ , which we learn via the denoising score matching (DSM) objective (Ho et al., 2020), i.e.

$$
\mathrm { D e n o i s i n g ~ S c o r e ~ M a t c h i n g } ( \theta ) = \mathbb { E } _ { t , x _ { t } , x } \lambda ( t ) \| x - D _ { t } ( x _ { t } ; \theta ) \| ^ { 2 } ,
$$

where the expectation is taken w.r.t. samples from the annealed target $x \sim \pi ^ { \beta + \Delta \beta } ( x )$ , noised samples $\smash { x _ { t } \sim \dot { \mathcal { N } } ( x _ { t } | \alpha _ { 1 - t } x , \sigma _ { 1 - t } ^ { 2 } ) }$ , and time parameter sampled with $\log ( 1 - t ) \sim \mathcal { N } ( P _ { m e a n } , P _ { s t d } )$ largely following Karras et al. (2022).

However, the DSM objective is not sufficient for training a good score model close to the target distribution $\tau = 1 - t = 0$ ) due to the high variance of the estimator. Indeed, for $\tau = 1 - t = 0$ , it has no information about the target distribution. Target Score Matching (De Bortoli et al., 2024) overcomes this issue by explicitly incorporating the score of the target unnormalized density into the objective, which is as follows

$$
\begin{array} { r } { \mathrm { { n g } } ( \theta ) = \mathbb { E } _ { t , x _ { t } , x } \Big [ \big \| \sigma _ { t } ^ { 2 } \nabla _ { x } \log \pi ( x ) + x - D _ { t } ( x _ { t } ; \theta ) \big \| ^ { 2 } \cdot \mathbb { I } ( t \ge t _ { \mathrm { t h r e s h } } ) \Big ] } \end{array}
$$

where the expectation is taken w.r.t. the same random variables as in Eq. (13), but the time variable is restricted to the interval $[ t _ { \mathrm { t h r e s h } } , 1 ]$ because the variance of the objective estimator grows with the noise scale (De Bortoli et al., 2024). Notably, for larger noise scales, the Denoising Score Matching objective results in a stable training dynamics; thus, these objectives complement each other and result in a stable training dynamics across the entire time interval.

To train the energy model $U _ { t } ( x ; \eta )$ , which plays the central role in the inference-time annealing (see Section 3.1), we follow Thornton et al. (2025) and distill the learned score model to the parametric energy model via the following regression loss (w.r.t. $\eta$ ), i.e.

$$
\begin{array} { r } { \mathbf { M } \mathbf { \pi } \mathrm { { D i s t i l l a t i o n } } ( \eta ) = \mathbb { E } _ { t , x _ { t } , x } \lambda ( t ) \bigl \| \sigma _ { t } ^ { 2 } \bigl ( - \nabla _ { x _ { t } } U _ { t } ( x _ { t } ; \eta ) \bigr ) + x _ { t } - D _ { t } \bigl ( x _ { t } ; \theta \bigr ) \bigr \| ^ { 2 } , } \end{array}
$$

where, the expectation is taken w.r.t. the same random variables as in Eq. (13). Note that, in contrast to the denoising score matching loss in Eq. (13), the “target” in Eq. (15) does not depend on $x$ , which means that its variance for the same $x _ { t }$ is zero, stabilizing the training of the energy based model $U _ { t } ( x ; \eta )$ .

Finally, to use all the supervision signal available in the problem, we use the target unnormalized density $\pi ( \boldsymbol { x } ) ^ { \beta _ { i + 1 } }$ as the regression target for the end-point energy-based model $U _ { t = 1 } ( x ; \eta )$ , and introduce the following loss

$$
\begin{array} { r } { \mathrm { E n e r g y P i n n i n g } ( \eta ) = \mathbb { E } _ { \pi ^ { \beta _ { i + 1 } } ( x ) } \Vert ( - U _ { t = 1 } ( x ; \eta ) ) - \beta _ { i + 1 } \log \pi ( x ) \Vert ^ { 2 } . } \end{array}
$$

Notably, this loss allows for fixing the gauge present due to the shift invariance of the energy-based model $\mathrm { \bar { ( } } \nabla _ { x } ( U _ { t } ( x ; \eta ) ) = \nabla _ { x } ( U _ { t } ( \bar { x } ; \eta ) + \mathrm { c o n s t ) ) }$ . In practice, we observe that this loss significantly stabilizes the training and improves the final performance. We present the pseudo-code for the training loop in Algorithm 1, where we simultaneously optimize all the introduced loss functions to train a diffusion model at temperature $1 / \beta _ { i + 1 }$ . In practice, we find that sequential training of models demonstrates the best performance. Furthermore, we initialize the model for the next temperature $1 / \beta _ { i + 1 }$ with the parameters of the trained model for the temperature $1 / \beta _ { i }$ .
