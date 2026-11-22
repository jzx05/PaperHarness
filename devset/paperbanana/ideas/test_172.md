# 4 OPHR: A Two-Phase Multi-Agent Framework for Volatility Trading

## Figure caption (what the figure must convey)

Figure 2: The overview of OPHR. The upper section depicts the trading environment containing market features, portfolio status, and Greeks measurements: both market and portfolio will affect the Greeks. The lower section shows the two-phase training process: In Phase I, a sub-optimal Oracle policy distills market knowledge to initialize the OP-Agent. In Phase II, the OP-Agent is trained alternatively with the HR-Agent, who selects a proper Hedger based on Greeks and market features.

## Method section

# 4 OPHR: A Two-Phase Multi-Agent Framework for Volatility Trading

In this section, we demonstrate our OPHR framework as shown in Figure 2 to solve the volatility trading problem. We first introduce the training of the option part, consisting of an OP-Agent, which involves an n-step TD error update. Then we introduce the hedging part, which consists of a set of Hedgers with different risk preferences and an HR-Agent selecting the optimal Hedger based on positions and market conditions. To make the two parts work coordinately with each other, we design a joint training method, which first initializes the OP-Agent with a sub-optimal Oracle policy, then trains the HR-Agent and the OP-Agent alternatively.

# 4.1 OP-Agent Optimization

OP-Agent is responsible for determining the holdings of options at each time step. Its primary objective is to adjust the overall payoff structure of the portfolio as a function of the price of the underlying asset, according to current market conditions, enabling the agent to systematically capture profits from price fluctuations of the underlying asset.

n-step TD Learning. In options trading, portfolio returns are typically realized over time, as long Gamma strategies rely on large price movements, and short Gamma strategies accumulate theta over time. In addition, frequent hedging incurs transaction costs, introducing noise into short-term rewards. These issues render the reward signal both delayed and noisy, limiting the effectiveness of one-step TD updates to capture the true value of positioning decisions. To address this, we adopt n-step TD learning, which incorporates a sequence of future rewards and a bootstrapped value estimation, enabling the agent to better estimate the long-term value of current positioning decisions.

$$
\mathcal { L } ( \theta ) = \mathbb { E } \left[ \left( \sum _ { k = 0 } ^ { n - 1 } \gamma ^ { k } r _ { j } ^ { ( k ) } + \gamma ^ { n } Q _ { \theta ^ { \prime } } ( s _ { j } ^ { ( n ) } , \mathrm { a r g } \operatorname* { m a x } _ { a } Q _ { \theta } ( s _ { j } ^ { ( n ) } , a ) ) - Q _ { \theta } ( s _ { j } , a _ { j } ) \right) ^ { 2 } \right]
$$

The algorithm for online learning is presented in Algorithm 1.

# Algorithm 1: OP-Agent Online Training via $n ^ { \mathrm { o p } }$ -step TD Error

# 4.2 HR-Agent Optimization with DT-Hedger Baseline

Baseline Hedger. As we mentioned in Section 2.2, DDH plays a vital role in volatility trading, which manages risk and realizes profit by adjusting the underlying position. The Delta threshold hedging strategy is a commonly used rule-based method that monitors the Delta exposure of the current portfolio and trades the hedging instruments to make the Delta exposure 0 when the Delta exposure exceeds the threshold. In this work, the Baseline Hedger $\hat { \pi } ^ { \mathrm { h e d g e r } }$ is used to compute the reward for the HR-Agent and in other baseline experiments.

Deep Hedgers. A key drawback of the Baseline Hedger is that it only considers the snapshot of $\Delta$ exposure. However, all Greeks $( \Delta , \Gamma , \Theta$ and Vega) are functions of time $t$ and IV $\sigma$ and the underlying price $S _ { t }$ , which change dynamically as time passes and the market evolves. Therefore, DRL-based methods have been applied to train better so-called Deep Hedgers to optimize the longterm performance. Murray et al. [2022] provides an actor-critic alternative to train a set of Deep Hedgers $\{ \pi _ { ( i ) } ^ { \mathrm { h e d g e r } } \} _ { i = 1 } ^ { K }$ with different risk aversions on simulated data.

Hedger-Routing Agent. However, as illustrated in Figure 1, it is important to consider the market condition when making the hedging decisions, but the Hedgers do not take the market conditions into account, and it is difficult to incorporate the real-world market data into the training protocol of Deep Hedgers by simulation. To further optimize the hedging behavior, we employ the HRAgent to select Deep Hedgers. The HR-Agent chooses an optimal Deep Hedger πhedger(ahrt ) based on the portfolio and market conditions at every $n ^ { \mathrm { { h r } } }$ step. We execute the selected Deep Hedger $\pi _ { ( a _ { t } ^ { \mathrm { h r } } ) } ^ { \bullet \bullet }$ r in Env and the Baseline Hedger $\hat { \pi } ^ { \mathrm { h e d g e r } }$ in a twin environment, $\widehat { E n v }$ duplicated from $E n v$ , for $n ^ { \mathrm { { h r } } }$ steps. Then the reward for $a _ { t } ^ { \mathrm { h r } }$ is computed as the difference of net values in the two environments:

$r _ { t + n ^ { \mathrm { h r } } } ^ { \mathrm { h r } } = V _ { t + n ^ { \mathrm { h r } } } - \hat { V } _ { t + n ^ { \mathrm { h r } } } .$ . This relative reward design helps the training of the HR-Agent. The training algorithm of the HR-Agent is demonstrated in Algorithm 2.

# Algorithm 2: HR-Agent Online Training via 1-step TD Error

1: Initialize Env and $\widehat { E n v }$   
2: for $t \in \mathrm { R a n g e } ( 0 , T , n ^ { \mathrm { h r } } )$ do   
3: With probability $\epsilon$ , choose a random action, otherwise $a _ { t } ^ { \mathrm { h r } } = \arg \operatorname* { m a x } _ { a } Q _ { \psi } ( s _ { t } ^ { \mathrm { h r } } , a ^ { \mathrm { h r } } )$   
4: for $t \in { \mathrm { R a n g e } } ( 0 , n ^ { \mathrm { p h r } } , 1 )$ do   
5: Get OP Action $a _ { t } ^ { \mathrm { o p } } = \pi ^ { \mathrm { o p } } ( s _ { t } ^ { \mathrm { o p } } )$   
6: Use selected Hedger $\pi _ { ( a _ { t } ^ { \mathrm { h r } } ) } ^ { \mathrm { n e a g e r } }$ in $E n v$ , and baseline Hedger $\hat { \pi } ^ { \mathrm { h e d g e r } }$ in $\widehat { E n v }$   
7: Execute actions and get the next State sopt+1   
8: Get $r _ { t + n ^ { \mathrm { h r } } } ^ { \mathrm { h r } }$ , store $( s _ { t } ^ { \mathrm { h r } } , a _ { t } ^ { \mathrm { h r } } , r _ { t + n ^ { \mathrm { h r } } } ^ { \mathrm { h r } } , s _ { t + n ^ { \mathrm { h r } } } ^ { \mathrm { h r } } )$ in ${ \mathcal { R } } ^ { \mathrm { { o p } } }$ , and synchronize $\widehat { E n v }$ with $E n v$   
9: Sample batch from ${ \mathcal { R } } ^ { \mathrm { { o p } } }$ and perform DQN update $\psi$ with Eq. (5), soft update $\psi ^ { \prime }$   
10: return $Q _ { \psi }$

# 4.3 OPHR Training

Phase 1: Offline Initialization. Long trajectories in n-step TD increase the variance of target returns, often leading to unstable training and slow convergence. So we employ a sub-optimal Oracle policy to generate initial experience for guidance in the initialization phase. The Oracle OP policy ${ \overline { { \pi } } } _ { \mathrm { O r a c l e } } ^ { \mathrm { o p } }$ generates long/short signals by comparing the future RV and current IV and employs the Baseline Hedger $\hat { \pi } ^ { \mathrm { h e d g e r } }$ to make hedging decisions. Specifically, if the future $\begin{array} { r } { \mathbf { R } \mathbf { V } \geq \sigma ( 1 + \beta ) } \end{array}$ places a long position, if the future $\begin{array} { r } { \mathbf { R } \mathbf { V } \le \sigma ( 1 - \beta ) } \end{array}$ places a short position; otherwise, place a neutral position. While inherently sub-optimal, its action aligns with desirable and profitable trading behaviors, significantly reducing the exploration burden, accelerating convergence.

Phase 2: Iterative Online Training. To further improve the trading performance, we alternatively train the HR-Agent and OP-Agent. The necessities of iterative training lie in 2 folds. i) From the MARL perspective: iterative training can reduce complexity, improve stability and convergence. ii) From the option trading perspective: the OP-Agent can take more aggressive positions if the hedging policy is more sophisticated, and the HR-Agent also needs to learn how to handle these more aggressive positions. The detailed implementation is presented in Algorithm 3 in Appendix B.3.
