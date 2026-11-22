# 3 Method

## Figure caption (what the figure must convey)

Figure 1: One cycle of LOOKAHEAD REASONING. The draft model proposes $\gamma = 3$ steps $\{ \hat { s _ { 1 } } , \hat { s _ { 2 } }$ , $\hat { s _ { 3 } } \}$ . The target model then generates $\left\{ s _ { 1 } , s _ { 2 } , s _ { 3 } \right\}$ based on prefixes and $\{ \hat { s _ { 1 } } , \hat { s _ { 2 } } , \hat { s _ { 3 } } \}$ , respectively. Verifier checks if draft and target steps are semantically equivalent (e.g., $s _ { 1 } \approx \hat { s _ { 1 } }$ ). If the first two steps are equivalent but the third is not, LOOKAHEAD REASONING outputs the verified draft steps $( \hat { s _ { 1 } } , \hat { s _ { 2 } } )$ followed by the target’s correction $\left( \boldsymbol { s } _ { 3 } \right)$ . This allows accepting multiple steps with only a lowered latency (e.g., $2 t + T )$ compared to the sequential target calls in autoregressive decoding (e.g., $3 T _ { , }$ ), where $t$ is draft step time and $T$ is target step time.

## Method section

# 3 Method

In this section, we explain the details of LOOKAHEAD REASONING, then provide theoretical analysis that shows its performance benefits. Furthermore, since both step-level and token-level speculative generation rely on increasing concurrency, we show that in real-world settings—where the two methods compete for limited concurrency resources—peak performance gains can only be achieved when combining both speculative strategies together.

# 3.1 LOOKAHEAD REASONING: Step-Level Speculative Generation Solution

The core idea of LOOKAHEAD REASONING is to perform speculation and verification on entire steps rather than individual tokens. To put it clear, we first presented a synchronous version of this approach in Algorithm 1, and then conceptually illustrate an optimized asynchronous variant in Figure 1.

As detailed in Algorithm 1 (sync version), one cycle of LOOKAHEAD REASONING proceeds as follows:

1. Draft Step Generation: Given token prefix $\pmb { x } _ { 1 : t }$ , the draft model $q$ first autoregressive generates a sequence of $\gamma$ candidate steps, denoted as $\hat { s _ { 0 } } , \dotsc , s _ { \gamma - 1 }$ . Each step $\hat { s _ { j } }$ is generated conditioned on the prefix extended by all preceding draft steps: as the step break as we found it’s a common flag $\pmb { x } _ { 1 : t } \oplus \oplus _ { k = 0 } ^ { j - 1 } \hat { s _ { k } }$ . In practice, we simply usearious reasoning models [5, $\cdot _ { \mathrm { { i n u n } } } ,$ 2. Parallel Target Step Generation: Same as in the standard speculative decoding [3], once all $\gamma$ draft steps are available, target model $p$ generates following steps $s _ { 0 } , \ldots , s _ { \gamma }$ accordingly in parallel. 3. Verification and Output Construction: The algorithm then determines the longest prefix of accepted draft steps. Verification between each draft step $\hat { s _ { j } }$ and its corresponding target step $s _ { j }$ is performed by a verifier $V ( s _ { j } , \hat { s _ { j } } )$ , which assesses whether if $\hat { s _ { j } }$ is an acceptable substitute for $s _ { j }$ , i.e. whether they are semantic similar.

# Algorithm 1 Lookahead Reasoning(Sync Version)

Input: Draft model $q$ , Target model $p$ , Prefix $\pmb { x } _ { 1 : t }$ , Max lookahead steps $\gamma$ , Verifier $V ( \cdot , \cdot )  \{ \mathrm { T r u e , F a l s e } \}$   
1: Initialize empty step sequences $\hat { \pmb { s } _ { 0 } } , \ldots , \pmb { s } _ { \gamma - 1 }$ , $\pmb { s } _ { 0 } , \ldots , \pmb { s } _ { \gamma }$   
2: $\pmb { x } _ { \mathrm { c u r r e n t } } \doteq \pmb { x } _ { 1 : t }$   
3: for $j = 0$ to $\gamma - 1$ do ▷ Generate $\gamma$ draft steps sequentially   
4: $\hat { s _ { j } } \doteq q$ .GenerateStep $. \pmb { x } \mathrm { \mathrm { _ { c u r r e n t } } } )$ ; ${ \pmb x } _ { \mathrm { c u r r e n t } } \doteq { \pmb x } _ { \mathrm { c u r r e n t } } \oplus \hat { \pmb s _ { j } }$   
5: in parallel do for $j = 0$ to $\gamma$ : $\triangleright$ Compute target steps $\boldsymbol { s } _ { j }$ in parallel based on draft prefixes   
6: Let $\pmb { x } _ { j } ^ { \prime } \doteq \pmb { x } _ { 1 : t } \oplus \oplus _ { k = 0 } ^ { j - 1 } \hat { \pmb { s } _ { k } }$ if $j \geq 1$ else $\pmb { x } _ { 1 : t }$ ▷ Prefix before draft step $j$   
7: $s _ { j } \doteq p$ .GenerateStep $( \pmb { x } _ { j } ^ { \prime } \rbrace$ )   
8: end parallel   
9: $j ^ { * } \doteq \mathrm { m i n } ( \{ j \in \{ 0 . . \gamma - 1 \} \mid V ( s _ { j } , \hat { s } _ { j } ) = = \mathrm { F a l s e } \} \cup \{ \gamma \} )$ ▷ Find first unaccepted step using $V$   
10: OutputSequence .= (Lj∗−1k=0 $\doteq ( \bigoplus _ { k = 0 } ^ { j ^ { * } - 1 } \hat { s _ { k } } ) \oplus { s _ { j ^ { * } } }$ ▷ Append verified drafts $^ +$ decisive target   
Output: OutputSequence

Verifier Selection. The choice of verifier $( V )$ is a pivotal design consideration in LOOKAHEAD REASONING. While an ideal semantic verifier ensures no accuracy loss, practical implementations face a primary trade-off between judgment precision and computational overhead; Furthermore, the strictness of verification (e.g., a threshold) presents a secondary trade-off, potentially boosting draft acceptance and speedup at the risk of degrading task accuracy from erroneously accepted steps. We explore three common paradigms for semantic assessment—LLM-as-a-Judge [7] for nuanced evaluation, embedding-based verifier [8] for efficient similarity, and target model scoring [9]—each with distinct cost-precision profiles, empirically evaluating their impact in $\ S 4 . 3$ .

Asynchronous Generation (Illustrated in Figure 1. In Algorithm 1, the parallel verification steps launch only after all $\gamma$ draft steps $\hat { s _ { j } }$ with $j \in \{ 0 . . . \gamma - 1 \}$ are produced. An optimized asynchronous implementation, conceptually depicted in Figure 1, can begin generating a target step $s _ { j }$ as soon as its required prefix (containing $\pmb { x } _ { 1 : t } , \hat { \pmb { s } _ { 0 } } , \dotsc , \pmb { s } _ { j - 1 } )$ becomes available from the draft model. This async execution brings overlap for draft/target generation and verification phases, which can significantly reduce end-to-end latency compared with the synchronous version. Note that in this asynchronous mode implementation, both the draft and target models will “lookahead” $\gamma$ steps, ensuring maximal utilization of parallel processing. This is different from the sync version that draft model generate $\gamma$ drafts while target model generate $\gamma + 1$ steps in each cycle.

Multi-Branch Drafting. To further increase the number of the accepted reasoning steps, we explored tree-structure generation where the draft model proposes multiple candidate steps at each speculative position. Specifically, instead of generating a single candidate chain, the draft $q$ can propose a set of $W$ alternative steps for each position $j$ in the draft sequence. Once a step is generated, the draft then proposes $W$ child candidates in parallel for the subsequent position $j + 1$ . This branching process continues up to a maximum $\gamma$ steps, leading to an exponential growth in the total number of candidate sequences explores, i.e., $W ^ { \gamma }$ . The target model $p$ , however, still generate one single candidate continuation step for each position $j$ (based on the draft prefix). The verifier $V$ would then check if any of the $W$ proposed draft branches for that position $j$ semantically aligns with the target model’s step. If such a match is found, that branch is accepted and other branches are discarded. This multi-branch strategy aims to boost the likelihood of speculative success, albeit at the cost of increased computational effort in the drafting phase. We discussed its trade-off in $\ S 4 . 3$ .

# 3.2 Theoretical Speedup Analysis for LOOKAHEAD REASONING

We now analyze the potential performance gains of LOOKAHEAD REASONING. We make simplifying assumptions for clarity: negligible verification overhead, constant cost for generating steps, and a single draft branch at each stage.

Notation: Let $\gamma _ { 1 }$ be the maximum number of draft steps generated sequentially, and $k _ { 1 } = \gamma _ { 1 }$ be the number of target steps that generate in parallel. Let $T$ be the wall-time cost for the target model $p$ to generate one step, and $c _ { 1 } T$ be the cost for the draft model $q$ ( $0 < c _ { 1 } < 1$ ). Let $\alpha _ { 1 } \in ( 0 , 1 )$ be the probability that a draft step is accepted.

Step-Level Speedup for Sync Version of LOOKAHEAD REASONING: The latency speedup for sync Lookahead Reasoning is

$$
f _ { s y n c } ( k _ { 1 } ) = \frac { 1 - \alpha _ { 1 } ^ { k _ { 1 } } } { \left( 1 - \alpha _ { 1 } \right) \left( 1 - c _ { 1 } + c _ { 1 } k _ { 1 } \right) } .
$$

Step-Level Speedup for Async Version of LOOKAHEAD REASONING: The speedup depends on whether the draft generation is limited by the maximum depth $k _ { 1 }$ or by the relative cost $c _ { 1 }$ . Let $X _ { i }$ be the number of consecutively accepted draft steps in stage $i$ . The expected number of accepted steps before a rejection is $E [ X _ { i } ] \stackrel { \cdot } { = } \alpha _ { 1 } \bar { / } ( 1 - \alpha _ { 1 } )$ .

We define the asymptotic speedup $S$ as the ratio of steps generated by LOOKAHEAD REASONING compared to a target-only baseline over the same wall-time. Two cases arise:

1. $k _ { 1 } \geq \lceil 1 / c _ { 1 } \rceil$ : The draft model is relatively slow, and generating $k _ { 1 }$ drafts takes longer than one target step. The depth limit $k _ { 1 }$ is effectively inactive. The speedup converges to:

$$
S _ { 1 } = \frac { 1 + E [ X _ { i } ] } { 1 + c _ { 1 } E [ X _ { i } ] } = \frac { 1 } { c _ { 1 } + ( 1 - c _ { 1 } ) ( 1 - \alpha _ { 1 } ) }
$$

2. $k _ { 1 } < \lceil 1 / c _ { 1 } \rceil$ : The draft model is fast enough to generate $k _ { 1 }$ steps within time $T$ . The maximum depth $k _ { 1 }$ limits the number of speculative steps per cycle. The speedup converges to:

$$
S _ { 2 } = { \frac { E [ 1 + X _ { i } ] } { E [ \lceil ( X _ { i } + 1 ) / k _ { 1 } \rceil + c _ { 1 } ( X _ { i } \bmod k _ { 1 } ) ] } } = { \frac { 1 - \alpha _ { 1 } ^ { k _ { 1 } } } { ( 1 - \alpha _ { 1 } ) + c _ { 1 } \big [ \alpha _ { 1 } - \alpha _ { 1 } ^ { k + 1 } - k _ { 1 } ( 1 - \alpha _ { 1 } ) \alpha _ { 1 } ^ { k _ { 1 } } \big ] } }
$$

(Detailed derivations are provided in Appendix B). Let $f _ { a s y n c } ( k _ { 1 } )$ denote the step-level speedup, where $f _ { a s y n c } ( k _ { 1 } ) = S _ { 1 }$ or $S _ { 2 }$ depending on the case.

# 3.3 Optimal Speculation Strategies under Concurrency Constraints

Token-level speculative decoding [3] and step-level speculative decoding are orthogonal to each other. If $k _ { 2 }$ is the number of additional tokens speculated by the draft model within each step generation (for both draft and target models, assuming they use internal speculation) and $c _ { 2 }$ is the ratio of execution time of the draft model and target model in speculative decoding, its speedup is given by $g ( k _ { 2 } )$ , based on the token acceptance rate $\alpha _ { 2 }$ :

$$
g ( k _ { 2 } ) = \frac { 1 - \alpha _ { 2 } ^ { k _ { 2 } } } { ( 1 - \alpha _ { 2 } ) \left( 1 - c + c k _ { 2 } \right) }
$$

Since these mechanisms operate at different granularities (inter-step vs. intra-step), their speedups multiply, yielding a combined speedup $h ( k _ { 1 } , k _ { 2 } ) = f ( k _ { 1 } ) \times g ( k _ { 2 } )$ . However, these two orthogonal parallelism dimensions compete for computational resources, making it crucial to determine the optimal resource allocation strategy to achieve maximum speedup. In this work, we focus on a fundamental question: is using both speculation methods superior to applying only one method?

# Optimality of Hybrid Approach under Budget Constraint:

In real-world systems, memory and computational constraints necessitate capping the total degree of parallelism $( M )$ available to the target model, i.e., $P a r a l l e l D i m _ { g } \times P a r a l l e l D i m _ { f }$ for step-level and token-level speculative decoding methods, respectively. This constraint transforms our earlier question into a resource allocation optimization problem: given a finite parallel budget $( M )$ , should we distribute resources across both parallelism dimensions or concentrate them on a single method? Consequently, our design goal becomes:

$$
\operatorname* { m a x } _ { P a r a l l e l D i m _ { g } \times P a r a l l e l D i m _ { f } \le M } h ( k _ { 1 } , k _ { 2 } ) = f ( k _ { 1 } ) \times g ( k _ { 2 } ) .
$$

$$
\operatorname* { m a x } _ { \gamma _ { 1 } \times \gamma _ { 2 } \leq M } f ( \gamma _ { 1 } ) \times g ( \gamma _ { 2 } ) .
$$

Where $P a r a l l e l D i m _ { g } = k _ { 2 }$ , and

$$
P a r a l l e l D i m _ { f } = { \left\{ \begin{array} { l l } { k _ { 1 } , } & { s y n c } \\ { \operatorname* { m i n } \{ \left[ { \frac { 1 } { c } } \right] , k _ { 1 } \} , } & { a s y n c } \end{array} \right. }
$$

It’s easy to see that if we set $k _ { 1 } = 1$ , then we are using purely token-level speculative decoding, whereas if we set $k _ { 2 } = 1$ , then we are using purely lookahead reasoning.

Theorem (Hybrid Method Optimality for Async Algorithm LOOKAHEAD REASONING): Under the conditions of acceptance rates $( 0 . 5 2 < \alpha _ { 1 } , \alpha _ { 2 } < 0 . 8 )$ , reasonably efficient draft models $( c _ { 1 } <$ $\textstyle { \frac { 1 } { 3 } } , c _ { 2 } < { \frac { 1 } { 5 } } )$ , and sufficient parallelism budget $M \geq 1 6$ , the maximum speedup $h ( k _ { 1 } , k _ { 2 } )$ is achieved if and only if a hybrid strategy is employed, meaning both $k _ { 1 } \geq 2$ and $k _ { 2 } \geq 2$ .

These conditions are broadly representative of real-world scenarios: acceptance rates $( \alpha _ { 1 } , \alpha _ { 2 } )$ in the 0.52-0.8 range are common in speculative decoding [10] and our experiments $( \ S 4 . 1 )$ ; draft model efficiency ratios $\left( c _ { 1 } \right)$ below $\textstyle { \frac { 1 } { 3 } }$ and $\left( c _ { 2 } \right)$ below $\frac { 1 } { 5 }$ are also common; and the parallelism budget $M \geq 1 6$ ) reflects typical GPU capabilities. This analysis demonstrates that neither pure step-level nor pure token-level speculation is optimal under a fixed parallelism budget. The highest theoretical speedup is obtained by judiciously combining both strategies, leveraging parallelism across steps $\left( k _ { 1 } \right)$ and within steps $\left( k _ { 2 } \right)$ . This motivates architectures and systems that can effectively manage and exploit both levels of speculative execution. It is empirically validated in $\ S 4 . 2$ . We provide a complete proof in Appendix B.1.2. Additionally, we analyze in detail the conditions under which single methods (either token-level or step-level) outperform hybrid approaches, and conversely, when combining both methods yields superior performance (Appendix B.1.2).
