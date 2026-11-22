# 3 Methodology: DyFlow Framework

## Figure caption (what the figure must convey)

Figure 2: DyFlow dynamically constructs reasoning workflows by generating stage subgraphs based on the current task state. A high-level designer plans operator sequences, while a low-level executor executes them using memory. The designer is trained via supervised distillation and self-play preference optimization.

## Method section

# 3 Methodology: DyFlow Framework

In this section, we introduce DyFlow, a reasoning framework that constructs dynamic workflows through iterative subgoal planning and feedback integration. At each step, a designer generates a task-specific plan, represented as a stage subgraph, which is conditioned on the current context and intermediate outputs. This design enables DyFlow to adapt its reasoning trajectory in response to execution results, offering greater flexibility than static or template-based workflows.

# 3.1 Formalization of DyFlow Planning

To support our dynamic workflow construction, this subsection formalizes DyFlow’s planning mechanism, detailing its state representation, operator templates, and the structure of stage subgraphs.

DyFlow formulates complex reasoning tasks as a dynamic sequence of decision-making steps. Each task $p \in \mathcal P$ requires a series of interdependent actions to reach a solution. At every step $t$ , the system maintains a state $s _ { t }$ , which captures the complete context necessary for planning and execution. $s _ { t }$ includes the original task specification, previously generated plans $( G _ { 0 } , \dots , G _ { t - 1 } )$ , intermediate outputs such as partial answers or review verdicts, and any encountered errors. The process begins with an initial state $s _ { 0 }$ , containing only the task itself, and this state is progressively updated as the system executes each planning step.

Figure 2: DyFlow dynamically constructs reasoning workflows by generating stage subgraphs based on the current task state. A high-level designer plans operator sequences, while a low-level executor executes them using memory. The designer is trained via supervised distillation and self-play preference optimization.

DyFlow draws from a finite set of operator templates $\mathcal { O } = \{ O _ { 1 } , . . . , O _ { N } \}$ , each corresponding to a basic type of reasoning or execution step. These templates define reusable operations that can be instantiated according to context. At each step, DyFlow constructs a structured plan represented as a stage subgraph $G _ { t } = \overline { { ( V _ { t } , E _ { t } , v _ { \mathrm { s t a r t } } ^ { t } , C _ { \mathrm { e n d } } ^ { t } ) } }$ . This directed graph specifies a set of actions to execute: $V _ { t }$ contains operator instances, each instantiated from a template in $\mathcal { O }$ . Formally, an operator instance $o \in V _ { t }$ is defined as a tuple $o = ( O _ { k } , \phi , \psi )$ , where $O _ { k } \in \mathcal { O }$ is the template, $\phi$ is a fine-grained instruction tailored to the current context, and $\psi$ is a list of input keys referencing a global memory buffer $\mathcal { M }$ , which stores previous outputs as key–value pairs. This design allows operator instances to flexibly reuse information across reasoning steps. The edge set $E _ { t }$ encodes dependencies between these operations, $v _ { \mathrm { s t a r t } } ^ { t }$ marks the entry point of execution, and $C _ { \mathrm { e n d } } ^ { t }$ defines conditions for plan termination. A complete list of operator templates and their descriptions is provided in Appendix C.

A full task execution generates a trajectory $\tau = ( s _ { 0 } , G _ { 0 } , s _ { 1 } , G _ { 1 } , \dots , G _ { T - 1 } , s _ { T } )$ , where each state transition $s _ { t } \to s _ { t + 1 }$ results from executing the corresponding plan $G _ { t }$ . Execution halts when the system triggers a terminate action, reaches a predefined step limit $T _ { \mathrm { m a x } }$ , or encounters an unrecoverable error. Through this formulation, DyFlow supports fine-grained, context-aware reasoning that can adaptively refine its strategy as execution unfolds. A formal theoretical analysis of DyFlow’s performance under dynamic planning is included in Appendix B.

# 3.2 Planning and Execution Process

Building on the formal definition of DyFlow’s planning mechanism, this subsection describes the execution process, focusing on the interaction between the high-level designer and the low-level executor during task solving.

DyFlow employs a layered control structure that separates high-level planning from low-level execution, ensuring adaptability in task-solving. This design aligns broad objectives with precise actions, using the state’s context to inform decisions.

The designer, implemented as a policy $\pi _ { \theta }$ with parameters $\theta$ , manages strategic planning. At step $t$ , it obtains a condensed state summary $f _ { \mathrm { s u m m a r y } } ( s _ { t } )$ using GPT-4o-mini, then uses this summary to determine a subgoal and generate a stage subgraph $G _ { t }$ , selecting and configuring operator instances $( V _ { t } )$ to achieve it. Formally, the designer generates:

$$
G _ { t } \sim \pi _ { \theta } ( { \cdot } | f _ { \mathrm { s u m m a r y } } ( s _ { t } ) )
$$

Require: Task $p$ , templates $\mathcal { O }$ , designer $\pi _ { \theta }$ , executor $\pi _ { \mathrm { e x e c } }$ , budget $T _ { \mathrm { m a x } }$ , summarizer $f _ { \mathrm { s u m m a r y } }$   
Ensure: Final answer $s _ { T }$ and trajectory $\tau$   
1: $s _ { 0 } \gets \{ p \}$ ; $\tau  [ ]$ ; $\mathcal { M }  \{ \}$ $\triangleright$ initial state, trace, and empty memory dictionary   
2: for $t = 0$ to $T _ { \mathrm { m a x } } - 1$ do   
3: $z _ { t } \gets f _ { \mathrm { s u m m a r y } } ( s _ { t } ) ;$ ; $G _ { t } \sim \pi _ { \theta } ( \cdot | z _ { t } )$ $\triangleright$ summarize context and sample stage subgraph   
4: for each $o \stackrel { \cdot } { = } ( O _ { k } , \phi , \psi ) \in V _ { t }$ (topological order) do   
5: Retrieve inputs $[ \mathcal { M } [ k ] \ | \ k \in \psi ]$ ▷ $\psi$ is a list of keys, $\mathcal { M }$ is a dictionary   
6: $r  \pi _ { \mathrm { e x e c } } ( \phi , [ \mathcal { \dot { M } } [ k ] \ | \ k \in \psi ] )$   
7: Generate a unique key $k _ { r }$ for $r$ ▷ e.g., by operator id or execution order   
8: $\mathcal { M } [ k _ { r } ] \gets r$ ▷ store output in memory dictionary   
9: end for   
10: $s _ { t + 1 } \gets$ UpdateState $( s _ { t } , G _ { t } , \mathcal { M } )$ ; $\tau . \mathrm { a p p e n d } ( ( s _ { t } , G _ { t } ) )$ ▷ update state and record step   
11: if $C _ { \mathrm { e n d } } ^ { t }$ satisfied or TERMINATE then   
12: break $\triangleright$ stop if designer signals completion   
13: end if   
14: end for   
15: return $s _ { T }$ , $\tau$

where $G _ { t } = ( V _ { t } , E _ { t } , v _ { \mathrm { s t a r t } } ^ { t } , C _ { \mathrm { e n d } } ^ { t } )$ and each operator instance $o \in V _ { t }$ is defined as $o = ( O _ { k } , \phi , \psi )$ with $O _ { k } \in \mathcal { O }$ . The graph structure is designed to guide step-specific reasoning toward subgoal resolution.

Unlike prior frameworks such as AFlow, MaAS [12, 15], which implement control structures like branching or looping via explicit edge logic in code-based graphs, DyFlow adopts a designer-centric design. Instead of hardcoding control flow into the graph topology, we delegate all execution control to the designer. At each planning step, the designer observes the current state, including intermediate outputs, error signals, and planning history, and decides whether to proceed, revise, backtrack, or terminate. This allows DyFlow to simulate conditional and iterative behaviors (such as if-else statements or while loops) through repeated subgraph planning, without relying on manually defined edge logic. As a result, dynamic workflows emerge naturally from context-aware decision making, which simplifies graph construction and enhances flexibility across tasks.

The workflow executor translates this plan into action. Given $G _ { t }$ and $s _ { t }$ , it carries out the operator instances in $V _ { t }$ according to the dependencies in $E _ { t }$ , beginning with $v _ { \mathrm { s t a r t } } ^ { t } \in V _ { t }$ . For each operator $o = ( O _ { k } , \phi , \psi )$ , the executor retrieves required inputs from the memory buffer $\mathcal { M }$ according to $\psi$ , executes the operation via $\pi _ { \mathrm { e x e c } }$ , and appends the result back to $\mathcal { M }$ . The updated memory is then used to construct the next state $s _ { t + 1 } = \operatorname { E x e c u t o r } ( s _ { t } , G _ { t } )$ . This mechanism ensures both consistent information flow and persistent memory accumulation across planning steps. The full procedure is summarized in Algorithm 1, which outlines the iterative interaction between the designer and executor.

# 3.3 Distilled Self-Play Learning

While the executor requires no additional training and can be directly instantiated using existing LLMs, the designer is trained separately to develop strong planning capabilities. We train the designer policy $\pi _ { \theta }$ using a two-phase method that combines knowledge distillation with self-play preference optimization [22, 23, 24]. The goal is to enable the designer to construct context-sensitive subgoal plans that improve execution outcomes. While the executor remains fixed throughout, the designer is trained to dynamically generate structured reasoning workflows.

The learning process begins by generating trajectories $\tau = ( s _ { 0 } , G _ { 0 } , s _ { 1 } , G _ { 1 } , \dots , G _ { T - 1 } , s _ { T } )$ using the current or a past version of the policy $\pi _ { \theta }$ across a diverse set of tasks. Each trajectory is executed by the workflow executor, and its outcome is compared to the correct solution to assess success. For successful trajectories, all stage-subgraph pairs $( f _ { \mathrm { s u m m a r y } } ( s _ { t } ) , G _ { t } )$ are labeled as “preferred,” reflecting effective planning. For failed trajectories, the corresponding pairs are labeled as “discarded,” capturing planning errors. All positive and negative examples are derived from these self-play trajectories, enabling the designer to learn from its own performance.

In the first phase, knowledge distillation initializes $\pi _ { \theta }$ to generate reliable subgraphs. Using a dataset $D _ { \mathrm { S F T } } = \{ ( f _ { \mathrm { s u m m a r y } } ( s _ { t } ) , G _ { t } ^ { \mathrm { e x p e r t } } ) \}$ of high-quality subgraphs from successful trajectories to optimize:

$$
\begin{array} { r } { \mathcal { L } _ { \mathrm { S F T } } ( \theta ; D _ { \mathrm { S F T } } ) = - \mathbb { E } _ { ( s , G ^ { \mathrm { e x p e r t } } ) \sim D _ { \mathrm { S F T } } } \left[ \log \pi _ { \theta } ( G ^ { \mathrm { e x p e r t } } | f _ { \mathrm { s u m m a r y } } ( s ) ) \right] } \end{array}
$$

This process distills knowledge from successful trajectories, producing the reference policy $\pi _ { \mathrm { r e f } }$ for the next phase.

In the second phase, self-play preference optimization refines $\pi _ { \theta }$ to favor subgraphs that lead to successful outcomes using KTO [23]. Using a dataset $D _ { \mathrm { p r e f } } = \{ ( f _ { \mathrm { s u m m a r y } } ( s _ { t } ) , G _ { t } , l _ { t } ) \}$ , collected from self-generated trajectories produced by current or past policies, where $l _ { t } \in \{$ {preferred, discarded $\}$ indicates whether the subgraph is positive or negative based on the trajectory’s success, the optimization encourages effective planning:

$$
\begin{array} { r } { \mathcal { L } _ { \mathrm { p r e f } } ( \theta ; D _ { \mathrm { p r e f } } , \pi _ { \mathrm { r e f } } , \beta ) = \mathbb { E } _ { ( s , G , l ) \sim D _ { \mathrm { p r e f } } } \left[ L _ { \mathrm { p r e f } } ^ { \mathrm { s i n g l e } } ( p _ { \theta } , p _ { \mathrm { r e f } } , l ; \beta ) \right] . } \end{array}
$$

Here, $l \in$ {preferred, discarded $\}$ indicates whether the subgraph $G$ is effective or not, and $\beta$ is a hyperparameter controlling the strength of preference alignment. Here, $L _ { \mathrm { p r e f } } ^ { \mathrm { s i n g l e } }$ is computed based on whether each subgraph is labeled as preferred or discarded, with $\beta$ controlling the alignment strength between $\pi _ { \theta }$ and $\pi _ { \mathrm { r e f } }$ . By leveraging feedback from self-generated trajectories, this off-policy self-play phase ensures the designer makes context-sensitive, adaptive decisions. This iterative self-improvement strategy equips DyFlow to deliver robust and versatile reasoning capabilities across a wide range of applications.

Preference Optimization Strategy. We adopt trajectory-level supervision for preference optimization, using full execution success or failure as the training signal. Assigning fine-grained rewards to individual subgraphs is unreliable in complex reasoning tasks, where even well-formed plans may fail due to executor variability. For similar reasons, we avoid DPO-style pairwise ranking [24], as it is often infeasible to construct clear positive–negative plan pairs: execution outcomes depend on downstream decisions, and the better plan is not always evident from intermediate states. Online reinforcement learning poses additional challenges, reward signals are typically sparse and delayed, and using LLM-based judges introduces high variance due to inconsistent evaluations across steps.[25] In contrast, our offline self-play setup with KTO [23] provides a more stable learning process, enabling effective designer refinement from diverse execution trajectories.
