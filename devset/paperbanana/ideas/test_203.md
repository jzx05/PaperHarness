# 4 Z-Score Guided Early Stopping For Beam Search

## Figure caption (what the figure must convey)

Figure 1: Illustration of our proposed method: Z-Score Guided Early Stopping for Beam Search (ZGES). The locally normalized z-score—which is calculated cumulatively based on the scores of all preceding and the current step—at the stopping point falls below $\lambda$ (due to step degradation), triggering early termination. The LLM policy then directly generates the remaining trajectory and final answer from the preceding step (i.e., the peak).

## Method section

# 4 Z-Score Guided Early Stopping For Beam Search

We address $\mathbf { Q } \mathbf { \Lambda } ^ { 2 }$ as follows. Section 4.1 establishes the consistency of z-scores between PRM Reward and Step Quality, forming the basis of our method. Section 4.2 introduces our heuristic method ZGES, and Section 4.3 reports experimental results demonstrating its effectiveness.

Figure 3: Residual Analysis: Linear fitting of mean PRM reward and step quality for candidates at each step under the same beam search settings, with MAE mean calculation.

# 4.1 Consistency of Z-Scores between PRM Reward and Step Quality

As established in Section 3, step quality degradation is a primary factor limiting the effectiveness of beam search in Long CoT reasoning tasks. This observation suggests a simple yet effective strategy: terminate the beam search at the point where the average step quality of candidates peaks, and let the LLM policy complete the remainder of the trajectory. Theoretically, this approach can maximize the expected likelihood that the final output includes a correct solution.

However, a key challenge is that PRM estimates—the only available signal during search—are evidently biased [17]. This calls for reinterpreting PRM scores and identifying a variable that better approximates true step quality. Notably, the average PRM reward of candidates exhibits a strong linear correlation with their average step quality (see Table 2 for Pearson correlation coefficients across beam search configurations on the same benchmark).

As observed, the Pearson correlation coefficients between them are consistently greater than 0.91, indicating a strong linear correlation. To further enhance our judgment, we performed residual analysis on the mean PRM reward and mean step quality under different beam search settings. Additionally, we calculated the mean MAE for each beam search configuration. The results are presented in Figure 3. The residual plots and low MAE confirm a good linear fit between the two variables.4

Having established the linear relationship, we further show that the $\mathbf { Z }$ -scores of the two variables remain consistent throughout the search process.

Lemma 4.1 ( $\mathbf { Z }$ -score Consistency). Let $x _ { t }$ and $y _ { t }$ denote the mean PRM reward and mean step-quality of all beam-search candidates at step $t$ under a fixed beam setting $B \times E$ :

$$
\begin{array} { r } { \boldsymbol { x } _ { t } = \frac { 1 } { B \times E } \displaystyle \sum _ { i = 1 } ^ { B \times E } r ( s _ { t - 1 } , a _ { t } ^ { ( i ) } ) , \quad \boldsymbol { y } _ { t } = \frac { 1 } { B \times E } \displaystyle \sum _ { i = 1 } ^ { B \times E } V ( s _ { t - 1 } , a _ { t } ^ { ( i ) } ) , } \end{array}
$$

where $\{ a _ { t } ^ { ( i ) } \sim \pi ( \cdot \mid s _ { t - 1 } ) \} _ { i = 1 } ^ { B \times E }$ are the beam candidates. If there exist constants $k > 0$ and $b$ such that $x _ { t } = k y _ { t } + b$ for all $t$ , then their $z$ -normalized forms

$$
x _ { t } ^ { \prime } = \frac { x _ { t } - \mu _ { x } } { \sigma _ { x } } , \quad y _ { t } ^ { \prime } = \frac { y _ { t } - \mu _ { y } } { \sigma _ { y } }
$$

satisfy $x _ { t } ^ { \prime } = y _ { t } ^ { \prime }$ for all $t$ . Hence, the z-scores of the mean PRM reward and the mean step-quality coincide throughout the search trajectory.

Proof. Since $x = k y + b$ , we have

$$
x ^ { \prime } = \frac { x - \mu _ { x } } { \sigma _ { x } } = \frac { k y + b - \mu _ { x } } { \sigma _ { x } } = \frac { k \left( y - \mu _ { y } \right) } { k \sigma _ { y } } = \frac { y - \mu _ { y } } { \sigma _ { y } } = y ^ { \prime } ,
$$

which proves the claim.

# 4.2 Method: ZGES

Section 4.1 shows that, for the Long CoT model, the average PRM reward and the average step quality of candidates at each beam search step exhibit strong alignment after applying z-normalization. Since z-scores reflect relative deviations from the local mean, they provide a principled way to monitor the dynamics of search: a negative z-score at the final step, for instance, indicates a local decline in quality relative to previous steps. This motivates the use of locally computed $\mathbf { Z }$ -scores as a signal for identifying potential performance drops during search. Our method can be formally described as follows.

1. Set the threshold $\lambda$ and Beam Search configuration $B \times E$ .   
2. Run Beam Search. At each step $t$ , record the mean PRM reward of all candidates, $x _ { t }$ .   
3. Compute the local $\mathbf { Z }$ -score of $x _ { t }$ using the sequence $\{ x _ { i } \} _ { i = 1 } ^ { t }$ .   
4. If $x _ { t } ^ { \prime } < \lambda$ , stop Beam Search early and directly decode from the candidates at step $t - 1$ ;   
otherwise, continue from Step 2.

Figure 1 illustrates the proposed ZGES method. The hyperparameter $\lambda$ governs the sensitivity of our dynamic early-stopping criterion—intuitively, a smaller $\lambda$ leads to later termination steps, while a larger $\lambda$ results in earlier stopping. In Section 5.1, we conduct a sweep over different $\lambda$ values and observe that ZGES performance remains stable across a wide range of settings. This insensitivity to $\lambda$ highlights the robustness of our method.

# 4.3 Experiment

Experiment Setup The experimental setup is consistent with Section 3.1. We compare our method with Majority $@ \mathbf { N }$ and the standard PRM-guided beam search methods, including Hard PRM and Soft PRM. Our method requires only simple modifications to the beam search algorithm. As noted in Section 3.3, we only report results for our method using the Hard PRM setting in this section. In all Beam Search settings, the expansion factor is fixed to 2. For the hyperparameter $\lambda$ , we set $\lambda = - 0 . 6$ for the 1.5B model and $\lambda = 0$ for the 7B model. As shown in Section 5.1, the performance is generally insensitive to the choice of $\lambda$ .

Figure 4: Model Performance Results.The term $B { \times } E$ or $N$ denotes the product of beam size and expansion in Beam Search, or the value of $N$ in Majority $@ \mathbf { N }$ , respectively.

Main Result The comparison results are presented in Figure 4. ZGES demonstrates highly competitive performance compared to the baselines, with the following notable advantages:

• Best Performance Across Settings. Under all model scales and benchmark configurations, ZGES consistently achieves best results.

• Robustness to Beam Size Scaling. As the beam size increases (from 4 to 64), ZGES outperforms all other baselines in most scenarios, indicating strong robustness.

• Improved Performance with Reduced Computational Cost. Compared to standard beam search methods, ZGES achieves best performance even with relatively small beam sizes (as indicated by the intersection of the ZGES curve and the best performance line in the figures). Moreover, by incorporating an early stopping mechanism, ZGES reduces the number of PRM calls required during beam search (Table 3), effectively lowering computational overhead while maintaining—or even enhancing—generation quality.
