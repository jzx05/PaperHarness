# 3 Methods

## Figure caption (what the figure must convey)

Figure 1: PID-controlled systems eliminate errors $\left( e _ { t } \right)$ at steady-state through the integral term while dampening overshoot via the derivative term. In the Langevin sampling context, we reinterpret PID’s value: vanilla Langevin samples can be trapped at non-optimal equilibrium points with zero gradients, requiring noise $\xi _ { t }$ and additional iterations to escape (dashed lines). The integral term provides a momentum-like effect that helps samples quickly escape these suboptimal points, though it introduces overshoot. The derivative term adds awareness of real-time tendencies, accelerating descent while reducing overshoot. Together, these mechanisms enhance both sampling speed and quality.

## Method section

# 3 Methods

To accelerate Langevin sampling, we reinterpret the method through the theoretical lens of feedback control. By leveraging fundamental principles from the field of feedback control, we then propose an innovative approach that integrates the Proportional-Integral-Derivative (PID) controller with Langevin sampling. Finally, building upon this framework, we validate the effectiveness of our method through toy experiments, analyze its performance characteristics, and formulate a comprehensive algorithmic framework.

# 3.1 Controlling Langevin Sampling

While LD serves as a crucial sampling method in generative modeling, it faces significant practical challenges. Firstly, standard LD suffers from slow convergence due to its random-walk behavior, requiring numerous iterations to reach the target distribution. Secondly, in multimodal distributions, sampling points rely heavily on stochastic noise to either overcome energy barriers between local minima or escape positions at unstable equilibrium points—critical locations with near-zero gradients between potential wells. Finally, its lack of dynamic response to gradient changes leads to unstable sampling across varying potential landscapes. Fundamentally, these limitations stem from the equilibrium-based nature of standard Langevin dynamics, which is ill-suited for the evolving dynamics of complex systems [22].

From a physical perspective, Langevin dynamics can be interpreted as a particle moving through a potential field $\bar { - U _ { \theta } ( x ) }$ while subject to thermal fluctuations. The standard discrete LD update corresponds to the continuous-time stochastic differential equation: $\begin{array} { r } { \frac { \mathrm { d } x } { \mathrm { d } t } = \nabla _ { x } U _ { \theta } ( x ) + \sqrt { 2 } \xi ( t ) } \end{array}$ . In this physical system, the gradient $\nabla _ { x } U _ { \theta } ( x )$ can be seen as the basic feedback control signal driving the particle toward high-probability regions. However, this simple feedback mechanism proves insufficient for complex high-dimensional landscapes. Drawing inspiration from control theory[2], we can enhance this physical system with a more sophisticated control force that utilizes not only the current gradient but also its gradient history (accumulated record of past gradient values, representing the integral of gradient trajectory over time) and gradient tendency (temporal derivative of the gradient, capturing the direction and rate of gradient change):

$$
\frac { \mathrm { d } x } { \mathrm { d } t } = u _ { \mathrm { c o n t r o l } } ( \nabla _ { x } U _ { \theta } ( x ) , \mathrm { G r a d i e n t H i s t o r y , G r a d i e n t T e n d e n c y } ) + \sqrt { 2 } \xi ( t )
$$

This enhanced control approach directly addresses the key challenges of Langevin dynamics through the following mechanisms:

• For sampling efficiency: Accumulated gradient history creates a momentum-like effect, providing a persistent directional force that reduces random walk behavior and accelerates convergence. Meanwhile, gradient tendency information allows the system to adapt its movement strength based on local landscape properties, accelerating movement towards directions where gradients consistently increase, thereby further improving efficiency. • For energy barrier and unstable equilibria: The accumulated gradient history forms an inertial force that helps particles traverse energy barriers and unstable equilibria between modes. This substantially reduces reliance on random noise for mode exploration and enables more systematic discovery of all significant modes in a multimodal distribution[2]. • For dynamic response: Gradient tendency information captures the rate of change in the potential landscape, allowing the system to stabilize its behavior in different regions dynamically. When the gradient changes abruptly, this term provides damping effects that reduce unnecessary overshoot [1].

The Proportional-Integral-Derivative (PID) controller offers an ideal framework for implementing this enhanced control approach. With the gradient $\nabla _ { x } U _ { \theta } ( x )$ as the error signal, each component serves a distinct purpose: the proportional term provides basic gradient guidance, the integral term accumulates gradient history to create persistent acceleration and barrier-penetration capabilities, and the derivative term captures gradient change rates to enable adaptive response to different landscape regions [1]. Based on this framework, we propose integrating a PID controller into Langevin dynamics:

$$
x _ { t + 1 } = x _ { t } + \epsilon \left( k _ { p } \nabla _ { x } U _ { \theta } ( x _ { t } ) + \frac { k _ { i } } { t } \sum _ { s = 0 } ^ { t } \nabla _ { x } U _ { \theta } ( x _ { s } ) + k _ { d } ( \nabla _ { x } U _ { \theta } ( x _ { t } ) - \nabla _ { x } U _ { \theta } ( x _ { t - 1 } ) ) \right) + \sqrt { 2 \epsilon } \xi _ { t } ,
$$

where $k _ { p } , k _ { i }$ , and $k _ { d }$ are the proportional, integral, and derivative coefficients, respectively. Empirically, to prevent the integral term from dominating the sampling process over time, we apply a $\textstyle { \frac { 1 } { t } }$ normalization factor. This balances the magnitudes of $\check { \mathrm { P } } , \mathrm { I } .$ , and $\mathrm { D }$ terms, maintaining system stability while ensuring similar influence across all components by default.

To demonstrate the effectiveness of our proposed PID-controlled Langevin dynamics, we conducted toy experiments (details in Appendix C.1) on a twodimensional Gaussian mixture distribution. Specifically, we used NCSN [33] to learn the distribution $\begin{array} { r l } { p _ { \mathrm { d a t a } } } & { { } = } \end{array}$ $\begin{array} { r } { \frac { 1 } { 5 } \mathcal { N } ( ( - 5 , - 5 ) , I ) + \frac { 4 } { 5 } \mathcal { N } ( ( 5 , 5 ) , I ) } \end{array}$ and compare our sampling method against the vanilla ALD. As Fig 2 shows, our method generates samples that more accurately match the actual distribution, evidenced by lower KL divergence. It also confirms that both integral and derivative terms accelerate convergence and enable the sampling to achieve a lower KL divergence after convergence.

Figure 2: KL divergence along sample steps using vanilla LD(baseline), LD with integral $\operatorname { t e r m } ( + \operatorname { I } )$ , LD with derivative term $( + \mathrm { D } )$ and the complete PID controlled $\mathrm { L D } ( + \mathrm { I } \& \mathrm { D } )$ . We use $k _ { p } = 1 , k _ { i } =$ $0 . 1 , k _ { d } = 6$ .

# 3.2 Method Analysis

Analysis of parameter effect. To quantitatively assess the effects of the newly added terms (integral, derivative) on sampling efficacy, we extended our analysis using the toy experiment from Section 3.1. We set $k _ { p } = 1$ to correspond with standard Langevin dynamics, while examining how varying values $k _ { i }$ and $k _ { d }$ influence distributional convergence measured by the KL divergence.

Figure 3: KL divergence during sampling with different parameter configurations.

As illustrated in Fig. 3a, within a specific range $( k _ { i } \in \{ 0 , 0 . 1 , 0 . 2 \} )$ , introducing progressively increasing integral control terms facilitates faster convergence of the KL divergence while reaching lower terminal values, suggesting that the integral term effectively assists sampling points in traversing energy barriers and unstable equilibria, thereby enhancing sampling quality. However, when $k _ { i }$ reaches 0.3, we observe a rebound phenomenon in the KL divergence, indicating failure to converge to the stationary distribution.

To address this limitation, we implement a time-dependent decay coefficient for the integral term: $k _ { i } ( t ) = \gamma ^ { t } \cdot k _ { i }$ , where $t$ denotes the sampling step and $\gamma < 1$ represents the decay rate. This mechanism stands as a principled implementation of continuous gain scheduling [19], a classic control strategy well-suited for the time-varying nature of Langevin sampling. The process requires conflicting gains: a high integral gain is beneficial in the early exploration phase to build momentum and traverse energy barriers, but becomes detrimental in the late convergence phase, causing the instability seen in Fig. 3a.

(a) Effect of $k _ { i }$ and $k _ { d }$ on bias. Adding $I$ term (left) (b) Effect of $k _ { i }$ and $k _ { d }$ on oscillation. Adding $D$ term excels in mitigating bias. (right) excels in reducing oscillation.   
Figure 4: Effect validation on $I$ term and $D$ term. The result for each hyperparameter setting is averaged over 100 independent runs with different random seeds.

Our exponential decay acts as an effective gain schedule, smoothly transitioning the controller’s behavior from aggressive exploration to stable convergence by ensuring the integral term’s influence diminishes as equilibrium is approached. Critically, this design guarantees that the sampling dynamics asymptotically reduce to standard Langevin dynamics $( k _ { i } ( t ) \to 0 )$ , thus ensuring theoretical convergence. As confirmed by results for $k _ { i } = 0 . 3$ and $\gamma = 0 . 9$ in Fig. 3b, this principled approach preserves the initial acceleration while resolving the instability. Further validation on Computer Vision tasks is provided in Appendix D.3.

From Fig. 3c, we observe that introducing a larger D term facilitates faster convergence of the KL divergence to lower values without exhibiting the rebound phenomenon. This indicates that the D term effectively helps sampling points navigate around distribution barriers, enabling them to converge more rapidly to lower points in the energy landscape representing the distribution within a finite number of steps, thereby enhancing sampling efficiency.

Analysis of control-theoretic effect. To empirically validate the control-theoretic effect [1] of the integral term on mitigating bias and the derivative term on reducing oscillation, we conducted further experiments (description of settings and metrics can be found in Appendix D.1 and Appendix D.2). For the bias-mitigating effect, we manually add a constant perturbation to the gradient and run annealed Langevin dynamics sampling. From Fig 4a, we observe that increasing $k _ { i }$ helps to decrease $d _ { 1 }$ and $d _ { 2 }$ , a measure of the final bias of cluster centers, while increasing $k _ { d }$ yields the opposite effect, which demonstrates it is the integral term that makes the sampling algorithm robust to gradient bias. For oscillation-reducing effect, we run the toy experiments with different $k _ { i }$ and $k _ { d }$ again, and record the summed Eucledian distance to the final cluster centers, $d _ { \mathrm { s u m } } ^ { ( 1 ) }$ and $d _ { \mathrm { s u m } } ^ { ( 2 ) }$ , as a measure of oscillation. From Fig 4b, we observe that $d _ { \mathrm { s u m } } ^ { ( 1 ) }$ and $d _ { \mathrm { s u m } } ^ { ( 2 ) }$ decrease as $k _ { d }$ m sumincreases, while they do not show a comparable decreasing trend as we increase $k _ { i }$ . The result echoes the PID control theoretic insight that the derivative term has the advantage of reducing the oscillation in the sampling process.

Analysis of convergence guarantee. To provide theoretical justification for the stabilizing effect of the derivative term, we analyze its impact on convergence under the standard assumption of local strong convexity—a tractable setting for studying behavior near a potential minimum. We formally establish that the D-term preserves the convergence guarantees of standard Langevin dynamics, confirming it acts as a proper stabilizing component without disrupting the sampling process:

Proposition 1 (Stability of Langevin Dynamics with Derivative Term). Consider the discrete-time modified Langevin dynamics:

$$
x _ { t + 1 } = x _ { t } + \epsilon \left( \nabla _ { x } U _ { \theta } ( x _ { t } ) + k _ { d } ( \nabla _ { x } U _ { \theta } ( x _ { t } ) - \nabla _ { x } U _ { \theta } ( x _ { t - 1 } ) ) \right) + \sqrt { 2 \epsilon } \xi _ { t } ,
$$

where $- U _ { \theta } ( x )$ is $m$ -strongly convex $( \nabla ^ { 2 } U _ { \theta } ( x ) \le - m I )$ , $\xi _ { t } \sim \mathcal { N } ( 0 , I )$ , and $\epsilon , k _ { d } > 0$ . In the deterministic case $\xi _ { t } \equiv 0$ ), the system is asymptotically stable at $x ^ { * }$ (where $\nabla U _ { \theta } ( x ^ { * } ) = 0 ,$ ) if

$$
\epsilon < \frac { 1 } { ( 1 + 2 k _ { d } ) m } .
$$

Require: Score function $\nabla _ { x } U _ { \theta } ( x ) = \nabla _ { x } \log p _ { \theta } ( x ) = \nabla _ { x } ( - f _ { \theta } ( x ) )$ , number of steps $T$ , step size ϵ, control   
parameters $k _ { p }$ , $k _ { i }$ , $k _ { d }$ , decay rate $\gamma < 1$ , initial point $x _ { 0 }$   
1: Initialize integral term $I _ { 0 } = \mathbf { 0 }$   
2: Compute initial score $s _ { 0 } = \nabla _ { x } U _ { \theta } ( x _ { 0 } )$   
3: for $t = 0$ to $T - 1$ do   
4: $s _ { t } = \nabla _ { x } U _ { \theta } ( x _ { t } )$   
5: $P _ { t } = s _ { t }$ {Proportional term}   
6: $\begin{array} { r } { I _ { t } = \frac { 1 } { t + 1 } \cdot ( \bar { I _ { t - 1 } } \cdot t + s _ { t } ) } \end{array}$ {Integral term}   
7: $D _ { t } = \left( s _ { t } - s _ { t - 1 } \right)$ {Derivative term}   
8: $u _ { t } = k _ { p } P _ { t } + k _ { i } I _ { t } + k _ { d } D _ { t }$ {Compute control signal}   
9: $x _ { t + 1 } = x _ { t } + \epsilon \cdot u _ { t } + \sqrt { 2 \epsilon } \cdot \xi _ { t }$ , where $\xi _ { t } \sim \mathcal { N } ( 0 , I )$ {Update state}   
10: $k _ { i } = k _ { i } \cdot \gamma$   
11: end for   
12: return $\hat { x } = x _ { T }$

Then with the random noise $( \xi _ { t } ~ \neq ~ 0 ,$ ), the system admits a unique stationary distribution, i.e.   
$x _ { \infty } \sim \pi ^ { * }$ .

The proof is provided in Appendix B. This proposition establishes that under appropriate step size and $k _ { d }$ constraints, our modified Langevin dynamics preserves the fundamental convergence property. Specifically, in locally strongly convex energy landscapes, convergence to the stationary distribution is ensured with properly calibrated parameters.

# 3.3 The Proposed Algorithm

Based on our empirical findings and theoretical analyses, we propose PIDLD (Proportional-IntegralDerivative Langevin Dynamics, Algorithm 1), a novel sampling algorithm that effectively combines the strengths of PID control theory with Langevin dynamics. This approach aims to address the limitations of traditional Langevin-based samplers, particularly in efficiently navigating complex energy landscapes characterized by multiple modes and energy barriers.

An application of PIDLD’s training-free, modular design is its seamless integration with annealed Langevin Dynamics (ALD) [33]. This integration preserves ALD’s beneficial annealing structure while enhancing efficiency at each noise level. The implementation is straightforward: the PIDLD controller replaces the vanilla Langevin steps within each noise level $\sigma _ { i }$ . Crucially, to maintain a smooth trajectory across noise scales, the final accumulated $I _ { t }$ and gradient $( \nabla _ { x } U _ { \theta } ( x _ { t } )$ for the derivative term) from the previous scale are carried over as the initial state for the next scale $\sigma _ { i - 1 }$ This ensures that historical information is leveraged continuously throughout the sampling process.
