# 3 Methodology

## Figure caption (what the figure must convey)

Figure 2: Overview of HETEROGENEOUS SWARMS: starting with a swarm of graphs represented by continuous adjacency matrices and a swarm of LLMs, HETEROGENEOUS SWARMS rotates between role-step and weight-step. In the role-step, we decode continuous adjacency adjacencies into discrete graphs, call the LLMs in topological order to fulfill a task, evaluate on the utility function, and optimize the adjacency matrices with particle swarm optimization. In the weight-step, models are randomly assigned to positions in the best-found network, evaluated by their individual contribution through the JFK-Score, and then optimized with particle swarm optimization. PSO denotes particle swarm optimization (Sec 2), G-Decode denotes Algorithm 2, and $f$ denotes the utility function.

## Method section

# 3 Methodology

We propose HETEROGENEOUS SWARMS, jointly optimizing model roles and weights for multi-LLM systems. We employ PSO for the optimization, since it uniquely enables us to leverage multiple diverse collaboration patterns and specialized model checkpoints, composing their expertise and strengths in multi-LLM systens. Starting from a pool of LLM experts as input, HETEROGENEOUS SWARMS discovers a directed acyclic graph of models representing heterogeneous roles with adapted model weights, iteratively employing role-step and weight-step (Figure 2).

# 3.1 Role-step

Unlike existing work that often manually specifies model roles through prompt engineering [25, 116], we propose to learn a directed acyclic graph of input-output relationships. To this end, HETEROGENEOUS SWARMS operationalizes the optimization of model roles as a graph optimization problem: discovering and optimizing directed acyclic graphs (DAGs) of LLMs to call them in the topological order for collaborative generation. We envision swarm intelligence as a viable and flexible tool by letting multiple potential DAGs explore the search space of graphs to adapt to a given task and utility function.

To make discrete graphs compatible with particle swarm optimization (Sec 2) that optimizes continuous tensors, we first represent graphs by continuous adjacency matrices $\mathbf { A } \in \mathbb { R } ^ { n \times n }$ , where $a _ { i j }$ denotes the likelihood of a directed edge from model $\mathbf { x } _ { i }$ to model $\mathbf { x } _ { j }$ . We propose G-decode, an algorithm to decodinverse out degrees $\begin{array} { r } { k = \mathrm { t o p } \mathrm { - p } ( \{ 1 / \sum _ { j = 1 } ^ { n } a _ { i j } \} _ { i = 1 } ^ { n } ) } \end{array}$ ous As. We first select an end node , where top-p denotes top-p sampli $k$ based on [35]. We then iteratively select a remaining node based on out degrees $\begin{array} { r } { u = \mathrm { t o p } \mathrm { - p } ( \{ \sum _ { j = 1 } ^ { n } a _ { i j } \} ) } \end{array}$ and add an edge between $u$ and any existing node $v$ with probability $\frac { \exp ( a _ { u v } ) } { \sum _ { i \in \mathcal { E } } \exp ( a _ { u i } ) }$ , until all nodes are considered. Graphs decoded with G-decode are directed since we only add directed edges and they are acyclic since new nodes only connect to existing nodes in the graph. The resulted DAGs define an input-output mapping: given an input, we call LLMs in the topological order of G-decode(A), and the output of the end node becomes the output of the multi-LLM system (Algorithm 4).

We evaluate the utility of the continuous adjacency matrix by decoding it into a DAG, call the models in topological order, and evaluate its performance on the utility function $f$ . Concretely, we initialize a swarm of $N$ continuous adjacency matrices $\{ \mathbf { A } ^ { i } \} _ { i = 1 } ^ { N } \sim \mathcal { U } _ { n \times n } \mathbf ( 0 , 1 )$ . For one role-step, we decode and evaluate their utility $f ( \mathrm { G - d e c o d e } ( \mathbf { A } ^ { i } ) )$ and optimize the continuous As through swarm intelligence:

$$
\{ \mathbf { A } ^ { i } \} _ { i = 1 } ^ { N } , \mathbf { A } _ { b e s t }  \mathrm { P S O } ( \{ \mathbf { A } ^ { i } \} _ { i = 1 } ^ { N } , \{ f ( \mathrm { G \mathrm { - } d e c o d e } ( \mathbf { A } ^ { i } ) ) \} _ { i = 1 } ^ { N } )
$$

The resulting $\{ \mathbf { A } ^ { i } \} _ { i = 1 } ^ { N }$ after a single PSO step will represent graphs that slightly better adapt to the task $f$ .

# 3.2 Weight-step

While existing work often uses static models across tasks and contexts [120, 21], we posit that model weights could be optimized to adapt to the task as well as model roles in the DAG. However, it is challenging to quantify the utility of a single LLM in a multi-LLM system, so that model weight optimization is compatible with swarm intelligence. We propose JFK-score2, an algorithm to evaluate individual contribution in multi-LLM systems.

Concretely, given the best-found DAG in the role-step $\mathbf { A } _ { b e s t }$ and the pool of LLM experts $\{ { \bf x } _ { i } \} _ { i = 1 } ^ { n }$ we randomly select an LLM for each position in $\mathbf { A } _ { b e s t }$ to obtain an assignment $\mathcal { X }$ , where $\mathbf { A } _ { b e s t } \mid \mathcal { X }$

# Algorithm 2: JFK-score

Input: adjacency matrix $\mathbf { A } _ { b e s t }$ and models $\{ { \bf x } _ { i } \} _ { i = 1 } ^ { n }$   
for $i = 1$ to $M$ do sample assignment $\mathcal { X } ^ { i }$ by randomly select models in $\{ { \bf x } _ { i } \} _ { i = 1 } ^ { n }$ to fill each position in $\mathbf { A } _ { b e s t }$ utility $f ( \mathcal { X } ^ { i } ) = f ( \operatorname { G - d e c o d e } ( \mathbf { A } _ { b e s t } \mid \mathcal { X } ^ { i } ) )$   
end   
for $i = 1$ to $n$ do $\begin{array} { r } { \mathrm { J F K - s c o r e } ( \mathbf { x } _ { i } ) = \frac { \sum _ { j = 1 } ^ { M } \mathrm { c n t } _ { i , j } \times f ( \mathcal { X } ^ { i } ) } { \sum _ { j = 1 } ^ { M } \mathrm { c n t } _ { i , j } } } \end{array}$ , $\mathrm { c n t } _ { i , j }$ denotes the frequency of $\mathbf { x } _ { i }$ in assignment $\mathcal { X } ^ { j }$   
end   
return $\{ \mathrm { J F K - s c o r e } ( \mathbf { x } _ { i } ) \} _ { i = 1 } ^ { n }$

# Algorithm 3: Heterogeneous Swarms

Input: language models $\{ { \bf x } _ { i } \} _ { i = 1 } ^ { n }$ , utility function $f$   
sample $\{ \mathbf { A } ^ { i } \} _ { i = 1 } ^ { N } \sim \mathcal { U } _ { n \times n } ( 0 , 1 )$ =   
while $f$ is improving do // role-step / $\begin{array} { r l } & { \mathbf { A } ^ { i } \} _ { i = 1 } ^ { N } , \mathbf { A } _ { b e s t } \cdot \mathrm { - P S O } ( \{ \mathbf { A } ^ { i } \} _ { i = 1 } ^ { N } , \{ f ( \operatorname { G - d e c o d e } ( \mathbf { A } ^ { i } ) ) \} _ { i = 1 } ^ { N } ) } \\ & { \mathrm { / ~ w e i g h t - s t e p ~ } } \\ & { \mathbf { x } _ { i } \} _ { i = 1 } ^ { n } , \mathbf { x } _ { b e s t } \gets \mathrm { P S O } ( \{ \mathbf { x } _ { i } \} _ { i = 1 } ^ { n } , \{ \mathrm { J F K - s c o r e } ( \mathbf { x } _ { i } ) \} _ { i = 1 } ^ { n } ) } \end{array}$   
end   
return $\mathrm { \ddot { G } - d e c o d e } ( \mathbf { A } _ { b e s t } \mid \{ \mathbf { x } _ { i } \} _ { i = 1 } ^ { n } )$

represents an instantiated multi-LLM system. We repeat assignment $M$ times to obtain $\{ \mathcal X ^ { i } \} _ { i = 1 } ^ { M }$ and evaluate their utility $f ( \mathcal { X } ^ { i } ) = f ( \operatorname { G - d e c o d e } ( \mathbf { A } ^ { i } \mid \bar { \mathcal { X } } ^ { i } ) )$ . The individual contribution of model $\mathbf { x } _ { i }$ should then be the aggregate of utility weighted by model $i$ ’s frequency: we denote the frequency of $\mathbf { x } _ { i }$ in $\mathcal { X } ^ { j }$ as $\begin{array} { r } { \mathrm { c n t } _ { i , j } = \sum _ { k = 1 } ^ { n } \mathbb { 1 } ( \mathcal { X } _ { k } ^ { j } = \mathbf { x } _ { i } ) } \end{array}$ and the individual contribution score should be:

$$
\mathrm { J F K - s c o r e } ( \mathbf { x } _ { i } ) = \frac { \sum _ { j = 1 } ^ { n } \mathrm { c n t } _ { i , j } \times f ( \mathcal { X } ^ { i } ) } { \sum _ { j = 1 } ^ { n } \mathrm { c n t } _ { i , j } }
$$

In this way, JFK-score $\left( \mathbf { x } _ { i } \right)$ quantifies the individual contribution of model $\mathbf { x } _ { i }$ across multiple roles and collaboration partners. (Algorithm 2) We optimize model weights guided by their individual contribution with swarm intelligence:

$$
\{ \mathbf { x } _ { i } \} _ { i = 1 } ^ { n } , \mathbf { x } _ { b e s t }  \mathrm { P S O } ( \{ \mathbf { x } _ { i } \} _ { i = 1 } ^ { n } , \{ \mathrm { J F K - s c o r e } ( \mathbf { x } _ { i } ) \} _ { i = 1 } ^ { n } )
$$

HETEROGENEOUS SWARMS alternates between role-step and weight-step, iteratively optimizing model roles and weights in the multi-LLM system to adapt to the task $f$ . We present the overall procedure in algorithm 3.
