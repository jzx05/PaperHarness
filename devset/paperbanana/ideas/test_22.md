# 4 Methodology

## Figure caption (what the figure must convey)

Figure 3: An illustration of the Belief-Calibrated Consensus Seeking (BCCS) framework. The arrows represent the workflows. After obtaining opinion groups, the belief-calibrated consensus judgment (BCCJ) module judges the consensus state of MAS. If MAS reaches partial consensus, the collaborator assignment (CA) module estimates the conflict levels between each two opinion groups through conflict scores, then assigns the collaborators for agents in each opinion group. If MAS reaches no consensus, the leader selection (LS) module selects leaders for each opinion group. The processes above iterate until reaching full consensus or maximum iteration number.

## Method section

# 4 Methodology

Figure 3: An illustration of the Belief-Calibrated Consensus Seeking (BCCS) framework. The arrows represent the workflows. After obtaining opinion groups, the belief-calibrated consensus judgment (BCCJ) module judges the consensus state of MAS. If MAS reaches partial consensus, the collaborator assignment (CA) module estimates the conflict levels between each two opinion groups through conflict scores, then assigns the collaborators for agents in each opinion group. If MAS reaches no consensus, the leader selection (LS) module selects leaders for each opinion group. The processes above iterate until reaching full consensus or maximum iteration number.

We propose the BCCS framework, grounded in the emerging paradigm of LLM-driven MAS [18]. The overall architecture is illustrated in Figure 3, which process is shown in Algorithm 1. Motivated by theoretical insights into the conditions required for achieving stable consensus, BCCS is designed to enhance consensus-seeking by iteratively executing three core modules: (1) The belief-calibrated consensus judgment (BCCJ) module judges the consensus status of the MAS based on agents’ individual answers and beliefs, classifying it as one of three states: full consensus, partial consensus, or no consensus. (2) In the case of partial consensus, the collaborator assignment (CA) module assigns the most suitable collaborator to each agent to encourage convergence. (3) When no consensus is detected, the leader selection (LS) module designates the leaders for each opinion group to facilitate consensus building. The iteration terminates when the MAS reaches full consensus or the maximum number of iterations is exceeded. The final answer is determined as the most frequently agreed-upon conclusion among all agents. Detailed implementations of each module are described below.

# 4.1 Belief Calibrated Consensus Judgment

In the $k$ -th round of collaboration, agents generate the collaborative outputs $\{ x _ { i } ^ { k } \} _ { i = 1 } ^ { n }$ along with their corresponding beliefs $\{ b _ { i } ^ { k } \} _ { i = 1 } ^ { n }$ in response to the input question $q$ . Unlike prior studies that solely rely on agents’ explicit answers to judge consensus, the BCCJ module also incorporates agents’ beliefs for calibration. It categorizes the consensus state of the MAS into three levels as follows.

Full Consensus A full consensus state is declared when a substantial majority of agents reach consensus with high belief levels. Specifically, the proportion $p _ { s } ^ { k }$ of agents in the dominant consensus group must exceed $\frac { 2 } { 3 }$ , as described in Section 2.2. Additionally, to avoid convergence to a suboptimal consensus, the average beliefs within the dominant group must be at least twice that of the conflicting group, according to the condition analogous to Equation (1):

$$
p _ { s } ^ { k } > \frac { 2 } { 3 } , \qquad \frac { \sum _ { a _ { i } \in A ^ { s } } b _ { i } ^ { k } } { | A ^ { s } | } > 2 \frac { \sum _ { a _ { i } \in A ^ { c } } b _ { i } ^ { k } } { | A ^ { c } | } \Rightarrow \frac { \sum _ { a _ { i } \in A ^ { s } } b _ { i } ^ { k } } { \sum _ { a _ { i } \in A ^ { c } } b _ { i } ^ { k } } > 4 \Rightarrow p _ { b } ^ { k } = \frac { \sum _ { a _ { i } \in A ^ { s } } b _ { j } ^ { k } } { \sum _ { a _ { i } \in A ^ { s } } b _ { i } ^ { k } + \sum _ { a _ { i } \in A ^ { c } } b _ { i } ^ { k } } > 0 . 8 .
$$

Thus, the MAS state is recognized as full consensus only if $\begin{array} { r } { p _ { s } ^ { k } > \frac { 2 } { 3 } } \end{array}$ and $p _ { b } ^ { k } > 0 . 8$ .

Partial Consensus When a subset of agents reaches consensus with moderate beliefs, the system is considered to be in a partial consensus state. In this case, at least two agents must form a dominant group whose aggregate belief in the consensus surpasses that of the conflicting group. The condition is formally defined as:

$$
p _ { s } ^ { k } \geq \frac { 2 } { n } , \qquad \sum _ { a _ { i } \in A ^ { s } } b _ { i } ^ { k } > \sum _ { a _ { i } \in A ^ { c } } b _ { i } ^ { k } \Rightarrow p _ { b } ^ { k } = \frac { \sum _ { a _ { i } \in A ^ { s } } b _ { i } ^ { k } } { \sum _ { a _ { i } \in A ^ { s } } b _ { i } ^ { k } + \sum _ { a _ { i } \in A ^ { c } } b _ { i } ^ { k } } > 0 . 5 .
$$

Therefore, when the preceding condition is satisfied but Equation (2) is not, the BCCJ module categorizes the state as partial consensus.

No Consensus A no consensus state is identified when neither the full nor partial consensus conditions (Equation (2) and (3)) are satisfied, indicating that no agents have reached agreement at a sufficiently high belief level.

The BCCS framework adopts distinct strategies for each of these states. Upon achieving full consensus, the collaboration terminates, and the resulting consensus is returned as the final output. Otherwise, the collaboration continues until full consensus is achieved or the predefined maximum number of interaction rounds is reached. For cases of partial or no consensus, two auxiliary modules are subsequently activated to facilitate consensus among agents.

# 4.2 Collaborator Assignment

In a partial consensus state, agents in the MAS may exhibit both supportive and conflicting relationships. Theorem 3.2 demonstrates that collaboration with supportive agents enables the MAS to reach a stable consensus, whereas collaboration with conflicting agents leads to an unstable one. However, relying solely on supportive agents may result in suboptimal solutions [5]. Therefore, agents with uncertain opinions must interact with both supportive and conflicting agents to ensure balanced decision-making. Within the BCCS framework, the most uncertain opinion group is identified as $G _ { u } = \arg \operatorname* { m a x } _ { G _ { p } } \{ U _ { p } \} _ { p = 1 } ^ { m }$ . To prevent least reliable agent with lowest belief in $G _ { u }$ from continuously driving the collaboration toward suboptimal solutions, the CA module selects the agent with the highest belief from the corresponding conflicting group to guide the opinion change. Conversely, to ensure all other agents that are more reliable continue to guide the process toward optimal consensus, the module selects the agents with the highest belief from the corresponding supportive groups to collaborate. By tailoring collaboration strategies based on the belief levels of agents, the CA module promotes convergence under partial consensus while effectively avoiding suboptimal outcomes.

To quantify the degree of conflict between opinion groups $G _ { p }$ and $G _ { q }$ , and to identify which groups are supportive and which are conflicting with respect to a given group, we propose a conflict score $\psi _ { p q }$ that captures both macro- and micro-level perspectives. It comprises the following two components.

Macro-Conflict The macro-conflict estimates the overall conflict level between $G _ { p }$ and $G _ { q }$ by measuring the proportion of belief inconsistencies among all opinions in both groups. The calculation of macro-conflict $\dot { \psi } _ { p q } ^ { \mathcal { G } }$ is shown in Equation (5), where $G _ { p } \oplus G _ { q }$ represents the complementary set of agents with the same answers. Notably, $\psi _ { p \underline { { q } } } ^ { \mathcal { G } }$ denotes the belief-weighted complement of the Jaccard similarity [19]. Following the Jaccard similarity threshold [19], $G _ { p }$ and $G _ { q }$ are considered to be in macro-conflict when $\psi _ { p q } ^ { \mathcal { G } } \geq 0 . 5$ .

Micro-Conflict The micro-conflict estimates the difference of local consistency between $G _ { p }$ and $G _ { q }$ According to Equation (2), we define the local consistency score as $\begin{array} { r } { \Theta _ { * } = \sum _ { a _ { i } \in G _ { * } ^ { s } } b _ { i } ^ { k } - 4 \sum _ { a _ { i } \in G _ { * } ^ { c } } b _ { i } ^ { \bar { k } } } \end{array}$ and $\Theta _ { * } > 0$ is the condition of full consensus. $G _ { * } ^ { s }$ and $G _ { * } ^ { c }$ indicate the opinion groups of agents with the agreed answers and disagreed answers, where $^ *$ indicates $p$ or $q$ . The difference of local consistency is estimated by the distance between the local consistency scores of $G _ { p }$ and $G _ { q }$ , and the lower bound is given in Equation (4). When the lower bound is strictly positive, it indicates a significant consensus difference between $G _ { p }$ and $G _ { q }$ , which implies a micro-conflict when $\psi _ { p q } ^ { \mathcal { L } } > 4$ in Equation (5).

$$
\left| \Theta _ { p } - \Theta _ { q } \right| \geq \bigg | \sum _ { a _ { i } \in G _ { p } ^ { s } } b _ { i } ^ { k } - \sum _ { a _ { i } \in G _ { q } ^ { s } } b _ { i } ^ { k } \bigg | - 4 \bigg | \sum _ { a _ { i } \in G _ { p } ^ { c } } b _ { i } ^ { k } - \sum _ { a _ { i } \in G _ { q } ^ { c } } b _ { i } ^ { k } \bigg | .
$$

$$
\psi _ { p q } ^ { \mathcal { G } } = \frac { \displaystyle \sum _ { a _ { i } \in G _ { p } \oplus G _ { q } } b _ { i } ^ { k } } { \displaystyle \sum _ { a _ { i } \in G _ { p } \cup G _ { q } } b _ { i } ^ { k } } , \qquad \psi _ { p q } ^ { \mathcal { L } } = \frac { \displaystyle \left. \sum _ { a _ { i } \in G _ { p } ^ { s } } b _ { i } ^ { k } - \sum _ { a _ { i } \in G _ { q } ^ { s } } b _ { i } ^ { k } \right. } { \displaystyle \left. \sum _ { a _ { i } \in G _ { p } ^ { c } } b _ { i } ^ { k } - \sum _ { a _ { i } \in G _ { q } ^ { c } } b _ { i } ^ { k } \right. } , \qquad \psi _ { p q } = \psi _ { p q } ^ { \mathcal { G } } \cdot \psi _ { p q } ^ { \mathcal { L } } .
$$

The conflicting score $\psi _ { p q }$ incorporates both macro- and micro-conflicts. Accordingly, $G _ { p }$ and $G _ { q }$ are considered to be in conflict when $\psi _ { p q } > 2$ . Besides, one opinion group is always self-supporting.

# 4.3 Leader Selection

When the multi-agent system reaches the no consensus state, there are no mutually supportive opinion groups in the system. According to the Theorem 3.3, it follows that selecting the agent with the highest belief value from each opinion group as a leader enables the opinions to converge most rapidly to the average of the leaders’ beliefs. Accordingly, the LS module selects the $n ^ { l }$ agents with the highest belief in each group, denoted as $A ^ { l }$ , to serve as leaders, while the remaining agents update their opinions by interacting exclusively with these leaders.

It can be found that selecting leaders with lower beliefs compromises the system’s robustness by reducing consensus reliability, while higher-belief leaders facilitate faster convergence. Our proposed method selects the agent with the highest beliefs as the leaders in each iteration to avoid non-robust outcomes, thereby preventing suboptimal agents from serving as long-term leaders. Situations where all agents have relatively low belief are rare. If such a case does occur, it indicates that none of the agents are capable of solving the problem, making it impossible to accomplish the task through collaboration mechanism, instead it will complete the task through the voting mechanism.
