# 3 Methodology

## Figure caption (what the figure must convey)

Figure 1: The SENATOR framework operates as follows: An entity state in the knowledge graph is (a) selected, (b) expanded, and (c) simulated using the LLM agent until a terminal node is reached. Specifically, we employ a random policy $\pi$ during the expansion phase. (d) Subsequently, signals from the value function $V ( \cdot )$ are backpropagated. This process is iterated multiple times, with the MCTS algorithm searching for (f) better trajectories guided by (e) signals from structural entropy to (g) generate data addressing knowledge deficiencies, (h) and repair model knowledge.

## Method section

# 3 Methodology

Given a knowledge graph, the number of possible knowledge paths $\mathcal { P }$ (i.e., Figure 1f) increases in a combinatorial speed along with the size of KG, making enumerating all possible paths and detecting the uncertainty of LLM on these paths computationally infeasible. To tackle this challenge, as shown in Figure 1, SENATOR employs MCTS to navigate the LLM-based agent to search on the KG for seeking out the most informative paths. To steer the agent to search toward regions with high uncertainty, we introduce a structural entropy based reward function. Based on the identified high-uncertainty paths, data are synthesized to remediate the identified knowledge deficiencies.

# 3.1 Structural Entropy Guided Knowledge Deficiency Detection

The structural entropy based reward function combines the uncertainty of LLM on individual KG triplets with the topological structure information of the KG, guiding the LLM-based agent to perform MCTS over the KG and discover knowledge paths with critical deficiencies.

Self-Information for Measuring Triplet-Level Uncertainty Self-Information (Shannon, 1948) quantifies the amount of information conveyed by a “fact” given its probability distribution. In KGs, a “fact” is represented as a triplet $\tau = <$ subject $u$ , relation $\rho$ , object $v \ >$ . To measure the LLM’s uncertainty of such “facts”, we transform $\tau$ into a cloze statement form. The cloze context is formed by combining the subject $u$ and the relation $\rho$ , creating a prompt to predict the missing object $v$ . The

self-information of a fact $\tau$ is defined as:

$$
I ( u , \rho , v ) = - \log _ { 2 } { P ( v \mid u , \rho ) } ,
$$

where $P ( v \mid u , \rho )$ is the probability of the output $v$ conditioned on the cloze context. Since the relation $\rho$ in KGs is directional, the self-information calculated in this manner serves as a measure of the factual knowledge confidence for the entire triplet.

Structural Entropy of Modeling Knowledge Path-Level Uncertainty To integrate the uncertainty of all triplets along a knowledge path while considering their structural importance, we adopt structural entropy (SE) as a more comprehensive measure of an LLM’s knowledge confidence, as shown in Figure 1e. Structural importance reflects the topological significance of a triplet $\tau$ within the knowledge graph. Triplets involving highly connected entities are considered more central, as these entities participate in more relational paths and exert broader influence across the graph. Unlike self-information or Shannon entropy, structural entropy accounts for the knowledge graph’s topological structure and the interdependencies among its elements. This is crucial because each triplet is not an isolated piece of information but part of a structured network. The relationships among entities contribute to the overall representation of knowledge. Given a knowledge graph $G = ( V , E )$ , each edge $\rho \in E$ is assigned a weight derived from the self-confidence in Equation 1. The weighted degree of an entity node $u \in V$ is defined as:

$$
d _ { u } = \sum _ { v \in \mathcal { N } ( u ) } I ( u , \rho , v ) ,
$$

where $\mathcal { N } ( u )$ denotes the set of neighbors of entity $u$ and $d _ { u }$ represents the overall uncertainty contained within the node. To quantify the average information content of the graph $G$ , we define the one-dimensional structural entropy of the weighted, connected graph $G$ as:

$$
{ \mathcal { H } } ^ { 1 } ( G ) = - \sum _ { u \in V } { \frac { d _ { u } } { \operatorname { v o l } ( G ) } } \log _ { 2 } { \frac { d _ { u } } { \operatorname { v o l } ( G ) } } ,
$$

where $\mathrm { v o l } ( G )$ represents the total weighted degree of $G$ . A higher ${ \mathcal { H } } ^ { 1 } ( G )$ indicates a more complex and less confidently represented region within the knowledge graph. By formulating SE as the exploration reward in MCTS, we enable the search algorithm to prioritize paths traversing maximally uncertain knowledge structures, thereby efficiently exposing the model’s systemic weaknesses.

# 3.2 MCTS for Knowledge Deficiency Detection

Given the SE-based reward function, we employ MCTS to explore the KG and identify potential knowledge deficiency paths in the model. We define the initial state $s _ { 0 }$ as the starting node for traversing the KG, where a set of seed entities from (Soman et al., 2024) is selected. KG triplets are incrementally incorporated into the knowledge paths until the maximum search depth $T$ is reached. This process enhances the LLM’s awareness of its knowledge deficiencies by maximizing the expected reward, which emphasizes the uncertainty associated with these deficiencies.

Node Selection. The objective of this stage is to identify and prioritize KG entities that are likely to expose the LLM’s knowledge deficiencies, as shown in Figure 1a. Formally, at state $s _ { t }$ , the LLM agent reaches entity node $u _ { t }$ of the KG, and the MCTS process choose from $\mathcal { A } = \{ a _ { 1 } , a _ { 2 } , \ldots , a _ { m } \}$ , representing the relation edges $\rho _ { t + 1 }$ that connect the current entity $u _ { t }$ to its neighbors $\mathcal { N } ( u _ { t } )$ . It is guided by two key variables: $Q ( s _ { t } , a )$ , the cumulative value of taking action $a$ in state $s _ { t }$ , and $N ( s _ { t } )$ , the visitation frequency of state $s _ { t }$ . Heuristically, $Q ( s _ { t } , a )$ guides exploitation by favoring actions with historically high rewards, while $N ( s _ { t } )$ encourages exploration of under-visited states. We integrate these complementary objectives using the PUCT algorithm (Rosin, 2011), which selects the next state as:

$$
s _ { t + 1 } ^ { * } = \arg \operatorname* { m a x } _ { s _ { t } } \left[ Q ( s _ { t } , a ) + c _ { \mathrm { p u c t } } \cdot P \left( a \mid s _ { t } \right) \frac { \sqrt { N \left( s _ { t } \right) } } { 1 + N \left( s _ { t } , a \right) } \right] ,
$$

where $\textstyle P ( { a } | { s } _ { t } )$ denotes the prior probability of selecting action $a$ given state $s _ { t }$ . In this way, an additional triplet $\tau$ is incorporated into the knowledge path $\mathcal { P }$ .

Path Expansion. Expansion occurs when a leaf node is reached during the selection phase, enabling the integration of new states and the assessment of immediate rewards. Upon reaching a leaf node, it is expanded by selecting all possible relation action from leaf node, where each action $a$ represents a transition from the current entity state $s _ { t }$ to a new entity state $s _ { t + 1 }$ in $\mathcal { N } ( s _ { t } )$ , as shown in Figure 1b. These unexplored entities $\sqrt { ( s _ { t } ) }$ are then added as leaf nodes to the search tree. The immediate reward function $r ( s _ { t } , a )$ quantifies the advantage of each action $a \in { \mathcal { A } }$ available at state $s _ { t }$ .

$$
\begin{array} { l } { r _ { t + 1 } = r ( s _ { t } , a ) = I ( s _ { t } , a , s _ { t + 1 } ) = - \log _ { 2 } \frac { d _ { s _ { t + 1 } } } { \operatorname { v o l } ( G ) } , } \\ { V ( s _ { t } ) = r _ { t + 1 } + \gamma V ( s _ { t + 1 } ) = \displaystyle \sum _ { k = 0 } ^ { T - k - 1 } \gamma ^ { k } r _ { t + k + 1 } , } \end{array}
$$

where $\gamma$ is the discount factor for future state values $V ( \cdot )$ and $T$ is the depth of the MCTS search space. To accommodate scenarios with limited decision steps and stable reward distributions, we eliminate the discount factor and instead compute the average of future immediate reward values, as formalized in Equation 6.

Reward Estimation. A simulation shown in Figure 1c is run from the new expanded node $s _ { t }$ by making random relation actions until a terminal state is reached. The newly expanded nodes are evaluated using an evaluation function integrating future rewards, state relevance, and actual outcomes. In this paper, we propose a novel intrinsic reward mechanism to address the limitation of Shannon entropy in handling structured data. To overcome this challenge, we define one-dimensional structural entropy as an intrinsic reward for effective exploration:

$$
\begin{array} { r l r } {  { V ( s _ { t } ) = H ( \mathcal { P } ) = \mathbb { E } [  \sum _ { k = 0 } ^ { T - k - 1 } r _ { t + k + 1 }  s _ { t } ] } } \\ & { } & { \approx \mathcal { H } ^ { 1 } ( \mathcal { G } ) = - \sum _ { s _ { t } \in \mathcal { P } } \frac { d _ { s _ { t } } } { \operatorname { v o l } ( \mathcal { G } ) } \log _ { 2 } \frac { d _ { s _ { t } } } { \operatorname { v o l } ( \mathcal { G } ) } , } \end{array}
$$

where $\mathcal { P } = \{ s _ { t } , s _ { t + 1 } , \cdot \cdot \cdot , s _ { T } \}$ denote the selection trajectory of $t$ -th iteration, which ends at the terminal state $s _ { T }$ after one complete simulation. For simplicity, the notation omits the relationships $\mathcal { A }$ between states. Specifically, $\mathcal { G }$ is a subgraph of the knowledge graph $G$ , representing a given search space, and we utilize the structural entropy on this subgraph to approximate the state value.

Backpropagation. We update the statistics of each state in the tree that was traversed during the selection stage. Specifically, the back propagation process updates the value estimates and visit counts of all ancestor nodes along the trajectory $\mathcal { P }$ as shown in Figure 1d, ensuring leaf node evaluation informs higher-level decision-making. The updated rules are as follows:

$$
\begin{array} { c l c r } { { } } & { { } } & { { N ( s _ { t } ) \gets N ( s _ { t } ) + 1 , } } \\ { { } } & { { } } & { { Q ( s _ { t } , a ) \gets \displaystyle \frac { 1 } { N ( s _ { t } , a ) } \sum _ { i = 1 } ^ { N ( s _ { t } ) } \mathbb { I } _ { i } ( s _ { t } , a ) V _ { i } ( s _ { t } ) , } } \end{array}
$$

where $N ( s _ { t } , a )$ is the number of times relation action $a$ has been selected from state $s _ { t }$ , $N ( s _ { t } )$ is the number of times a simulation has been run from state $s _ { t }$ , and $\mathbb { I } _ { i } ( s _ { t } , a )$ is 1 if relation action $a$ was selected from state $s _ { t }$ on the $i$ -th simulation run from state $s _ { t }$ , or 0 otherwise.

# 3.3 Deficiency Knowledge Synthesis and Repair

As shown in Figure 1f to 1h, our framework leverages the trajectories with the highest SE values obtained via MCTS to guide synthetic data generation. Specifically, we prompt the LLM agent to synthesize a set of QA pairs based on the identified knowledge path on which the LLM shows high uncertainty, so that the knowledge deficiency of the LLM can be remedied by training on these QA pairs. Formally, as shown in Figures 5 and 6, given a trajectory $\mathcal { P } = \{ \bar { s } _ { 1 } , s _ { 2 } , . . . , s _ { T } \}$ , the prompt instructs the LLM to generate a question that focuses on $\mathcal { P }$ and an answer that logically explains on the relationship $\rho _ { t + 1 }$ between $s _ { t }$ and its neighboring entities $\mathcal { N } ( s _ { t } )$ in $\mathcal { P }$ . So that the synthesized QA pair can adhere to the underlying knowledge about the knowledge path and remedy the knowledge deficiency of the LLM. Furthermore, to maintain high data quality, we implement a multi-tiered evaluation mechanism that includes both heuristic rules and LLM-based judgments. Our quality standards encompass: Format Consistency: The generated QA pairs must strictly adhere to the predefined prompt template, ensuring that the structure, punctuation, and length conform to our specifications. This guarantees that the synthesized data maintains a uniform format that facilitates downstream processing. Logical Coherence: The QA pairs must exhibit clear and rational reasoning. The answer should provide a logically consistent explanation that reflects the relationships and context derived from the knowledge trajectory, ensuring that the data effectively captures and addresses the identified knowledge deficiencies. Hallucination Avoidance: The generated content must be grounded in the input trajectory. Specifically, all entities and facts mentioned in the QA pair must originate exclusively from the given trajectory, preventing the introduction of extraneous or unsupported information that could undermine the model’s reliability. Data samples that do not meet these criteria are filtered out through our evaluation mechanism A.1, thereby ensuring that only high-quality synthetic data is used to remediate the LLM’s knowledge gaps.

The training process can be divided into two stages: First, a knowledge injection stage, that aims to enrich the LLMs with deficiency medical knowledge $D _ { K }$ . Second, a medical instruction tuning stage, that tailors the model to align with the medical QA domain. (see Appendix A.3 for details).
