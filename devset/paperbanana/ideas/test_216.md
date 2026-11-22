# 3 Approach

## Figure caption (what the figure must convey)

Figure 2: SPINT architecture. The model performs continuous behavioral decoding by predicting behavior covariates at the last timestep given a past window of activity from an unordered set of neural units. The universal Neural ID Encoder infers identities of the units using few-shot unlabeled calibration trials, while the cross-attention mechanism selectively aggregates information from the units to decode behavior.

## Method section

# 3 Approach

# 3.1 A permutation-invariant framework for few-shot continuous behavioral decoding

We study the problem of real-time, cross-session iBCI decoding, where behavior needs to be decoded in a causal manner from a continuous stream of neural observations. Concretely, within a single session $s$ , let $X _ { i , t }$ denote the binned spiking activity of neural unit $i$ at time $t$ , $X _ { i , }$ : denote all the activity of unit $i$ , and $X _ { : , t }$ denote the activities of all units at time $t$ . Given a past observation window of population activity $\boldsymbol { X } _ { : , t - W + 1 : t } \in \mathbb { R } ^ { N _ { s } \times W }$ , where $N _ { s }$ is the number of recorded neural units in session $s$ and $W$ is the length of the observation window, we aim to estimate the corresponding last time step of behavior output $Y _ { t } \in \mathbb { R } ^ { B }$ , where $B$ is the dimensionality of behavior covariates. Model parameters are fitted with gradient descent using labeled data from $k$ training (held-in) sessions and evaluated on $k ^ { \prime }$ testing (held-out) sessions without gradient updates or labels. At our disposal on each held-out session is a short calibration period $X _ { i , [ C ] } \in \mathbb { R } ^ { T ^ { \prime } }$ consisting of $M$ -shot variable-length trials lasting for $T ^ { \prime }$ timesteps, to be used for cross-session adaptation.

Traditional approaches consider the population activity at each timestep as a "token" and decode behavior by modeling temporal dynamics of population activity [33, 20, 38]. By treating temporal snapshots of population activity $\bar { X _ { : , t } } \in \mathbb { R } ^ { N _ { s } }$ as input vectors, these approaches assume a fixed number and order of neural units, requiring explicit spatial re-alignment when applied to another session with a different size and order [20, 19, 23, 13, 17]. Recent methods incorporating factorized spatialtemporal modeling [40, 55, 39] face similar challenges, while approaches with explicit spatiotemporal tokens [14, 21, 15, 41, 42] still require fine-tuning unit identity in novel sessions. These design choices hinder out-of-the-box generalizability of neural decoders across sessions, as a universal decoder should ideally be invariant to the permutation and size of the input population.

To realize this goal, we treat windows of individual neural units $X _ { i , t - W + 1 : t } \in \mathbb { R } ^ { W }$ as an unordered set of tokens and aggregate information from these units to decode behavior using the cross-attention mechanism [53]. To compensate for the loss of consistent order that the decoder can leverage for behavior decoding, we embed a notion of neural identity to each unit based on its spiking signature during a few-shot, unlabeled calibration period $X _ { : , [ C ] }$ in the same session. $X _ { : , [ C ] }$ is either provided in limited amount in held-out sessions at test time, or is artificially sampled from held-in sessions during training. This context-dependent neural identity is inferred by a universal neural identity encoder that is shared across units and sessions, enabling gradient-free adaptation to novel population compositions at test time.

# 3.2 Encoding identity of neural units

Let $X _ { i } ^ { C } \in \mathbb { R } ^ { M \times T }$ be the trialized version of $X _ { i , [ C ] } \in \mathbb { R } ^ { T ^ { \prime } }$ . $X _ { i } ^ { C }$ is the collection of $M$ calibration trials of neural unit $i$ interpolated to a fixed length $T$ . We infer neural identity $E _ { i } \in \mathbb { R } ^ { W }$ of unit $i$ by a neural network IDEncoder:

$$
E _ { i } = \mathrm { I D E n c o d e r } ( X _ { i } ^ { C } ) = \psi ( p o o l ( \phi ( X _ { i } ^ { C } ) ) )
$$

where $\psi$ and $\phi$ are multi-layer fully connected networks and $p o o l$ is the mean pooling operation across $M$ trials. Due to the permutation invariant nature of the mean operation and the fact that $\psi$ and $\phi$ are applied trial-wise, IDEncoder is invariant to the order of $M$ calibration trials by design [50].

# 3.3 Decoding behavior via selective aggregation of information from neural population units

After inferring the identity for each unit from its calibration period, we add $E _ { i }$ to all $X _ { i }$ windows to form identity-aware representations $Z _ { i }$ . $Z _ { i }$ contains the time-varying activity of each unit while also being informed of the unit’s stable identity within one session. In matrix form:

$$
Z = X + E
$$

where $Z _ { i }$ ’s, $X _ { i }$ ’s, $E _ { i }$ ’s constitute rows of the $Z , X , E$ matrices.

We leverage the cross-attention mechanism to selectively aggregate information from population units and decode behavior outputs:

$$
Y = \mathrm { C r o s s A t t n } ( Q , Z , Z ) = \mathrm { s o f t m a x } \left( { \frac { Q K ^ { \top } } { \sqrt { d _ { k } } } } \right) V
$$

where $K = Z W _ { K } , V = Z W _ { V } \in \mathrm { R } ^ { N _ { s } \times W }$ are projections of the identity-informed neural activity $Z$ , and $Q \in \mathrm { R } ^ { B \times W }$ is a learnable matrix to query the behavior from Z. Q is initialized at random and learned during training. In future work, SPINT can be extended to accommodate multi-task setup by having multiple Q matrices, one for each behavior task, as in [41]. We use the standard cross-attention module with pre-normalization and feedforward layers (see details in Appendix).

Proposition 1. Cross-attention with identity-informed neural activity (Equation 3) is invariant to the permutation of neural units, i.e.,

$$
\mathrm { C r o s s A t t n } ( Q , Z , Z ) = \mathrm { C r o s s A t t n } ( Q , P _ { R } Z , P _ { R } Z ) ,
$$

where $P _ { R }$ is the row permutation matrix. (See proof in Appendix).

$E$ in Equations 2 and 3 can be understood as a special kind of positional embedding for attention mechanism, where $E$ is equivariant to the order of tokens (neural units), i.e., permuting the rows in $X$ also permutes the rows in $E$ accordingly. Hence, unlike traditional positional embeddings in the transformer literature where positional embeddings are fixed entities, our proposed $E$ is context dependent. This context-dependent positional embedding enables cross-session generalization by design, as $E$ is stable for all samples within the same context (session), and can readily adapt in a gradient-free manner to new populations with arbitrary size and order.

After cross-attention, we project down $Y$ by a fully connected layer to a one-dimensional vector representing the predicted behavior covariates at the last timestep, based on which we compute the mean squared error (MSE) between the predicted and the ground truth behavior covariates. The IDEncoder and cross-attention module are trained in an end-to-end manner using this MSE objective.

# 3.4 Encouraging model robustness to inconsistent population composition

Neural population distributes its computation among many neural units, allowing us to effectively decode behavior even though we can only record neural activity with a limited number of electrodes. Leveraging this insight and in order to encourage model robustness to different compositions of neural membership across recording sessions, we employ dynamic channel dropout to avoid overfitting to the population composition seen during training. Unlike classical population dropout methods where only a fixed fraction of neurons/timesteps [56, 57, 38] or a variable fraction of neurons/timesteps sampled from a conservative range [58, 15] is removed during training, we uniformly sample a dropout rate between 0 and 1 each training iteration and remove population units with the sampled dropout rate. With dynamic channel dropout, we not only encourage the model to be robust to the unit membership but also encourage it to be robust to the size of the population, leading to improved cross-session generalization without additional tuning of dropout rates (see Section 4.8 and Figure 4).

# 3.5 Gradient-free, few-shot cross-session adaptation in unseen neural populations with variable size and order

The overall framework is depicted in Figure 2. We use labeled data from all training sessions to train all model parameters following the above pipeline. The model naturally digests populations of arbitrary size and order in all sessions without any need of session-specific alignment layer or fixed positional embeddings for neural units, hence having the potential to scale up to a large amount of data. When testing on a held-out session, we reuse the trained IDEncoder and only need a few unlabeled calibration trials to infer identities of neural units in the test session, without the need of gradient descent updates to fine-tune session-specific alignment layers or unit/session embeddings. With these benefits, our proposed model removes the time and computation overhead usually required for re-calibrating neural decoders before each session, and facilitates its applicability in real-world iBCI settings where test-time labels are inherently unavailable.
