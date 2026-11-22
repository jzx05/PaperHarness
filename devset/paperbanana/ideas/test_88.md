# 3 Methodology

## Figure caption (what the figure must convey)

Figure 1: Overview of MISQ-HF. In the MCTS block, green nodes ( ) and red nodes ( ) represent $v ^ { \tilde { A } }$ and $v ^ { N }$ respectively, corresponding to possibilities after affirmative and negative answers to a question. The blue arrows indicate the information-seeking question loop (steps 4-8). Towards the end of decision-making, targeted questions are generated, denoted by the loop of dashed arrows (steps 9-6-7-8). Finally, when the user response $a _ { t }$ (step 7) confirms the target detection, the conversation is terminated (step 10) and the feedback mechanism updates the reward bonus along the successful questioning trajectory in the decision tree, enabling the system to adapt for similar future cases.

## Method section

# 3 Methodology

# 3.1 Problem Formulation

The task is modeled as a sequential interaction between a Questioner (an LLM) and an Answerer (a human; here, simulated by an LLM). Let $\Omega$ be the space of possible target outcomes, with an unknown target $\omega \in \Omega$ . The interaction proceeds over turns $t = 1 , \dots , T$ , where $T$ is the maximum allowed turns. At each turn, the system asks a question $q _ { t }$ and receives an answer $a _ { t }$ , which is either binary (yes/no) or open-ended. The history $h _ { t } = \{ q _ { 1 } , a _ { 1 } , \ldots , q _ { t - 1 } , a _ { t - 1 } \}$ represents all previous interactions. At each step $t$ , the current possibility set $\Omega _ { t }$ is updated based on prior interactions. The updated set $\Omega _ { t }$ contains all elements consistent with the history $h _ { t }$ . Questions in the first $\delta * T$ turns, where $\delta \in ( 0 , 1 )$ , are selected strategically by traversing the decision tree of potential questions, and the remaining turns are reserved for making informed decisions about what the outcome (target) is, based on $h _ { t }$ and $\Omega _ { t }$ . Here, $\delta$ denotes the proportion of turns reserved for asking information-seeking questions. The process ends when the Questioner identifies $\omega$ or reaches the maximum turns $T$ .

Upon reaching terminal states in the decision tree (where $| \Omega _ { t } | \leq 2 )$ ), the Questioner LLM transitions from asking information-seeking questions to making targeted questions about specific outcomes. In the Closed Set scenario, where the target is one of the items within a predefined set $\Omega$ , the tree construction is well-defined. However, this space is often unknown in real-world situations, leading to an Open Set scenario, where the models operate without prior knowledge of the outcomes. To address this, we follow the approach used in [8], where we directly prompt the Question Generator to first define the initial possibility space $\Omega$ based on the problem description and then update it progressively based on the history of interactions $h _ { t }$ . In practice, it is important to declare the set of all possible items $\Omega$ in the initial prompt for the Questioner LLM to avoid longer dialogues and failures due to arbitrary guesses in the Closed Set scenario. Hence, we ensure that the Questioner LLM is explicitly informed about $\Omega$ once at the beginning of each interaction. This helps fixing the items that appear in the targeting questions. To justify this modification, we report results with and without the $\Omega$ -aware prompt.

# 3.2 Decision Tree of Questions

The question generation process employs a hierarchical approach that combines LLMs with MCTS to efficiently construct a tree of potential questions represented by nodes. In the information-seeking phase, at each turn $t$ , the system either traverses or expands the tree to find the most optimal questions to ask, with the goal of maximizing information gain. This tree is cached and reused across all data-points belonging to a given dataset.

The root node represents the initial conversational state in the decision tree, containing the complete predefined set of possibilities $\Omega$ in a dataset or specific domain. Over each of the question-answer turns, some of these possibilities are eliminated by asking information-seeking questions. Starting with a common, fixed superset of possibilities allows for efficiency, as the generated questions (child nodes) can be reused for future samples. This can lead to more general or broadly applicable questions in the beginning. However, for more relevant questions, we can initialize the root node as a constrained set of possibilities $\Omega _ { c } \subseteq \Omega$ , conditioned by a user’s problem description. Specifically, when a new problem arrives, the LLM is prompted to classify likely and unlikely outcomes in $\Omega$ based on the user’s problem. Upon determining $\Omega _ { c }$ , we search the existing first layer of tree for a root node whose possibility set $\Omega _ { r o o t }$ is a superset of the constrained set, i.e., $\Omega _ { r o o t } \supseteq \Omega _ { c }$ . If such a root node is found, we initiate the questioning process from that node, leveraging the existing question paths or generating more from there. Otherwise, a new root node is added to the tree, initialized with the constrained set $\Omega _ { c }$ . This can lead to a wider tree, as there are multiple possible root nodes, essentially representing different subsets of $\Omega$ . We report results with both types of initializations.

The LLM-based question generator takes two inputs at turn $t$ : the current possibility set $\Omega _ { t }$ and the ancestral context $\boldsymbol { \mathcal { A } } _ { \Omega t }$ which consists of the sequence of question-answer pairs corresponding to all the ancestor nodes of the current node that led to the formation of $\Omega _ { t }$ . This context prevents the generation of redundant or previously asked questions, thereby providing a clearer path of deduction. Let $v$ represent a node in the decision tree at turn $t$ . With slight abuse of notation, we define $\Omega _ { v }$ as the possibility set corresponding to node $v$ . For each non-terminal node $v$ , where $| \Omega _ { v } | > 2$ , the LLM generates $m$ candidate questions which form its immediate child nodes:

$$
Q _ { v } = \{ q _ { v } ^ { ( 1 ) } , q _ { v } ^ { ( 2 ) } , . . . , q _ { v } ^ { ( m ) } \} = L L M _ { g e n } ( \Omega _ { v } , \mathcal { A } _ { \Omega v } )
$$

For each generated question, $L L M _ { g e n }$ performs a binary partitioning of the possibility set $\Omega _ { v }$ into two disjoint subsets $\Omega _ { v } ^ { A }$ and $\Omega _ { v } ^ { N }$ , corresponding to affirmative and negative responses respectively, such that $\Omega _ { v } = \Omega _ { v } ^ { A } \cup \dot { \Omega } _ { v } ^ { N }$ . The LLM is prompted to generate questions that maximize information gain by creating balanced partitions where: $| \bar { \Omega } _ { v } ^ { A } | - | \bar { \Omega } _ { v } ^ { N } |  0$ .

Each question spawns two child nodes $v ^ { A }$ and $v ^ { N }$ corresponding to affirmative and negative responses, storing $\Omega _ { v } ^ { A }$ and $\Omega _ { v } ^ { N }$ respectively. For example, if the possibility set is $\begin{array} { r l } { \Omega _ { v } } & { { } = } \end{array}$ $\{ \mathtt { f l u }$ , pneumonia, enteritis, asthma $\}$ , the question “Do you have difficulty breathing?" will partition the set as: $\Omega _ { v } ^ { A } = \left\{ \begin{array} { l l } { \begin{array} { r l r } \end{array} } \end{array} \right.$ {pneumonia, asthma}, $\Omega _ { v } ^ { N } = \{ \boldsymbol { \mathrm { f i u } }$ , enteritis $\}$ .

# 3.3 Information Gain

To quantify the effectiveness of each question in reducing uncertainty, entropy-based metrics are employed ([8]). Following the formulation of reward structure in UoT, let $\dot { p } _ { v } ^ { \bar { A } } = | \Omega _ { v } ^ { A } | / | \Omega _ { v } |$ and $p _ { v } ^ { N } = \mathbf { \bar { l } } - p _ { v } ^ { A }$ . The expected information gain at $v$ is:

$$
I G _ { v } ( X ) = - p _ { v } ^ { A } \log p _ { v } ^ { A } - p _ { v } ^ { N } \log p _ { v } ^ { N }
$$

The reward function, given by $R _ { I G } ( v )$ , achieves its maximum value when the subsets $\Omega _ { v } ^ { A }$ and $\Omega _ { v } ^ { N }$ have equal probabilities, signifying the greatest reduction in uncertainty. It attains its minimum value

when one of the subsets has a probability of zero, indicating no reduction in uncertainty. To normalize and sharpen rewards, a scaling parameter $\lambda > 0$ is employed. Formally,

$$
R _ { I G } ( v ) = \frac { - p _ { v } ^ { A } \log p _ { v } ^ { A } - p _ { v } ^ { N } \log p _ { v } ^ { N } } { 1 + \lambda ^ { - 1 } | p _ { v } ^ { A } - p _ { v } ^ { N } | }
$$

The expected reward of asking a question, $R _ { e } ( v )$ , is obtained by recursively adding the immediate reward $R _ { I G } ( v )$ (information gain at the current node) and the expected rewards of its child nodes. The total information gained until node $v$ of an interaction trajectory is denoted by the accumulated reward, $R _ { a } ( v )$ , which is obtained by starting at the root and propagating down to the node $v$ .

$$
\begin{array} { r l } & { R _ { a } ( v ) : = R _ { I G } ( v ) + \left\{ \begin{array} { l l } { 0 } & { v \mathrm { ~ i s ~ r o o t , } } \\ { R _ { a } ( p a r e n t ( v ) ) } & { \mathrm { o t h e r w i s e . } } \end{array} \right. } \\ & { R _ { e } ( v ) : = \left\{ \begin{array} { l l } { R _ { a } ( v ) , } & { v \mathrm { ~ i s ~ a ~ l e a f , } } \\ { p _ { v } ^ { A } R _ { e } ( v ^ { A } ) + p _ { v } ^ { N } R _ { e } ( v ^ { N } ) } & { \mathrm { o t h e r w i s e . } } \end{array} \right. } \end{array}
$$

where $v ^ { A }$ and $v ^ { N }$ are the child nodes of $v$ corresponding to affirmative and negative responses respectively. For each non-terminal response-specific node $v ^ { \alpha }$ , $\alpha \in \{ A , N \}$ , the expected reward $R _ { e } ( v ^ { \alpha } )$ is the average expected reward of its child nodes, denoted as children $( v ^ { \alpha } )$ . Formally,

$$
R _ { e } ( v ^ { \alpha } ) = { \frac { 1 } { | c h i l d r e n ( v ^ { \alpha } ) | } } \sum _ { v ^ { \prime } \in c h i l d r e n ( v ^ { \alpha } ) } R _ { e } ( v ^ { \prime } )
$$

# 3.4 Monte Carlo Tree Search (MCTS)

The decision tree of questions is constructed iteratively when MCTS is executed over $K$ iterations at each decision-making step across samples. Each iteration includes four phases:

1. Selection: Considering the current node as the root, a child node is selected based on the widely used UCT formulation that balances exploration and exploitation:

$$
U C T ( v ) = \frac { R _ { \mathrm { t o t a l } } ( v ) } { N _ { v } } + C \sqrt { \frac { \ln { N _ { p } } } { N _ { v } } }
$$

where $R _ { t o t a l } ( v )$ refers to the cumulative reward, $N _ { v }$ is the visit count of node $v$ , $N _ { p }$ is its parent node’s visit count, and $C$ is the exploration constant. We initialize $R _ { t o t a l } ( v ) = 0$ and $\bar { N } _ { v } = 0$ when a node is added to the tree. $R _ { t o t a l } ( v )$ is updated by adding expected reward $R _ { e } ( v )$ over time.

This selection strategy follows the UCT algorithm [11], which applies UCB1 (Upper Confidence Bounds) from multi-armed bandit theory to guide Monte Carlo Tree Search. The first term $\frac { R _ { \mathrm { t o t a l } } ( v ) } { N _ { v } }$ estimates the average reward of the node, promoting high-reward questions (maximizing information gain). The second term q ln NpNv , derived from UCB1, encourages exploration of under-visited nodes and grows as $N _ { v }$ remains small relative to the parent’s visit count $N _ { p }$ . This balance enables UCT to trade off exploitation and exploration effectively. UCT has been proven consistent, with the probability of selecting suboptimal actions at the root decreasing polynomially with more samples [11]. Empirically, it has shown strong performance in large-scale domains such as Go and planning under uncertainty [2].

2. Expansion: The expansion step aims to create child nodes by generating potential questions that split the possibility set, thereby narrowing down the search space of the tree. When the selected node is non-terminal $( | \Omega _ { v } | > 2 )$ and does not have child nodes, candidate questions are formulated according to Equation 1. If child nodes already exist, we skip this step and proceed to simulation.

3. Simulation: A rollout policy is used to estimate the expected reward of the selected node by simulating a random interaction up to a predefined depth $d _ { s }$ or a terminal state, whichever occurs first. In the rollout phase, we traverse $d _ { s }$ levels down from the selected node, choosing one of its child nodes at random, following a single level of expansion if child nodes did not exist. This step provides an estimate of the long-term utility of selecting a particular question.

4. Backpropagation: After reaching a leaf node $u$ at the end of the simulation, the expected reward $R _ { e } ( u )$ is backpropagated up the tree to update the ancestor nodes along the path to the selected (simulated) node. During backpropagation, the cumulative reward, $R _ { \mathrm { t o t a l } } ( u )$ of every ancestor node of $u$ is updated, and their visit counts are incremented by 1. Formally, for each node $v$ in the path from $u$ to the root:

$$
R _ { \mathrm { t o t a l } } ( v )  R _ { \mathrm { t o t a l } } ( v ) + R _ { e } ( u )
$$

This backpropagation process ensures that nodes closer to successful outcomes, i.e., nodes leading to higher rewards, are more likely to be selected in subsequent iterations.

Finally, after completing $K$ iterations of MCTS, the system asks the question having the highest expected information gain. This corresponds to finding $v ^ { * }$ , the child node of the current root having the maximum expected reward:

$$
v ^ { * } = \arg \operatorname* { m a x } _ { v ^ { \prime } \in \mathbb { C } ( \mathrm { r o o t } ) } R _ { e } ( v ^ { \prime } )
$$

# 3.5 Feedback Mechanism and Cluster-Based Reward Adjustment

Learning from experience is a critical component of decision-making systems. We introduce a clustering-based approach for dynamic reward adjustments by propagating feedback through the tree after a successful conversation. When the system successfully identifies the target, it triggers a series of updates to the bonus rewards of nodes that led to the target.

# 3.5.1 Cluster Assignment and Creation

When a new sample (user) arrives, we generate a text embedding of their problem description. This embedding is then compared with existing cluster medoids to determine its assignment. A similarity threshold $\tau$ is used to decide whether to assign the embedding to an existing cluster or create a new one. Let e represent the embedding of the current data point and $\mathbf { m } _ { k }$ denote the medoid of cluster $k$ . The similarity condition is given by:

$$
\mathrm { S i m i l a r i t y } ( \mathbf { e } , \mathbf { m } _ { k } ) = { \frac { \mathbf { e } \cdot \mathbf { m } _ { k } } { \| \mathbf { e } \| _ { 2 } \| \mathbf { m } _ { k } \| _ { 2 } } } \geq \tau
$$

where $\ast$ represents the dot product, and $\| \cdot \| _ { 2 }$ represents the L2 norm. If no existing cluster satisfies this condition, a new cluster is created with e as its initial medoid. If assigned to an existing cluster, $\mathbf { e }$ is added to that cluster’s set of embeddings $\mathcal { C } _ { k }$ , and the medoid $\mathbf { m } _ { k }$ is recomputed as:

$$
\mathbf { m } _ { k } = { \underset { \mathbf { x } \in \mathcal { C } _ { k } } { \operatorname { a r g m a x } } } \sum _ { \mathbf { y } \in \mathcal { C } _ { k } } { \frac { \mathbf { x } \cdot \mathbf { y } } { \| \mathbf { x } \| _ { 2 } \| \mathbf { y } \| _ { 2 } } }
$$

# 3.5.2 Bonus Rewards for Feedback Propagation

For each node $v$ , we maintain a dictionary $B _ { k } ( v )$ which maps each cluster $k$ to the bonus reward (initialized as zero) earned on reaching the target successfully. Once the target $\mathbf { \Pi } ( \omega )$ is correctly identified, $B _ { k } ( v )$ is updated for each node along the path from the current node back to the root, if $\boldsymbol \omega \in \Omega _ { v }$ . $B _ { k } ( v )$ is a proportion of the node’s cumulative reward and depends on the absolute depth of the node, given by $d _ { v }$ controlled by an exponential decay as we move upward in the tree. The bonus reward for node $v$ corresponding to cluster $k$ is updated after every success:

$$
B _ { k } ( v )  B _ { k } ( v ) + \beta \cdot R _ { \mathrm { { t o t a l } } } ( v ) \cdot \gamma ^ { d _ { v } }
$$

where $\beta$ is a task-specific scaling factor (denoting proportion of total reward), and $\gamma \in ( 0 , 1 )$ is a decay factor that controls the influence of the bonus. $B _ { k } ( v )$ is a scalar value that is higher for early-stage questions which have proven effective to narrow down the large possibility set, and lower for later-stage questions near the terminal nodes which are often more specific to each unique case.

To incorporate these bonus rewards into decision-making, we modify the UCT formula used in the selection step to handle similar cases while maintaining exploration capabilities. We introduce a cluster-specific bonus term to bias selection toward question nodes that led to successful outcomes for similar data points in the past. The modified UCT formula becomes:

$$
U C T _ { \mathrm { f e e d b a c k } } ( v , k ) = \frac { R _ { \mathrm { t o t a l } } ( v ) } { N _ { v } } + C \sqrt { \frac { \ln N _ { p } } { N _ { v } } } + B _ { k } ( v )
$$

# 3.6 Efficiency Gains

We evaluate the number of LLM calls required for planning. Consider using an exhaustive tree search to find the most rewarding question. At each node $v$ , one LLM call can generate $m$ candidate questions, each splitting $\Omega$ into affirmative and negative response sets, thereby giving rise to $b = 2 m$ child nodes. In the first simulation, every node up to depth $d _ { s }$ must be processed. Hence, the total number of LLM calls equals the total number of nodes:

$$
\sum _ { k = 0 } ^ { d _ { s } - 1 } b ^ { k } = \frac { b ^ { d _ { s } } - 1 } { b - 1 }
$$

In subsequent turns, only the nodes at the frontier (depth $d _ { s . }$ ) are expanded, requiring $b ^ { d _ { s } }$ calls. Thus, the overall computational cost for exhaustive search can be represented as $O ( b ^ { d _ { s } } ) = O ( ( 2 m ) ^ { d _ { s } } )$ , which grows exponentially with depth.

An iteration of MISQ-HF proceeds in four stages. During selection, the tree is traversed according to the UCT policy (Eq. 7,13) to identify a promising node, which does not require LLM prompting. The expansion of the selected node requires at most one LLM call; none if child nodes exist in cached tree. In simulation, a random rollout explores the tree to depth $d _ { s }$ ; each step may involve one LLM call, re

# Algorithm 1 MISQ-HF

Require: Dataset $s$ , question ratio $\delta$ , Embedding model,   
cluster-embeddings hashmap $\mathcal { C }$ , similarity threshold $\tau$   
maximum turns $T$ , MCTS iterations $K$ , LLM   
1: Initialize $B _ { k } ( v ) = 0$ , $\forall k \in \{ 1 , 2 , . . . , | \mathcal { C } | \}$ for each node   
$v$   
2: for sample $s \in S$ do   
3: $\mathbf { e } _ { s } \gets$ Embedding[description(s)]   
4: $\mathcal { C } _ { k } \gets$ AssignCluster $( \mathbf { e } _ { s } , \mathcal { C } , \tau )$ ▷ Use Eq. 10-11   
5: Initialize $\Omega _ { v } = \Omega$ at current root node $v$   
6: Initialize conversation history $h = \emptyset$ and $t = 0$   
7: while $t < T$ and target $( s )$ undetected do   
8: if $t < \delta * T$ and $\left| \Omega _ { v } \geq 2 \right|$ then   
9: $v ^ { * } \gets \mathrm { M C T S } ( v , K , \mathcal { C } _ { k } )$ $\triangleright$ Use Eq. 3-8, 13   
10: qt ← question(v∗) ▷ Use Eq. 9   
11: at ← UserResponse(qt, h)   
12: v ← child(v∗|at)   
13: else   
14: qt ← TargetingPrompt(Ωv)   
15: at ← UserResponse(qt, h)   
16: end if   
17: $\begin{array} { l } { h  h \cup \{ q _ { t } , a _ { t } \} } \\ { t  t + 1 } \end{array}$   
18:   
19: end while   
20: if target(s) detected then $\triangleright$ Successful conversation   
21: $v ^ { \prime }  \dot { v }$ $\triangleright$ Feedback Propagation   
22: while parent $( v ^ { \prime } ) \neq \emptyset$ do   
23: Update $B _ { k } ( v ^ { \prime } )$ ▷ Use Eq. 12   
24: $v ^ { \prime }  p a r e n t ( v ^ { \prime } )$   
25: end while   
26: end if   
27: end for

sulting in fewer than $d _ { s }$ calls per rollout. Finally, backpropagation updates values along the path to the root, requiring no LLM prompting. Therefore, each iteration costs at most $d _ { s } + 1$ LLM calls, and performing $K$ iterations per decision gives $Q G C _ { \mathrm { M I S Q } } \leq K ( d _ { s } + 1 )$ , which leads to complexity of $O ( K \cdot d _ { s } )$ , highlighting the linear scaling advantage over exponential growth of exhaustive search.

Hierarchical feedback adds a bonus reward (Eq. 12) which improves efficiency without changing asymptotic complexity. Semantic clustering for cluster assignment requires $O ( n _ { c } )$ comparisons per sample, but this cost is negligible compared to LLM calls and amortized across turns. Hence, MISQ-HF achieves significantly better efficiency while retaining deep search capability.
