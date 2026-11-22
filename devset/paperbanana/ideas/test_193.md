# 4 Proposed framework

## Figure caption (what the figure must convey)

Figure 1: Overview of PROSPERO. Each active learning iteration begins with training a surrogate model on the current dataset (A). The surrogate is then used to identify fitness-relevant residues within the top sequence (B), which are subsequently masked, yielding partially masked sequences (C). EvoDiff, guided by the surrogate, completes these sequences to generate new candidates $( \mathrm { D } )$ , which are evaluated by the oracle and added to the dataset (E).

## Method section

# 4 Proposed framework

Algorithm 1: Active Learning with PROSPERO

Input: Oracle $f$ , proxy $f _ { \theta }$ , initial dataset $\mathcal { D } _ { 0 }$ , active learning rounds $N$ , pre-trained generative model $\mathcal { P }$ , oracle budget $K$ , SMC batch size $B$   
1 for $n \gets 1$ to $N$ do   
2 Fit $f _ { \theta }$ on dataset $\mathcal { D } _ { n - 1 }$ : $\theta \gets \arg \operatorname* { m i n } _ { \theta } \mathbb { E } _ { x \sim D _ { n - 1 } } \left[ ( f ( x ) - f _ { \theta } ( x ) ) ^ { 2 } \right]$   
3 Select starting sequence: $x _ { \mathrm { s t a r t } } \gets \arg \operatorname* { m a x } _ { x \in \mathcal { D } _ { n - 1 } } f ( x )$   
4 Get masked variants of $x _ { \mathrm { s t a r t } }$ : $\left\{ \tilde { x } ^ { ( i ) } \right\} _ { i = 1 } ^ { B } \gets \mathrm { T A R G E T E D M A S K I N G } ( x _ { \mathrm { s t a r t } } , f _ { \theta } )$ // Algorithm 2   
5 Propose new candidate sequences: $\{ x ^ { ( i ) } \} _ { i = 1 } ^ { K }  \mathrm { C O N S T R A I N E D S M C } ( \{ \tilde { x } ^ { ( i ) } \} _ { i = 1 } ^ { B } , \mathcal { P } , f _ { \theta } )$ // Algorithm 3   
6 oracle: $\hat { \mathcal { D } _ { n } } \gets \left\{ ( \boldsymbol { x } ^ { ( i ) } , f ( \boldsymbol { x } ^ { ( i ) } ) ) \right\} _ { i = 1 } ^ { K }$   
7 Update dataset: $\mathcal { D } _ { n }  \mathcal { D } _ { n - 1 } \cup \hat { \mathcal { D } } _ { n }$

PROSPERO follows the active learning loop illustrated in Figure 1 and outlined in Algorithm 1, consisting of: (i) training the surrogate model $f _ { \theta }$ on the current dataset $\mathcal { D } _ { n - 1 }$ by minimizing the loss $\mathcal { L } ( \theta ) = \breve { \mathbb { E } } _ { x \sim D _ { n - 1 } } \big [ ( f ( \breve { x ) } - f _ { \theta } ( x ) \breve { ) ^ { 2 } } \big ] ;$ (ii) identifying and masking fitness-relevant residues in $x _ { \mathrm { s t a r t } }$ with targeted masking; (iii) sampling new candidate sequences using biologically-constrained SMC; (iv) evaluating candidates with the oracle $f$ and augmenting $\mathcal { D } _ { n - 1 }$ . As demonstrated by Antoniuk et al. [32], the use of the active learning loop is expected to expand the support of the surrogate model, thereby providing a more reliable guiding signal to the pre-trained generative model. In the remainder of this section, we describe two core innovations of our framework: the targeted masking and the biologically-constrained SMC (line 4 and line 5 of Algorithm 1, respectively), which represent the key methodological advances of PROSPERO over prior approaches.

# 4.1 Targeted masking

Our targeted masking strategy is inspired by alanine scanning, a mutagenesis technique used both experimentally and in silico to identify functionally important residues by substituting each position with alanine—a neutral amino acid that disrupts side-chain interactions [33–36]. Traditionally, alanine scanning aims to locate critical residues one at a time based on wet-lab experiments or $i n$ silico structural modeling. In PROSPERO, we propose a batched strategy that operates purely in sequence space to identify positions within $x _ { \mathrm { s t a r t } }$ that are fitness-relevant but at the same time tolerant to mutation. Specifically, we construct $S$ batches of $B$ mutated sequences (denoted collectively as $\{ x ^ { ( i ) } \} _ { i = 1 } ^ { B \cdot S } )$ by randomly substituting a subset of residues at locations $\mathcal { T } ^ { ( i ) } \subset \{ 1 , \ldots , L \}$ with alanine. Each such mutated sequence is scored by the surrogate model $f _ { \theta }$ , which returns a predictive mean and uncertainty estimate: $f _ { \theta } ( x ^ { ( i ) } ) = ( \bar { \mu _ { \theta } } ( x ^ { ( i ) } ) , \sigma _ { \theta } \bar { ( } x ^ { ( i ) } ) )$ . We select the top $B$ sequences according to the Upper Confidence Bound (UCB) [37] acquisition function, identifying substitutions that are not immediately harmful yet exhibit uncertainty suggestive of functional relevance of the affected residues. For each selected sequence, we construct a partially masked sequence $\tilde { x } ^ { ( i ) }$ by replacing previously substituted positions with a mask token: $\tilde { x } ^ { ( i ) } [ j ] = [ \mathrm { M A S K } ]$ if $j \in \mathcal { T } ^ { ( i ) }$ , and $\tilde { x } ^ { ( i ) } [ j ] = x _ { \mathrm { s t a r t } } [ j ]$ otherwise. The resulting batch $\{ \tilde { x } ^ { ( i ) } \} _ { i = 1 } ^ { B }$ is then used as input to the guided generative procedure described next.

# 4.2 Biologically-constrained Sequential Monte Carlo

To design sequences with high fitness, one aims to sample from the posterior $p ( x \mid y ) \propto p ( y \mid x ) p ( x )$ Since querying the true fitness function given by an oracle $f$ is assumed to be expensive, $p ( y \mid x )$ is

typically approximated using a surrogate $f _ { \theta }$ . This yields the following target posterior distribution:

$$
\gamma ( x ) = \frac { f _ { \theta } ( x ) \cdot \mathcal { P } ( x ) } { Z } ,
$$

where ${ \mathcal { P } } ( x )$ denotes a prior over sequences and $Z$ is a normalization constant. ${ \mathcal { P } } ( x )$ can be modeled in various ways; here, we use EvoDiff-OADM [38]. This formulation poses two key challenges: (i) surrogate models may exhibit low fidelity on out-of-distribution sequences, and (ii) direct sampling from $\gamma ( x )$ is infeasible due to the intractability of $Z$ . Next, we describe how PROSPERO overcomes these challenges.

Addressing surrogate misspecification with biologically constrained exploration To encourage biologically plausible exploration even under potential surrogate misspecification, we constrain candidate sampling in PROSPERO by leveraging the charge class of wild-type residues as an explicit biological prior. This draws inspiration from reduced amino acid alphabets (RAAs), which simplify sequence space by grouping residues with similar physicochemical and functional properties, exploiting the many-to-one relationship between sequence and structure [39, 40]. Biasing exploration toward substitutions within the same class favors alternative sequences that are more likely to preserve wild-type fitness, irrespective of the surrogate quality. We select charge as the grouping criterion, given its both fundamental and universal role in stabilizing protein structure via salt bridges, hydrogen bonding, and electrostatic interactions [41]. Specifically, for each partially masked sequence $\tilde { x ( \ i ) }$ , we further divide the set of masked positions $\bar { \mathcal { T } } ^ { ( i ) }$ into three disjoint subsets: positive $\mathcal { T } _ { ( + ) } ^ { ( i ) } = \{ j \in \mathcal { T } ^ { ( i ) } \ | \ x _ { \mathrm { s t a r t } } [ j ] \in \{ \mathrm { R } , \mathrm { K } , \mathrm { H } \} \}$ ; negative $\mathcal { T } _ { ( - ) } ^ { ( i ) } = \{ j \in \mathcal { T } ^ { ( i ) } \ | \ x _ { \mathrm { s t a r t } } [ j ] \in \{ \mathrm { D } , \mathrm { E } \} \}$ ; and neutral $\mathcal { T } _ { ( 0 ) } ^ { ( i ) } = \{ j \in \mathcal { I } ^ { ( i ) } \mid x _ { \mathrm { s t a r t } } [ j ] \notin \{ \mathbf { R } , \mathbf { K } , \mathbf { H } , \mathbf { D } , \mathbf { E } \} \}$ . We formalize constrained sampling as sampling from the conditional distribution $\mathcal { P } _ { R A A } ( \cdot \mid \cdot )$ , defined over normalized logits of the base model $\mathcal { P }$ restricted to amino acids in the same charge class as the wild-type residues at positions $\boldsymbol { \mathcal { T } ^ { ( i ) } }$ .

Sampling from an intractable distribution using Sequential Monte Carlo To sample from the intractable target distribution $\gamma ( x )$ , in PROSPERO we perform approximate inference using SMC. Rather than directly sampling from complex, high-dimensional $\gamma ( x _ { 1 : L } )$ defined over full sequences, SMC decomposes the problem into sequential sampling from a series of simpler, unnormalized intermediate target distributions $\{ \tilde { \gamma } _ { l } ( x _ { 1 : l } ) \} _ { l = 1 } ^ { L }$ , relying on a tractable proposal distribution and resampling based on intermediate importance weights (for background, refer to Appendix C). This allows us to sample sequences from the approximate target posterior in a residue-by-residue manner. We start by capitalizing on EvoDiff’s order-agnostic nature by defining the sampling permutation order for each $\tilde { x } ^ { ( i ) }$ as $\pi ^ { ( i ) } = \mathrm { c o n c a t } ( \{ j \notin \mathbb { Z } ^ { ( i ) } \} , \mathbb { Z } _ { ( - ) } ^ { ( i ) } , \mathbb { Z } _ { ( + ) } ^ { ( i ) } , \mathbb { Z } _ { ( 0 ) } ^ { ( i ) } )$ . For simplicity, we assume that all sequences in the batch share the same number of masked positions $\begin{array} { r } { \left| \mathcal { I } \right| = \operatorname* { m a x } _ { i = 1 } ^ { B } \left| \mathcal { T } ^ { ( i ) } \right| } \end{array}$ . In practice, for sequences with fewer masked tokens, no new proposals are made once all masked positions have been filled, but these sequences remain in the population and are still included in weighting and resampling (see Algorithm 3). We proceed by performing the following operations at each unmasking step $t = L - | \mathcal { T } | + 1 , \dots , L$ :

(i) Constrained proposal: constrained base model: $\tilde { x } ^ { ( i ) }$ no acid at position . $\pi ^ { ( i ) } ( t )$ from the $\tilde { x } _ { \pi ( t ) } ^ { ( i ) } \sim \mathcal { P } _ { R A A } ( \tilde { x } _ { \pi ( t ) } ^ { ( i ) } \mid \tilde { x } _ { \pi ( < t ) } ^ { ( i ) } )$

(ii) Weighting: since the surrogate model $f _ { \theta }$ operates only on fully unmasked sequences, intermediate targets $\tilde { \gamma } _ { t } \big ( \tilde { x } _ { \pi ( \leq t ) } \big )$ are defined only implicitly and cannot be used directly to compute importance weights $w _ { t }$ . Instead, we approximate $w _ { t }$ by first rolling out the remainder of each sequence with the base model:

$$
x _ { \mathrm { u n r o l l } } ^ { ( i ) } \sim \prod _ { s = t + 1 } ^ { T } \mathcal { P } _ { R A A } ( \tilde { x } _ { \pi ( s ) } ^ { ( i ) } \mid \tilde { x } _ { \pi ( < s ) } ^ { ( i ) } ) ,
$$

followed by scoring it with the surrogate model logits of the base model are constrained to char $\hat { y } ^ { ( i ) } = \mu _ { \theta } ( x _ { \mathrm { u n r o l l } } ^ { ( i ) } ) + k \cdot \sigma _ { \theta } ( x _ { \mathrm { u n r o l l } } ^ { ( i ) } )$ . As thees from $\mathcal { P } _ { R A A }$ do not reflect the true prior over sequences. We therefore compute the perplexity of the unconstrained model $\mathcal { P }$ , compensating for cases where $\mathcal { P } _ { R A A }$ assigns uniformly low

likelihoods across all available choices:

$$
\mathrm { P e r p } ( x _ { \mathrm { u n r o l l } } ^ { ( i ) } ) = \exp \left( - \frac { 1 } { | \mathcal { Z } | } \sum _ { s = T - | \mathcal { Z } | + 1 } ^ { T } \log \mathcal { P } ( x _ { \mathrm { u n r o l l } _ { \pi ( s ) } } ^ { ( i ) } \mid x _ { \mathrm { u n r o l l } _ { \pi ( < s ) } } ^ { ( i ) } ) \right) .
$$

Finally, the unnormalized importance weights for each sequence $\tilde { x } ^ { ( i ) }$ are computed as $w _ { t } ^ { ( i ) } \ = \ \hat { y } ^ { ( i ) } / \operatorname { P e r p } ( x _ { \mathrm { u n r o l l } } ^ { ( i ) } )$ , with the perplexity term correcting bias introduced by the constrained sampling.

(iii) Resampling: we sample a new population of partially masked sequences based on their normalized weights, effectively discarding sequences improbable under $\tilde { \gamma } _ { t } \big ( \tilde { x } _ { \pi ( \leq t ) } \big )$ :

$$
\tilde { x } ^ { ( i ) } \sim \mathrm { C a t } \left( \{ \tilde { x } ^ { ( i ) } \} _ { i = 1 } ^ { B } , \left\{ \frac { w _ { t } ^ { ( i ) } } { \sum _ { j = 1 } ^ { B } w _ { t } ^ { ( j ) } } \right\} _ { i = 1 } ^ { B } \right) .
$$

After all sequences have been fully unmasked, we select the top $K$ candidates for oracle evaluation by ranking both the final population and intermediate rollouts from the last $n _ { \mathrm { k e e p } }$ unmasking steps according to their predicted UCB scores $\hat { y }$ .
