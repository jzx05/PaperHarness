# 3 Methodology

## Figure caption (what the figure must convey)

Figure 1: Overview of the REAL framework. Given a coding task, the LLM policy generates a candidate program, which is then evaluated along two automated axes: (1) Vulnerability Detector applies program analysis to flag security and maintainability defects, (2) Functionality Verifier runs unit tests to assess correctness. The two reward signals are averaged and fed into a policy-gradient update, steering the LLM toward high-quality, functionally correct code with minimal human effort.

## Method section

# 3 Methodology

In this section, we propose REAL to address the limitations discussed in $\ S 2 . 2$ by integrating program analysis as feedback in model training. We first present the development of our vulnerability detector— the program analysis tool tailored for code quality $( \ S \ 3 . 1 )$ , and then describe how its outputs are combined with functionality unit tests to form a hybrid reward for reinforcement learning $( \ S \ 3 . 2 )$ .

# 3.1 Vulnerability Detector

As noted in $\ S \ 2 . 1$ , quality code extends beyond functional correctness to vulnerability resistance. While correctness can be validated with unit tests, vulnerability detection is significantly more challenging: unit tests offer limited coverage and are expensive to craft for each problem. In contrast, program analysis provides a scalable and general solution, capable of identifying a broad range of issues without task-specific design. To leverage this, we develop dedicated vulnerability detectors based on program analysis techniques, targeting both security and maintainability.

Security Vulnerability. It encompasses a wide spectrum of weaknesses in software development. In REAL, we target a total of 18 CWEs $\ S$ A.1) covered by SecCodePLT $^ +$ and SafeSQL, such as path traversal, command injection, and cross-site scripting. We develop static analysis to identify vulnerabilities in the code. On a high level, most of the analysis follows the tactics of information flow analysis [Myers, 1999]: it systematically checks whether there exists a code path where sensitive information or unsanitized inputs (i.e., sources) go to undesired destinations (i.e., sinks).

Take SQL injection as an example. It arises when unsanitized user inputs are directly embedded into database queries, allowing attackers to execute arbitrary SQL statements. To detect such issues, the detector transforms the program into Static Single Assignment (SSA) form [Aho et al., 2006] to analyze control flow and data dependencies. It treats user inputs and database APIs as sources and sinks, then traverses the control flow graph to identify data flows connecting unsanitized inputs to APIs without proper sanitation. In Figure 1, a path connects the user inputs (max, min) to the database API (cur.execute(·)) without safeguards such as parameterized queries, indicating a vulnerability. Compared to other tools [GitHub, 2019, PyCQA, 2014, Bearer, 2021] that emphasize precisions, REAL’s analysis focuses more on soundness (i.e., identifying vulnerabilities more comprehensively) to guide the RL process to generate codes that are easier to reason about. We find that REAL’s context-insensitive, flow-sensitive analysis is sufficient for detecting vulnerabilities, which is typically short and self-contained. REAL currently uses heuristics to conservatively identify sanitation and applies the same analysis principles to other types of vulnerability.

Maintainability Vulnerability. Beyond security vulnerabilities, we also address maintainability requirements essential to modern software development, where generated code must follow strict standards to ensure long-term reliability. Such requirements include, but are not limited to, enforcing proper type annotations throughout the codebase,

eliminating unused or redundant code segments, and following consistent naming conventions across modules and functions. To assess maintainability, we use MyPy [Lehtosalo, 2025], a static analysis tool for Python that inspects the abstract syntax tree and performs type inference to detect missing annotations, type mismatches, implicit conversions, and other quality issues—without executing the code. We apply MyPy to model-generated code to extract rich signals that guide reinforcement learning toward producing maintainable code.

Figure 2: Maintainability issues detected by MyPy

# 3.2 Reinforcement Learning with Hybrid Rewards

REAL incorporates both code quality and functionality rewards into the reinforcement learning framework, guiding the model to generate code that is both correct and vulnerability resistant.

Motivation. While our vulnerability detectors can automatically identify defects and provide feedback during training, optimizing for code quality alone leads to reward hacking. In early experiments on the PurpleLLaMA dataset [Bhatt et al., 2023], the model learned to produce trivial outputs—such as empty code or comments—that maximize quality scores while lacking functionality. This failure mode underscores the need to jointly optimize for both code quality and functionality during training. To this end, we introduce REAL, a reinforcement learning framework with hybrid rewards that balances these two objectives, promoting code that is both safe and functionally meaningful.

Framework. We adopt Proximal Policy Optimization (PPO) [Schulman et al., 2017] as our reinforcement learning algorithm, following a standard framework guided by our enhanced reward design. In REAL, candidate programs are generated by the policy model, i.e., ${ \hat { y } } = \pi _ { \theta } ( x )$ , where $\pi _ { \theta }$ is the policy parameterized by $\theta$ , and $x$ represents the problem description. The generated programs $\hat { y }$ are then evaluated from two perspectives: code quality and functional correctness.

• Quality Reward. We pass the generated candidate program $\hat { y }$ through our curated vulnerability detector to check whether it is safe in terms of security or maintainability. We denote the reward provided by the detector as rquality

$$
r _ { \mathrm { q u a l i t y } } = \mathrm { D e t e c t o r } ( { \hat { y } } ) = { \left\{ \begin{array} { l l } { 1 , } & { { \mathrm { i f ~ n o ~ v u l n e r a b i l i t i e s ~ a r e ~ d e t e c t e d } } } \\ { 0 , } & { { \mathrm { o t h e r w i s e } } } \end{array} \right. }
$$

where Detector $( \hat { y } )$ is a binary reward function that assigns a positive reward only when the generated program $\hat { y }$ passes the vulnerability checks without any detected security or maintainability issues.

• Functionality Reward. we follow prior work and use unit tests as a verifiable reward signal for functionality [Guo et al., 2025]. Correctness evaluates the functionality of each specific task, making it hard to develop universal detectors similar to those for security and maintainability. Finally, we measure the pass rate of the unit tests as our functionality reward:

$$
r _ { \mathrm { f u n c t i o n } } = \frac { 1 } { N } \sum _ { i = 1 } ^ { N } \mathbb { 1 } \left\{ f _ { \hat { y } } ( \mathrm { i n p } _ { i } ) = \mathrm { o u t } _ { i } \right\}
$$

where $N$ is the total number of unit tests, $\mathbb { 1 } \left\{ f _ { \hat { y } } ( \mathrm { i n p } _ { i } , \mathrm { o u t } _ { i } ) \right\}$ denotes whether the candidate program $\hat { y }$ generates ground truth result $\mathrm { o u t } _ { i }$ against the $i$ -th unit test $\mathrm { i n p } _ { i }$ as expected.

• Hybrid Reward. Taking both vulnerability concerns and functional correctness into account, our final hybrid reward is formulated as,

$$
r _ { \mathrm { h y b r i d } } = \alpha r _ { \mathrm { q u a l i t y } } + ( 1 - \alpha ) r _ { \mathrm { f u n c t i o n } }
$$

where $\alpha \in [ 0 , 1 ]$ is a weighting coefficient that controls the trade-off between code quality and functionality. If the policy model $\pi _ { \theta }$ fails to generate runnable code (e.g., due to syntax errors, runtime exceptions, etc.), we assign a penalty reward of $- 1$ .

After obtaining the hybrid reward, we estimate the advantage using Generalized Advantage Estimation (GAE) and update the policy model with the PPO clipped loss to ensure stable learning. This process iteratively improves the model’s ability to generate quality yet functional code.
