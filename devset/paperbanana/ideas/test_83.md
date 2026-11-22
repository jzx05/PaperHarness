# 3 Method

## Figure caption (what the figure must convey)

Figure 1: Overview. FNOPE approximates the posterior over function-valued parameters of a mechanistic model conditioned on function-valued observations. We use a FNO architecture with a flow matching objective to efficiently represent the function-valued parameters, enabling us to estimate extremely high dimensional posterior distributions at arbitrary discretizations of the domain.

## Method section

# 3 Method

To extend the standard SBI setting to inferring function-valued parameters, we develop FNOPE by extending FMPE with FNOs as backbone (Figs. 1,2). FNOPE takes the function-valued parameters $\theta$ and observations $x$ as input, and estimates the FMPE flow-field $v ^ { \phi }$ for function-valued parameters using a combination of several FNO blocks.

We assume that $\theta$ as well as $x$ are evaluated on discretizations specified by positions $l ^ { \theta }$ and $l ^ { x }$ , which means we choose it from some set of $( l ^ { \theta } , l ^ { x } ) \in \mathcal { D } _ { \theta } \times \mathcal { D } _ { x }$ . Here, the parameter positions $l ^ { \theta }$ are independent of the observation positions $l ^ { x }$ and can additionally vary between samples $i$ . To adapt the parameter prior to function-valued parameters, we define a prior draw as an evaluation of an underlying measure $\mu$ (e.g., a Gaussian Process) at specific locations $l ^ { \theta } \colon \theta \sim p _ { l ^ { \theta } }$ . The simulator then returns observations $x$ at locations $l ^ { x }$ following the likelihood $p _ { l ^ { x } } ( x \mid \theta , l ^ { \theta } )$ . Many such simulations create a dataset $S = \{ ( l _ { i } ^ { \theta } , \theta _ { i } , l _ { i } ^ { x } , x _ { i } ) \} _ { i = 1 } ^ { K }$ for a number of simulations $K$ . The explicit usage of the positions $l ^ { x }$ and $l ^ { \theta }$ allows for flexible conditioning of the posterior.

# 3.1 Function-valued FMPE objective

To learn the velocity field $v ^ { \phi }$ , we adapt the FMPE objective function [9] for the function-valued setting. Given a discretized observation $( x _ { o } , l _ { o } ^ { x } )$ , and a desired parameter discretization $l ^ { \theta }$ , we want to sample $\theta \sim p _ { l ^ { \theta } } ( \theta \mid x _ { o } , l _ { o } ^ { x } )$ . This is done by first sampling from a base distribution $\xi _ { 1 } \sim p _ { l ^ { \theta } } ( \xi )$ and then learning the velocity field for clarity. The learned veloc $v _ { l ^ { \theta } } ^ { \phi } ( t , \xi _ { t } , x _ { o } , l _ { o } ^ { x } )$ for us to $\xi _ { t }$ . In the following,teratively denoise e omit the arguinto a sample nts of from $v _ { l ^ { \theta } } ^ { \phi }$ $\xi _ { 1 }$ $\xi _ { 0 }$ target posterior distribution. Note that the noise distribution is discretized on the same positions $l ^ { \theta }$ as the parameter $\theta$ . Similarly to Eq. 1, the velocity field $v _ { l ^ { \theta } } ^ { \phi }$ is optimized via the loss function

$$
\mathcal { L } _ { 1 } = \mathbb { E } _ { t \sim \mathcal { U } [ 0 , 1 ] , ( l ^ { \theta } , \theta , l ^ { x } , x ) \sim S , \xi _ { t } \sim p _ { l ^ { \theta } } ( \xi _ { t } | \theta ) } | | v _ { l ^ { \theta } } ^ { \phi } - u _ { t } ( \xi _ { t } \mid \theta ) | | ^ { 2 } .
$$

Here, $p _ { t , l ^ { \theta } } ( \xi _ { t } \mid \theta _ { t } )$ describes a known noising process such that $\xi _ { 1 } \mid \theta$ is (approximately) drawn from the base distribution $p _ { l ^ { \theta } } ( \boldsymbol { \xi } )$ . Furthermore, $\bar { u } _ { t } ( \xi _ { t } \mid \theta )$ is the true vector field of the path defined by $p _ { t , l ^ { \theta } } ( \xi _ { t } \mid \theta _ { t } )$ . We use the rectified flows formulation [18], such that $u _ { t } ( \xi _ { t } \mid \theta _ { t } ) = ( \xi _ { t } - \theta )$ .

The noise distribution, $\xi _ { 1 } ~ \sim ~ p _ { l ^ { \theta } } ( \xi )$ , is commonly defined to be independent Gaussian white noise, $\xi \sim \mathcal { N } ( 0 , I )$ . Such distributions give rise to samples with a uniform power spectrum of $\xi$ . As FNOs typically operate on the lower frequency modes of their inputs, independent Gaussian white noise would not be a suitable base distribution choice for our application. Instead, we sample noise from a Gaussian Process $\xi \sim \mathcal { G P } ( \bar { 0 , } k ( \cdot , \cdot ) )$ [19, 20], where $k ( \cdot , \cdot )$ is the square exponential kernel with lengthscale $l$ . Using Bochner’s theorem (Appendix S3.1) [21, 22], the spectral density of samples is

$$
P ( f ) = ( 2 \pi l ^ { 2 } ) ^ { d _ { \theta } / 2 } \exp \left( - 2 \pi ^ { 2 } l ^ { 2 } f ^ { 2 } \right) ,
$$

where $d _ { \theta }$ is the domain dimension of $\theta$ (and therefore of $\xi$ ). We choose $l$ to be dependent on the highest Fourier mode $M$ used by the FNO. This ensures that the majority of the signal power in the noise samples $\xi _ { 1 }$ is conserved by the FNO block. We use the heuristic 2π(M/2+1) , which in expectation assures that $> 9 9 \%$ of the spectral density of samples $\xi$ is in the lower $M$ frequency modes (derivation in Appendix S3.2). The covariance kernel $k$ of the Gaussian Process is scaled to have unit marginal variance and defines the FMPE noise sampling during training via

Figure 2: FNOPE architecture. FNOPE is based on several FNO blocks (gray): A FNO block receives the discretization-dependent spectral features of the function-valued parameters and observations as an input and processes them in a linear layer before transforming it back to the original domain via the approximate inverse transformation. A pointwise linear operation on the input is added, along with embeddings of the flow time, point positions, and vector-valued parameters. We expand this setup to several parallel channels and stack layers. The vector-valued velocities are separately estimated via a MLP.

$$
p _ { l ^ { \theta } } ( \xi _ { t } \mid \theta ) = \mathcal { N } ( ( 1 - t ) \theta , t ^ { 2 } k ( l ^ { \theta } , l ^ { \theta } ) ) .
$$

# 3.2 Adapting to non-uniform, unseen discretizations of the domain

To operate on non-uniform discretizations, we adopt the work of Lingsch et al. [23] and use a

FNO with a type II non-uniform fast Fourier transform (NUDFT, [24]). The NUDFT allows us to approximate the first $M$ spectral modes of data or parameters discretized on any $N$ points in the domain. We additionally add the positions $l ^ { \theta }$ and $l ^ { x }$ to the input of the FNO blocks through multilayer perceptrons (MLPs, omitted in Fig. 2 for clarity) [25, 26].

In addition to non-uniform discretizations, FNOPE is also able to deal with distinct data and parameter discretizations at training and evaluation time. If we can query the simulator for arbitrary discretizations $l ^ { \theta } , l ^ { x }$ , we can generate the training data with mixed discretizations. However, this is not the case for all simulators. To mitigate errors when evaluating the posterior at non-uniform discretizations unseen during training, we perform data augmentation during training. First, we independently mask parts of the parameters and observations by randomly removing entries of $\theta _ { i }$ and $x _ { i }$ and the corresponding positions $l _ { i } ^ { \theta }$ and $l _ { i } ^ { x }$ . Second, we add small, independent Gaussian noise to the remaining positions (Appendix S3.3).

In addition to this flexible implementation, we provide and evaluate FNOPE (fix), a variant of FNOPE which uses the fast Fourier transform (FFT) in the FNO blocks and can be used for applications which exclusively consider parameters and observations discretized on uniform grids. The FFT computes spectral components in $O ( N \log N )$ in the number of points in the discretization $N$ , compared to ${ \cal { O } } ( N \cdot M ^ { D } )$ for the NUDFT, where $D$ is the domain dimension. Therefore, FNOPE scales favorably with the parameter dimensionality $N$ (the number of points in the discretization), but FNOPE (fix) scales favorably with the domain dimensionality $D$ (details in Appendix S3.4).

# 3.3 Inferring additional parameters

As most real world simulators have additional vector-valued parameters $\eta$ , we extend the FNOPE architecture to also infer their posterior distribution. Vector-valued parameters are drawn from a known prior distribution $p ( \eta )$ and the model likelihood becomes $p _ { l _ { i } ^ { x } } \big ( x _ { i } \mid \theta _ { i } , l _ { i } ^ { \theta } , \eta \big )$ . The resulting inference problem is to estimate the posterior distribution $p _ { l ^ { \theta } } ( \theta , \eta \mid x _ { o } , l _ { o } ^ { x } )$ . Hence, we now condition the velocity field $v _ { l ^ { \theta } } ^ { \phi }$ additionally on the vector-valued parameters $\eta$ by embedding them into the channel-dimension and subsequently adding them to the input of the FNO blocks (Fig. 2).

To estimate the velocity field of the vector-valued parameters $v _ { \eta } ^ { \phi }$ (Fig. 2), we use a multilayer perceptron (MLP) to process the spectral features of the output of the final FNO block together with the vector-valued parameters and the spectral features of the observation. This approach results in a network which targets the combined velocity $v ^ { \phi } = [ v _ { l ^ { \theta } } ^ { \phi } , v _ { \eta } ^ { \phi } ]$ . The combined network can be trained by an extension of the loss in Eq. 3,

where the noise $p ( \boldsymbol { z } _ { t } ~ | ~ \eta )$ of the vector-valued parameters is given by a normal distribution $\mathcal { N } ( z _ { t } ; ( 1 - t ) \eta , t ^ { 2 } \mathbf { I } )$ , and $\ddot { u _ { t } } = [ u _ { t } ( \xi _ { t } \mid \theta ) , u _ { t } ( z _ { t } \mid \bar { \eta } ) ]$ . The vector field $u _ { t } ( z _ { t } \mid \eta )$ for the vectorvalued parameters is analogously defined as $u _ { t } ( z _ { t } \mid \eta ) \stackrel { } { = } ( z _ { t } - \eta )$ . In practice, we separately normalize the loss for $v _ { l ^ { \theta } } ^ { \phi }$ and $v _ { \eta } ^ { \phi }$ by the number of parameters (Appendix S3.5).

# 4.1 Baseline methods

We compare FNOPE to three baseline methods: NPE (with normalizing flows) [3] and FMPE [9] on the coefficients of the spectral basis functions of the parameters (NPE/FMPE (spectral) respectively, details in Appendix S4). We also compare to FMPE with a fixed parameter discretization (FMPE (raw)).

For all baseline methods, we use the sbi toolbox [29]. For the SIRD simulator we compare to Simformer [30], a transformer-based amortized inference approach that is also capable of flexible discretization of function-valued parameters. The other baselines cannot be applied in their basic version to this task because they do not support non-uniform discretizations of both parameters and observations.

# 4.2 Linear Gaussian

We first show the ability of FNOPE to approximate the true posterior of a linear Gaussian, as commonly done in SBI benchmarks [31]. To illustrate FNOPE’s ability to infer a large number of parameters, we increase the dimensionality to 1000. We also replace the independent Gaussian prior in this task with a Gaussian process to model smoothly-varying function-valued parameters.

FNOPE clearly outperforms all benchmark methods on this problem (Fig. 3). With a training dataset of $1 0 ^ { 2 }$ simulations the SWD is close to zero for both FNOPE and FNOPE (fix). In contrast, both NPE and FMPE based on spectral features need as many as $1 0 ^ { 5 }$ simulations to achieve similar performance. Furthermore, this example shows that the data augmentation applied in training FNOPE, results in a small difference between FNOPE and FNOPE (fix), which is an effect of the introduced positional noise. FNOPE learns a posterior under a slightly broader likelihood than what is defined by the model and for very constrained posteriors the posterior quality is slightly poorer. However, we will see that for more challenging tasks, this is an acceptable trade off, as we gain flexibility on evaluation points.

Figure 3: Linear Gaussian simulator. Sliced-Wasserstein distance (SWD) to ground truth posterior.

We perform ablation experiments (Appendix S7.1), and observe that the performance of FNOPE is dependent on using sufficiently many Fourier modes in the FNO blocks (Fig. S1a,b). However, other hyperparameters show less influence on the performance (Fig. S1c-e).

# 4.3 SIRD: Inference on unseen, non-uniform discretizations

Next, we consider the Susceptible-Infected-Recovered-Deceased (SIRD) model [32] to demonstrate the ability of FNOPE to solve inference problems on non-uniform discretizations of the parameters and observations that were not seen in the training data. In addition, we also show its ability to simultaneously infer vector-valued parameters. The model has three parameters: recovery rate, death rate, and contact rate [33, 34]. We use the same setup as in Gloeckler et al. [30], where we assume that the contact rate varies over time, but recovery and death rates are constant in time. We sample training simulations on a dense uniform grid for both parameters and observations. For evaluation we sample 100 observations, each discretized on a different set of 40 randomly sampled time points in [0, 50], using contact rates defined on a distinct set of 40 randomly sampled times.

FNOPE, as well as Simformer, can reliably infer the posterior distribution (Fig. 4a) and the observations lie close to the mean of the posterior predictive (Fig. 4b). Both methods are comparable in terms of MSE of posterior predictive samples to the observations, as well as producing well-calibrated posteriors (Fig. 4c). When we use only 20 timepoints to condition on, the performance of FNOPE slightly decreases (Fig. S2). This highlights the necessity of the FNO block to have enough observation points to perform a reliable (approx.) Fourier transformation. We also observe that FNOPE performs robustly across the base distribution lengthscale (Fig. S3). This experiment shows that FNOPE is on par with the state of the art on this low dimensional problem: It successfully infers function-valued parameters together with vector-valued parameters and can be conditioned on arbitrary discretizations of the observations. However, FNOPE can also be applied to very high dimensional problems, as shown in the following experiment.

# 4.4 Darcy flow: Scalable inference in high dimensions

The Darcy flow is defined by a second order elliptic PDE and has been used to model many processes including the deformation of linearly elastic materials, or the electric potential in conductive materials.

Figure 4: SIRD model. (a) Posterior conditioned on 40 time points. left: Posterior (mean $\pm$ std.) of the time-varying parameter and ground truth parameters (dashed). right: Two dimensional posterior of vector-valued parameters and ground truth parameters (dot). (b) Posterior predictive (mean $\pm$ std.) of infected, recovered and deceased populations with observations marked. (c) upper: MSE of posterior predictive samples to observations. lower: Simulation-based calibration error of diagonal (SBC EoD). ‘Lower bound’ refers to the SBC EoD for uniformly sampled posterior ranks (details in Appendix S2).

In the geosciences, the Darcy equation is used to describe the distribution of groundwater as a function of the spatially variable hydraulic permeability, which can be inferred from point observations in wells [35]. The Darcy flow is a common benchmark model for FNO applications, especially in the context of training PDE emulator models [13, 36, 37].

We consider the steady-state of the two dimensional Darcy flow equation on a unit square:

$$
\begin{array} { r l } { - \nabla \cdot ( a ( x ) \nabla u ( x ) ) = 1 \qquad } & { { } x \in ( 0 , 1 ) ^ { 2 } } \\ { u ( x ) = 0 \qquad } & { { } x \in \partial ( 0 , 1 ) ^ { 2 } , } \end{array}
$$

where $a ( x ) \geq 0$ is the permeability we want to infer and $u ( x )$ is the hydraulic potential. We adapt the implementation from [38], which provides a GPU-optimized solver. We use a log-normal prior distribution for the permeability, similar to Lim et al. [37]: $b = \log ( a ) \sim N ( 0 , ( - \Delta + \bar { \tau } I ) ^ { - 2 } )$ , where $\Delta$ is the Laplacian operator and $\tau = 9$ . We sample the prior on a $1 2 9 \times 1 2 9$ grid which results in $\approx 1 6 \mathrm { k }$ parameters. For FNOPE, we use the first 32 Fourier modes in both spatial dimensions and for spectral NPE/FMPE we used the first 16 modes, resulting in $2 \cdot 1 6 ^ { 2 } = 5 \dot { 1 2 }$ parameter dimensions. For all methods, we infer the log-permeability and evaluate in the original space (as in [37]).

Samples from the posterior inferred with FNOPE closely resemble the ground truth (Fig. 5a and Fig. S6). Both FNOPE and FNOPE (fix) correctly capture the fine-structure of the posterior samples and reproduce parameters at much higher fidelity than all baseline methods. While the spectral methods learn oversmoothed posteriors that do not capture local structures, the posterior samples from FMPE (raw) are much noisier and only capture the rough global structure. The posterior means show a similar trend (Fig. S7), and the standard deviations of the baseline methods are higher compared to FNOPE (Fig. S8).

The MSEs between posterior predictive samples and ground truth observations of FNOPE and FNOPE (fix) are consistently better compared to the spectral baseline methods, especially at lower simulation budgets, and are in the same range as FMPE (raw) (Fig. 5b). While all methods are reasonably well-calibrated (Fig. 5c), the visual appearance is vastly different. We additionally measure the posterior quality in terms of posterior log-probability (normalized by the number of pixels) of the associated ground truth parameter $\theta$ [31]. FNOPE has a much higher log probability (Fig. 5d) compared to FMPE (raw). FNOPE (fix) also achieves strong performance for a sufficient number of simulations. As the spectral methods do not model the parameters directly, we cannot calculate the log-probabilities they assign to the ground truth parameters. Overall, FNOPE is the only method that consistently performs well on all presented metrics. In additional ablation experiments (Fig. S4), we show that FNOPE attains strong performance across different hyperparameter choices, and that our lengthscale heuristic (Sec. 3.1) is an appropriate choice for this task.

Figure 5: Darcy flow. (a) Ground truth parameter and posterior samples for a simulation budget of $1 0 ^ { \overline { { 4 } } }$ training samples (more posterior samples in Fig. S6). (b) MSE of posterior predictives to the ground truth observation (FNOPE, FNOPE (fix) and FMPE (raw) visually overlap). (c) Simulationbased calibration Error of Diagonal (EoD) for 50 dimensions. (d) Posterior log-probability of ground truth samples normalized by the number of dimensions (higher is better).

# 4.5 Mass balance rates of Antarctic ice shelves: Real world application

Finally, we turn to a real-world task from glaciology: Inference of snow accumulation and basal melt rates of Antarctic ice shelves from radar internal reflection horizons (IRHs) [39–41]. Snow continuously accumulates on top of the ice shelf. Over time, it is transported to larger depths where the former surfaces are further deformed by ice flow and form internal layers of constant age, which are measured by radar (Fig. 6a,b). The inference of accumulation and melt rates is a challenging SBI task, where the model is misspecified, as it cannot accout for all real-world effects. We use an isochronal advection scheme forward model as described in [39]. In this work, the authors consider simulations on a grid of 500 points along a one-dimensional spatial domain and directly infer 50 parameters on a fixed downsampling of this domain using NPE. We refer to this approach as NPE (raw) and compare it to FNOPE and the baseline methods.

First, we evaluate all methods on a test set of simulations (Fig. 6c). As with the previous tasks, the performance of FNOPE at $1 0 ^ { 3 }$ simulations is comparable to the performance of the other methods at $\mathrm { \dot { 1 } 0 ^ { 5 } }$ simulations in terms of predictive MSE, and is only marginally worse at $1 0 ^ { 2 }$ simulations. All methods show a reasonable calibration in terms of SBC EoD at all simulation budgets (Fig. 6d). We then test the performance of all methods on real data (as in [39]). Posterior predictive samples from FNOPE match the observation very well (Fig.6b), and while FNOPE still performs better at low simulation budgets than the other methods, the relative improvement compared to the baselines is smaller than the one observed on synthetic data (Fig. 6e). We note that this modeling problem was explicitly set up by Moss et al. [39] so that NPE (raw) can infer the posterior using a feasible number of simulations. FNOPE achieves the same performance with two orders of magnitude fewer simulations. Additionally, FNOPE is able to infer the full parameter dimensionality (500) instead of downsampling to 50 dimensions (Fig. S5).

Figure 6: Mass balance rates of ice shelves. (a) Measurement transect of the radar data in Ekström Ice Shelf, Antarctica (adapted from [39], published under Creative Commons CC BY license). (b) Posterior predictive results obtained with FNOPE (trained on $1 0 ^ { 5 }$ simulations), compared to radarbased observation on one layer in the ice shelf. (c)-(e) Performance measures on test simulations and the real observation, where NPE (raw) refers to the method used in [39].

# S4 Baseline Methods

# S4.1 Spectral preprocessing

For spectral NPE/FMPE we first apply a Fourier transformation to the parameters, take the first $M$ Fourier modes and expand these $M$ complex values to a real vector of dimension $2 M - 1$ representing the real and imaginary parts (the imaginary part of the first component is always 0, hence it is discarded). For two dimensional data, the same preprocessing results in $2 M ^ { 2 } - 1$ parameters. After inferring the posterior of the parameters in Fourier space and sampling from it, we apply the inverse Fourier transform to get samples in the spatial domain.

For the one dimensional problems (Linear Gaussian and Ice Shelf) we first pad the data by replicating the first/last value and perform a real FFT with torch.fft.rfft. We then use the first $M$ fourier components and expand these complex numbers to a real tensor of dimension $2 M$ , which we use as input to NPE/FMPE. For the Linear Gaussian and Ice Shelf we use $M = 5 0 , 1 0$ , respectively. We then revert this process for samples from the posterior with torch.fft.irfft with the corresponding settings.

For the two dimensional Darcy flow, we use the two dimensional FFT implemented in pytorch on the padded data (in mode replicate). We then center the frequencies before cropping to the first $M$ Fourier components in both dimensions, and expanding it to a real tensor of dimension $2 M ^ { 2 }$ . For posterior samples we again revert this process with the corresponding settings.

# S4.2 NPE (spectral)

For NPE (spectral) we infer the posterior over the coefficients of the first $M$ Fourier modes following the spectral preprocessing described above. We use NPE [3] with normalizing flows. We do not apply spectral preprocessing to the observations but pass raw observations through an embedding net as it is common practice in NPE.

# S4.3 NPE (raw)

For the mass balance experiment (Sec. 4.5), we also compare to the approach of Moss et al. [39], which we refer to as NPE (raw). This approach infers the mass balance parameters on a fixed discretization of 50 gridpoints. The authors use a Neural Spline Flow with 5 transformations, two residual blocks of 50 hidden units each, ReLU nonlinearities and 10 bins. The embedding net used to embed the 441-dimensional observation is a CNN with two convolutional layers of kernel size 5, with ReLU activations and max pooling of kernel size 2. The convolutional layers are followed by two linear layers with 50 hidden units and output dimension 50. The same settings are used in the 500-dimensional experiment (Appendix S7.4). Training is performed with a batch size of 200 and an Adam optimizer with learning rate of 0.0005.

# S4.4 FMPE (spectral)

As with NPE (spectral), in this approach we apply spectral preprocessing to the parameters, and infer the coefficients of the top $M$ Fourier modes, but process the observations directly using an embedding net. We use MLPs to estimate the flows, as in Wildberger et al. [9], as implemented in the sbi toolbox [29]. This implementation also uses the rectified flow [18] objective for FMPE, and we use independent Gaussian noise as the noise distribution. The flow networks are conditioned on time by concatenating the time to the inputs.

# S4.5 FMPE (raw)

In this approach, we infer the parameters directly on a fixed discretization of the domain. We again use embedding nets to encode the observations, and MLPs to learn the flows. As with FMPE (spectral), we use a rectified flow objective, and independent Gaussian noise as the noise distribution, as in the sbi toolbox. The flow networks are conditioned on time by concatenating the time to the inputs.

# S4.6 Simformer

For the SIRD experiment, we apply Simformer with the same settings as in Gloeckler et al. [30]. That is, we use a transformer model with a token dimension of 50, 8 layers, and 4 heads. The widening factor is 3, and the training was performed with a batch size of 1000 and an Adam optimizer. We train Simformer to learn all conditionals, and so uniformly draw between the posterior, joint, and likelihood masks, as well as two random masks drawn from Bernoulli distributions with $p = 0 . 3$ and $p = 0 . 7$ respectively. For both SIRD experiments, where we evaluate on 20 and 40 time points respective, we use the same Simformer model which is trained using 20 randomly sampled time points.

# S5 Simulators

# S5.1 Linear Gaussian model

The Gaussian Simulator is inspired by Lueckmann et al. [31], but instead of a 10 dimensional Gaussian distribution with independent dimensions we expanded the problem to 1000 dimensions and use a Gaussian Process prior (see below). Draws from the simulator are still drawn independently per dimension as $x \sim \mathcal { N } ( \boldsymbol { \theta } , \boldsymbol { \sigma } ^ { 2 } \boldsymbol { I } )$ , where $\sigma ^ { 2 } = 0 . 1$ (as in [31]).

Prior The prior is defined as a Gaussian process $\mathcal { G P }$ on $[ 0 , 1 ]$ with an equidistant discretization with 1000 timepoints. A draw from the prior is therefore defined as $\theta \sim \mathcal { G P } ( \bar { 0 } , k ( \cdot , \cdot ) )$ , where $k$ is the squared exponential kernel, $\begin{array} { r } { k ( t , t ^ { \prime } ) = \exp ( - \frac { ( t - t ^ { \prime } ) ^ { 2 } } { 2 l ^ { 2 } } ) } \end{array}$ . We set the lengthscale $l = 0 . 0 5$ and variance to 1. Only in the ablation experiments (Fig. S1a,b) we changed the lenghtscale $l$ to 0.005.

Evaluation parameters The results for Fig. 3 is based on 100 observations and 1000 posterior samples for each observation.

# S5.2 SIRD model

Similar to Gloeckler et al. [30] we extend the SIRD (Susceptible, Infected, Recovered, Deceased) model to have a time-dependent contact rate. Compared to the classical SIR framework the model additionally incorporates a deceased (D) population. Similar models were explored by Chen et al. [33], Schmidt et al. [34]. This addition is important for modeling diseases with significant mortality rates. The SIRD model, including a time-dependent contact rate $\beta ( t )$ , is defined by the following set

of differential equations:

$$
\begin{array} { l } { \displaystyle \frac { d S } { d t } = - \beta ( t ) S I , } \\ { \displaystyle \frac { d I } { d t } = \beta ( t ) S I - \gamma I - \mu I , } \\ { \displaystyle \frac { d R } { d t } = \gamma I , } \\ { \displaystyle \frac { d D } { d t } = \mu I . } \end{array}
$$

Here, S, I, R and $\mathbf { D }$ are the susceptible, infected, recovered, and deceased population, $\beta ( t )$ is the time dependent contact rate, and $\gamma$ and $\mu$ are the recovery and mortality rates among the infected population. We simulate on a dense uniform grid of 100 time points for parameters and observations. The simulations are additionally contaminated by an observation noise model, which is described by a log-normal distribution with mean $S ( t )$ and standard deviation $\sigma = 0 . 0 5$ .

Prior We impose the same prior as in Gloeckler et al. [30]: the global variables $\gamma$ and $\mu$ are drawn from a uniform distribution, $\gamma , \mu \sim \mathrm { U n i f } ( 0 , 0 . 5 )$ . For the time-dependent contact rate we define a for all Gaussian process prior which is further transformed by a sigmoid function to ensure that $t$ . For the Gaussian process we use a RBF kernel $k$ defined as $\begin{array} { r } { k ( t , t ^ { \prime } ) = \exp ( - \frac { \Vert t - t ^ { \prime } \Vert ^ { 2 } } { 2 \cdot 7 ^ { 2 } } ) } \end{array}$ kt−t0k2 ). $\beta ( t ) \in [ 0 , 1 ]$

Evaluation parameters MSE as well as SBC EoD is based on 100 observations with 1000 posterior samples each (Fig. 4c and Fig. S2c). To calculate the posterior predictive, we sample the initial condition $I ( 0 )$ from the Simformer prediction for both methods, as opposed to the prior defined above, to match the setting of Gloeckler et al. [30].

# S5.3 Darcy Flow

Details for the Darcy model are already given in the main text. We additionally scale the logpermebility $a$ by the scale factor of 1000 before taking the exponential - this results in permeabilities which produce sufficiently variable solutions using the Darcy flow simulator, and the permeabilities on the same scale as reported in Lim et al. [37]. The simulation output is additionally corrupted by an independent Gaussian observational noise per pixel $\zeta _ { i } \sim \mathcal { N } ( 0 , \sigma _ { i } ^ { 2 } )$ . We set $\sigma _ { i } = \mathbf { \dot { E } } [ u _ { i } ^ { 2 } / \dot { 3 } 0 ]$ , where the expectation is per simulation batch, resulting in a signal to noise ratio (SNR) of 30.

Evaluation Parameters All metrics are calculated over a test set of 10 observations (Fig. 5 b-d). For MSE and SBC EoD, 100 posterior samples were used for each observation and for each method. Finally, for SBC EoD, we use a subset of 50 pixels of the full $1 2 9 \times 1 2 9$ as the marginals used for the reducing functions. The same pixels were used across all methods and all observations.

# S5.4 Mass balance rates of Antarctic Ice Shelves

We use the same simulator as described in Moss et al. [39]. This model takes in spatially varying surface accumulation rates $\dot { a } ( l )$ , which are related to the basal melt rates $\dot { b } ( l )$ through the total balance condition $\dot { m } ( l ) = \dot { a } ( l ) - \dot { b } ( l )$ . $\dot { m } ( l )$ is known and fixed across all simulations.

The layer prediction model consists of a set of isochronal layer with prescribed thicknesses $\{ h _ { 1 } ( l ) , h _ { 2 } ( l ) , \dots , h _ { K } ( l ) \}$ such that $\textstyle \sum _ { k = 1 } ^ { K } h _ { k } ( l ) = h ( l )$ , where $h ( l )$ is the known and fixed total ice shelf thickness. At each time step, the thickness of the layers are simultaneously updated through an advection equation,

$$
\frac { \partial h _ { k } } { \partial t } = - \nabla \cdot ( h _ { k } \boldsymbol { u } ) ,
$$

where $u ( l )$ is the known velocity profile of the ice shelf which is fixed across simulations. Additional layers are added at the top of the ice shelf and removed from the bottom according to $\dot { a } ( l ) , \dot { b } ( l )$ accordingly. The noise model approximates the observation noise of the radar measurement given an assumed density profile of the ice shelf. At the final timestep $T$ , the layer that most closely matches the ground truth observation $x ^ { o }$ according to the $L ^ { 2 }$ -norm is selected as the simulator output. Full details are described in Moss et al. [39].

Prior The prior is defined over the accumulation rate parameter $\dot { a } ( l )$ , and is motivated by physical observations at Ekström ice shelf. Prior samples are drawn using

$$
\dot { a } ( l ) = \sigma _ { \mathrm { s c } } \dot { \alpha } + \mu _ { \mathrm { o f f } } ,
$$

where $\mu _ { \mathrm { o f f } } \sim \mathcal { N } ( 0 . 5 , 0 . 2 5 ^ { 2 } )$ , $\sigma _ { \mathrm { s c } } \sim \mathcal { U } ( [ 0 . 1 , 0 . 3 ] )$ , and $\dot { \alpha }$ is drawn from a Gaussian Process with a unit-variance, zero-mean Matérn- $\nu$ kernel of lengthscale 2500 and $\nu = 2 . 5$ .

Evaluation Parameters For SBC EoD, as well as the predictive MSE on synthetic test simulations, we use 100 test observations and sample 10 posterior samples for each observations and for each method. The real test data consists of one field observation (shown in Fig. 6a-b), and the posterior predictive was estimated using 1000 posterior samples.
