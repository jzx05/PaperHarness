# 3 Proposed Approach

## Figure caption (what the figure must convey)

Figure 3: Overview of the KVCOMM framework in a three-agent scenario. Initially, each agent precomputes and stores the KV-cache of prefix segments from its prompt template for future reuse. At runtime, upon receiving a new request, agents check placeholder shareability and query matched anchors. Matched anchors help approximate KV-cache offsets for placeholders and subsequent prefixes through embedding-based interpolation. The matching criteria consider length compatibility and embedding proximity. The updated KV-caches are concatenated for efficient decoding. After decoding, the KV-cache Communication module assesses newly generated caches for potential sharing with other agents based on the established matching rules.

## Method section

# 3 Proposed Approach

# 3.1 Preliminaries

Large Language Models and KV-cache. Let $\mathbf { x } = [ \mathbf { h } ^ { 1 } , \dots , \mathbf { h } ^ { L } ]$ denote a list of token embedding sequences, with $\mathbf { h } ^ { l } \in \mathbb { R } ^ { N \times D }$ representing the input token embedding of the $l$ -th transformer layer, where $N$ is the number of tokens and $D$ is the feature dimension. For $\mathbf { h } _ { n } ^ { l }$ (where $n = 1 , 2 , \ldots , N )$ , it is projected by the $l$ -th transformer layer to Query, Key, and Value vectors for the subsequent attention computation using: $\mathbf { q } _ { n } ^ { l } = R _ { n } W _ { Q } ^ { l } \mathbf { h } _ { n } ^ { l }$ , $\mathbf { k } _ { n } ^ { l ^ { - } } = \mathbf { \dot { { R } } } _ { n } W _ { K } ^ { l } \mathbf { h } _ { n } ^ { l }$ , $\mathbf { v } _ { n } ^ { l } = W _ { V } ^ { l } \mathbf { h } _ { n } ^ { l }$ , where $\mathbf { q } _ { n } ^ { l } , \mathbf { k } _ { n } ^ { l } , \mathbf { \dot { v } } _ { n } ^ { l } \in$ $\mathbb { R } ^ { d }$ denotes the $Q , K , V$ values for the $n$ -th input token, $W _ { Q } ^ { l } , W _ { K } ^ { l } , W _ { V } ^ { l }$ refer to the corresponding projection weight matrices, and $R _ { n }$ is the position embedding at position $n$ , such as rotary position embedding (RoPE) [37]. During autoregressive decoding, the model repeatedly attends to all past positions, and stores every $( \mathbf { k } _ { n } ^ { l } , \mathbf { v } _ { \underline { { n } } } ^ { l } )$ pair in GPU memory, known as $K V .$ -cache. Therefore, prefilling a prompt of $N$ tokens costs $\mathcal { O } ( N ^ { 2 } d )$ multiply-adds per layer, dominating inference latency for long contexts. Since RoPE applies the fixed rotation matrix to both Key and Query at each position, cached keys remain valid across subsequent steps with no further arithmetic modification, making KV-cache reuse the primary source of speed-ups in subsequent prefilling and decoding.

Directed-Graph Multi-agent Systems. Following [57, 69, 65], we model a multi-agent system as a directed graph $\mathcal { G } = ( \mathcal { M } , \mathcal { E } )$ whose nodes $m \in \mathcal { M }$ are agents and edges $e = ( m _ { s } \to m _ { t } ) \in \mathcal { E }$ denote one-way message passing from the $m _ { s }$ -th agent to the $m _ { t }$ -th agent. At interaction step $t$ , the $m$ -th agent composes an input prompt $\mathbf { s } _ { m } ^ { ( t ) }$ in the template consisting of (i) fixed prefix segments shared across all turns, and (ii) placeholder segments filled at runtime with user queries, tool results, or upstream agent outputs, as formulated as follows, where prompt, $\mathbf { p } _ { ( m , i ) }$ is the subsequent prefix segment of the $i$ -th placeholder $\mathbf { p } _ { ( m , 0 ) }$ is usually a role-specific system $\phi _ { ( m , i ) } ^ { ( t ) }$ .

$$
\mathbf { s } _ { m } ^ { ( t ) } = \bigl [ \mathbf { p } _ { ( m , 0 ) } , \boldsymbol { \phi } _ { ( m , 1 ) } ^ { ( t ) } , \mathbf { p } _ { ( m , 1 ) } , \boldsymbol { \phi } _ { ( m , 2 ) } ^ { ( t ) } , \mathbf { p } _ { ( m , 2 ) } , \dots , \boldsymbol { \phi } _ { ( m , i ) } ^ { ( t ) } , \mathbf { p } _ { ( m , i ) } \bigr ] .
$$

Our work targets a distinct yet practical setting: a directed multi-agent graph in which each node is an identical RoPE-based LLM checkpoint instantiated with a role-specific system template. Since agents differ in the length of both prefixes and incoming messages, none of the existing static policies can predict the correct positional and contextual shifts; misalignment either forces full recomputation or yields steep accuracy loss. We therefore develop a training-free, prompt-adaptive cache-sharing mechanism, termed KVCOMM, which estimates the true offset on the fly and maintains an online anchor pool to accommodate rapidly changing interaction patterns, reducing prefilling latency without sacrificing task performance. The overall workload of KVCOMM is illustrated in Figure 3, which proceeds as follows.

Positional Alignment is Indispensable. Before analyzing two arbitrary tokens’ cache correlation, we should first solve the position mismatch induced by RoPE. If a token is at position $n$ in one prompt but at $n + \varDelta$ in another, the raw keys differ by an orthogonal rotation $R _ { \varDelta }$ , whose difference can be orders of magnitude larger than the contextual deviation we care about, as demonstrated in Figure 1b. Hence, KVCOMM always de-rotates the stored key by $R _ { - } { \varDelta }$ before measuring similarity between

Figure 4: (a)(b) KV-cache proximity experiments for token pairs sharing identical prefixes: (a) shows the KV-cache distances (measured by $\ell _ { 2 }$ norm) across layers of the token pairs, which are grouped into “near”, “mid”, and “far” by embedding distance between the two tokens in the token pairs. (b) shows the Spearman [36] correlation between embedding distances and KV-cache proximity across layers. (c)(d) KV-cache offset proximity experiments for token pairs prefixed by two distinct contexts: (c) shows the layer-wise KV-cache offset distances between tokens grouped by embedding proximity. (d) shows the Spearman correlation between embedding distance and KV-cache offset proximity. Experimental details are shown in Appendix 6.3.1.

Key cache offsets of two tokens under the same context change. The following analysis assumes this alignment as completed so that the remaining deviations stem mainly from token identity and context.

# 3.2 Token-level Key/Value Similarity for KV Reuse

Motivation. KVCOMM hinges on the empirical observation that per-token KV vectors remain remarkably similar across distinct conversational contexts as long as the model parameters are shared. Intuitively, the residual pathway in every Transformer block keeps a copy of the input representation and adds the attention (Attn) and feed-forward (FFN) refinements:

$$
\mathbf h _ { n } ^ { l + 1 } = \mathbf h _ { n } ^ { l } + \mathrm { F F N } ^ { l } \bigl ( \mathbf h _ { n } ^ { l } + \mathrm { A t t n } ^ { l } ( \mathbf h ^ { l } ) _ { n } \bigr ) ,
$$

where $\mathrm { F F N } ^ { l }$ and $\mathrm { A t t n } ^ { l }$ refer to the FFN and Attn modules in the $l$ -th layer. Hence, the identity information carried by the original embedding ${ \mathbf h } _ { n } ^ { 1 }$ is never overwritten but accumulates across layers, suppressing the variation of the projected keys/values. Below we make this insight precise and quantify how far two distinct tokens are when prefixed with the same contexts.

Proposition 1 (KV-Distance Between Different Tokens). Let $\mathbf { k } _ { n } ^ { l }$ and $\tilde { \mathbf { k } } _ { n } ^ { l }$ be the key vectors of two different tokens at position n at layer $l$ that are prefixed with the same token sequence. Assume Attnl is $\alpha ^ { l }$ -Lipschitz, $\mathrm { F F N } ^ { l }$ is $\beta ^ { l }$ -Lipschitz [20]. Define $\sigma ^ { l } \triangleq \beta ^ { l } ( 1 + n \alpha ^ { l } )$ . Then

$$
\begin{array} { r } { \big \| \mathbf { k } _ { n } ^ { l } - \tilde { \mathbf { k } } _ { n } ^ { l } \big \| \leq C _ { R } C _ { K } ^ { l } \prod _ { j = 1 } ^ { l - 1 } \bigl ( 1 + \sigma ^ { j } \bigr ) \delta _ { n } , \qquad \delta _ { n } = \operatorname* { m a x } _ { k \leq n } \bigl \| \mathbf { h } _ { k } ^ { 1 } - \tilde { \mathbf { h } } _ { k } ^ { 1 } \bigr \| , } \end{array}
$$

where $C _ { R } > 0$ is related to RoPE and $C _ { K } ^ { l } > 0$ is related to $l$ -th layer projection key matrix $W _ { K } ^ { l }$ Similarly, the inequality also holds for the value caches of the two tokens.

The proof is deferred to Appendix 6.2.2. It can be observed that Eq. (3) bounds the KV distance by the embedding gap scaled through layers, so tokens that start closer in embedding space have tighter bounds and greater cache-reuse potential. Figure 4a and $^ \mathrm { 4 b }$ empirically demonstrate this insight, where the KV-caches of “near” token pairs are consistently closer to each other than the other two groups, and the KV-cache proximity is highly correlated to the token embedding distance.

We now examine this relation in multi-agent settings, where two similar tokens face different prefixes.   
two different tokens at positionare the key vectors of the twodenote the key cache deviation at layer ens at peach toke $\mathbf { k } _ { n _ { a } } ^ { l }$ $\tilde { \mathbf { k } } _ { n _ { a } } ^ { l }$ $n _ { a }$ $l$ $\mathbf { p } _ { a }$ $\bar { \mathbf { k } } _ { n _ { b } } ^ { l }$ $\tilde { \bar { \mathbf { k } } } _ { n _ { b } } ^ { l }$ $n _ { b }$ $l$ $\mathbf { p } _ { b }$ $l$ $\dot { \Delta } ^ { l } = \bar { \mathbf { k } } _ { n _ { b } } ^ { l } - \dot { \mathbf { k } } _ { n _ { a } } ^ { l } , \tilde { \Delta } ^ { l } = \bar { \mathbf { k } } _ { n _ { b } } ^ { l } - \tilde { \mathbf { k } } _ { n _ { a } } ^ { \bar { l } }$   
the same Lipschitz assumptions as Proposition $\cdot$ and after positional alignment,

$$
\begin{array} { r } { \| \Delta ^ { l } - \tilde { \Delta } ^ { l } \| \leq 2 C _ { R } C _ { K } ^ { l } \prod _ { j = 1 } ^ { l - 1 } ( 1 + \sigma ^ { j } ) \delta _ { n _ { a } } , \qquad \delta _ { n _ { a } } \ = \ \operatorname* { m a x } _ { k \leq n _ { a } } \big \| \mathbf { h } _ { k } ^ { 1 } - \tilde { \mathbf { h } } _ { k } ^ { 1 } \big \| . } \end{array}
$$

Similarly, the inequality also holds for the value caches of the two tokens.

Proof is in Appendix 6.2.2. Eq. (4) shows that tighter embedding gaps again yield smaller deviation bounds, supporting cross-context offset reuse. Figs. 4c and 4d validate this under the same setup as Figure 4a, with each token evaluated under two distinct prefixes, where the KV-cache offsets of “near” token pairs are also consistently closer to each other than the other two groups, and the KV-cache offset proximity is also highly correlated to the token embedding distance.

The above propositions motivate an anchor-based KV-sharing scheme that stores representative offsets as reusable anchors for future agent interactions to reduce all redundant prefilling latency of agents.

# 3.3 Anchor-based KV-cache Communication

We now introduce our anchor-based communication framework to unify the KV-cache sharing mechanism in multi-agent systems. During setup, each agent extracts placeholder information from its role-specific prompt into a structured dictionary, indicating token positions. The naming conventions for placeholders are detailed in Appendix 6.2.3. Each placeholder initializes an individual anchor pool upon receiving the first sample.

At runtime, subsequent input samples trigger a reuse check across agent placeholders. Agents reuse KV-caches directly from corresponding anchor pools if reuse conditions are satisfied, significantly speeding up inference by skipping redundant prefilling. Otherwise, agents revert to standard prefilling, updating anchor pools with newly computed KV-caches to enrich future reuse opportunities.

Anchor Pool Design. An anchor pool stores key information for each placeholder sample: (1) the base KV-cache, computed independently without external contexts; (2) offsets between the base and actual KV-caches within each agent’s context; and (3) offsets of subsequent neighboring prefix segment’s KV-cache. Thus, an anchor is represented as {ph_name: base KV, agent_id_ph: placeholder offset, agent_id_pf: prefix offset}. Neighboring prefix offsets are crucial due to position-dependent KV-cache shifts introduced by the placeholder’s context changes, as highlighted by the sink attention mechanism [53], which emphasizes local contextual dependencies.

Anchor Prediction. Determining whether newly-generated KV-caches, e.g., responses, user inputs, etc., could be shared or treated as new anchors involves evaluating the embedding-based proximity [61, 29, 64, 59] and token length compatibility with existing anchors. The prediction criterion is designed as follows:

$$
\begin{array} { r } { \mathcal { P } _ { a n c h o r } ( \phi ) = ( \mathcal { L } _ { \phi } > \operatorname* { m a x } _ { \psi \in A } \mathcal { L } _ { \psi } ) \cup ( \mathcal { H } _ { \phi | A } > \gamma \log | \mathcal { A } _ { \phi } | ) , \quad \mathcal { H } _ { \phi | A } = \sum _ { \psi \in A _ { \phi } } w _ { \phi \to \psi } \log w _ { \phi \to \psi } , } \end{array}
$$

where $\mathcal { A }$ refers to the anchor pool that the placeholder $\phi$ belongs to, $\psi$ denotes an anchor in $\mathcal { A }$ , $\mathcal { L } _ { \star }$ represents the sequence length of the sample $\star$ , $\mathcal { H } _ { \phi | \mathcal { A } }$ measures entropy of the embedding-distancebased weights among longer anchors in the anchor pool, $w _ { \phi \to \psi } = { \tt s o f t m a x } ( - \| \mathbf h _ { \phi } - \mathbf h _ { \psi } \| ) , \psi \in \mathcal A _ { \phi }$ , $| \mathcal { A } _ { \phi } |$ refers to the number of anchors longer than $\phi$ in $| { \cal A } |$ , and $\gamma$ is a threshold to determine how far a shareable sample could be away from the anchors of $\mathcal { A }$ in the embedding space. Intuitively, anchors closer in embedding space yield more reliable offset predictions (validated by Prop. 2 and Figure 4c), and length compatibility ensures correct positional alignment (see Figure 1b).

Anchor Update. When KV-cache sharing criteria are unmet, the newly-generated cache becomes a new anchor’s base KV-cache. Agents relying on this unshareable placeholder revert to regular prefilling, providing agent-specific offsets for both the placeholder and its neighboring prefix segments to populate the new anchor entry. Due to GPU memory constraints, we implement an adaptive anchor pruning strategy: once anchor pools reach a predefined size $\nu$ , the least frequently accessed anchor among the earliest-added entries is discarded, maintaining a relevant and efficient anchor repository.

# 3.4 Anchor-based Cache Update

When placeholders in an agent’s prompt are predicted shareable, we efficiently update their KV-caches via anchor matching and offset approximation.

Anchor Matching. We retrieve reliable anchors identified during prediction, performing parallel reads due to independent addressing, leading to negligible overhead compared to traditional prefilling.

Offset Approximation. Using matched anchors, we approximate placeholders’ KV-caches within agent-specific contexts. Neighboring prefix segments are updated similarly based on the placeholder

Table 1: Performance of three cache-management strategies under different numbers of collaborating agents. Accuracy is reported for MMLU and GSM8K (Llama-3.1-8B-Instruct); $\mathrm { P a s s } @ 1$ is reported for HumanEval (Qwen-2.5-coder-7B). Higher is better. In addition, the Reuse Rate is reported for both KVCOMM and CacheBlend. Note that the Reuse Rate for CacheBlend is defined as the proportion of tokens reusing KV-caches in whole token sequences, while the Reuse Rate of KVCOMM is defined as the frequency of agents reusing all KV-caches in the whole serving procedure.   
sample’s embedding proximity. Formally, the KV-cache of the $i$ -th placeholder in the $m$ -th agent is approximated as follows:

$$
\begin{array} { r } { ( \hat { \mathbf { k } } / \hat { \mathbf { v } } ) _ { \phi _ { ( m , i ) } } = ( \mathbf { k } / \mathbf { v } ) _ { \phi _ { ( m , i ) } } + \sum _ { \psi \in A _ { \phi _ { ( m , i ) } } } w _ { \phi _ { ( m , i ) } \to \psi } \cdot \Delta ( \mathbf { k } / \mathbf { v } ) _ { ( m , \psi ) } ^ { \phi } , } \end{array}
$$

where $( \hat { \mathbf { k } } / \hat { \mathbf { v } } ) _ { \phi _ { ( m , i ) } }$ refers to the approximated K/V cache for the placeholder $\phi _ { ( m , i ) }$ . $( \mathbf { k } / \mathbf { v } ) _ { \phi _ { ( m , i ) } }$ is the base K/V cache for the placeholder $\phi _ { ( m , i ) }$ . $w _ { \phi _ { ( m , i ) } \to \psi }$ is the softmax mapping of $- \| \mathbf { h } _ { \phi _ { ( m , i ) } } - \mathbf { h } _ { \psi } \|$ across the anchor dimension. $\Delta ( \mathbf { k } / \mathbf { v } ) _ { ( m , \psi ) } ^ { \phi }$ is the placeholder $\phi$ ’s cache offsets in the $m$ -th agent for the anchor $\psi$ . Prefix segment updates follow an analogous process:

$$
\begin{array} { r } { ( \hat { \mathbf { k } } / \hat { \mathbf { v } } ) _ { \mathbf { p } _ { ( m , i ) } } = ( \mathbf { k } / \mathbf { v } ) _ { \mathbf { p } _ { ( m , i ) } } + \sum _ { \psi \in A _ { \phi _ { ( m , i ) } } } w _ { \phi _ { ( m , i ) }  \psi } \cdot \Delta ( \mathbf { k } / \mathbf { v } ) _ { ( m , \psi ) } ^ { \mathbf { p } } , } \end{array}
$$

where $( \hat { \mathbf { k } } / \hat { \mathbf { v } } ) _ { \mathbf { p } _ { ( m , i ) } }$ refers to the approximated K/V cache for the prefix segment p $\mathbf { p } ( m , i )$ . $( \mathbf { k } / \mathbf { v } ) _ { \mathbf { p } _ { ( m , i ) } }$ (m,i)is the base K/V cache for the prefix segment p(m,i). ∆(k/v) (m,ψ) is the corresponding prefix segment’s cache offset in the $m$ -th agent for the anchor $\psi$ .

After approximation, updated caches are concatenated and directly fed into decoding, substantially reducing prefilling latency via parallel processing. The overall algorithm is listed in Appendix 6.2.5.
