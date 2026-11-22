# 3 Reducing zs-POSGs to Transition-Independent zs-SGs

## Figure caption (what the figure must convey)

Figure 2: An influence diagram of a transition-independent, two-player, zero-sum stochastic game.

## Method section

# 3 Reducing zs-POSGs to Transition-Independent zs-SGs

This section presents the main contribution of this work: a lossless reduction from any zs-POSG to a strategically equivalent transition-independent zs-SG. The reduced model preserves the value function, equilibrium structure, and information constraints of the original zs-POSG, thereby enabling the exact transfer of dynamic programming principles and solution methods. The key insight behind this reduction is to factor the game into local planning processes, one for each player, while maintaining the strategic dependencies of the original interaction through a shared global state.

We reformulate the original zs-POSG as a planning process—a transition-independent zsSG—through two complementary perspectives. The centralised view casts it as a planning problem executed by an uninformed planner, a hypothetical central authority that selects joint decision rules without access to any observations. The decentralised view decomposes this process into two playerspecific focal planners, each reasoning independently over a single player’s sequence of decision rules. This planning process unfolds stage by stage. At each time step $t$ , the underlying global state is an uninformed occupancy state $x _ { t }$ : a distribution over hidden states, private action-observation histories, and public observations, induced by the sequence of decision rules $\boldsymbol { \theta } _ { t } \doteq ( d _ { 1 , 0 } , d _ { 2 , 0 } , \ldots , d _ { 1 , t - 1 } , d _ { 2 , t - 1 } )$ . This global state captures the full strategic context of the game but remains unobservable to either player. Instead, each player reasons over a local state $x _ { i , t }$ , defined as a player-specific occupancy set: the collection of uninformed occupancy states consistent with their own sequence of decision rules $( d _ { , 0 } , \dots , d _ { , t - 1 } )$ , regardless of the opponent’s choices. Based solely on this local state, player $j$ selects a decision rule $d _ { , t }$ and transitions to the next local state $\tau _ { i } ( x _ { i , t } , d _ { i , t } )$ , formed by appending the selected rule. This decentralised process continues until the planning horizon $\ell + 1$ is reached. At each step, the environment returns an immediate payoff $\rho ( x _ { t } , d _ { 1 , t } , d _ { 2 , t } )$ and updates the global state via $\tau ( x _ { t } , d _ { \cdot , t } , d _ { \cdot , t } )$ , both unobservable to the players. Crucially, each local state evolves independently of the opponent, and the current global state satisfies $\left\{ x _ { t } \right\} = x _ { 1 , t } \cap x _ { 2 , t }$ . These properties define a structured model known as a transition-independent zero-sum stochastic game $( z s { - } S G )$ , cf. Figure 2.

Figure 2: An influence diagram of a transition-independent, two-player, zero-sum stochastic game.

We first describe model $\mathcal { M } _ { j }$ for each player-specific focal planner—a single-agent planner that selects policies for player $j$ , based only on their own decision-rule history, with no access to observations or the opponent’s policy. This defines the least informed level of the planner hierarchy and serves as the local computational engine underlying decentralised dynamic programming within the zs-SG.

Definition 3.1. A player-specific focal planning process $\mathcal { M } _ { i } = ( \mathcal { X } _ { i } , \mathcal { F } _ { i } , \mathcal { D } _ { i } , \tau _ { i } , \rho _ { i } )$ consists of: a set $\mathcal { X } _ { j }$ of local states (occupancy sets); a set $\mathcal { F } _ { j } \subset \mathcal { X } _ { j }$ of (terminal) occupancy sets at stage $\ell + 1$ ; a set of decision rules $\Phi _ { j } ,$ a local transition operator $\tau _ { i } ( x _ { i } , d _ { i } ) = \{ \tau ( x , d _ { i } , d _ { - i } ) | x \in X _ { i }$ , $d _ { - i } \in \mathcal { D } _ { - i } \}$ , and a local payoff function, which is zero if $x _ { i } \in \mathcal { X } _ { i } \backslash \mathcal { F } _ { i }$ and $\rho _ { i } : x _ { i } \mapsto { \overline { { \mathsf { o p t } } } } _ { x \in x } g ( x )$ otherwise, where the operator opt corresponds to min for player 1 and max for player 2, and, for any uninformed occupancy state $x _ { t + 1 }$ , $\begin{array} { r } { g ( x _ { t + 1 } ) \doteq \mathbb { E } _ { ( s _ { 0 } , a _ { 1 , 0 } , a _ { 2 , 0 } , \ldots , s _ { t } , a _ { 1 , t } , a _ { 2 , t } , s _ { t + 1 } ) \sim \mathsf { P r } ( \cdot | x _ { t + 1 } ) } [ \sum _ { t ^ { \prime } = 0 } ^ { t } \gamma ^ { t ^ { \prime } } \cdot r ( s _ { t ^ { \prime } } , a _ { 1 , t ^ { \prime } } , a _ { 2 , t ^ { \prime } } ) ] . } \end{array}$ .

Having formalised the focal planning processes as $\mathcal { M } _ { 1 }$ and $\Re _ { 2 }$ , we now lift these constructions to define the transition-independent zero-sum stochastic game $\mathcal { M } ^ { \prime }$ , which governs the joint dynamics over uninformed occupancy states and their associated objective.

Definition 3.2. A transition-independent zero-sum stochastic game $\left( z s  – S G \right)$ is a tuple $\begin{array} { r l } { \mathrm { { \mathcal { M } } } ^ { \prime } } & { { } = } \end{array}$ $( \mathfrak { X } , \mathcal { F } , \mathfrak { M } _ { \mathrm { i } } , \mathfrak { M } _ { 2 } , \tau , \varphi , \rho , \ell , \gamma )$ , where $\mathcal { X }$ is the set of uninformed occupancy states; $\mathcal { F } \subset \mathcal { X }$ is the set of (terminal) uninformed occupancy states at stage $\ell + 1$ ; $\tau : ( x , d _ { 1 } , d _ { 2 } ) \mapsto x \prime$ is the global transition function, that is, for all hidden states ${ \mathfrak { s } } { \prime }$ , private action-observation histories $( h , a , z )$ for player $j _ { ; }$ , and public observation histories $( h _ { p u b } , w )$ ,

$\begin{array} { r } { x \prime ( s \prime , ( h _ { i } , a _ { i } , z _ { i } ) _ { i } , ( h _ { p u b } , w ) ) = \sum _ { s } x ( s , h _ { 1 } , h _ { 2 } , h _ { p u b } ) p ( s \prime , z _ { 1 } , z _ { 2 } , w | s , a _ { 1 } , a _ { 2 } ) \prod _ { i } d _ { i } ( a _ { i } | h _ { i } , h _ { p u b } ) ; } \end{array}$ $\varphi ( x _ { 1 } , x _ { 2 } ) = X$ , where $\{ x \} = x _ { 1 } \cap x _ { 2 } ; \rho : ( x , d _ { 1 } , d _ { 2 } ) \mapsto \mathbb { R }$ is the stage-wise payoff function, given by $\begin{array} { r } { \jmath ( X , d _ { 1 } , d _ { 2 } ) = \sum _ { s } \sum _ { h _ { 1 } , h _ { 2 } } \sum _ { h _ { \mathrm { s u b } } } X ( \pmb { s } , h _ { 1 } , h _ { 2 } , h _ { p u b } ) \sum _ { a , a _ { 2 } } d _ { 1 } ( a _ { 1 } | h _ { 1 } , h _ { p u b } ) d _ { 2 } ( a _ { 2 } | h _ { 2 } , h _ { p u b } ) r ( \pmb { s } , a _ { 1 } , a _ { 2 } ) ; } \end{array}$ $\ell + 1$ is the horizon and $\gamma \in [ 0 , 1 )$ the discount factor. Each component ${ \mathfrak { M } } _ { j }$ captures the planning process from the perspective of player $i ,$ , see Definition 3.1.

Having defined the transition-independent zs-SG $\mathcal { \mathrm { M } } ^ { \prime }$ , we now specify the objective of solving it. The goal is to find policies $\psi _ { 1 } : \mathcal { X } _ { 1 }  \mathcal { D } _ { 1 }$ and $\psi _ { 2 } \colon \Upsilon _ { 2 }   { \mathcal { D } } _ { 2 }$ that map player-specific occupancy sets to decision rules. These are occupancy-set dependent policies, tailored to the decentralised structure of the reduced game. Let $\Psi _ { j }$ denote the set of such policies for player $i .$ . Given an initial uninformed occupancy state $x _ { 0 } = b$ and initial occupancy sets $X _ { 1 , 0 } = X _ { 2 , 0 } = \{ b \}$ , the expected cumulative discounted payoff under joint policy $( \psi _ { 1 } , \psi _ { 2 } )$ is defined as

$$
\begin{array} { r } { \pmb { \nu } _ { \psi _ { 1 } , \psi _ { 2 } } ^ { \prime } ( b ) \doteq \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } \cdot \rho ( x _ { t } , d _ { 1 , t } , d _ { 2 , t } ) | x _ { t } = \varphi ( x _ { 1 , t } , x _ { 2 , t } ) , d _ { i , t } = \psi _ { i } ( x _ { i , t } ) , x _ { i , t } = \tau _ { i } ( x _ { i , t - 1 } , d _ { i , t - 1 } ) . } \end{array}
$$

Player 1 seeks to maximise this quantity, while player 2 aims to minimise it. We now show that the reduced game $\mathcal { \mathrm { M } } ^ { \prime }$ admits a well-defined value and satisfies the minimax property, enabling us to reason about optimal policies via standard game-theoretic principles.

Lemma 1. The reduced game $\mathcal { { M } ^ { \prime } }$ admits a well-defined value $v _ { * } ^ { \prime } ( b )$ , which satisfies the minimax identity: $\begin{array} { r } { V _ { * } ^ { \prime } ( b ) = \mathsf { m i n } _ { \psi _ { 2 } \in \Psi _ { 2 } } \mathsf { m a x } _ { \psi _ { 1 } \in \Psi _ { 1 } } V _ { \psi _ { 1 } , \psi _ { 2 } } ^ { \prime } ( b ) = \mathsf { m a x } _ { \psi _ { 1 } \in \Psi _ { 1 } } \mathsf { m i n } _ { \psi _ { 2 } \in \Psi _ { 2 } } V _ { \psi _ { 1 } , \psi _ { 2 } } ^ { \prime } ( b ) . } \end{array}$ .

The objective in solving $\mathcal { M } ^ { \prime }$ is to compute an optimal policy $\psi _ { j } ^ { * }$ for each player $j$ such that

$$
\begin{array} { r } { \mathfrak { m i n } _ { \psi _ { 2 } \in \Psi _ { 2 } } V _ { \psi _ { 1 } ^ { * } , \psi _ { 2 } } ^ { \prime } ( b ) = \mathfrak { m a x } _ { \psi _ { 1 } \in \Psi _ { 1 } } V _ { \psi _ { 1 } , \psi _ { 2 } ^ { * } } ^ { \prime } ( b ) = V _ { * } ^ { \prime } ( b ) . } \end{array}
$$

We now formally state our main theoretical result, which establishes that the reduced game satisfies the lossless reduction criteria introduced above.

Theorem 1. The reduced game $\mathcal { M } ^ { \prime }$ constitutes a lossless reduction of the original zs-POSG M.

This reformulation preserves the strategic structure of the original zs-POSG while enabling dynamic programming across a hierarchy of planners, avoiding explicit reasoning over joint policy spaces and supporting scalable, $\varepsilon$ -exact solution methods.

# B Reducing zs-POSGs to Transition-Independent zs-SGs

# B.1 Proof of Lemma 1

Lemma 1. The reduced game $\mathcal { { M } ^ { \prime } }$ admits a well-defined value $v _ { * } ^ { \prime } ( b )$ , which satisfies the minimax identity: $\begin{array} { r } { V _ { * } ^ { \prime } ( b ) = \mathsf { m i n } _ { \psi _ { 2 } \in \Psi _ { 2 } } \mathsf { m a x } _ { \psi _ { 1 } \in \Psi _ { 1 } } V _ { \psi _ { 1 } , \psi _ { 2 } } ^ { \prime } ( b ) = \mathsf { m a x } _ { \psi _ { 1 } \in \Psi _ { 1 } } \mathsf { m i n } _ { \psi _ { 2 } \in \Psi _ { 2 } } V _ { \psi _ { 1 } , \psi _ { 2 } } ^ { \prime } ( b ) . } \end{array}$ .

Proof. The proof shows that any occupancy-set dependent policy induces a valid behavioural strategy, thereby enabling the application of the minimax theorem. Let $\psi _ { i } \colon x _ { i , t } \mapsto d _ { i , t }$ be an occupancy-set dependent policy for player $j .$ , assigning a decision rule at each occupancy set $x _ { i , t }$ . This induces a behavioural strategy $\pi _ { j }$ in the extensive-form game associated with the zs-POSG. The construction is recursive. Let $x _ { \mathrm {  { \vert , 0 } } }$ denote the initial occupancy set induced by the prior $\{ b \}$ . At each stage $t = 0 , \ldots , \ell$ , define: $\dot { d } _ { i , t } \dot { = } \psi _ { i } ( X _ { i , t } )$ , and for all $( h _ { i , t } , h _ { \mathrm { p u b } , t } ) \in \mathcal { H } _ { i , t } \times \mathcal { H } _ { \mathrm { p u b } , t }$ , define: $\pi _ { \mathit { i } } ( \cdot | h _ { \mathit { i } , t } , h _ { \mathrm { p u b } , t } ) \doteq$ $d _ { i , t } ( \cdot | h _ { i , t } , h _ { \mathrm { p u b } , t } )$ . The next occupancy set is obtained by the deterministic transition $X _ { i , t + 1 } = \tau _ { i } ( X _ { i , t } , d _ { i , t } )$ This construction yields a behavioural strategy $\pi _ { j }$ that is fully defined across all stages, consistent with the player’s local information, and realisable in the extensive-form game associated with the zsPOSG. Since the game has perfect recall, the equivalence between behavioural and mixed strategies holds [Kuhn, 1953], and thus the minimax theorem [Neumann, 1928, Sion, 1958] applies to the reduced game $\mathcal { \mathrm { M } } ^ { \prime }$ by turning it into a normal-form game where actions are pure strategies–also known as deterministic history-dependent policies [Delage et al., 2023]. This concludes the proof. □

# B.2 Proof of Theorem 1

Theorem 1. The reduced game $\mathcal { M } ^ { \prime }$ constitutes a lossless reduction of the original zs-POSG M.

Proof. The proof verifies that the reduced game $\mathcal { M } ^ { \prime }$ satisfies the three criteria of a lossless reduction from the original zs-POSG $\mathcal { M }$ . Let $( \psi _ { 1 } , \psi _ { 2 } )$ be a joint policy in the reduced game. The value of $\mathcal { M } ^ { \prime }$ under this policy, starting from the initial uninformed occupancy state $x _ { 0 } = b$ , is given by:

$$
\begin{array} { r l } & { V _ { \psi _ { 1 } , \psi _ { 2 } } ^ { \prime } ( b ) \doteq \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } \cdot \rho ( x _ { t } , d _ { 1 , t } , d _ { 2 , t } ) | x _ { t } = \varphi ( x _ { 1 , t } , x _ { 2 , t } ) , d _ { i , t } = \psi _ { i } ( x _ { i , t } ) , x _ { i , t } = { \tau _ { i } } ( x _ { i , t - 1 } , d _ { i , t - 1 } ) } \\ & { \qquad = \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } \cdot { \mathbb { E } } _ { ( s _ { t } , a _ { 1 , t } , a _ { 2 , t } ) \sim { \mathrm { P r } } ( \cdot | x _ { t } , d _ { 1 , t } , d _ { 2 , t } ) } [ r ( s _ { t } , a _ { 1 , t } , a _ { 2 , t } ) ]  } \\ & { \qquad = \sum _ { t = 0 } ^ { \ell } { \mathbb { E } } _ { ( s _ { 0 } , \ldots , s _ { \ell } , a _ { 1 , 0 , t } , a _ { 2 , 0 , t } ) \sim { \mathrm { P r } } ( \cdot | b , d _ { 1 , 0 , \ell } , d _ { 2 , 0 , \ell } ) } [ \gamma ^ { t } \cdot r ( s _ { t } , a _ { 1 , t } , a _ { 2 , t } ) ] } \\ & { \qquad = \sum _ { t = 0 } ^ { \ell } { \mathbb { E } } _ { ( s _ { 0 } , \ldots , s _ { \ell } , a _ { 1 , 0 , \ell } , a _ { 2 , 0 , \ell } ) \sim { \mathrm { P r } } ( \cdot | b , \pi _ { 1 } , \pi _ { 2 } ) [ \gamma ^ { t } \cdot r ( s _ { t } , a _ { 1 , t } , a _ { 2 , t } ) ] \doteq { \cal V } _ { \pi _ { 1 } , \pi _ { 2 } } ( b ) } } \end{array}
$$

Equations (1)–(3) follow from the definition of $\rho$ , linearity of expectation, and the mapping $\pi _ { j } =$ $( d _ { \cdot , 0 } , \ldots , d _ { \cdot , \ell } )$ induced by $\psi _ { j }$ . This establishes value preservation.

If we let $( \psi _ { 1 } ^ { * } , \psi _ { 2 } ^ { * } )$ be an optimal strategy in $\mathcal { { M } ^ { \prime } }$ , then for any $\psi _ { i } \in \Psi _ { i }$ ,

$$
V _ { \psi _ { 1 } , \psi _ { 2 } ^ { * } } ^ { \prime } ( b ) \leq v _ { \psi ^ { * } , \psi _ { 2 } ^ { * } } ^ { \prime } ( b ) \leq v _ { \psi ^ { * } , \psi _ { 2 } } ^ { \prime } ( b ) .
$$

Let $\psi _ { i } ( x _ { i , t } ) ~ = ~ d _ { i , t }$ , with $d _ { i , t } ( \cdot | h _ { i , t } ) ~ = ~ \pi _ { i } ( \cdot | h _ { i , t } )$ , where $x _ { i , t }$ is the occupancy set summarising $( d _ { , 0 } , \dots , d _ { , t - 1 } )$ . Then, by (3) and (4), for any $\pi _ { j } \in \Pi _ { j }$ ,

$$
v _ { \pi _ { 1 } , \pi _ { 2 } ^ { * } } ( b ) \leq v _ { \pi _ { 1 } ^ { * } , \pi _ { 2 } ^ { * } } ( b ) \leq v _ { \pi _ { 1 } ^ { * } , \pi _ { 2 } } ( b ) ,
$$

which confirms equilibrium correspondence.

Conversely, any joint policy $( \pi _ { 1 } , \pi _ { 2 } )$ in the original game induces decision-rule sequences $( d _ { i , 0 } , \ldots , d _ { i , \ell } )$ , which define an occupancy-set dependent policy $\psi _ { j }$ such that $\psi _ { i } ( x _ { i , t } ) = d _ { , t }$ . By the same construction, v ′ψ ,ψ ( $v _ { \psi _ { 1 } , \psi _ { 2 } } ^ { \prime } ( b ) = \stackrel {  } { v } _ { \pi _ { 1 } , \pi _ { 2 } } ( b )$ , which ensures that all equilibria and values in the original game are preserved in the reduced game.

Finally, the definition of admissible decision rules $\widetilde { \Phi } _ { i , t }$ for $\mathcal { \mathrm { M } } ^ { \prime }$ at each stage $t$ and player $j$ remains unchanged with respect to admissible decision rules for the original game $\mathcal { M }$ :

$$
\begin{array} { r } { \widetilde { \boldsymbol { \mathrm { \Phi } } } _ { j , t } = \boldsymbol { \mathrm { \Phi } } _ { j , t } . } \end{array}
$$

The reduction preserves the original observation structure and introduces no informational asymmetry, ensuring that the information structure is preserved.

Combining (3), (5), and (6), we conclude that $\mathcal { M } ^ { \prime }$ is a lossless reduction of $\mathcal { M }$ .

# C Solving Transition-Independent zs-SGs via A Hierarchy of Planners

# C.1 Proof of Theorem 2

Theorem 2. The optimal state-value function $v _ { i , * } \colon \mathcal { X } _ { i } \to \mathbb { R }$ of $\textstyle { \mathcal { M } } _ { i }$ satisfies Bellman’s optimality equations: $v _ { { \mathrm { , * } } } ( x _ { i } ) = \rho _ { i } ( x _ { i } )$ if $x _ { i } \in { \mathcal F } _ { j } ,$ , and $V _ { \smash { j , * } } ( X ) = \mathrm { o p t } _ { \smash { d \in \mathscr { D } _ { i } } } V _ { \smash { j , * } } ( \tau _ { i } ( X , d _ { i } ) )$ otherwise; with an optimal policy given by $\psi _ { i } ^ { \ast } : X _ { i } \mapsto \mathsf { a r g o p t } _ { d _ { i } \in \mathcal { D } _ { i } } V _ { i , \ast } ( \tau _ { i } ( X _ { i } , d _ { i } ) )$ , where the optimisation operator opt corresponds to max for player 1 and min for player 2.

Proof. We prove the theorem by induction on the number of remaining stages until the planning horizon $\ell + 1$ , starting from a focal occupancy set $\boldsymbol { x } _ { i , t } \in \mathcal { X } _ { i }$ .

Base case (stage $t = \ell + 1$ ): At the final decision stage, the focal planner reaches a terminal occupancy set $\pmb { \chi } _ { i , \ell + 1 } \in \mathcal { F } _ { i }$ . By definition, the expected return from this state is the terminal reward:

$$
v _ { i , * } ( x _ { i , \ell + 1 } ) = \rho _ { i } ( x _ { i , \ell + 1 } ) ,
$$

which matches the first part of the optimality equations.

Inductive step: Suppose Bellman’s optimality equation holds at stage $t + 1$ for all $\boldsymbol { X } _ { i , t + 1 } \in \mathcal { X } _ { i }$ , i.e.,

$$
\begin{array} { r } { V _ { i , * } \bigl ( X _ { i , t + 1 } \bigr ) = \left\{ \begin{array} { l l } { \rho _ { i } \bigl ( X _ { i , t + 1 } \bigr ) } & { \mathrm { i f ~ } X _ { i , t + 1 } \in \mathcal { F } _ { i } , } \\ { \mathsf { o p t } _ { d _ { i , t + 1 } \in \mathcal { D } _ { i } } { V } _ { i , * } \bigl ( \tau ; ( X _ { i , t + 1 } , d _ { i , t + 1 } ) \bigr ) } & { \mathrm { o t h e r w i s e } . } \end{array} \right. } \end{array}
$$

Now consider stage $t .$ . The planner must choose a decision rule $d _ { i , t } \in \mathcal { D } _ { i }$ , transitioning to $x _ { i , t + 1 } =$ $\tau _ { i } ( x _ { i , t } , d _ { , t } )$ , and then continuing optimally from there. The value of applying the optimal continuation policy in policy space $\Pi _ { j , t }$ from occupancy set $x _ { i , t }$ is:

$$
\begin{array} { r l } & { V _ { i , * } \big ( X _ { i , t } \big ) = \mathsf { o p t } _ { \psi _ { i , t } \in \Psi _ { i , t } } V _ { i , \psi _ { i , t } } \big ( X _ { i , t } \big ) } \\ & { \qquad = \mathsf { o p t } _ { d _ { i , t } \in \mathcal { D } _ { i , t } } \mathsf { o p t } _ { \psi _ { i , t + 1 } \in \Psi _ { i , t + 1 } } V _ { i , \psi _ { i , t + 1 } } \big ( \tau _ { i } ( X _ { i , t } , d _ { i , t } ) \big ) } \\ & { \qquad = \mathsf { o p t } _ { d _ { i , t } \in \mathcal { D } _ { i , t } } V _ { i , * } \big ( \tau _ { i } ( X _ { i , t } , d _ { i , t } ) \big ) , } \end{array}
$$

which proves the recursive part of Bellman’s optimality equation.

Conclusion: By induction, Bellman’s optimality equations hold at all stages $t = \ell , \ell - 1 , \ldots , 0 .$ . The greedy policy $\psi _ { i } ^ { * } ( x _ { i , t } ) \in \mathsf { a r g o p t } _ { d _ { i , t } \in \mathcal { D } _ { i , t } } V _ { i , * } ( \tau _ { i } ( x _ { i , t } , d _ { i , t } ) )$ selects the optimising decision rule at each stage and is therefore optimal. □

# C.2 Proof of Theorem 3

Theorem 3. The optimal state-value function $v _ { * } \colon \mathcal { X }  \mathbb { R }$ of $\mathcal { M } ^ { \prime }$ satisfies Bellman’s optimality equations: $v _ { * } ( x ) = 0$ if $x \in { \mathcal { F } }$ , and $\begin{array} { r } { V _ { * } ( X ) = \mathsf { m a x } _ { d _ { 1 } \in \mathcal { D } _ { 1 } } \mathsf { m i n } _ { d _ { 2 } \in \mathcal { D } _ { 2 } } \left[ \rho ( X , d _ { 1 } , d _ { 2 } ) + \gamma V _ { * } ( \tau ( X , d _ { 1 } , d _ { 2 } ) ) \right] } \end{array}$ otherwise. For player $i$ , the value of their focal planner at occupancy set $X _ { j }$ at stage $t$ is given by:

$$
V _ { i , * } \bigl ( X _ { i } \bigr ) = \overline { { \mathrm { o p t } } } _ { x \in { \boldsymbol { x } } _ { i } } [ g ( x ) + \gamma ^ { t } V _ { * } ( x ) ] , \quad \forall x _ { i } \in \mathcal { X } _ { i } .
$$

Proof. We proceed by induction on the number of remaining stages until the horizon $\ell + 1$ , starting from any uninformed occupancy state $x \in \mathcal { X }$ .

Base case $( t = \ell + 1 )$ ): By construction, all terminal states $x \in { \mathcal { F } }$ yield no further payoff. Thus, the expected cumulative reward is zero: $v _ { * } ( x ) = 0$ , for all $x \in { \mathcal { F } }$ .

Inductive step: Assume that the optimal value satisfies Bellman’s equation at stage $t + 1$ , i.e.,

$$
\begin{array} { r } { V _ { * } ( X ) = \mathsf { m a x } _ { d _ { \mathsf { i } } \in \mathscr { D } _ { 1 } } \mathsf { m i n } _ { d _ { \mathsf { i } } \in \mathscr { D } _ { \Sigma } } [ \rho ( X , d _ { 1 } , d _ { \mathsf { i } } ) + \gamma V _ { * } ( \tau ( X , d _ { 1 } , d _ { \mathsf { i } } ) ) ] \quad \mathrm { f o r ~ a l l ~ } x \mathrm { ~ w i t h ~ } \ell - t - 1 \mathrm { ~ s t a g e s } \{ \mathsf { m a x } _ { d _ { \Sigma } } \} , } \end{array}
$$

Now consider an uninformed occupancy state $x$ at stage $t .$ . The planner selects a joint decision rule $( d _ { \parallel } , d _ { \perp } )$ , leading deterministically to the next state $\tau ( x , d , d _ { \mathrm { 2 } } )$ . The expected cumulative reward is the sum of the immediate stage return and the discounted future value:

$$
\begin{array} { r l } { V _ { < } ( X ) } & { = \underset { \stackrel { \mathrm { R e } } { \tau } , \{ \tau \} , \{ \tau \} , \{ \tau \} , \{ \tau \} , \{ \tau \} , , \ \{ \tau \} , , \ \{ \tau \} , \{ \tau \} , \ } \\ & { = \underset { \stackrel { \mathrm { T e } } { \tau } , \{ \tau \} , \{ \tau \} , \ \tau , \tau _ { 2 } , \ \ \tau _ { 1 , 4 } , \ \tau } { \mathrm { m i n } } , \quad V _ { \tau ; \tau ; \tau _ { 2 , 4 } , \tau _ { 2 } , \ \tau _ { 1 , 4 } , \tau _ { 1 , 4 } , \tau _ { 1 , 5 } , \tau _ { 2 , 2 } , \{ X } } , \quad \mathrm { ( b y ~ l i ~ ~ } \tau _ { 1 , \tau _ { 2 , 4 } , \tau _ { 2 } , \tau _ { 1 , 4 } , \tau _ { 1 } } ) } \\ & { = \underset { \stackrel { \mathrm { R e } } { \tau } , \{ \tau \} , \ \tau , \ \tau _ { 1 , 4 } , \tau \leq T _ { 3 , 4 } } { \mathrm { m i n } } , \quad \mathrm { ~ m i n } } \\ &  \mathrm { B o t s } e ^ { \tau _ { 4 } \tau _ { 1 , 4 } } \ \underset { \leq \tau } { \tau \} , \ \ \mathrm { T m a x } , \ \ \mathrm { f l u a } , \ \ \mathrm { T m a x } , \ \ \mathrm { f l u } , \ \ \mathrm { T m i n } , \ \ \mathrm { m i n } } \\ & { \mathrm { S i n s e } ^ { \tau _ { 4 } \tau _ { 1 , 4 } } \ \underset {  { \tau \ } , \tau \ } { \mathrm { m i n } } , \ \ \mathrm { ~ m i n } } \\ & { = \mathrm { B i n s e } ^ { \tau _ { 4 } \tau _ { 1 , 5 } \tau _ { 1 , 4 } } \ \underset {  { \tau \ } , \tau \ } { \mathrm { m i n } } , \ \ \mathrm { f l u a x } , \ \mathrm { f l u a l } , \ \ \mathrm { T m i n } , \ \mathrm { ~ m i n } } \\ & { = \underset { \int M _ { \tau _ { 2 , 4 } , \tau \geq 0 } } { \mathrm { m i n } } , \ \mathrm { f l u a x } , \ \mathrm { f l u a l } , \ \mathrm { m i n } } \\ &  = \underset { \int M _ { \tau _ { 2 , 4 } , \tau \geq 0 } } { \mathrm { m i n } } , \ \mathrm { f l u a l } , \ \mathrm { f l u a l } , \ \mathrm { f l u a l } , \ \mathrm  f l \end{array}
$$

which confirms the recursive Bellman’s optimality equations for the uninformed planner.

For each player $j$ , recall that the value of $\mathcal { M } _ { j }$ at occupancy set $\pmb { \chi } _ { j }$ at stage $t$ is defined as the worst-case expected return under any possible realisation of the opponent’s strategy:

$$
\begin{array} { r l } { V _ { i , * } ( x _ { i } ) = \operatorname { o p t } _ { \pi _ { i , i \in \Pi _ { i } } } V _ { i , \pi _ { i } , i } ( x _ { i } ) , \quad \mathrm { ( b y ~ d e f i n i t i o n ) } } \\ { = } & { \operatorname { p } \mathbf { f } _ { \pi _ { i , i \in \Pi _ { i } } , \rho } \underline { { \rho } } ( X _ { i , \ell + 1 } ) | X _ { i , \ell + 1 } = \mathcal { T } _ { i } \left( \tau _ { i } \left( \dots , \tau _ { i } ( \tau _ { i } ( X _ { i } , d _ { i } , t _ { i } ) , d _ { i , t + 1 } ) \dots \right) , d _ { i , \ell } \right) } \\ { = } & { \operatorname { o p t } _ { \pi _ { i , i \in \Pi _ { i } } } \operatorname { o p t } _ { X _ { i , * + 1 } \in X _ { i , i \in \mathcal { A } _ { i , t + 1 } } } g ( X _ { \ell + 1 } ) } \\ { = } & { \operatorname { o p } \mathbf { f } _ { \pi _ { i , i \in \Pi _ { i } } } \operatorname { o p } \mathbf { f } _ { X _ { \ell + 1 } \in \tau _ { i } ( X _ { i , \ell } , d _ { i , \ell } ) } g ( X _ { \ell + 1 } ) } \\ { = } & { \operatorname { o p t } _ { \pi _ { i , i \in \Pi _ { i } } } \operatorname { o p t } _ { X _ { \ell } \in X _ { i , \ell } } \operatorname { o p t } _ { d _ { i , \ell } \in \mathcal { C } ^ { - 1 } , \dots , \ell } g ( \tau ( X _ { \ell } , d _ { i , \ell } , d _ { i , \ell } ) ) } \\ { = } & { \operatorname { o p t } _ { \pi _ { i , \ell } \in \Pi _ { i , i } } \operatorname { o p t } _ { X _ { \ell } \in X _ { i , \ell } } \operatorname { o p t } _ { d _ { i - i , \ell } \in \mathcal { D } - \dots , \ell } [ g ( X _ { \ell } ) + \gamma ^ { \ell } \cdot \rho ( X _ { \ell } , d _ { i , \ell } , d _ { i , \ell } ) ] } \\ { = } &  \operatorname { o p t } _ { \pi _ { i , \ell } \in \Pi _ { i , i } } \operatorname { o p t } _ { X _ { \ell } \in X _ { i , \ell } } \operatorname { o p t } _ { d _ { i - i , \ell } \in \mathcal { D } - \dots , d _ { i } } [ Q ( X _ { \ell } ) \end{array}
$$

Observe that any two min or two max operators can be swapped freely. Moreover, a min and a max operator can be interchanged when both appear in the innermost (rightmost) positions. With appropriate ordering of operations, this flexibility allows arranging the optimisation operators in any desired sequence. It then follows that:

$$
\begin{array} { r l } & { v _ { i , * } ( X _ { i } ) = \overline { { \mathsf { o p t } } } _ { x \in { \cal x } _ { i } } g ( x ) + \gamma ^ { t } \mathsf { o p t } _ { \pi _ { i , t } \in \Pi _ { i } } \overline { { \mathsf { o p t } } } _ { \pi _ { - i , t } \in \Pi _ { - i , t } } v _ { \pi _ { i , t } , \pi _ { - i , t } } ^ { \prime } ( x ) , \quad \mathrm { ( s w a p ~ o p t ~ a n d ~ \overline { { \mathsf { o p t } } } ) } } \\ & { \qquad = \overline { { \mathsf { o p t } } } _ { x \in { \cal x } _ { i } } \left[ g ( x ) + \gamma ^ { t } v _ { * } ( x ) \right] , } \end{array}
$$

where $\overline { { \mathsf { o p t } } }$ is min for $j = 1$ and max for $1 = 2$ . This concludes the connection between the focal value function and that of the uninformed planner.

Conclusion: By induction, $v _ { * }$ satisfies Bellman’s optimality equations across $\mathcal { X }$ , and induces the focal planners’ values as minimax aggregations over their respective occupancy sets. □

# C.3 Proof of Theorem 4

Theorem 4. The optimal state-value function $v _ { * } \colon \mathcal { X } \to \mathbb { R }$ of transition-independent zs-SG $\mathcal { { M } ^ { \prime } }$ , as defined by Bellman’s optimality equations in Theorem 3, is a linear map over informed occupancy states. Specifically, $i f x \in { \mathcal { F } }$ , then $v _ { * } ( x ) = 0$ ; otherwise,

$$
\begin{array} { r l } & { v _ { * } ( x ) = \sum _ { h _ { m i t } \in \mathcal { H } _ { p i n } } \mathsf { P r } ( h _ { p u b } | x ) \mathsf { m a x } _ { d _ { 1 , h _ { m i t } } \in \mathcal { D } _ { 1 , h _ { m i t } } } \mathsf { m i n } _ { d _ { \le h _ { m i t } } \in \Omega _ { 2 , h _ { m i t } } } q _ { * } ( O _ { ( x , h _ { m i t } ) } , d _ { 1 , h _ { m i t } } , d _ { 2 , h _ { m i t } } ) } \\ & { q _ { * } ( O _ { ( x , h _ { m i t } ) } , d _ { 1 , h _ { m i t } } , d _ { 2 , h _ { m i t } } ) = \rho ( O _ { ( x , h _ { m i t } ) } , d _ { 1 , h _ { m i t } } , d _ { 2 , h _ { m i t } } ) + \gamma V _ { * } ( \tau ( O _ { ( x , h _ { m i t } ) } , d _ { 1 , h _ { m i t } } , d _ { 2 , h _ { m i t } } ) ) , } \end{array}
$$

where $O _ { ( x , h _ { \scriptscriptstyle | \nu _ { u b } } ) }$ denotes the informed occupancy state induced by $( x , h _ { p u b } )$ .

Proof. The result follows from Theorem 3, leveraging the linearity of $\rho$ and $\tau$ , and the fact that uninformed occupancy states are convex combinations of informed occupancy states.

Linearity of $\rho$ . Suppose $\begin{array} { r } { X = \sum _ {  { h _ { \mathrm { p u b } } } \in \mathcal { H } _ { \mathrm { p u b } } } \mathsf { P r } ( h _ { \mathrm { p u b } } | X ) \cdot \left(  { \partial _ { ( x , h _ { \mathrm { p u b } } ) } } \otimes \pmb { \theta } _ { h _ { \mathrm { p u b } } } \right) } \end{array}$ . Then,

$$
\begin{array} { r l } & { \rho ( x , d _ { 1 } , d _ { 2 } ) \doteq \sum _ { s } \sum _ { h _ { 1 } , h _ { 2 } } \sum _ { h _ { \mathrm { p u b } } } x ( s , h _ { 1 } , h _ { 2 } , h _ { \mathrm { p u b } } ) \sum _ { a _ { 1 } , a _ { 2 } } d _ { 1 } ( a _ { 1 } | h _ { 1 } , h _ { \mathrm { p u b } } ) d _ { 2 } ( a _ { 2 } | h _ { 2 } , h _ { \mathrm { p u b } } ) r ( s , a _ { 1 } , a _ { 2 } ) } \\ & { \qquad = \sum _ { h _ { \mathrm { p u b } } } \mathsf { P r } ( h _ { \mathrm { p u b } } | x ) \cdot \rho ( \boldsymbol { o } _ { ( x , h _ { \mathrm { p u b } } ) } , d _ { 1 , h _ { \mathrm { p u b } } } , d _ { 2 , h _ { \mathrm { p u b } } } ) , } \end{array}
$$

where $d _ { i , h _ { \mathrm { p u b } } } ( a _ { i } | h _ { i } ) = d _ { i } ( a _ { i } | h _ { i } , h _ { \mathrm { p u b } } )$ .

Linearity of $\tau$ . Let $X / = \tau ( X , d _ { 1 } , d _ { 2 } )$ , and use the same decomposition of $x$ as above. Then:

$$
\begin{array} { r l } & { \chi \prime ( s \prime , ( h _ { i } , a _ { i } , z _ { i } ) _ { i } , ( h _ { \mathrm { p u b } } , w ) ) \doteq \sum _ { s } x ( s , h _ { 1 } , h _ { 2 } , h _ { \mathrm { p u b } } ) p ( s \prime , z _ { 1 } , z _ { 2 } , w | s , a _ { 1 } , a _ { 2 } ) \prod _ { i } d _ { i } ( a _ { i } | h _ { i } , h _ { \mathrm { p u b } } ) } \\ & { \qquad = \operatorname* { P r } ( h _ { \mathrm { p u b } } | x ) \cdot \tau ( { \cal O } _ { ( x , h _ { \mathrm { p u b } } ) } , d _ { 1 , h _ { \mathrm { m i } } } , d _ { 2 , h _ { \mathrm { p u b } } } ) ( s \prime , ( h _ { i } , a _ { i } , z _ { i } ) _ { i } , w ) . } \end{array}
$$

Hence, $\tau ( x , d _ { 1 } , d _ { 2 } )$ is a convex combination of next informed states.

Linearity of $v _ { * }$ . From Theorem 3, we have:

$$
\begin{array} { r l } & { \prime _ { * } ( x ) = \operatorname* { m a x } _ { d _ { i } } \operatorname* { m i n } _ { d _ { 2 } } [ \rho ( x , d _ { 1 } , d _ { 2 } ) + \gamma V _ { * } ( \tau ( x , d _ { 1 } , d _ { 2 } ) ) ] } \\ & { \qquad = \sum _ { h _ { \mathrm { o b } } } \operatorname* { P r } ( h _ { \mathrm { p u b } } | x ) \cdot \operatorname* { m a x } _ { d _ { \mathrm { i } , h _ { \mathrm { o b } } } } \operatorname* { m i n } _ { d _ { 2 , h _ { \mathrm { m i n } } } } [ \rho ( \boldsymbol { o } _ { ( x , h _ { \mathrm { m i n } } ) } , d _ { 1 , h _ { \mathrm { m i n } } } , d _ { 2 , h _ { \mathrm { m i n } } } ) + \gamma V _ { * } ( \tau ( \boldsymbol { o } _ { ( x , h _ { \mathrm { m i n } } ) } , d _ { 1 , h _ { \mathrm { m i n } } } , d _ { 2 , h _ { \mathrm { m i n } } } ) , } \\ & { \qquad = \sum _ { h _ { \mathrm { m i n } } } \operatorname* { P r } ( h _ { \mathrm { p u b } } | x ) \cdot V _ { * } ( \boldsymbol { o } _ { ( x , h _ { \mathrm { m i n } } ) } ) , } \end{array}
$$

where the final equality holds by definition of the informed value $V _ { \ast } \big ( O _ { ( X , h _ { \mathrm { p u b } } ) } \big )$ , by an abuse of notation, completing the proof. □

# C.4 Proof of Theorem 5

Theorem 5. The optimal state-value function $v _ { * } : \mathcal { X } \to \mathbb { R }$ is uniformly continuous across uninformed occupancy states. There exists a collection $\Gamma _ { 1 }$ of finite sets $\Gamma _ { 2 }$ of functions $\alpha _ { 2 }$ , each linear over marginal occupancy states $c _ { 2 }$ , such that for any uninformed occupancy state $x$ , we have:

$$
\begin{array} { r } { V _ { * } ( X ) = \sum _ { h _ { p u b } \in \mathcal { K } _ { p u b } } \mathsf { P r } ( h _ { p u b } | x ) \left[ \mathsf { m a x } _ { \mathsf { f } _ { \Sigma } \in \mathbb { F } _ { \Sigma } } \sum _ { h _ { 2 } \in \mathcal { H } _ { 2 } } \mathsf { P r } ( h _ { 2 } | h _ { p u b } , x ) \mathsf { m i n } _ { \alpha _ { 2 } \in \mathbb { Z } } \alpha _ { 2 } ( C _ { 2 , ( x , h _ { p u b } , h _ { 2 } ) } ) \right] . } \end{array}
$$

Proof. The result follows from the definition of the optimal value function of the focal planner and the convex decomposition of uninformed occupancy states $x$ at stage $t$ :

$$
\begin{array} { r l } & { v _ { * } ( x ) = \mathsf { m a x } _ { \pi _ { 1 , \ell - t } \in \Pi _ { 1 , \ell - t } } \mathsf { m i n } _ { \pi _ { 2 , \ell - t } \in \Pi _ { 2 , \ell - t } } v _ { \pi _ { 1 , \ell - t } , \pi _ { 2 , \ell - t } } ( x ) } \\ & { \qquad = \sum _ { h _ { \mathsf { p a b } } } \mathsf { P r } ( h _ { \mathsf { p u b } } | x ) \mathsf { m a x } _ { \pi _ { 1 , \ell - t } } \mathsf { m i n } _ { \pi _ { 2 , \ell - t } } v _ { \pi _ { 1 , \ell - t } , \pi _ { 2 , \ell - t } } ( o _ { ( x , h _ { \mathsf { p u b } } ) } ) } \\ & { \qquad = \sum _ { h _ { \mathsf { p a b } } } \mathsf { P r } ( h _ { \mathsf { p u b } } | x ) \mathsf { m a x } _ { \pi _ { 1 , \ell - t } } \sum _ { h _ { 2 } } \mathsf { P r } ( h _ { 2 } | x , h _ { \mathsf { p u b } } ) \mathsf { m i n } _ { \alpha _ { 2 } \in \mathsf E _ { \pi _ { 2 , \ell - t } } } \alpha _ { 2 } \bigl ( \mathcal { C } _ { 2 , ( x , h _ { \mathsf { p u b } } , h _ { 2 } ) } \bigr ) } \\ & { \qquad = \sum _ { h _ { \mathsf { p a b } } } \mathsf { P r } ( h _ { \mathsf { p u b } } | x ) \mathsf { m a x } _ { \mathsf { f } _ { \mathsf { E } } \in \mathsf F _ { 1 } } \sum _ { h _ { 2 } } \mathsf { P r } ( h _ { 2 } | x , h _ { \mathsf { p u b } } ) \mathsf { m i n } _ { \alpha _ { 2 } \in \mathsf E _ { 2 } } \alpha _ { 2 } \bigl ( \mathcal { C } _ { 2 , ( x , h _ { \mathsf { p u b } } , h _ { 2 } ) } \bigr ) . } \end{array}
$$

Equation (7) follows from the definition of the optimal value rooted at $x$ . Equation (8) uses the convex decomposition of $x$ across informed occupancy states, that is, $\begin{array} { r } { \boldsymbol { x } = \sum _ { \boldsymbol { h } _ { \mathrm { p u b } } } \mathsf { P } \bar { \mathsf { r } } ( \boldsymbol { h } _ { \mathrm { p u b } } | \boldsymbol { x } ) \cdot ( \boldsymbol { o } _ { ( \boldsymbol { x } , \boldsymbol { h } _ { \mathrm { p u b } } ) } \otimes \pmb { \mathscr { e } } _ { \boldsymbol { h } _ { \mathrm { p u b } } } ) } \end{array}$ Equation (9) follows by expressing $x$ as a convex combination over marginal occupancy states indexed by public and private histories. Equation (10) introduces a collection $\Gamma _ { 1 }$ of sets $\lceil _ { 2 , \pi _ { 1 , \ell - t } }$ , one for each focal policy $\pi _ { 1 , \ell - t }$ . Although the space of such policies is uncountably infinite—since policies lie in a continuum—each set $\Gamma _ { 2 , \pi _ { 1 , \ell - t } }$ in Equation (9) is finite, as it contains only deterministic policy trees $\delta _ { 2 , \ell - t } \in \Delta _ { 2 , \ell - t }$ . Each element $\alpha _ { 2 } \in \Gamma _ { 2 , \pi _ { 1 , \ell - t } }$ is a linear function over marginal occupancy states, defined as $\alpha _ { 2 } \colon ( s , h _ { \mathbb { 1 } } ) \mapsto v _ { \pi _ { \mathbb { 1 } , \ell - t } , \delta _ { 2 , \ell - t } } ( s , h _ { \mathbb { 1 } } ) -$ —we draw inspiration from the literature on partially observable Markov decision processes [Pineau et al., 2003]. □

# D $\varepsilon$ -Optimally Solving $\mathcal { M }$ as $\mathcal { M } ^ { \prime }$ via Point-Based Value Iteration

Existing uniform continuity properties are weaker. Recent work has established various uniform continuity properties of optimal value functions to support the design of efficient point-based operators [Wiggers et al., 2016, Delage et al., 2023, Cunha et al., 2023]. To formulate these properties precisely, we introduce two notions associated with an uninformed occupancy state: marginals and conditionals. For any uninformed occupancy state $x$ , the marginal $m _ { 2 }$ of player 2 is defined as the marginal distribution of $x$ over private histories $\boldsymbol h _ { 2 } \in \mathcal { H } _ { 2 }$ and public histories $h _ { \scriptscriptstyle { \mathscr { p u b } } } \in \mathcal { H } _ { \scriptscriptstyle { \mathscr { p u b } } }$ :

$$
\begin{array} { r } { m _ { 2 } ( h _ { 2 } , h _ { \mathcal { p u b } } ) = \sum _ { \pmb { s } \in \mathcal { S } } \sum _ { h _ { 1 } \in \mathcal { K } _ { 1 } } x ( \pmb { s } , ( h _ { 1 } , h _ { 2 } , h _ { \mathcal { p u b } } ) ) . } \end{array}
$$

Moreover, for any $x$ , and any pair $( h _ { 2 } , h _ { p u b } )$ , the conditional occupancy state $\pmb { C } _ { 2 , ( x , h _ { 2 } , h _ { p u b } ) }$ is the marginal1 distribution over $( s , h _ { 1 } )$ given $( h _ { 2 } , h _ { p u b } )$ , such that:

$$
C _ { 2 , ( x , h _ { 2 } , h _ { p u b } ) } ( \pmb { S } , h _ { 1 } ) = \frac { x ( \pmb { S } , ( h _ { 1 } , h _ { 2 } , h _ { p u b } ) ) } { m _ { 2 } ( h _ { 2 } , h _ { p u b } ) } .
$$

We write $\pmb { c } _ { 2 }$ to denote the family of such conditionals: $\left\{ C _ { 2 , ( x , h _ { 2 } , h _ { p u b } ) } \mid h _ { 2 } \in \mathcal { H } _ { 2 } , h _ { p u b } \in \mathcal { H } _ { p u b } \right\}$ , and use ${ \pmb { c } } _ { \geq } \odot m _ { \geq }$ to denote a unique uninformed occupancy state $x$ reconstructed from this decomposition:

$$
\begin{array} { r } { \boldsymbol { x } ( \boldsymbol { s } , ( h _ { \mathit { \Pi } } , h _ { \scriptscriptstyle 2 } , h _ { \rho _ { U I b } } ) ) = \boldsymbol { C } _ { \scriptscriptstyle 2 , ( x , h _ { \scriptscriptstyle 2 } , h _ { \rho _ { U b } } ) } ( \boldsymbol { s } , h _ { \scriptscriptstyle 1 } ) \cdot \boldsymbol { m } _ { \scriptscriptstyle 2 } ( h _ { \scriptscriptstyle 2 } , h _ { \rho _ { U I b } } ) , } \end{array}
$$

for all $\boldsymbol { s } \in \mathcal { S }$ and $( h _ { 1 } , h _ { 2 } , h _ { p u b } ) \in \mathcal { H }$ . We are now ready to formally present the known uniform continuity properties.

Figure 5: Generalization across marginals of the value function given by a collection $\boldsymbol { G } ^ { \mathrm { ~ } } =$ $\{ g _ { \pmb { c } _ { 2 } } , g _ { c _ { 2 } } , g _ { \pmb { c } _ { 2 } } \}$ of linear functions over unknown marginals. Figure $\mathbf { A }$ shows no generalization on marginal $m _ { 2 }$ because $m _ { 2 } \not \in \{ m _ { 2 } , m _ { 2 } , m _ { 2 } \}$ , cf. Theorem D.1. Figure $\mathbf { B }$ shows generalization over unknown marginal occupancy state $m _ { 2 }$ from known marginal $m _ { 2 }$ with offset $\kappa \| \boldsymbol { x } - \pmb { \mathscr { o } } _ { 2 } \odot m _ { 2 } \| \boldsymbol { \mathscr { \mathbf { 1 } } } , \pmb { \mathscr { c } } _ { 3 }$ f. Theorem D.2. Best viewed in color.

Theorem D.1 (Adapted from Wiggers et al. [2016]). For any arbitrary $\mathcal { \mathrm { M } } ^ { \prime }$ , the optimal value functions $v _ { * }$ defined in Theorem $^ { 4 }$ are convex over marginals, conditioned on a fixed conditional family. That is, there exists a collection $G$ of linear functions over marginals such that for any stage t and any uninformed occupancy state $\pmb { X } = \pmb { C } _ { 2 } \odot \pmb { m } _ { 2 }$ , $V _ { * } ( X ) = \mathsf { m a x } _ { g _ { \pm } \in G } g _ { \pm } ( m _ { 2 } )$ , where each $g _ { \pmb { c } _ { 2 } } : \mathcal { H } _ { 2 } \times \mathcal { H } _ { p u b }  \mathbb { R }$ is associated with the conditional family $\pmb { c } _ { 2 }$ .

Wiggers et al. [2016] provides a detailed proof of Theorem D.1, showing that if two uninformed occupancy states share the same conditional family, value generalisation from one to the other is possible. However, this conditional uniform continuity property does not support generalisation across uninformed occupancy states with differing conditionals. Figure 5 (A) visualises this limitation. To address this, Delage et al. [2023] combine the conditional property with Lipschitz continuity, thereby enabling generalisation to previously unseen uninformed occupancy states.

Theorem D.2 (Adapted from Delage et al. [2023]). For any arbitrary $\mathcal { { M } ^ { \prime } }$ , the optimal value functions $\boldsymbol { v } _ { \ast }$ defined in Theorem 4 are Lipschitz continuous over uninformed occupancy states. That is, there exists a collection $G$ of linear functions over marginals such that, for any stage and any uninformed occupancy state $\pmb { X } = \bar { \pmb { c } } _ { 2 } \odot m _ { 2 }$ , $V _ { * } ( X ) \leq g _ { \pmb { c } } ( m _ { 2 } ) + \kappa \| \pmb { \chi } - \pmb { c } _ { 2 } \odot \pmb { m } _ { 2 } \| _ { 1 }$ , where κ is the Lipschitz constant associated with $v _ { * }$ , and $g _ { \pmb { c } _ { 2 } } \in G$ is any function associated with the conditional family $\pmb { c } _ { 2 }$ .

Despite enabling broader generalisation, Theorem D.2 suffers from loose approximations due to the use of global Lipschitz constants—see Figure 5 (B). Furthermore, applying greedy-action selection operators with non-linear value approximations requires evaluating exponentially many decision rules for player 2: $( v , x ) \mapsto \mathsf { a r g m a x } _ { d _ { 1 } \in \mathscr { D } _ { 1 } } \mathsf { m i n } _ { d _ { 2 } \in \mathscr { D } _ { 2 } } \rho ( x , d _ { 1 } , d _ { 2 } ) + \gamma v ( \tau ( x , d _ { 1 } , d _ { 2 } ) )$ . Delage et al. [2023] implement such operators using linear programs with exponentially many constraints. When $v$ is known, a corresponding linear program takes the form:

$$
\begin{array} { r } { \mathsf { m a x } \left\{ v \mid v \leq \rho ( x , d _ { 1 } , d _ { 2 } ) + \gamma V ( \tau ( x , d _ { 1 } , d _ { 2 } ) ) , \forall d _ { 2 } \in \mathcal { D } _ { 2 } \right\} , } \end{array}
$$

for each $d _ { 1 } \in \mathcal { D } _ { 1 }$ , involving $O ( | \mathcal { A } _ { 2 } | ^ { | \mathcal { H } _ { 2 } ( x ) \times \mathcal { H } _ { p u b } ( x ) | } )$ constraints, where

$$
\mathcal { H } _ { 2 } ( x ) \times \mathcal { H } _ { p u b } ( x ) = \left\{ ( h _ { 2 } , h _ { p u b } ) \in \mathcal { H } _ { 2 } \times \mathcal { H } _ { p u b } ~ | ~ \mathsf { P r } ( h _ { 2 } , h _ { p u b } \mid x ) > 0 \right\} .
$$

To mitigate this burden, Delage et al. [2023] restrict attention to previously encountered (stochastic) decision rules rather than the full decision space. Nevertheless, these limitations hinder algorithmic efficiency and highlight the need for alternative approaches. Our uniform continuity property, presented in Theorem 5, is strictly stronger than all previously established results, enabling seamless generalisation across arbitrary uninformed occupancy states. Notably, prior work typically defined the optimal value function over marginal distributions, whereas we define it over conditional distributions of uninformed occupancy states—following the approach commonly adopted in partially observable Markov decision processes [Smallwood and Sondik, 1973, Sondik, 1978] and decentralised variants [Dibangoye et al., 2016]. This shift unveils markedly stronger uniform continuity properties.

# D.1 Proof of Corollary 1

Corollary 1. The optimal action-value function $q _ { * } \colon \mathcal { X } \times \mathcal { D } _ { \mathrm { ~ i ~ } } \to \mathbb { R }$ is uniformly continuous across uninformed occupancy states. There exists a collection $\Phi _ { \uparrow }$ of finite sets $\Phi _ { 2 }$ of functions $\phi _ { 2 }$ , each linear over marginal occupancy states $c _ { 2 }$ and private decision rules $d$ . Thus, for any uninformed occupancy state $x$ and private decision rule $d$ ,

$$
\mathsf { J } _ { * } ( x , d _ { 1 } ) = \sum _ { h _ { p a b } } \mathsf { P r } ( h _ { p a b } | x ) \operatorname* { m a x } _ { \phi _ { 1 } \in \Delta ( \Phi _ { 1 } ) } \sum _ { \Phi _ { 2 } \in \Phi _ { 1 } } \phi _ { 1 } ( \Phi _ { 2 } ) \sum _ { h _ { 2 } } \mathsf { P r } ( h _ { 2 } | x , h _ { p a b } ) \operatorname* { m i n } _ { a _ { 2 } , \phi _ { 2 } \in \Phi _ { 2 } } \phi _ { 2 } ( C _ { 2 , ( x , h _ { p a b } , h _ { 2 } ) } , d _ { 1 } , a _ { 2 } ) ,
$$

Proof. The result follows from the uniform continuity of $v _ { * }$ over uninformed occupancy states $( c f .$ Theorem 5) and the convex decomposition of such states. Starting from the definition of the optimal action-value function: for any uninformed occupancy state $x$ and decision rule $d _ { 1 }$ ,

$$
\begin{array} { r } { q _ { * } ( x , d _ { 1 } ) \doteq \operatorname* { m i n } _ { \scriptstyle d _ { 2 } \in \mathscr { D } _ { 2 } } \operatorname* { m a x } _ { \pi _ { 1 , \ell - t } \in \Pi _ { 1 , \ell - t } } \operatorname* { m i n } _ { \pi _ { 2 , \ell - t } \in \Pi _ { 2 , \ell - t } } q _ { \pi _ { 1 , \ell - t } , \pi _ { 2 , \ell - t } } ( x , d _ { 1 } , d _ { 2 } ) . } \end{array}
$$

Expanding the occupancy state over public observation histories $h _ { \mathrm { p u b } } \in \mathcal { H } _ { \mathrm { p u b } }$ yields:

$$
\begin{array} { r } { q _ { * } ( x , d _ { \mathfrak { i } } ) = \operatorname* { m i n } _ { d _ { 2 } } \sum _ { h _ { \mathrm { s u b } } } \operatorname* { P r } ( h _ { \mathrm { p u b } } | x ) \operatorname* { m a x } _ { \pi _ { 1 , \ell - t } } \operatorname* { m i n } _ { \pi _ { 2 , \ell - t } } q _ { \pi _ { 1 , \ell - t } , \pi _ { 2 , \ell - t } } ( o _ { ( x , h _ { \mathrm { p u b } } ) } , d _ { \mathfrak i } , d _ { \mathfrak o } ) . } \end{array}
$$

Refining ${ O } _ { ( x , h _ { \mathrm { p u b } } ) }$ over private histories $\boldsymbol { h } _ { 2 } ~ \in ~ \mathcal { H } _ { 2 }$ of player 2, and defining finite set $\Phi _ { 2 , \pi _ { 1 , \ell - t } } =$ $\{ q _ { \pi _ { 1 , \ell - t } , \delta _ { 2 , \ell - t } } : \delta _ { 2 , \ell - t } \in \Delta _ { 2 , \ell - t } \}$ of function $\phi _ { 2 }$ linear across marginal occupancy states and decision rules of player 1, induced by policy trees $\delta _ { 2 , \ell - t } \in \Delta _ { 2 , \ell - t }$ of player 2, we obtain:

$$
= \operatorname* { m i n } _ { \boldsymbol { d } _ { c } } \sum _ { h _ { \mathrm { i n i b } } } \mathsf { P r } ( h _ { \mathrm { p u b } } | \boldsymbol { x } ) \operatorname* { m a x } _ { \pi _ { 1 } , \varepsilon - t } \sum _ { h _ { 2 } } \mathsf { P r } ( h _ { \varepsilon } | \boldsymbol { x } , h _ { \mathrm { p u b } } ) \operatorname* { m i n } _ { \boldsymbol { \phi } _ { 2 } \in \Phi _ { 2 , \pi _ { 1 } , \varepsilon - t } } \sum _ { \boldsymbol { a } _ { c } } d _ { \varepsilon , h _ { \mathrm { p u b } } } ( \boldsymbol { a } _ { \perp } | h _ { \ge } ) \cdot \phi _ { 2 } ( \boldsymbol { c } _ { , ( \boldsymbol { x } , h _ { \mathrm { p u b } } , h _ { \ge } ) } , d _ { 1 } , \boldsymbol { a } _ { 2 } )
$$

Letting $\Phi _ { 1 } = \left\{ \Phi _ { 2 , \pi _ { 1 , \ell - t } } | \pi _ { 1 , \ell - t } \in \Pi _ { 1 , \ell - t } \right\}$ , and observing that $d _ { 2 , h _ { \mathrm { p u b } } } ( { a } _ { 2 } | h _ { 2 } ) = d _ { 2 } ( { a } _ { 2 } | h _ { 2 } , h _ { \mathrm { p u b } } ) ,$ , we can apply Neumann [1928] to exchange the min–max ordering:

$$
\mathcal { I } _ { * } ( x , d _ { 1 } ) = \sum _ { h _ { \mathrm { s i b } } } \operatorname* { P r } ( h _ { \mathrm { p u b } } | x ) \operatorname* { m a x } _ { \phi _ { 1 } \in \Delta ( \Phi _ { 1 } ) } \sum _ { \Phi _ { 2 } \in \Phi _ { 1 } } \phi _ { 1 } ( \Phi _ { 2 } ) \sum _ { h _ { \mathrm { \ge } } } \operatorname* { P r } ( h _ { \mathrm { \ge } } | x , h _ { \mathrm { p u b } } ) \operatorname* { m i n } _ { a , \phi _ { \mathrm { \ge } } \Phi _ { 2 } } \phi _ { 2 } ( c _ { 2 , ( x , h _ { \mathrm { \tiny { s i b } } } , h _ { \mathrm { \ge } } ) } , d _ { 1 } , a _ { \mathrm { \ge } } ) ,
$$

which completes the proof.

# D.2 Proof of Theorem 6

Theorem 6. Let o be an informed occupancy state. Then the decision rule $d _ { \parallel }$ maximising $q ( o , \cdot )$ can be computed as the solution of the following linear program with:

• $O ( | \Phi _ { 1 } | \cdot | \mathcal { H } _ { 1 } ( o ) | \cdot | \mathcal { A } _ { 1 } | )$ variables, • $O ( | \Phi _ { 1 } | \cdot | \Phi _ { 2 } ^ { * } | \cdot | \mathcal { H } _ { 2 } ( o ) | \cdot | \mathcal { A } _ { 2 } | )$ constraints,

where $\Phi _ { 2 } ^ { * }$ denotes the largest set of linear functions within any $\Phi _ { 2 } \in \Phi _ { 1 }$ . The linear program is:

$$
\begin{array} { r l } & { \sum _ { \Phi _ { 2 } \in \Phi _ { 1 } } \sum _ { h _ { \varepsilon } \in \mathcal H _ { \varepsilon } ( o ) } \mathsf P \mathsf r ( h _ { 2 } | o ) \cdot v ( h _ { \varepsilon } , \Phi _ { 2 } ) } \\ & { \sum _ { a _ { 1 } \in A _ { 1 } } \sum _ { \Phi _ { 2 } \in \Phi _ { 1 } } \xi _ { 1 } ( a _ { 1 } , \Phi _ { 2 } | h _ { 1 } ) = 1 , \quad \forall h _ { 1 } \in \mathcal H _ { 1 } ( o ) , } \\ & { v ( h _ { 2 } , \Phi _ { 2 } ) \le \sum _ { h _ { 1 } } \sum _ { a _ { 1 } } \xi _ { 1 } ( a _ { 1 } , \Phi _ { 2 } | h _ { 1 } ) \sum _ { s \in \mathcal S } \phi _ { 2 } ( s , h _ { 1 } , a _ { 1 } , a _ { 2 } ) \cdot c _ { \phi , ( o , h _ { \varepsilon } ) } ( s , h _ { 1 } ) , } \\ & { \forall \Phi _ { 2 } , \forall \phi _ { 2 } \in \Phi _ { 2 } , \forall a _ { 2 } \in A _ { 2 } , \forall h _ { 2 } \in \mathcal H _ { 2 } ( o ) , } \end{array}
$$

where $\mathcal { H } _ { i } ( o )$ denotes the finite set of private histories of player $j$ reachable in o. The variable $\xi _ { \parallel } ( a _ { \parallel } , \Phi _ { 2 } | h _ { \parallel } )$ encodes the probability of taking action $a _ { 1 }$ in history $h _ { 1 }$ , assuming the value model $\Phi _ { 2 }$ is drawn from $\phi _ { 1 }$ . The inner constraint ensures that the worst-case evaluation $\upsilon ( h _ { 2 } , \Phi _ { 2 } )$ is always pessimistic—i.e., no matter how the opponent reacts, the value function bound holds.

Proof. Corollary 1 shows that $q _ { * } ( o , d _ { \mathrm { 1 } } )$ is the maximum over concave combinations of linear functions $\phi _ { 2 }$ , each defined over marginal occupancy states, i.e.,

$$
\begin{array} { r } { q _ { * } ( o , d _ { 1 } ) = \mathsf { m a x } _ { \phi _ { 1 } \in \Delta ( \Phi _ { 1 } ) } \sum _ { \Phi _ { \delta } \in \Phi _ { 1 } } \phi _ { 1 } ( \Phi _ { 2 } ) \sum _ { h _ { \delta } } \mathsf { P r } ( h _ { \delta } | o ) \mathsf { m i n } _ { a \in \mathcal { A } _ { 2 } , \phi _ { 2 } \in \Phi _ { 2 } } \phi _ { 2 } ( c _ { 2 , ( o , h _ { \delta } ) } , d _ { 1 } , a _ { 2 } ) . } \end{array}
$$

If we let $\xi _ { 1 } ( a _ { 1 } , \Phi _ { 2 } | h _ { 1 } ) = \phi _ { 1 } ( \Phi _ { 2 } ) \cdot d _ { 1 } ( a _ { 1 } | h _ { 1 } )$ encode the probability of taking action $a _ { \scriptscriptstyle 1 }$ in history $h _ { 1 }$ , assuming the value model is drawn from $\phi _ { 1 }$ , then:

$$
\begin{array} { r } { \xi _ { 1 } ^ { * } \in \mathsf { a r g m a x } _ { \xi _ { 1 } \in \triangle ( \Phi _ { 1 } ) \times \mathcal { D } _ { 1 } } \sum _ { \Phi _ { 2 } \in \Phi _ { 1 } } \sum _ { h _ { 2 } } \mathsf { m i n } _ { a _ { 2 } \in A _ { 2 } , \phi _ { 2 } \in \Phi _ { 2 } } \mathsf { P r } ( h _ { 2 } | o ) \cdot \phi _ { 1 } ( \Phi _ { 2 } ) \cdot \phi _ { 2 } ( c _ { 2 , ( o , h _ { 2 } ) } , d _ { 1 } , a _ { 2 } ) . } \end{array}
$$

To extract a greedy rule, we represent $q _ { * } ( o , d _ { 1 } )$ as a linear objective with auxiliary variables $v ( h _ { 2 } , \Phi _ { 2 } )$ that lower-bound the worst-case value against each opponent history and linear function, i.e.,

$$
\begin{array} { r } { v ( h _ { \geq } , \Phi _ { 2 } ) \leq \phi _ { 1 } \left( \Phi _ { 2 } \right) \cdot \phi _ { 2 } ( c _ { \geq , ( o , h _ { \geq } ) } , d _ { 1 } , a _ { \emptyset } ) , \quad \forall \Phi _ { 2 } , \forall \phi _ { 2 } \in \Phi _ { 2 } , \forall a _ { \emptyset } \in \mathcal { A } _ { 2 } , \forall h _ { \geq } \in \mathcal { H } _ { 2 } ( o ) . } \end{array}
$$

he linearity in $d _ { \parallel }$ and marginal state structure ensures the objective and constraints remain linear,

$$
\begin{array} { r } { v ( h _ { \geq } , \Phi _ { 2 } ) \leq \sum _ { h } \sum _ { a } \xi _ { 1 } ( a _ { 1 } , \Phi _ { 2 } | h _ { 1 } ) \sum _ { s \in \mathcal { S } } \phi _ { 2 } ( s , h _ { 1 } , a _ { 1 } , a _ { 2 } ) \cdot C _ { \scriptscriptstyle { \mathcal { O } , ( o , h _ { \geq } ) } } ( s , h _ { 1 } ) . } \end{array}
$$

This yields a valid linear program whose optimum corresponds to the desired decision rule.

It is worth noting that each set $\Phi _ { 2 }$ is derived from a corresponding set $\Gamma _ { 2 }$ ; that is, for every $\phi _ { 2 } ^ { \nu } \in \Phi _ { 2 }$ there exists a mapping $\nu \colon \mathcal { Z } _ { 2 } \times \mathcal { W } \mapsto \Gamma _ { 2 }$ such that:

$$
\phi _ { 2 } ^ { \nu } ( s , h _ { 1 } , a _ { 1 } , a _ { 2 } ) = r ( s , a _ { 1 } , a _ { 2 } ) + \gamma \sum _ { s ^ { \prime } , z _ { 1 } , z _ { 2 } , w } p ( s ^ { \prime } , z _ { 1 } , z _ { 2 } , w | s , a _ { 1 } , a _ { 2 } ) \cdot \nu ( z _ { 2 } , w ) ( s ^ { \prime } , ( h _ { 1 } , z _ { 1 } , a _ { 1 } ) ) .
$$

Evidently, $| \Phi _ { 2 } |$ is exponential in the worst case, i.e., $| \Phi _ { 2 } | \in O ( | \Gamma _ { 2 } | ^ { | \mathcal { Z } _ { 2 } | \cdot | \mathcal { W } | } )$ . To enhance scalability when selecting greedy decision rules, one may instead optimise directly over $\Gamma _ { 1 }$ , thereby reducing the number of constraints from exponential to linear.

Theorem D.3. Let o be an informed occupancy state. Then the decision rule $d _ { 1 }$ that maximises $q ( o , \cdot )$ can be obtained as the solution to the following linear program:

where $\Gamma _ { 2 } ^ { * }$ denotes the largest value function set across all $\Gamma _ { 2 } \in \Gamma _ { 1 }$ . The linear program is:

$$
\begin{array} { r l } { m i s e } & { \displaystyle \sum _ { h _ { 2 } \in \mathcal { H } _ { \mathbb { Z } } ( 0 ) } f _ { \theta } ( h _ { 2 } ) } \\ { c t t o } & { \displaystyle \sum _ { \mathbb { E } \in \mathbb { F } _ { 1 } } \displaystyle \sum _ { a _ { 1 } \in A _ { 1 } } \theta _ { \mathbb { Z } } ( a _ { 1 } | h _ { 1 } ) = 1 , \quad \forall h _ { 1 } \in \mathcal { H } _ { 1 } ( o ) } \\ & { f _ { \theta } ( h _ { 2 } ) \le \displaystyle \sum _ { \mathbb { E } \in \mathbb { F } _ { 1 } } \displaystyle \sum _ { z _ { 2 } \in \mathcal { E } _ { 2 } } \displaystyle \sum _ { w \in \mathcal { W } } \beta _ { \mathbb { E } } ( h _ { 2 } , a _ { 2 } , z _ { 2 } , w ) , \quad \forall h _ { 2 } \in \mathcal { H } _ { 2 } ( o ) , \forall a _ { 2 } \in \mathcal { A } _ { 2 } } \\ & { \displaystyle \beta _ { \mathbb { E } } ( h _ { 2 } , a _ { 2 } , z _ { 2 } , w ) \le \displaystyle \sum _ { a _ { 1 } \in A _ { 1 } } \displaystyle \sum _ { h _ { 1 } \in \mathcal { E } ^ { H } \backslash \mathbb { Z } } \theta _ { \mathbb { E } } ( a _ { 1 } | h _ { 1 } ) \cdot g _ { \mathbb { E } , a _ { 2 } } ( h _ { 1 } , h _ { 2 } , a _ { 1 } , a _ { 2 } , z _ { 2 } , w ) , } \\ & { \displaystyle \forall \mathbb { Z } \in \mathbb { F } _ { 1 } , \forall \alpha _ { 2 } \in \mathbb { Z } , \forall h _ { 2 } \in \mathcal { H } _ { 2 } ( o ) , \forall a _ { 2 } \in \mathcal { A } _ { 2 } , \forall z _ { 2 } \in \mathcal { Z } _ { 2 } , \forall w \in \mathcal { W } } \end{array}
$$

where $\mathcal { H } _ { i } ( o )$ is the finite set of private histories of player $j$ reachable in $o$ .

The variable $\theta _ { \bar { \mathsf { F } } } ( a _ { 1 } | h _ { 1 } )$ encodes the probability of taking action $a _ { 1 }$ at history $h _ { 1 }$ , under value model $\Gamma _ { 2 }$ . The inner constraint ensures that $f _ { \theta } ( h _ { 2 } )$ is a pessimistic estimate—i.e., it remains valid regardless of how the opponent responds. This is achieved by ensuring the intermediate evaluation $\beta _ { \mathrm { { E } } } ( \cdot )$ is also pessimistic—i.e., valid for all $\alpha _ { 2 } \in \mathbb { I } _ { 2 }$ . The value of following policy $\alpha _ { 2 }$ is given by:

$$
\begin{array} { r l r } {  { p _ { \varepsilon , \alpha _ { 2 } } : ( h _ { 1 } , h _ { 2 } , a _ { 1 } , a _ { 2 } , z _ { 2 } , w ) \mapsto \sum _ { s \in \mathbb { S } } o ( s , h _ { 1 } , h _ { 2 } ) \cdot \beta _ { 2 } ( s , h _ { 1 } , a _ { 1 } , a _ { 2 } , z _ { 2 } , w ) , } } \\ & { } & { \beta _ { 2 } : ( s , h _ { 1 } , a _ { 1 } , a _ { 2 } , z _ { 2 } , w ) \mapsto r ( s , a _ { 1 } , a _ { 2 } ) + \gamma \sum _ { s ^ { \prime } \in \mathbb { S } } \sum _ { \boldsymbol { z } _ { 1 } \in \mathcal { Z } _ { 1 } } p ( s ^ { \prime } , z _ { 1 } , z _ { 2 } , w | s , a _ { 1 } , a _ { 2 } ) \cdot \alpha _ { 2 } ( s ^ { \prime } , h _ { 1 } , a _ { 1 } , z _ { 1 } ) } \end{array}
$$

Proof. The proof starts with the definition of the greedy decision rule selection at informed occupancy state $o$ at stage $t .$ , assuming uniformly continuous value function $v$ . Let $q \colon ( o , d , d _ { \mathit { \mathrm { 2 } } } ) \mapsto \rho ( o , d , d _ { \mathit { \mathrm { 2 } } } ) +$ $\gamma v ( \tau ( o , d , d _ { \mathrm { 2 } } ) )$ . Then, $d _ { \textrm { , } o } \in \mathsf { a r g m a x } _ { d } \ \mathsf { m i n } _ { d } \ q ( o , d _ { \textrm { , } } d _ { \mathrm { 2 } } )$ . The following holds by the application of the uniform continuity property of the optimal value function from Theorem 5:

$$
\begin{array} { r } { \prime ( \tau ( o , d _ { 1 } , d _ { \mathcal { Z } } ) ) = \mathsf { m a x } _ { \mathrm { E } \in \Gamma } \sum _ { b _ { 1 } , z , a , w } \mathsf { P r } ( h _ { \mathcal { Z } } , a _ { \mathcal { Z } } , z _ { 2 } , w | \tau ( o , d _ { 1 } , d _ { \mathcal { Z } } ) ) \mathsf { m i n } _ { \alpha _ { c } \in \Gamma } \alpha _ { \mathcal { Z } } ( \mathcal { C } _ { : , \tau ( o , d , d ) , ( h _ { 2 } , a , z , w ) } ) } \end{array}
$$

If we replace the $\boldsymbol { \mathrm { m } } \boldsymbol { \mathrm { a x } } _ { \mathrm { F } \in \mathrm { F } }$ by $\mathtt { m a x } _ { \xi \in \Delta ( \Gamma _ { 1 } ) }$ then there is no loss in optimality, i.e., $\begin{array} { r } { = \mathsf { m a x } _ { \xi \in \Delta ( \Gamma ) } \sum _ { h , z , z , a , w } \sum _ { \mathbb { E } \in \mathbb { F } } \mathsf { m i n } _ { a z \in \mathbb { E } } \xi ( \Gamma ) \cdot \mathsf { P r } ( h _ { \ge } , a _ { \ge } , z _ { 2 } , w | \tau ( o , d _ { 1 } , d _ { \ge } ) ) \alpha _ { 2 } ( \mathcal { C } _ { : , ( \tau ( o , d , d ) , ( h , \hat { a } , z , z , w ) ) } , } \end{array}$ ))). Notice that the product rule provides us with the following relation:

$$
\begin{array} { r l } & { \mathsf { P r } ( s \prime , h _ { 1 } , a _ { 1 } , z _ { 1 } , h _ { 2 } , a _ { 2 } , z _ { 2 } , w | o , d _ { 1 } , d _ { 2 } ) } \\ & { = \mathsf { P r } ( h _ { 2 } , a _ { 2 } , z _ { 2 } , w | \tau ( o , d _ { 1 } , d _ { 2 } ) ) \cdot C _ { 2 , ( \tau ( o , d _ { 1 } , d _ { 2 } ) , ( h _ { 2 } , a _ { 2 } , z _ { 2 } , w ) ) } ( s \prime , h _ { 1 } , a _ { 1 } , z _ { 1 } ) } \\ & { = d _ { 1 } ( a _ { 1 } | h _ { 1 } ) \cdot d _ { 2 } ( a _ { 2 } | h _ { 2 } ) \cdot \sum _ { s } o ( s , h _ { 1 } , h _ { 2 } ) \cdot p ( s \prime , z _ { 1 } , z _ { 2 } , w | s , a _ { 1 } , a _ { 2 } ) . } \end{array}
$$

Exploiting this insight along with the linearity of $\alpha _ { 2 }$ yields:

$$
\begin{array} { r l } & { v ( \tau ( o , d _ { 1 } , d _ { 2 } ) ) = \operatorname* { m a x } _ { \xi \in \triangle ( \Gamma _ { 1 } ) } \sum _ { h _ { 2 } , z _ { 2 } , a _ { 2 } , w } \sum _ { \ f \in \Gamma _ { 1 } } \operatorname* { m i n } _ { \alpha _ { 2 } \in \Gamma _ { 2 } } } \\ & { \qquad \sum _ { s , s ; \ h _ { 1 } , a _ { 1 } , z _ { 1 } } \xi ( \Gamma _ { 2 } ) \cdot \alpha _ { 2 } ( s \prime , h _ { 1 } , a _ { 1 } , z _ { 1 } ) \cdot d _ { 1 } ( a _ { 1 } | h _ { 1 } ) \cdot d _ { 2 } ( a _ { 2 } | h _ { 2 } ) \cdot } \\ & { \qquad \quad o ( s , h _ { 1 } , h _ { 2 } ) \cdot p ( s \prime , z _ { 1 } , z _ { 2 } , w | s , a _ { 1 } , a _ { 2 } ) . } \end{array}
$$

Define the following two intermediate functions $g _ { \bar { \Gamma } , \alpha _ { 2 } }$ and $\beta _ { 2 }$

$$
\begin{array} { r l } & { J _ { \mathbb { C } , \alpha _ { 2 } } \colon ( h _ { 1 } , h _ { 2 } , a _ { 1 } , a _ { 2 } , z _ { 2 } , w ) \mapsto \sum _ { s \in \mathbb { S } } o ( s , h _ { 1 } , h _ { 2 } ) \cdot \beta _ { 2 } ( s , h _ { 1 } , a _ { 1 } , a _ { 2 } , z _ { 2 } , w ) } \\ & { _ { 2 } ( s , h _ { 1 } , a _ { 1 } , a _ { 2 } , z _ { 2 } , w ) \doteq r ( s , a _ { 1 } , a _ { 2 } ) + \gamma \sum _ { s ^ { \prime } \in \mathbb { S } } \sum _ { z _ { 1 } \in z _ { 1 } } p ( s ^ { \prime } , z _ { 1 } , z _ { 2 } , w | s , a _ { 1 } , a _ { 2 } ) \cdot \alpha _ { 2 } ( s ^ { \prime } , h _ { 1 } , a _ { 1 } , z _ { 1 } ) . } \end{array}
$$

Consequently, the action value can be rewritten as follows:

$$
\begin{array} { r l } & { q ( o , d _ { 1 } , d _ { 2 } ) = \mathfrak { M a x } _ { \xi \in \Delta ( \Gamma _ { 1 } ) } \sum _ { h _ { 2 } , a _ { 2 } } d _ { 2 } ( a _ { 2 } | h _ { 2 } ) \sum _ { \Gamma _ { 2 } \in \Gamma _ { 1 } } \xi ( \Gamma _ { 2 } ) } \\ & { \qquad \displaystyle \sum _ { z _ { 2 } , w } \underset { \alpha _ { 2 } \in \Gamma _ { 2 } } { \operatorname* { m i n } } \sum _ { h _ { 1 } , a _ { 1 } } d _ { 1 } ( a _ { 1 } | h _ { 1 } ) \cdot g _ { \Gamma _ { 2 } , \alpha _ { 2 } } ( h _ { 1 } , h _ { 2 } , a _ { 1 } , a _ { 2 } , z _ { 2 } , w ) . } \end{array}
$$

Let us define the decision variable $\theta _ { \Gamma } ( a _ { 1 } | h _ { 1 } ) \doteq d _ { 1 } ( a _ { 1 } | h _ { 1 } ) \cdot \xi ( \Gamma _ { 2 } )$ then our greedy decision rule is the solution of the following maximin optimisation problem:

$\begin{array} { r } { \mathfrak { n a x } _ { \theta } \operatorname* { m i n } _ { d _ { 2 } } \sum _ { h _ { 2 } , a _ { 2 } } d _ { 2 } ( a _ { 2 } | h _ { 2 } ) \sum _ { \Gamma _ { 2 } \in \mathbb { F } _ { 1 } } \sum _ { z _ { 2 } , w } \mathfrak { m i n } _ { \alpha _ { 2 } \in \mathbb { F } _ { 2 } } \sum _ { h _ { 1 } , a _ { 1 } } \theta _ { \mathbb { E } } ( a _ { 1 } | h _ { 1 } ) \cdot g _ { \mathbb { E } , \alpha _ { 2 } } ( h _ { 1 } , h _ { 2 } , a _ { 1 } , a _ { 2 } , z _ { 2 } , w ) . } \end{array}$ Using Wald’s maximin model we can convert this maximin optimisation problem into a maximisation mathematical program, $i . e .$ .,

$$
\begin{array} { r l } { \mathrm { M a x i m i s e ~ } } & { \sum _ { h _ { 2 } \in \mathcal { H } _ { 2 } ( \mathcal { O } ) } f _ { \theta } ( h _ { 2 } ) } \\ { \mathrm { S u b j e c t ~ t o } } & { \sum _ { \mathbb { E } _ { \geq \in \mathsf { F } _ { 1 } } } \sum _ { a _ { 1 } \in A _ { 1 } } \theta _ { \mathbb { E } } ( a _ { 1 } | h _ { 1 } ) = 1 , \quad \forall h _ { 1 } \in \mathcal { H } _ { 1 } ( o ) } \\ & { f _ { \theta } ( h _ { 2 } ) \leq \sum _ { \mathbb { E } _ { \geq \mathsf { f } _ { 1 } } } \sum _ { z _ { 2 } \in \mathbb { Z } _ { 2 } } \sum _ { w \in \mathcal { W } } \beta _ { \mathbb { E } } ( h _ { 2 } , a _ { 2 } , z _ { 2 } , w ) , \quad \forall h _ { 2 } \in \mathcal { H } _ { 2 } ( o ) , \forall a _ { 2 } \in \mathcal { A } _ { 2 } } \\ & { \beta _ { \mathbb { E } _ { 2 } } ( h _ { 2 } , a _ { 2 } , z _ { 2 } , w ) \leq \sum _ { a _ { 1 } \in A _ { 1 } } \sum _ { h _ { 1 } \in \mathcal { H } _ { 1 } } \theta _ { \mathbb { E } } ( a _ { 1 } | h _ { 1 } ) \cdot g _ { \mathbb { E } , \alpha _ { 2 } } ( h _ { 1 } , h _ { 2 } , a _ { 1 } , a _ { 2 } , z _ { 2 } , w ) , } \\ & { \forall \Gamma _ { 2 } \in \Gamma _ { 1 } , \forall \alpha _ { 2 } \in \Gamma _ { 2 } , \forall h _ { 2 } \in \mathcal { H } _ { 2 } ( o ) , \forall a _ { 2 } \in \mathcal { A } _ { 2 } , \forall z _ { 2 } \in \mathcal { Z } _ { 2 } , \forall w \in \mathcal { W } } \end{array}
$$

Then, the solutin of the linear program in the theorem is the greedy decision rule of the focal player, which ends the proof. □

# D.3 Proof of Corollary 2

Corollary 2. Let $v$ and $q$ be the current state- and action-value functions represented by finite collections $\Gamma _ { 1 }$ of sets $\Gamma _ { 2 }$ , and $\Phi _ { \uparrow }$ of sets $\Phi _ { 2 }$ , respectively. Let o be an informed occupancy state, and let $\xi _ { 1 }$ denote the solution of the greedy linear program from Theorem $6$ at $o$ . We define an updated value function v′ by augmenting $\Gamma _ { 1 }$ with a new set $\bar { \Gamma } _ { 2 , ( \mathcal { C } _ { 2 } ^ { \prime } , \xi _ { 1 } ) }$ of linear functions $\alpha _ { 2 , ( c _ { 2 } ) }$ given by:

$$
\begin{array} { r } { \alpha _ { \mathcal { Q } , ( c _ { \mathcal { Q } } ) } = \sum _ { \Phi _ { 2 } \in \Phi } \mathsf { a r g m i n } _ { \alpha _ { 2 } ^ { \phi _ { 2 } , a _ { 2 } } : \phi _ { 2 } \in \Phi _ { 2 } , \ a _ { 0 } \in A _ { 2 } } \alpha _ { 2 } ^ { \phi _ { 2 } , a _ { 2 } } ( c _ { 2 } ) } \\ { \alpha _ { 2 } ^ { \phi _ { 2 } , a _ { 2 } } ( \pmb { s } , \pmb { h } _ { 1 } ) = \sum _ { a } \xi _ { 1 } \big ( \pmb { a } _ { 1 } , \Phi _ { 2 } | \pmb { h } _ { 1 } \big ) \cdot \phi _ { 2 } ( \pmb { s } , \pmb { h } _ { 1 } , \pmb { a } _ { 1 } , \pmb { a } _ { 2 } ) . \qquad } \end{array}
$$

Then $v \prime ( x ) \geq v ( x )$ for any uninformed occupancy state $x$ induced by $\mathcal { C } _ { 2 } ^ { \prime }$ , and $v \prime ( x ) > v ( x )$ for at least one such $x$ if the greedy update yields a strict improvement.

Proof. We are given that the value function $v$ is represented by a collection $\Gamma _ { 1 }$ of finite sets $\Gamma _ { 2 }$ , where each $\Gamma _ { 2 }$ contains functions linear over marginal occupancy states. Let $o$ be an informed occupancy state and $\xi _ { 1 }$ the greedy decision rule obtained by solving the linear program in Theorem 6 at $o$ .

We define a new set of linear functions $\Gamma _ { 2 , ( \mathcal { C } _ { 2 } ^ { \prime } , \xi _ { 1 } ) }$ supported on the sampled marginal states ${ \mathcal { C } } _ { 2 } ^ { \prime }$ . For each $\boldsymbol { c } _ { 2 } \in \mathcal { C } _ { 2 } ^ { \prime }$ , define the linear function

$$
\begin{array} { r l } & { \alpha _ { \mathcal { Q } , ( \sigma _ { \mathcal { Q } } ) } = \sum _ { \Phi _ { 2 } \in \Phi _ { 1 } } \mathsf { a r g m i n } _ { \alpha _ { 2 } ^ { \phi _ { 2 } , a _ { 2 } } : \phi _ { 2 } \in \Phi _ { 2 } , \ a _ { 0 } \in A _ { 2 } } \alpha _ { 2 } ^ { \phi _ { 2 } , a _ { 2 } } ( c _ { 2 } ) } \\ & { \alpha _ { 2 } ^ { \phi _ { 2 } , a _ { 2 } } ( \pmb { s } , \pmb { h } _ { 1 } ) = \sum _ { a } \xi _ { 1 } \big ( \pmb { a } _ { 1 } , \Phi _ { 2 } | \pmb { h } _ { 1 } \big ) \cdot \phi _ { 2 } ( \pmb { s } , \pmb { h } _ { 1 } , \pmb { a } _ { 1 } , \pmb { a } _ { 2 } ) . } \end{array}
$$

These functions satisfy the constraints of the linear program at $o$ and define a new set $\Gamma _ { 2 , ( \mathcal { C } _ { 2 } ^ { \prime } , \xi _ { 1 } ) }$ . We then update the value function by setting

$$
\Gamma _ { 1 } ^ { \prime } = \Gamma _ { 1 } \cup \left\{ \Gamma _ { 2 , ( \mathcal { C } _ { 2 } ^ { \prime } , \xi _ { 1 } ) } \right\} .
$$

Let $v \prime$ be the value function induced by $\Gamma _ { \uparrow } ^ { \prime }$ , and fix an uninformed occupancy state $x$ such that all the marginal states $c _ { ^ { 2 } , ( x , h _ { \mathrm { p u b } } , h _ { 2 } ) }$ involved in its convex decomposition lie in ${ \mathcal { C } } _ { 2 } ^ { \prime }$ . Then, by construction of improved state-value function $v \prime$ ,

$$
\begin{array} { r } { V / ( X ) = \mathsf { m a x } _ { \Gamma _ { 2 } \in \Gamma _ { 1 } ^ { \prime } } \sum _ { h _ { \mathsf { p u b } } } \mathsf { P r } ( h _ { \mathsf { p u b } } | x ) \sum _ { h _ { 2 } } \mathsf { P r } ( h _ { 2 } | \boldsymbol { h } _ { \mathsf { p u b } } , x ) \mathsf { m i n } _ { \alpha _ { 2 } \in \Gamma _ { 2 } } \alpha _ { 2 } ( C _ { 2 , ( x , h _ { \mathsf { p u b } } , h _ { 2 } ) } ) . } \end{array}
$$

Since we have added a new set of functions that are constructed to satisfy the linear program constraints at $o$ , this new maximum is at least as large as before. Thus,

$$
v \prime ( x ) \geq v ( x ) .
$$

Finally, if the greedy linear program solution $\xi _ { 1 }$ at $o$ strictly improves the linear program objective compared to the current value function $v$ , then there exists at least one marginal occupancy state $\boldsymbol { c } _ { 2 } \in \mathcal { C } _ { 2 } ^ { \prime }$ where the new linear function yields strictly higher value than all previous ones. This yields:

$$
v \prime ( x ) > v ( x )
$$

for some $x$ whose decomposition includes that $c _ { 2 }$

# D.4 Algorithms

# D.5 Proof of Theorem 7

Theorem 7. For any marginal occupancy sample sets $\mathcal { C } \boldsymbol { I } _ { 2 , 0 : \ell }$ , the exploitability of the focal policy obtained via PBVI and evaluated at the initial state distribution, is bounded as

$$
\varepsilon \leq \frac { 4 m \delta } { ( 1 - \gamma ) ^ { 2 } } \cdot [ 1 + ( \ell + 1 ) \gamma ^ { \ell + 2 } - ( \ell + 2 ) \gamma ^ { \ell + 1 } ] .
$$

Proof. Let $\pi _ { 1 }$ be an optimal focal policy with value $v _ { 1 , * } ( b )$ . Let $( x _ { 0 } , \ldots , x _ { \ell } )$ denote the sequence of uninformed occupancy states induced by $\pi _ { 1 }$ and the opponent policy $\pi _ { 2 }$ , for which PBVI yields the worst estimate. Let $( x _ { 0 } ^ { \prime } , \ldots , x _ { \ell } ^ { \prime } )$ be the closest sequence of uninformed occupancy states to $( x _ { 0 } , \ldots , x _ { \ell } )$ in $\ell _ { 1 }$ 0   ℓ-norm, induced by the sampled marginal set $\mathcal { C } _ { 2 , 0 : \ell } ^ { \prime }$ . As a consequence, the following inequality holds $\| X _ { t } - X _ { t } ^ { \prime } \| _ { 1 } \leq \delta$ for any stage $t .$ Let $V _ { 1 }$ be the approximate value function, and $\pi _ { 1 } ^ { \prime }$ the induced focal policy computed by PBVI over $\mathcal { C } _ { 2 , 0 : \ell } ^ { \prime }$ . Let $v _ { * }$ and $v$ be the value functions induced by pairs of behavioural strategies, each linear over uninformed occupancy states, such that $v _ { * } ( b ) = v _ { 1 , * } ( b )$ and $v ( b ) = v _ { \parallel } ( b )$ , respectively. These functions always exist for a fixed joint policy, e.g., $V _ { * } = V _ { \pi _ { 1 } , \pi _ { 2 } }$ . Then,

$$
\begin{array} { r l } & { \varepsilon \doteq V _ { 1 , * } ( b ) - \mathsf { m i n } _ { \pi _ { 2 } ^ { \prime } \in \Pi _ { 2 } } V _ { \pi _ { 1 } ^ { \prime } , \pi _ { 2 } ^ { \prime } } ( b ) } \\ & { \quad = V _ { 1 , * } ( b ) - V _ { 1 } ( b ) + V _ { 1 } ( b ) - \mathsf { m i n } _ { \pi _ { 2 } ^ { \prime } \in \Pi _ { 2 } } V _ { \pi _ { 1 } ^ { \prime } , \pi _ { 2 } ^ { \prime } } ( b ) \quad \mathrm { ( a d d i n g ~ z e r o ) } . } \end{array}
$$

Since the values of the focal and uninformed planners coincide at the initial state distribution, i.e., $v _ { 1 , * } ( b ) = v _ { * } ( x _ { 0 } )$ and $v _ { \scriptscriptstyle \mathrm { 1 } } ( b ) = v ( x _ { 0 } )$ , we have:

$$
\begin{array} { r l } & { v _ { 1 , * } ( b ) - v _ { 1 } ( b ) = v _ { * } ( x _ { 0 } ) - v ( x _ { 0 } ) } \\ & { \qquad = \left( \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } \cdot \rho ( x _ { t } , d _ { 1 , t } , d _ { 2 , t } ) \right) - v ( x _ { 0 } ) \quad \mathrm { ( b y ~ d e f i n i t i o n ) } } \\ & { \qquad = \left( \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } \cdot \rho ( x _ { t } , d _ { 1 , t } , d _ { 2 , t } ) \right) - \sum _ { t = 1 } ^ { \ell } \gamma ^ { t } ( v ( x _ { t } ) - V ( x _ { t } ) ) - v ( x _ { 0 } ) \quad \mathrm { ( a d d i n g ~ z e r o ) } . } \end{array}
$$

Using the convention $v _ { \ell + 1 } \left( \cdot \right) \doteq 0$ , we rearrange terms:

$$
\begin{array} { r l } & { = \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } \cdot \rho ( x _ { t } , d _ { 1 , t } , d _ { \mathcal { L } , t } ) + \left( \gamma ^ { \ell + 1 } v ( x _ { \ell + 1 } ) + \sum _ { t = 1 } ^ { \ell } \gamma ^ { t } v ( x _ { t } ) \right) - \left( \gamma ^ { 0 } v ( x _ { 0 } ) + \sum _ { t = 1 } ^ { \ell } \gamma ^ { t } v ( x _ { t } ) \right) } \\ & { = \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } \cdot \rho ( x _ { t } , d _ { 1 , t } , d _ { \mathcal { L } , t } ) + \sum _ { t = 0 } ^ { \ell } \gamma ^ { t + 1 } v ( x _ { t + 1 } ) - \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } v ( x _ { t } ) } \\ & { = \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } \left( \rho ( x _ { t } , d _ { 1 , t } , d _ { \mathcal { L } , t } ) + \gamma v ( x _ { t + 1 } ) - v ( x _ { t } ) \right) } \\ & { = \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } \left( q ( x _ { t } , d _ { 1 , t } , d _ { \mathcal { L } , t } ) - v ( x _ { t } ) \right) . } \end{array}
$$

Now substitute $x _ { t } ^ { \prime }$ in place of $x _ { t }$ :

$$
\begin{array} { r l } & { = \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } \left( q ( x _ { t } , d _ { 1 , t } , d _ { 2 , t } ) - q ( x _ { t } , d _ { 1 , t } , d _ { 2 , t } ) + q ( x _ { t } , d _ { 1 , t } , d _ { 2 , t } ) - v ( x _ { t } ) \right) } \\ & { = \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } \left( q ( x _ { t } , d _ { 1 , t } , d _ { 2 , t } ) - q ( x _ { t } ^ { \prime } , d _ { 1 , t } , d _ { 2 , t } ) + q ( x _ { t } ^ { \prime } , d _ { 1 , t } , d _ { 2 , t } ) - v ( x _ { t } ) \right) . } \end{array}
$$

Because the greedy rule for $q ( x _ { t } ^ { \prime } , \cdot , \cdot )$ achieves value $v ( x _ { t } ^ { \prime } )$ , we have:

$$
\begin{array} { r l } & { \le \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } \left( q ( x _ { t } , d _ { 1 , t } , d _ { 2 , t } ) - q ( x _ { t } ^ { \prime } , d _ { 1 , t } , d _ { 2 , t } ) + V \big ( X _ { t } ^ { \prime } \big ) - V ( x _ { t } ) \right) } \\ & { = \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } \left( q ( x _ { t } , d _ { 1 , t } , d _ { 2 , t } ) - v ( x _ { t } ) - q ( x _ { t } ^ { \prime } , d _ { 1 , t } , d _ { 2 , t } ) + V ( x _ { t } ^ { \prime } ) \right) } \\ & { = \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } \left( q ( \cdot , d _ { 1 , t } , d _ { 2 , t } ) - v ( \cdot ) \right) \cdot \left( x _ { t } - x _ { t } ^ { \prime } \right) . } \end{array}
$$

Applying Hölder’s inequality, using the definition of $\delta$ , and the fact that $r$ is bounded:

$$
\begin{array} { r l } { V _ { 1 , * } ( b ) - V _ { 1 } ( b ) \leq \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } \cdot \| g ( \cdot , d _ { 1 , t } , d _ { 2 , t } ) - V ( \cdot ) \| _ { \infty } \cdot \| X _ { t } - X _ { t } ^ { \prime } \| _ { 1 } } & { } \\ { \leq \delta \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } \cdot \| q ( \cdot , d _ { 1 , t } , d _ { 2 , t } ) - v ( \cdot ) \| _ { \infty } } & { } \\ { \leq 2 m \delta \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } \cdot \| g ( \cdot , d _ { 1 , t } , d _ { 2 , t } ) - \vartheta ( \cdot ) \| _ { \infty } } & { } \\ { = 2 m \delta \sum _ { t = 0 } ^ { \ell } \sum _ { t = 0 } ^ { \ell } \sum _ { t = t _ { 0 } } ^ { \ell } \gamma ^ { t - t _ { 0 } } , } & { ( q \mathrm { ~ a n d ~ } V \mathrm { ~ b e i n g ~ l i n e a r ~ a c r o s s ~ } x _ { t } ) } \\ { = 2 m \delta \sum _ { t = 0 } ^ { \ell } \sum _ { t _ { 0 } = 0 } ^ { \ell } \sum _ { t _ { 1 } = t _ { 0 } } ^ { \ell } \gamma ^ { t } } & { } \\ { = 2 m \delta \sum _ { t _ { 0 } = 0 } ^ { \ell } \frac { \gamma ^ { t _ { 0 } } - \gamma ^ { t + 1 } } { 1 - \gamma } } & { } \\ { = \frac { 2 m \delta } { 1 - \gamma } \sum _ { t = 0 } ^ { \ell } ( \gamma ^ { t _ { 0 } } - \gamma ^ { \ell + 1 } ) } & { } \\ { = \frac { \mathcal { D } } { ( 1 - \gamma ) ^ { t _ { 0 } } } \left[ 1 + ( \ell + 1 ) \gamma ^ { \ell + 2 } - ( \ell + 2 ) \gamma ^ { \ell + 1 } \right] . } \end{array}
$$

A similar argument yields for this part $v _ { 1 } ( b ) - \mathsf { m i n } _ { \pi _ { 2 } ^ { \prime } \in \Pi _ { 2 } } v _ { \pi _ { 1 } ^ { \prime } , \pi _ { 2 } ^ { \prime } } ( b )$ . Let $\pi _ { 2 }$ be a best-response to the focal policy $\pi _ { \uparrow } ^ { \prime }$ induced by $v _ { 1 } ( b )$ . Let $V _ { \pi _ { 1 } ^ { \prime } , * }$ and $\boldsymbol { v } _ { \pi _ { 1 } ^ { \prime } }$ be the value functions induced by the pairs of behavioural strategies, each linear over uninformed occupancy states, such that $v _ { \pi _ { 1 } ^ { \prime } , * } ( b ) =$ $\mathsf { m i n } _ { \pi _ { 2 } ^ { \prime } \in \Pi _ { 2 } } V _ { \pi _ { 1 } ^ { \prime } , \pi _ { 2 } ^ { \prime } } ( b )$ and $v _ { \pi _ { 1 } ^ { \prime } } ( b ) = v _ { 1 } ( b )$ , respectively.

$$
\begin{array} { r } { v _ { 1 } ( b ) - \mathsf { m i n } _ { \pi _ { 2 } ^ { \prime } \in \Pi _ { 2 } } v _ { \pi _ { 1 } ^ { \prime } , \pi _ { 2 } ^ { \prime } } ( b ) = v _ { \pi _ { 1 } ^ { \prime } } ( x _ { 0 } ) - v _ { \pi _ { 1 } ^ { \prime } , * } ( x _ { 0 } ) \mathrm { . } } \end{array}
$$

Let $( x _ { 0 } , \ldots , x _ { \ell } )$ denote the sequence of uninformed occupancy states induced by $\pi _ { \uparrow } ^ { \prime }$ and the selected bein response -norm, in $\pi _ { 2 }$ . Let ced $x _ { 0 } ^ { \prime } , \ldots , \bar { x } _ { \ell } ^ { \prime } )$ be the closezt seqpled marginal set of uninformed occupancy states to . Then, it follows that: $( x _ { 0 } , \ldots , x _ { \ell } )$ $\ell _ { 1 }$ $\mathcal { C } _ { 2 , 0 : \ell } ^ { \prime }$

$$
\begin{array} { r l } & { = V _ { \pi _ { 1 } ^ { \prime } } ( x _ { 0 } ) - ( \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } \cdot \rho ( x _ { t } , d _ { 1 , t } , d _ { 2 , t } ) ) , \quad \mathrm { ( b y ~ D e f i n i t i o n ) } } \\ & { = V _ { \pi _ { 1 } ^ { \prime } } ( x _ { 0 } ) + \sum _ { t = 1 } ^ { \ell } \gamma ^ { t } \cdot ( V _ { \pi _ { 1 } ^ { \prime } } ( x _ { t } ) - V _ { \pi _ { 1 } ^ { \prime } } ( x _ { t } ) ) - ( \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } \cdot \rho ( x _ { t } , d _ { 1 , t } , d _ { 2 , t } ) ) , \quad \mathrm { ( a d d i n g ~ z e r o ) } . } \end{array}
$$

Using the convention $v _ { \pi _ { 1 } ^ { \prime } } ( X _ { \ell + 1 } ) \doteq 0$ , we rearrange terms:

$$
\begin{array} { r l } & { = \big ( V _ { \pi _ { 1 } ^ { \prime } } ( x _ { 0 } ) + \sum _ { t = 1 } ^ { \ell } \gamma ^ { t } \cdot V _ { \pi _ { 1 } ^ { \prime } } ( X _ { t } ) \big ) - \big ( \gamma ^ { \ell + 1 } \cdot V _ { \pi _ { 1 } ^ { \prime } } ( X _ { \ell + 1 } ) + \sum _ { t = 1 } ^ { \ell } \gamma ^ { t } \cdot V _ { \pi _ { 1 } ^ { \prime } } ( X _ { t } ) \big ) - \big ( \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } \cdot \rho ( X _ { t } , d _ { 1 , t } , d _ { 2 , t } ) } \\ & { = \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } \cdot V _ { \pi _ { 1 } ^ { \prime } } ( X _ { t } ) - \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } \cdot \gamma V _ { \pi _ { 1 } ^ { \prime } } ( X _ { t + 1 } ) - \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } \cdot \rho ( X _ { t } , d _ { 1 , t } , d _ { 2 , t } ) } \\ & { = \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } \cdot ( V _ { \pi _ { 1 } ^ { \prime } } ( X _ { t } ) - \gamma V _ { \pi _ { 1 } ^ { \prime } } ( X _ { t + 1 } ) - \rho ( X _ { t } , d _ { 1 , t } , d _ { 2 , t } ) ) } \\ & { = \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } \cdot ( V _ { \pi _ { 1 } ^ { \prime } } ( X _ { t } ) - [ \rho ( X _ { t } , d _ { 1 , t } , d _ { 2 , t } ) + \gamma { V } _ { \pi _ { 1 } ^ { \prime } } ( X _ { t + 1 } ) ] ) } \\ & { = \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } \cdot ( V _ { \pi _ { 1 } ^ { \prime } } ( X _ { t } ) - q _ { \pi _ { 1 } ^ { \prime } } ( X _ { t } , d _ { 1 , t } , d _ { 2 , t } ) ) , \quad \mathrm { ( b y ~ D e f i n i t i o n ) } } \\ &  = \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } \cdot ( V _ { \pi _ { 1 } ^ { \prime } } ( X _ { t } ) - q _ { \pi _ { 1 } ^ { \prime } } ( X _ { t } , d _ { 1 , t } , d _  2  \end{array}
$$

Because the greedy rules in $q _ { \pi _ { \cdot } ^ { \prime } } ( x _ { t } ^ { \prime } , d _ { \cdot , t } , d _ { \cdot , t } )$ achieves value $V _ { \pi _ { 1 } ^ { \prime } } ( X _ { t } ^ { \prime } )$ , we have:

$$
\begin{array} { r l } & { \leq \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } \cdot ( v _ { \pi _ { 1 } ^ { \prime } } ( x _ { t } ) - q _ { \pi _ { 1 } ^ { \prime } } ( x _ { t } , d _ { 1 , t } , d _ { 2 , t } ) - q _ { \pi _ { 1 } ^ { \prime } } ( x _ { t } ^ { \prime } , d _ { 1 , t } , d _ { 2 , t } ) + V _ { \pi _ { 1 } ^ { \prime } } ( x _ { t } ^ { \prime } ) ) , \quad \mathrm { ( a d d i n g ~ z e r o ) } } \\ & { = \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } \cdot ( [ v _ { \pi _ { 1 } ^ { \prime } } ( x _ { t } ) - q _ { \pi _ { 1 } ^ { \prime } } ( x _ { t } , d _ { 1 , t } , d _ { 2 , t } ) ] - [ v _ { \pi _ { 1 } ^ { \prime } } ( x _ { t } ^ { \prime } ) - q _ { \pi _ { 1 } ^ { \prime } } ( x _ { t } ^ { \prime } , d _ { 1 , t } , d _ { 2 , t } ) ] ) } \\ & { = \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } \cdot ( v _ { \pi _ { 1 } ^ { \prime } } ( \cdot ) - q _ { \pi _ { 1 } ^ { \prime } } ( \cdot , d _ { 1 , t } , d _ { 2 , t } ) ) \cdot ( x _ { t } - x _ { t } ^ { \prime } ) . } \end{array}
$$

Applying Hölder’s inequality, using the definition of $\delta$ , and the fact that $r$ is bounded:

$$
\begin{array} { r l } & { v _ { 1 } ( b ) - \mathsf { m i n } _ { \pi _ { 2 } ^ { \prime } \in \Pi _ { 0 } } v _ { \pi _ { 1 } ^ { \prime } , \pi _ { 2 } ^ { \prime } } ( b ) \leq \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } \cdot \| v _ { \pi _ { 1 } ^ { \prime } } ( \cdot ) - q _ { \pi _ { 1 } ^ { \prime } } ( \cdot , d _ { 1 , t } , d _ { 2 , t } ) \| _ { \infty } \cdot \| x _ { t } - x _ { t } ^ { \prime } \| , } \\ & { \leq \delta \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } \cdot \| v _ { \pi _ { 1 } ^ { \prime } } ( \cdot ) - q _ { \pi _ { 1 } ^ { \prime } } ( \cdot , d _ { 1 , t } , d _ { \mathcal { L } , t } ) \| _ { \infty } } \\ & { \leq 2 m \delta \sum _ { t = 0 } ^ { \ell } \gamma ^ { t } \mathsf { S } _ { t = 0 } ^ { \ell } \gamma ^ { t } 1 _ { \infty } \gamma ^ { t } 1 _ { \infty } } \\ & { = 2 m \delta \sum _ { t = 0 } ^ { \ell } \sum _ { t _ { 1 } = 0 } ^ { \ell } \gamma ^ { t _ { 1 } } } \\ & { = 2 m \delta \sum _ { t = 0 } ^ { \ell } \frac { \gamma ^ { t _ { 0 } } - \gamma ^ { t _ { 1 } + 1 } } { 1 - \gamma } } \\ & { = \frac { 2 m \delta } { 1 - \gamma } \sum _ { t = 0 } ^ { \ell } \gamma ^ { t _ { 0 } } - \gamma ^ { \ell + 1 } } \\ & { = \frac { 2 m \delta } { ( 1 - \gamma ) ^ { 2 } } [ 1 + ( \ell + 1 ) \gamma ^ { \ell + 2 } - ( \ell + 2 ) \gamma ^ { \ell + 1 } ] . } \end{array}
$$

Combining both bounds gives the final exploitability guarantee and concludes the proof.

While it is theoretically sufficient to define a focal policy by computing values over the entire set of uninformed occupancy states, this approach is often impractical due to the exponential growth of that set with the horizon. To address this, we construct a worst-case trajectory through the uninformed occupancy space by solving a sequence of linear programs. At each step, the primal LP from Theorem 6 provides a greedy decision rule for the focal player. To complete the picture, we require a dual LP that identifies a worst-case response for the opponent, certifying the pessimism constraints that underpin the primal solution. This primal–dual pair induces a compact trajectory of uninformed occupancy states along which a focal policy can be explicitly extracted. The corollary below formalises the dual program that supports this construction.

Corollary D.4. Let o be an informed occupancy state. Then the pessimistic evaluation $q ( o , \cdot ) ,$ defined in Theorem 6, can equivalently be computed by solving the following linear program with:

where $\left| { \Phi } _ { 2 } ^ { * } \right| \doteq \mathsf { m a x } _ { \Phi _ { 2 } \in \Phi _ { 1 } } \left| { \Phi } _ { 2 } \right|$ . The dual linear program is:

Minimise $\begin{array} { r } { \sum _ { h _ { 2 } \in \mathcal { H } _ { 2 } ( o ) } \mathsf { P r } ( h _ { 2 } \mid o ) \cdot u ( h _ { 2 } , \Phi _ { 2 } ) } \end{array}$

$$
\begin{array} { r } { \sum _ { \Phi _ { 2 } \in \Phi _ { 1 } } \sum _ { \phi _ { 2 } \in \Phi _ { 2 } } \sum _ { \pmb { a } _ { 2 } \in \mathcal { A } _ { 2 } } \lambda ( \Phi _ { 2 } , \phi _ { 2 } , h _ { 2 } , \pmb { a } _ { 2 } ) = 1 , \quad \forall h _ { 2 } \in \mathcal { H } _ { 2 } ( \pmb { o } ) , } \end{array}
$$

$\begin{array} { r } { U ( h _ { 2 } , \Phi _ { 2 } ) \geq \sum _ { \phi _ { 2 } \in \Phi _ { 2 } } \sum _ { a _ { 2 } \in A _ { 2 } } \lambda ( \Phi _ { 2 } , \phi _ { 2 } , h _ { 2 } , a _ { 2 } ) \sum _ { s \in \mathcal { S } } \phi _ { 2 } ( s , h _ { 1 } , a _ { 1 } , a _ { 2 } ) \cdot C _ { 2 , ( o , h _ { 1 } ) } ( s , h _ { 2 } ) , } \end{array}$ $\forall \Phi _ { 2 } \in \Phi _ { 1 } , \forall h _ { 1 } \in \mathcal { H } _ { 1 } ( o ) , \forall a _ { 1 } \in \mathcal { A } _ { 1 } .$ .

The variable $\lambda ( \Phi _ { 2 } , \phi _ { 2 } , h _ { 2 } , a _ { 2 } ) \in [ 0 , 1 ]$ represents the conditional probability of model–action pair $( \phi _ { 2 } , a _ { 2 } )$ under value model set $\Phi _ { 2 }$ and private history $h _ { 2 }$ . The variable $u ( h _ { 2 } , \Phi _ { 2 } )$ upper-bounds the expected value of Player $I$ ’s return under the induced model $\Phi _ { 2 }$ . The normalisation constraint ensures that for each $h _ { 2 }$ , the conditional distribution $\lambda ( \cdot \mid h _ { 2 } )$ is valid. This dual program reflects the adversary’s strategy: choosing a worst-case model-action distribution per private history $h _ { 2 }$ that maximises cost to Player $I$ while respecting model uncertainty through $\Phi _ { 2 } \in \Phi _ { 1 }$ .

Proof. The proof follows directly from the proof for the primal linear program, see Theorem 6.
