# 3 World Alignment by NeuroSymbolic Learning (WALL-E)

## Figure caption (what the figure must convey)

Figure 3: NeuroSymbolic Learning of Code Rules. WALL-E iteratively refines the symbolic knowledge with the agent’s actual trajectories in the environment and the world model’s predicted trajectories. The NeuroSymbolic learning takes 4 stages: (1) comparing predicted and actual trajectories; (2) learning new symbolic knowledge from real trajectories; (3) translating symbolic knowledge to code; and (4) Code rule set pruning via solving a maximum coverage problem.

## Method section

# 3 World Alignment by NeuroSymbolic Learning (WALL-E)

We consider a Partially Observable Markov Decision Process (POMDP) defined by $\mathcal { M } \ = \ ( \mathcal { S } , \mathcal { A } , \mathcal { O } , \rho , \mathcal { T } , \gamma )$ , where $s$ is the set of hidden (unobservable) states, $\mathcal { A }$ the action space, $\mathcal { O }$ the space of textual observations available to the agent, including possibly partial descriptions of the environment. The reward function $\rho : \mathcal { S } \times \mathcal { \bar { A } } \to \mathbb { R }$ assigns a scalar reward, $\mathcal { T } ( s _ { t + 1 } \mid s _ { t } , a _ { t } )$ defines transition dynamics, and $\gamma \in [ 0 , 1 ]$ is the discount factor. Since the agent cannot observe the true state $s _ { t }$ , it must act based on partial observations $o _ { t } \in \mathcal { O }$ .

# 3.1 NeuroSymbolic Learning of Code Rules

# 3.1.1 Stage 1: Exploration of Trajectory Data

To evaluate inconsistencies between the LLM world model and the real environment, we compare the environment-generated (real) trajectory $\tau ^ { \mathrm { r e a l } } = \{ \delta ^ { \mathrm { r e a l } } = ( o _ { t } , a _ { t } , o _ { t + 1 } ) \} _ { t = 0 } ^ { T }$ and the model-predicted trajectory $\tau ^ { \mathrm { p r e d i c t e d } } = \{ \delta ^ { \mathrm { p r e d i c t e d } } = ( o _ { t } , \bar { a } _ { t } , \hat { o } _ { t + 1 } ) \} _ { t = 0 } ^ { T }$ .

Specifically, our world model first predicts whether a transition will succeed or fail (binary classification), and then predicts the next observation $o _ { t + 1 }$ . This design choice is motivated by the fact that $o _ { t + 1 }$ can be attributed to the success or failure of an action. For example, if the action “craft a table” succeeds, the number of tables increases and the corresponding materials decrease in $o _ { t + 1 }$ . In contrast, directly predicting the full observation $o _ { t + 1 }$ regardless of the action’s consequence is more challenging and susceptible to noise from minor environmental details (e.g., weather or creature presence). Thus, we perform consistency checks on $o _ { t + 1 }$ and $\hat { o } _ { t + 1 }$ based on transition success/failure only. We then classify all transitions in τ predicted into two sets: correctly predicted transitions $\delta ^ { \mathrm { c o r } } \in { \mathcal { D } } ^ { \mathrm { c o r } }$ and incorrectly predicted transitions $\delta ^ { \mathrm { i n c } } \in { \mathcal { D } } ^ { \mathrm { i n c } }$ .

As shown in Step 1 of Figure 3, the real trajectories $\tau ^ { \mathrm { r e a l } }$ are used to induce code rules that align the LLM world model with the true environment (Sec. 3.1.2, 3.1.3). $\mathcal { D }$ incorrect then serves as a diagnostic set for pruning redundant or conflicting code rules via a maximum coverage problem (Sec. 3.1.4).

# 3.1.2 Stage 2: Learning Symbolic Knowledge

Extraction of Action Rules: Deterministic Transitions We use the LLM’s inductive reasoning to extract action rules from real tr ectories $\tau _ { t _ { - } k : t } ^ { \mathrm { r e a l } }$ , where $\tau _ { t - k : t } ^ { \mathrm { r e a l } }$ denotes the past $k$ real transitions $t$ $k$ defines a finite context window for the trajectory. These rules capture deterministic constraints in the environment and help enforce correct decision-making (an example is shown in the stage 2 of Figure 3). For example, an action rule might specify: “For action make, if table is not in near_objects, the action will fail.” Formally,

$$
\mathscr { R } _ { t } = f _ { \mathrm { L L M r u l e } } \Big ( \tau _ { t - k : t } ^ { \mathrm { r e a l } } \Big ) \cup \mathscr { R } _ { t - k }
$$

where $f _ { \mathrm { L L M r u l e } }$ is implemented by prompting an LLM to generate action rules (see Appendix B.1 for detailed prompt), and $\mathcal { R } = \{ r _ { 1 } , r _ { 2 } , . . . , r _ { | \mathcal { R } | } \}$ denotes the extracted rule set.

Knowledge Graph: Constraints in the POMDP We construct a knowledge graph $\mathcal { G } ^ { \mathrm { k n o w l e d g e } } =$ $( \nu , \mathcal { E } )$ to represent feasibility constraints and action prerequisites, where nodes $\nu$ are entities (e.g., materials, tools) and edges $\mathcal { E }$ denote symbolic relations. The graph is incrementally updated by merging new relations extracted from recent trajectories:

$$
\mathcal { G } _ { t } ^ { \mathrm { k n o w l e d g e } } ~  ~ \{ f _ { \mathrm { L L M k g } } ( \tau _ { t - k : t } ^ { \mathrm { r e a l } } ) ~ \cup ~ \mathcal { G } _ { t - k } ^ { \mathrm { k n o w l e d g e } } ,
$$

where $f _ { \mathrm { L L M k g } }$ prompts the LLM to extra on triples $\{ ( u , v , e ) \mid u , v \in \mathcal { V } , e \in \mathcal { E } \}$ om $\tau _ { t - k : t } ^ { \mathrm { r e a l } }$ $( u , v , e )$ $u$ another entity $v$ under the label $e$ , e.g., “require”, “consume”, and “enable”. For instance, if the LLM observes that item $A$ always fails to be created unless $x$ units of $B$ and $y$ units of $C$ are available, it induces the constraints $( B , A$ , require $x$ ) and $( C , A ,$ , require $y$ ).

Scene Graph: Complementing Partial Observations To handle partial observability in POMDPs, we construct a Scene Graph (SG) to augment the agent’s local observation with global context. Formally, $\mathcal { G } ^ { \mathrm { s c e n e } } = ( \nu , \mathcal { E } )$ , where $\nu$ represents observed entities (e.g., objects, locations), while $\mathcal { E }$ captures spatial relations such as “ownership”, “in” or “adjacency to”. For example, if the environment contains multiple rooms, and each room includes certain items, SG can record the specific items located in every room, complementing the agent’s local observation with global information. At each time step $t$ , we update the SG via:

$$
\mathcal { G } _ { t } ^ { \mathrm { s c e n e } } = f _ { \mathrm { s c e n e } } ( o _ { t } ) \cup \mathcal { G } _ { t - 1 } ^ { \mathrm { s c e n e } } ,
$$

where $f _ { \mathrm { s c e n e } }$ is a function that analyzes the agent’s observation $o _ { t }$ and generates a sub-graph recording the spatial relationships among entities present in $o _ { t }$ .

# 3.1.3 Stage 3: Translating Symbolic Knowledge to Compact Code Rules

Next, given the rules $\mathcal { R }$ and the graphs $\mathcal { G } ^ { \mathrm { k n o w l e d g e } }$ and $\mathcal { G } ^ { \mathrm { s c e n e } }$ (which, unless otherwise specified, refer to $\mathcal { R } _ { t }$ , $\mathcal { G } _ { t } ^ { \mathrm { k n o w l e d g e } }$ , and $\mathcal { G } _ { t } ^ { \mathrm { s c e n e } }$ , respectively, throughout the rest of the paper), we prompt the LLM fLLMcode to generate executable code rules as below (see Appendix B.2 for the detailed prompt):

$$
\mathcal { R } ^ { \mathrm { c o d e } } = f _ { \mathrm { L L M c o d e } } ( \mathcal { R } , \mathcal { G } ^ { \mathrm { k n o w l e d g e } } , \mathcal { G } ^ { \mathrm { s c e n e } } ) .
$$

An example rule $r _ { i } ^ { \mathrm { c o d e } } \in \mathcal { R } ^ { \mathrm { c o d e } }$ is shown on the right (all examples in Appendix D). Each rule returns: feedback $( f d ^ { \mathrm { c o d e } } )$ , success flag $( \hbar a g ^ { \mathrm { c o d e } } )$ , and suggestion $( s u g ^ { \mathrm { c o d e } } )$ . The flag indicates transition success, while feedback and suggestion guide corrective re-planning. These compact functions distill symbolic knowledge to enhance planning.

def CodeRule_example ( state , action , kg / sg ): tool $=$ action . get (" args " , {}) . get (" toolname " ) inventory $=$ state . get (" inventory " , {}) for res , amt in kg . get ( tool , {}) . items () : if inventory . get ( res , 0) $<$ a m t : return f" Action failed : Not enough { res }. " , False , f" Collect more { res }. " return " Success !" , True , ""

# 3.1.4 Stage 4: Code Rules Pruning

To ensure that the code rules derived from neuro-symbolic learning are correct, executable, and compact, we employ a multi-stage validation and pruning pipeline that integrates empirical testing with optimization.

As described earlier, our world model predicts the success or failure of environment transitions. Accordingly, each code rule evaluates transition feasibility in the form: “if [state, action conditions] then [transition success/failure], otherwise [null]” (see code format in Section 3.1.3). A rule is triggered when its conditions are satisfied, returning a non-null output. By comparing these predictions against collected transitions, we can systematically pruning rules through the following steps.

Each candidate rule is first tested against ground-truth transitions sampled from the real trajectory $\tau ^ { \mathrm { r e a l } }$ . If a rule misfires, producing outputs inconsistent with the true environment dynamics, it is immediately discarded. This ensures that only rules faithfully aligned with actual behavior remain. Next, they are checked for executability, each rule is run in a controlled environment, and any rule that raises a runtime or logical error is eliminated. Together, these two verification steps guarantee that only correct and executable rules remain in the pool.

After verification, we optimize the retained rule set using a maximum coverage objective. The goal is to prioritize rules that best explain and correct incorrectly predicted transitions $\mathcal { D } ^ { \mathrm { i n c } }$ . If a code rule $r _ { i } ^ { \mathrm { c o \bar { d } e } }$ corrects a mispredicted transition $\delta _ { j } ^ { \mathrm { i n c } }$ , we define that $\bar { \delta } _ { j } ^ { \mathrm { i n c } }$ is covered by $r _ { i } ^ { \mathrm { c o d e } }$ . Thus, we frame code rule selection as a maximum coverage problem, aiming to find a compact subset $\mathcal { R } ^ { * } \subseteq \mathcal { R } ^ { \mathrm { c o d e } }$ that maximally covers $\mathcal { D } ^ { \mathrm { i n c } }$ ,

$$
\mathcal { R } ^ { * } = \underset { \mathcal { R } \subseteq \mathcal { R } ^ { \mathrm { c o d e } } } { \arg \operatorname* { m a x } } | \bigcup _ { r ^ { \mathrm { c o d e } } \in \mathcal { R } } \mathcal { D } ^ { c o v } | , \mathrm { s . t . , } | \mathcal { R } | \leq l ,
$$

where $\mathcal { D } ^ { c o v }$ is the subset of transitions covered by code rules, i.e., $\begin{array} { r c l } { { \mathcal D } ^ { c o v } } & { \triangleq } & { \{ \delta ^ { \mathrm { i n c } } \in \begin{array} { c } { { \mathcal D } ^ { \mathrm { i n c } } } \end{array} \} } \end{array}$ $\delta ^ { \mathrm { i n c } }$ covered by $r ^ { \mathrm { c o d e } } \in \mathcal { R } ^ { \mathrm { c o d e } } \}$ . The parameter $l > 0$ is the limit of selected code rules, and we find that a large $l$ usually leads to better performance.

We solve this optimization problem using a greedy algorithm (see Appendix E). Through this process, we eliminate code rules covering only correct transitions, as they cannot address misalignments, and redundant code rules fully covered by more comprehensive ones (see Step 4 in Figure 3).

The NeuroSymbolic learning process consists of four stages: (1) comparing predicted and real trajectories, (2) extracting symbolic knowledge, (3) translating this knowledge into executable code rules, and (4) pruning the rules via verification and a maximum coverage objective. This procedure, defined as NSLEARNING(), yields a compact and effective rule set:

$$
\mathcal { R } ^ { \mathrm { c o d e } }  \mathrm { N S L E A R N I N G } ( \tau ^ { \mathrm { p r e d } } , \tau ^ { \mathrm { r e a l } } ) .
$$

The resulting rules enhance the LLM world model’s alignment and improve decision-making quality.

# 3.2 Model-Predictive Control for World Model-based LLM Agents

As shown in Figure 2, at each MPC step, the agent queries the LLM world model $f _ { \mathrm { L L M w m } }$ , asking, “What happens if I take action $a _ { t }$ in observation $o _ { t } ? ^  \}$ , the model generates the next observation $\hat { o } _ { t + 1 }$ , textual feedback $f b$ , detailed suggestion $s u g$ , and flag identifying action’s success/failure, according to the agent’s action $a _ { t }$ in $o _ { t }$ , as described below.

$$
\left( \hat { o } _ { t + 1 } , f b , s u g , f a g \right) = f _ { \mathrm { L L M w m } } ( o _ { t } , a _ { t } ) .
$$

To align predictions with the true environment dynamics, the code rules $\mathcal { R } ^ { \mathrm { c o d e } }$ derived from exploration are applied. Importantly, these code rules do not replace the LLM world model. Instead, they serve as corrective constraints that mitigate LLM’s residual misalignments, while the LLM itself already captures most of the environment dynamics and contributes essential prior knowledge for prediction. Specifically, the LLM’s outputs are verified against the rule set $\mathcal { R } ^ { \mathrm { c o d e } }$ , which can generate corrective feedback (fbcode, $( f b ^ { \mathrm { c o d e } } , s u g ^ { \mathrm { c o d e } } , f a g ^ { \mathrm { c o d e } } )$ (as discussed in Section 3.1.3). The final aligned output is handled by

$$
\begin{array} { r } { ( \hat { o } _ { t + 1 } , f b , s u g , f a g ) = \mathrm { A L I G N } \big ( \mathcal R ^ { \mathrm { c o d e } } , f _ { \mathrm { L L M w m } } , o _ { t } , a _ { t } \big ) , } \end{array}
$$

which internally combines the outputs of $f _ { \mathrm { L L M w m } }$ and $\mathcal { R } ^ { \mathrm { c o d e } }$ mentioned above. Concretel

$$
\mathrm { A L I G N } = \left\{ \begin{array} { l l } { f _ { \mathrm { L L M w m } } ( o _ { t } , a _ { t } , f b ^ { \mathrm { c o d e } } , s u g ^ { \mathrm { c o d e } } , \mathrm { } f a g ^ { \mathrm { c o d e } } ) , } & { \mathrm { i f ~ } f a g ^ { \mathrm { c o d e } } \neq \mathrm { } f l a g , } \\ { f _ { \mathrm { L L M w m } } ( o _ { t } , a _ { t } ) , } & { \mathrm { o t h e r w i s e } , } \end{array} \right.
$$

In the conflicting case $\displaystyle f l a g ^ { \mathrm { c o d e } } \neq { f l a g }$ , the world model is re-invoked with $f b ^ { \mathrm { c o d e } } , s u g ^ { \mathrm { c o d e } } , f a g ^ { \mathrm { c o d e } }$ to revise its prediction in line with code rules. We avoid using $\mathcal { R } ^ { \mathrm { c o d e } }$ ’s outputs directly, as they lack the

full context needed for the LLM agent to follow reliably (as shown in Section 3.1.3). If $\begin{array} { r } { \mathrm { ~ \it ~ \mathcal ~ { ~ \it ~ \mathcal ~ { ~ f ~ l ~ a ~ g ~ } ~ } ~ } = \mathrm { F a l s e } } \end{array}$ the agent uses the feedback and suggestions to revise its plan accordingly.

$$
a _ { t } \gets \mathrm { L L M A G E N T } \big ( o _ { t } , f b , s u g \big ) .
$$

This refinement loop continues until the proposed action passes verification or the replanning limit is hit (as shown in Algorithm 1). The entire MPC process is defined as:

$$
a _ { t } , \hat { o } _ { t + 1 } \gets \mathbf { M P C } ( o _ { t } , \mathcal { R } ^ { \mathrm { c o d e } } )
$$

Crucially, unlike conventional MPC methods that rely on computationally expensive action search methods such as cross entropy method (CEM) [30] and derivative-free optimization (DFO) [31], WALL-E leverages the rich prior knowledge and reasoning capabilities of pretrained LLMs to implement a highly efficient look-ahead optimizer (i.e., LLMAGENT $( \cdot ) _ { , }$ ), substantially reducing the search space and computational complexity, especially in complex or high-dimensional environments.

WALL-E alternately executes MPC and NeuroSymbolic learning. In each MPC phase, actions proposed by the LLM agent are predicted and validated by the world model using the code rules. Meanwhile, NeuroSymbolic learning continuously extracts and updates code rules from recent interactions, which are then integrated into the world model. The full procedure is in Algorithm 2.

# Algorithm 1 Model-Predictive Control (MPC)

# Algorithm 2 WALL-E

1: Input: $o _ { t }$ , Rcode   
2: Initialize: $f b \gets [ ]$ , $s u g \gets [ ]$ , $c o u n t \gets 0$   
3: repeat   
4: at ← LLMAGENT(ot, fb, sug) /\*eq.(10)\*/   
5: oˆt+1, fb, sug, flag ← $\mathrm { A L I G N } ( \mathcal { R } ^ { \mathrm { c o d e } } , f _ { \mathrm { L L M w m } } , o _ { t } , a _ { t } )$ /\*eq.(8)\*/   
6: count ← count + 1   
7: if f lag then   
8: break /\*Action accepted\*/   
9: end if   
10: until count $\geq$ REPLANLIMIT   
11: Output: $a _ { t }$ , $\hat { o } _ { t + 1 }$   
1: /\* NSLEARNING() in Sec. 3.1; MPC() in Sec. 3.2 \*/   
2: Initialize $R ^ { \mathrm { c o d e } }  \emptyset , \tau ^ { \mathrm { r e a l } } , \tau ^ { \mathrm { p r e d } }  \ [ ] , t $ 0, $o _ { 0 }  \mathrm { E N V } \big ( \big )$   
3: while ¬TASKCOMPLETE $\left( o _ { t } \right)$ and ¬AGENTDIED $\left( o _ { t } \right)$ do   
4: $a _ { t } , \hat { o } _ { t + 1 } \gets \mathbf { M P C } \big ( o _ { t } , \mathcal { R } ^ { \mathrm { c o d e } } \big ) / { * } \mathrm { e q . } ( 1 1 ) ^ { * } /$   
5: $o _ { t + 1 } \gets \mathrm { E N V } ( a _ { t } )$   
6: τ real . $\mathrm { A P P E N D } \big ( \big ( o _ { t } , a _ { t } , o _ { t + 1 } \big ) \big )$   
7: τ p $\cdot \mathrm { e d } _ { . \mathrm { A P P E N D } } \big ( \big ( o _ { t } , a _ { t } , \hat { o } _ { t + 1 } \big ) \big )$   
8: Rcode ← NSLEARNING(τ pred, τ real) /\*eq.(6)\*/   
9: t ← t + 1   
10: end while
