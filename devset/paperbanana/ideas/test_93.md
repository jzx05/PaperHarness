# 3 Method

## Figure caption (what the figure must convey)

Figure 1: An overview of FlowDAS. We introduce a stochastic interpolant-based framework for data assimilation, named FlowDAS, to estimate states $\pmb { x } _ { L : K }$ from the noisy (sparse or low-resolution) observations $\pmb { y } _ { L : K }$ . FlowDAS models the stochastic dynamics of the system with a flow-based stochastic differential equation (SDE) and incorporates the observations to improve the prediction accuracy. On the right, we show a conceptual illustration of the geometry of the process to estimate $\hat { \pmb x } _ { k + 1 }$ from $\scriptstyle { \mathbf { { \mathit { x } } } } _ { k }$ . $\mathcal { M } _ { s }$ denotes the generative manifold at interpolation step $s$ . The gradient guidance $\nabla _ { { \pmb x } _ { s } } \| { \pmb y } - { \pmb A } ( { \hat { \pmb x } } ) \| _ { 2 } ^ { 2 }$ enforces observation consistency during the generation process.

## Method section

# 3 Method

# 3.1 Stochastic Interpolants for Data Assimilation

Using stochastic interpolants as the engine of data assimilation is attractive but not a plug-and-play replacement for existing forward models: it raises three fundamental challenges that FlowDAS must overcome. Below we formulate each challenge and describe the corresponding FlowDAS solution.

Challenge I: Observation-consistent state generation Stochastic interpolants approximate the state transition $p ( \pmb { x } _ { k + 1 } \mid \pmb { x } _ { k } )$ by interpolating between the state variables $\scriptstyle { \mathbf {  { x } } } _ { k }$ and $\scriptstyle { \pmb { x } } _ { k + 1 }$ using the SDE defined in Equation (4) and Equation (6) with boundary conditions $\pmb { X } _ { 0 } , \pmb { X } _ { 1 } = \pmb { x } _ { k } , \pmb { x } _ { k + 1 }$ . Moreover, DA forward surrogate must respect the observation ${ \mathbf { } } ^ { \pmb { y } _ { k + 1 } }$ while drawing the future state $\mathbf { \boldsymbol { x } } _ { k + 1 }$ . For stochastic interpolants, this requires an observation-conditioned SDE. FlowDAS augments the original drift $b _ { s } ( X _ { s } , \bar { X } _ { 0 } )$ via Bayes’ rule (Appendix A.1):

$$
b _ { s } (  { \boldsymbol { X } } _ { s } ,  { \boldsymbol { y } } ,  { \boldsymbol { X } } _ { 0 } ) = b _ { s } (  { \boldsymbol { X } } _ { s } ,  { \boldsymbol { X } } _ { 0 } ) + \frac { \nabla \log p (  { \boldsymbol { y } } \mid  { \boldsymbol { X } } _ { s } ,  { \boldsymbol { X } } _ { 0 } ) } { \lambda _ { s } \beta _ { s } } .
$$

Challenge II: Estimating the observation-informed drift The term $\nabla \log p ( \pmb { y } \mid \pmb { X } _ { s } , \pmb { X } _ { 0 } )$ captures the observation information, however, it is intractable because the observation model only directly links $y = y _ { k + 1 }$ and ${ X } _ { 1 } ~ = ~ { \pmb x } _ { k + 1 }$ . FlowDAS produces unbiased estimate of it by Monte-Carlo marginalization, i.e., integrating with respect to $X _ { 1 }$ , which can be approximated by $J$ Monte Carlo samples X(j)1 ${ \bf X } _ { 1 } ^ { ( j ) } \sim p ( { \bf X } _ { 1 } \mid \bar { \bf X } _ { s } , \bar { \bf X } _ { 0 } )$ :

$$
\nabla \log p ( \pmb { y } \mid X _ { s } , \pmb { X } _ { 0 } ) = \frac { \nabla \mathbb { E } _ { \pmb { X } _ { 1 } \sim p ( \pmb { X } _ { 1 } \mid \pmb { X } _ { s } , \pmb { X } _ { 0 } ) } [ p ( \pmb { y } \mid \pmb { X } _ { 1 } ) ] } { \mathbb { E } _ { \pmb { X } _ { 1 } \sim p ( \pmb { X } _ { 1 } \mid \pmb { X } _ { s } , \pmb { X } _ { 0 } ) } [ p ( \pmb { y } \mid \pmb { X } _ { 1 } ) ] } \approx \sum _ { j = 1 } ^ { J } w _ { j } \nabla \log p ( \pmb { y } \mid \pmb { X } _ { 1 } ^ { ( j ) } ) ,
$$

where we apply a softmax function to the $J$ scalars $\{ \log p ( \pmb { y } \mid \pmb { X } _ { 1 } ^ { ( j ) } ) \} _ { j = 1 } ^ { J }$ to compute the sample weights $\begin{array} { r } { \boldsymbol { w _ { j } } = p ( \pmb { y } \mid \pmb { X } _ { 1 } ^ { ( j ) } ) / \sum _ { j = 1 } ^ { J } p ( \pmb { y } \mid \pmb { X } _ { 1 } ^ { ( j ) } ) } \end{array}$ . We leave detailed derivation in Appendix A.3.

Challenge III: Efficient Monte Carlo sampling Accurate sampling from $p ( { X } _ { 1 } \mid { X } _ { s } , { X } _ { 0 } )$ requires solving the SDE in Equation (4), which can be computationally intensive. FlowDAS accelerates this step with low-order stochastic integrators:

First-order Milstein method [44, p. 317]:

$$
\hat { X } _ { 1 } = X _ { s } + b _ { s } ( X _ { s } , X _ { 0 } ) ( 1 - s ) + \int _ { s } ^ { 1 } \sigma _ { \tau } \mathrm { d } W _ { \tau }
$$

and second-order stochastic Runge-Kutta method [44, p. 324]:

$$
\hat { X } _ { 1 } ^ { \prime } = X _ { s } + \frac { b _ { s } ( X _ { s } , X _ { 0 } ) + b _ { 1 } ( \hat { X } _ { 1 } , X _ { 0 } ) } { 2 } ( 1 - s ) + \int _ { s } ^ { 1 } \sigma _ { \tau } \mathrm { d } W _ { \tau } .
$$

Both approximations introduce slight numerical bias (i.e., $\mathcal { O } ( ( 1 - s ) ^ { 2 } )$ and $\mathcal { O } ( ( 1 - s ) ^ { 3 } )$ , respectively) but significantly accelerated sampling speed. Appendix C.2 further compares these approximations.

Advantages of FlowDAS. Compared with other data-driven surrogates, FlowDAS offers two key advantages.

• Observation-consistent probabilistic forecasts. Neural operators such as FNO and Transolver learn a deterministic map ${ \pmb x } _ { k } \mapsto { \pmb x } _ { k + 1 }$ ; they yield a single forecast and require a separate optimisation step to reconcile that forecast with the observation ${ \mathbf { } } ^ { \pmb { y } _ { k + 1 } }$ . FlowDAS learns the full conditional distribution $p ( \pmb { x } _ { k + 1 } \mid \pmb { x } _ { k } , \pmb { y } _ { k + 1 } )$ . It therefore generates an ensemble of forecasts that are already consistent with the incoming measurement, eliminating the need for any post-hoc update.

• Local and physics-aligned transport. FlowDAS directly learns a local bridge between adjacent states, so the diffusion process spans a short distance in state space. Training therefore remains numerically stable and provides clear physical insight into one-step dynamics. By contrast, scorebased diffusion models construct a global path from Gaussian noise to data; the network must master a far longer transformation and learn the state transition dynamics through channel correlations, which often obscures physical interpretability and can degrade accuracy.

# 3.2 Implementation Details

Training We train a user-defined neural network as the drift model $b _ { s } ( X _ { s } , X _ { 0 } )$ , which outputs the velocity given the current interpolant $X _ { s }$ and conditioned on the initial state $X _ { 0 }$ . The network architecture of the drift model may vary across tasks, for example, a Multi-Layer Perceptron (MLP) is adopted for the low-dimensional Lorenz-63 system in Section 4.1, a U-Net for high-dimensional fluid system governed by incompressible Navier-Stokes equations in Section 4.2, and a FNO for the weather forecasting task in Section 4.3. The model is optimized using collected trajectories $\pmb { x } _ { 0 : K }$ , minimizing an empirical loss between predicted and target velocities over sampled interpolation times $s \in [ 0 , 1 ]$ . The discrepancy metric (e.g., $\ell _ { 1 }$ or squared $\ell _ { 2 }$ norm, etc.) is also task-dependent.

Inference Given a trained drift model $\hat { b } _ { s } ( X _ { s } , X _ { 0 } )$ , FlowDAS performs inference in an autoregressive manner to estimate the state trajectory $\scriptstyle { \hat { \mathbf { x } } } _ { 1 : K }$ . At each time step $k$ , we begin from the known state $\scriptstyle { \hat { \mathbf { x } } } _ { k }$ and predict the next state $\hat { \pmb { x } } _ { k + 1 }$ using a discretized stochastic interpolant over a time grid $s _ { 0 } = 0 < s _ { 1 } < \cdots < s _ { N } = 1 $ . We use $N = 5 0 0$ in our experiments. We set the interpolant state $X _ { s _ { 0 } } \gets \hat { \pmb x } _ { k }$ and retrieve the next observation ${ \mathbf { } } ^ { \pmb { y } _ { k + 1 } }$ . For each interpolation step $s _ { n }$ , we simulate a forward transition using the learned drift and noise. To enforce observation consistency, we generate $J$ int samples . A softmax $\hat { X } _ { 1 } ^ { ( j ) }$ , and compute their likelihoods under the these values gives importance weights rement model, i.e.,. We then apply a $\lVert \pmb { y } - \pmb { \mathcal { A } } ( \hat { \pmb { X } } _ { 1 } ^ { ( j ) } ) \rVert _ { 2 } ^ { 2 }$ $\{ w _ { 1 : J } \}$ correction to the interpolant using a weighted gradient $\begin{array} { r l } {  { - \zeta _ { n } \nabla _ { \mathbf { X } _ { s _ { n } } } \sum _ { j = 1 } ^ { J } w _ { j } \| \pmb { y } - \pmb { \mathcal { A } } ( \hat { \mathbf { X } } _ { 1 } ^ { ( j ) } ) \| _ { 2 } ^ { 2 } } } \end{array}$ , where $\zeta _ { n }$ denotes the step size. After reaching $s = 1$ , we set $\hat { \pmb { x } } _ { k + 1 }  \pmb { X } _ { s _ { N } }$ and proceed to the next time step. Repeating this procedure over all $K$ yields the full trajectory.

Conditioning While the original stochastic interpolants framework which only models the $p ( \pmb { x } _ { k + 1 } \ |$ ${ \bf { \mathit { x } } } _ { k } )$ , we take in a sequence of previous states to achieve the transition from $p ( \pmb { x } _ { k } \mid \pmb { x } _ { k - 1 } . . . \pmb { x } _ { k - l } )$ to $p ( \pmb { x } _ { k + 1 } \mid \pmb { x } _ { k } , \pmb { x } _ { k - 1 } . . . \pmb { x } _ { k - l } )$ inspired by [45–48], thus achieving probabilistic prediction conditioned on several previous states. This straightforward extension allows FlowDAS to handle non-Markovian dynamics and empirically leads to markedly improved performance on weather-forecasting task (Section 4.3).

# C.2 Posterior Estimation Methods

We also evaluate the impact of different methods for posterior estimation: as defined in Equations (9) and (10). The results are presented in Table S.7, where “1st-order” and “2nd-order” refer to 1storder Milstein method and 2nd-order stochastic Runge-Kutta method, respectively. “No correction” indicates forecasting purely based on the model without incorporating observation information. The results show that both 1st-order and 2nd-order estimations provide reasonable accuracy. However, the 2nd-order estimation consistently delivers better performance. This suggests that employing more accurate estimations of $p \left( { { X } _ { 1 } } | { { X } _ { s } } , { { X } _ { 0 } } \right)$ can effectively enhance model performance. Beyond the 2nd-order method, higher-order approaches like the Runge-Kutta 4th-order (RK4) method could further improve accuracy. However, these methods come with increased computational cost: 2ndorder estimation requires two neural network evaluations per step compared to one for 1st-order estimation, while RK4 requires four evaluations per step. In our experiments, we find that the 2nd-order estimation strikes a good balance between performance and efficiency, making it a practical choice. Further exploration of higher-order methods will be left for future research.

Table S.7: Effect of posterior estimation. The RMSE of vorticity estimate from FlowDAS is evaluated on the incompressible Navier-Stokes task using different posterior estimation methods as defined in Equations (9) and (10), and forecasting without observations (i.e., no correction). For the super-resolution tasks $1 6 ^ { 2 }  1 2 8 ^ { 2 }$ and $3 2 ^ { 2 }  1 \bar { 2 } 8 ^ { 2 }$ , both posterior estimation methods significantly outperform forecasting without observations. Among them, the 2nd-order method achieves the lowest RMSE.

# C.3 Particle Collapse and Robustness of Likelihood-based Sampling

The likelihood-based sampling in Equation (8) can, in principle, suffer from particle collapse, which is a well-known issue in high-dimensional importance sampling where a few weights dominate the normalization sum, leading to an effective sample size close to one. We provide further analysis and our mitigation strategy below.

Observed behavior. During the stochastic interpolation process, we observed that the likelihood score $\| \pmb { y } - \pmb { \mathcal { A } } \pmb { x } _ { s } \| _ { 2 } ^ { 2 }$ typically decreases as the sampling proceeds, but in some cases starts to increase sharply near the end of the trajectory (typically within the final 30 to 50 steps). This abnormal increase coincides with the particle weights $w _ { j }$ becoming heavily concentrated on a single particle $\hat { X } _ { 1 } ^ { ( j ) }$ , indicating a collapse of the Monte Carlo estimator.

Empirically, we observed two distinct regimes:

• When the likelihood term decreases as expected, the weights remain balanced across particles, ensuring stable estimation.   
• When the likelihood begins to rise unexpectedly, one or two particles dominate the weights (approaching $100 \%$ ), leading to collapse and potential divergence.

Mitigation strategies. To prevent collapse, we employ a two-step remedy:

• Resampling: When abnormally concentrated weights are detected, we immediately perform resampling to regenerate a balanced particle set. This is a standard correction technique in sequential importance sampling.

• Alternative sampling strategy: If resampling does not stabilize the process, we switch to the alternative sampling strategy detailed in Appendix C.1. Although this approach may yield slightly less precise estimates, it significantly enhances robustness and prevents divergence in high-dimensional settings.

# C.4 Alternative Likelihood Score Approximation

In the main formulation, the likelihood score term $\nabla \log p ( \pmb { y } \ | \ X _ { 0 } , X _ { s } )$ is estimated via Monte Carlo sampling over particles $\{ X _ { 1 } ^ { ( j ) } \} _ { j = 1 } ^ { K }$ , which provides an unbiased approximation at the cost of potential particle collapse in high-dimensional settings. An alternative approach is to adopt a DPS-type approximation [42]:

$$
\nabla \log p ( \pmb { y } \mid \pmb { X } _ { 0 } , \pmb { X } _ { s } ) \approx \nabla \log p ( \pmb { y } \mid \hat { \pmb { X } } _ { 1 } ) , \quad \mathrm { w h e r e ~ } \hat { \pmb { X } } _ { 1 } : = \mathbb { E } [ \pmb { X } _ { 1 } \mid \pmb { X } _ { 0 } , \pmb { X } _ { s } ] .
$$

This estimator replaces the Monte Carlo sampling with the conditional expectation $\hat { X } _ { 1 }$ , thereby avoiding weight collapse but introducing a bias bounded by Jensen’s inequality.

To assess the effect of this approximation, we directly substituted the DPS-type term into Equation (8) of the main paper and re-ran the weather forecasting experiment. The quantitative comparison is summarized in Table S.8.

The DPS estimate can mitigate collapse and sometimes improve numerical stability. However, the denominator in Equation (S.34) (see derivation below) can approach zero when $s \to 0$ , causing the optimization to become unstable. To prevent this, we select a cutoff value $s _ { c }$ and apply the DPS-type update only for $s > s _ { c }$ . In the weather forecasting experiment, we set $s _ { c } = 0 . 0 4$ via grid search. This parameter may vary across datasets and is problem dependent, with no closed-form theoretical criterion for selection. Further tuning of parameters $( \alpha _ { s } , \beta _ { s } , \sigma _ { s } )$ could improve the method, which we leave for future work.

Table S.8: Comparison of likelihood approximations on the weather forecasting task. While the DPS approximation slightly improves RMSE, it introduces theoretical bias due to Jensen’s gap and requires additional stabilization.   
Overall, FlowDAS-DPS provides a biased yet more stable alternative that complements our main FlowDAS formulation and demonstrates the flexibility of the framework.

Short derivation of FlowDAS-DPS. To derive the DPS-type approximation, we notice that

$$
\begin{array} { r } { \pmb { b } _ { s } ( \pmb { X } _ { s } , \pmb { X } _ { 0 } ) = \dot { \alpha } _ { s } \pmb { X } _ { 0 } + \dot { \beta } _ { s } \mathbb { E } [ \pmb { X } _ { 1 } \mid \pmb { X } _ { 0 } , \pmb { X } _ { s } ] + \sqrt { s } \dot { \sigma } _ { s } \mathbb { E } [ z \mid \pmb { X } _ { 0 } , \pmb { X } _ { s } ] , } \end{array}
$$

Besides,

$$
\begin{array} { r } { \pmb { X _ { s } } = \alpha _ { s } \pmb { X _ { 0 } } + \beta _ { s } \mathbb { E } [ \pmb { X _ { 1 } } \mid \pmb { X _ { 0 } } , \pmb { X _ { s } } ] + \sqrt { s } \sigma _ { s } \mathbb { E } [ z \mid \pmb { X _ { 0 } } , \pmb { X _ { s } } ] . } \end{array}
$$

By combining the above two equations, we obtain

$$
\operatorname { \mathbb { E } } [ X _ { 1 } \mid X _ { 0 } , X _ { s } ] = { \frac { \sigma _ { s } b _ { s } ( X _ { s } , { \pmb X } _ { 0 } ) - { \dot { \sigma } } _ { s } { \pmb X } _ { s } - ( \sigma _ { s } { \dot { \alpha } } _ { s } - \alpha _ { s } { \dot { \sigma } } _ { s } ) { \pmb X } _ { 0 } } { \sigma _ { s } { \dot { \beta } } _ { s } - \beta _ { s } { \dot { \sigma } } _ { s } } } ,
$$

# C.5 Ablation on Conditioning Horizon

To study the effect of the conditioning horizon, we perform an ablation by varying the number of observed past states used during inference. We evaluate performance using the Continuous Ranked Probability Score (CRPS), a proper scoring rule that jointly measures accuracy and uncertainty calibration of probabilistic forecasts—the lower the CRPS, the better the performance.

Table S.9: Effect of conditioning horizon. Longer conditioning horizons consistently improve CRPS, indicating better probabilistic forecasting performance.   
The results clearly show that incorporating a longer conditioning horizon leads to consistent improvements in forecast accuracy and uncertainty estimation. In the Navier–Stokes task, extending the horizon from 1 to 10 steps yields approximately a $30 \%$ reduction in CRPS, highlighting the benefit of temporal context in capturing complex dynamics. Similarly, in the SEVIR precipitation forecasting task, conditioning on six previous frames achieves the best predictive accuracy. These findings confirm that longer temporal conditioning enables FlowDAS to leverage sequential dependencies more effectively, which is crucial for accurate data assimilation in high-dimensional and nonlinear dynamical systems.

Table S.10: Comparison of model size, total training time, and inference time on the weather forecasting task using a single A100 GPU.

Table S.11: Accuracy–speed trade-off for stochastic integrators. The hybrid “2nd order $\times 4 0 0 +$ Flo $\mathrm { ~ w ~ } \times 1 0 0 ^ { 3 }$ improves RMSE only slightly (absolute gain 0.0007) but increases computation time by $\sim 7 \times$ and peak memory by $\sim 1 8 \times$ compared with the second–order integrator.

# C.6 Runtime and Parameter Comparison

We report the model sizes, total training times, and inference costs for the SEVIR weather forecasting task using a single NVIDIA A100 GPU in Table S.10. FlowDAS achieves the shortest training time among all baselines, converging roughly twice as fast as PDEDiff and nearly four times faster than Transolver, despite having a comparable model size.

The iterative correction mechanism in FlowDAS introduces a modest increase in inference time compared to purely feedforward models. However, this process is essential for producing observationconsistent predictions and stabilizing long-horizon forecasts. Importantly, FlowDAS exhibits strong training efficiency, reaching convergence significantly faster than other baselines.

# C.7 Bias–efficiency trade-offs of stochastic integrators

Our stochastic integrators in Equations (9) and (10) approximate the observation–conditioned $\hat { X } _ { 1 }$ and therefore introduce discretization bias. We quantify the accuracy–speed trade-off on the weather forecasting task by comparing three settings: a first–order integrator, a second–order integrator, and a hybrid method that follows the second–order scheme for the first 400 steps and then computes the full stochastic–interpolant path to the endpoint $X _ { 1 }$ for the last 100 steps (“2nd order $\times 4 0 0 + \mathrm { F l o w }$ $\times ~ 1 0 0 ^ { \cdot } )$ . The hybrid reduces bias but is much more costly.

We also considered a full-path variant $( ^ { 6 4 } \mathrm { F l o w } \times 5 0 0 ^ { 3 } )$ that computes $X _ { 1 }$ exactly at every step by rolling out the leftward stochastic interpolant. This requires $5 0 0 + { \overset { \cdot } { ( } } 5 0 0 + 4 9 9 + \cdot \cdot \cdot + 1 ) \approx 2 . 5 \times 1 0 ^ { 5 }$ forward passes and retaining the entire computation graph to backpropagate $\log p ( \pmb { y } \mid \pmb { X } _ { 1 } )$ , which leads to out-of-memory failures even on A100 GPUs. In contrast, the first– and second–order schemes provide stable inference with much lower cost while maintaining competitive accuracy.

These results shown in Table S.11 support our choice: conditioning on observations at each interpolation step delivers most of the DA benefit, whereas reducing the small integrator bias further yields only marginal accuracy gains at a very high computational and memory cost. We include this analysis and the table above in the appendix for clarity.
