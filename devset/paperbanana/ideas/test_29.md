# 3 Methodology

## Figure caption (what the figure must convey)

Figure 3: The framework of $S ^ { 2 } \mathrm { T } S$ -LLM. After processing the input time series through $\cdot$ spectral symbolization and $\cdot$ contextual segmentation, we obtain time-aware textual abstractions and remapped positions. $\cdot$ These, together with the time series, are embedded, packed with prompts, and fed into the pre-trained LLM. $\cdot$ The LLM outputs are fused and projected to generate predictions.

## Method section

# 3 Methodology

Given a sequence of textual tokens $\pmb { X } = \{ x _ { i } \} _ { i = 1 } ^ { l - 1 }$ , LLMs typically encode tokens via a tokenizer $\psi ( \cdot )$ and assign sequential positional indices $P = \{ p _ { i } \} _ { i = 1 } ^ { l - 1 }$ for tokens to generate next output tokens $\pmb { Y } = \{ y _ { i } \} _ { i = l } ^ { L }$ as follows,

$$
\{ \pmb { y } _ { i } \} _ { i = l } ^ { L } = \mathbf { L } \mathbf { L } \mathbf { M } \mathbf { s } \left( \psi \left( \left\{ \pmb { x } _ { i } \right\} _ { i = 1 } ^ { l - 1 } \right) , \{ p _ { i } \} _ { i = 1 } ^ { l - 1 } \right) , \quad \mathrm { w h e r e } \quad p _ { i } = i \forall i \in \{ 1 , \ldots , l - 1 \} ,
$$

where $\psi ( \cdot )$ transforms tokens into $d$ -dimension representations. $p _ { i }$ indicates the position of token $x _ { i }$ in a sequence, allowing LLMs to capture the token’s contextual dependence. When applying LLMs to time series analysis, the inherent gaps in representation space and contextual structure between time series and natural language hinder the models’ capacity for temporal reasoning. To unlock the potential of LLMs for time series tasks, we focus on bridging time series and linguistics by (i) learning textual representations to align with time series patterns and (ii) reassigning the positional indices to alleviate the contextual mismatches.

Figure 3: The framework of $S ^ { 2 } \mathrm { T } S$ -LLM. After processing the input time series through $\cdot$ spectral symbolization and $\cdot$ contextual segmentation, we obtain time-aware textual abstractions and remapped positions. $\cdot$ These, together with the time series, are embedded, packed with prompts, and fed into the pre-trained LLM. $\cdot$ The LLM outputs are fused and projected to generate predictions.

# 3.1 Overview

As depicted in Figure 3, our framework encompasses four core components: (1) spectral symbolization, (2) contextual segmentation, (3) LLM-based embedding, and (4) time-linguistic fusion. Given a sequence of observations $\pmb { X } \in \mathbb { R } ^ { N \times L }$ , where $\boldsymbol { X }$ consists of $N$ univariate time series over $L$ time steps. Following conventional LLM-based approaches [22], we initially separate multivariate time series into $N$ univariate series, where the $n$ -th univariate time series is denoted as $\boldsymbol { X } ^ { ( n ) } \in \mathbb { R } ^ { 1 \times L }$ . Each univariate time series is partitioned independently into $\begin{array} { r } { Q = \lfloor \frac { L - M } { R } \rfloor + 1 } \end{array}$ patches, denoted as $\hat { \pmb X } ^ { ( n ) } \in \mathbb { R } ^ { Q \times M }$ , using a patch size of $M$ and a stride of $R$ . Subsequently, these patches undergo a spectral symbolization to craft a textual abstraction $\pmb { T } ^ { ( n ) }$ for representing temporal patterns, and a contextual segmentation to reassign positional indices $P ^ { ( n ) }$ for capturing temporal context. Upon feedforwarding time series, textual abstractions and positional indices through a pre-trained LLM, we fuse the LLM’s time-linguistic outputs and project them to derive the predictions $\hat { Y } ^ { ( n ) }$ for downstream tasks such as forecasting, classification, etc., with the overall objective to minimize the errors between ground truth $\mathbf { Y }$ and predictions.

# 3.2 Spectral Symbolization

To bridge the representation gap between time series and linguistics, a common strategy is aligning time series with existing vocabulary via transformations, such as converting time series into word embeddings [24, 23] or prototypes [9, 7]. However, these transformations aim to textually represent temporal sequence in a time domain rather than frequency domain, yet they struggle to losslessly describe complex variations of time series. For example, a sequence [66, 45, 24, 32, 27, 33, 16, 8] could be transformed into a textual abstraction like “The series starts at 66 and drops to 24 over the first three points. After reaching 24, it briefly fluctuates between 32, 27, and 33, then falls again to 16 and finally 8”. While accurate, this lossless abstraction is far longer than the original sequence, reducing the efficiency of LLM learning and limiting practical applicability. In practice, a common alternative is to simplify temporal dynamics by tokenizing the same sequence merely as “decreasing from 66 to 8”. While this achieves efficiency, it overlooks critical local variations (e.g., the intermediate fluctuations $3 2  2 7  3 3$ ). As such, how to textually abstract time series in a brief yet precise manner—thereby enhancing LLMs’ temporal comprehension—remains an open issue.

To achieve this, we propose a spectral symbolization paradigm that transforms frequency-domain patterns of time series $\bar { \pmb X } ^ { ( n ) } \in \bar { \mathbb { R } } ^ { Q \times M }$ into symbolic sequences, rather than modeling time-domain features. Technically, a time series can be expressed as a superposition of sine waves characterized by various frequencies through Fast Fourier Transform (FFT) [10],

$$
\left[ f _ { q , 1 } , f _ { q , 2 } , \cdot \cdot \cdot , f _ { q , \lfloor \frac { M } { 2 } \rfloor } \right] = \mathrm { F F T } \left( \hat { X } _ { q } ^ { ( n ) } \right) ,
$$

where $\hat { X } _ { q } ^ { ( n ) }$ is the $q$ -th patch of time series and $f _ { q , * }$ denotes a specific frequency. $\lfloor \frac { M } { 2 } \rfloor$ is the number of frequencies, equal to half of the dimensions $M$ because of the symmetry of FFT. Compared to timedomain data, frequency-domain signals are typically sparse and dominated by a few components, which helps reduce noise caused by complex temporal variations [13]. The compact nature of frequency allows us to use a finite and fixed set of textual tokens for time-series representation,

$$
\Big [ v _ { 1 } , v _ { 2 } , \cdot \cdot \cdot , v _ { \lfloor \frac { M } { 2 } \rfloor } \Big ] \longleftarrow \Big [ f _ { q , 1 } , f _ { q , 2 } , \cdot \cdot \cdot , f _ { q , \lfloor \frac { M } { 2 } \rfloor } \Big ] ,
$$

where $v _ { m }$ is the $m$ -th textual token corresponding to $f _ { q , m }$ . To distinguish time series representation between patches, we further identify salient textual tokens from $\left[ v _ { 1 } , \cdots , v _ { \lfloor \frac { M } { 2 } \rfloor } \right]$ for each patch $\hat { X } _ { q } ^ { ( n ) }$ to describe its unique patterns. Specifically, we select the textual tokens corresponding to the top- $k$ frequencies with the highest amplitudes to form an abstraction of the time series, denoted as $\pmb { T _ { q } ^ { ( n ) } } = \{ v _ { i } \} _ { i = 1 } ^ { k }$ ,

$$
\{ v _ { 1 } , v _ { 2 } , \cdots , v _ { k } \} \underset { k \in \{ 1 , \cdots , \lfloor \frac { M } { 2 } \rfloor \} } { \longleftarrow } \{ f _ { q , 1 } , f _ { q , 2 } , \cdots , f _ { q , k } \} = \underset { k \in \{ 1 , \cdots , \lfloor \frac { M } { 2 } \rfloor \} } { \arg \mathrm { T o p k } } \left( \mathrm { A m p } \left( \mathrm { F F T } \left( \hat { X } _ { q } ^ { ( n ) } \right) \right) \right)
$$

where $\mathrm { A m p } ( \cdot )$ represents the calculation of amplitude values. $\{ f _ { q , 1 } , f _ { q , 2 } , \cdot \cdot \cdot , f _ { q , k } \}$ are top- $k$ frequency components selected from the $q$ -th data patch. Although these top- $k$ frequencies carry relatively compact information, they are capable of capturing the global patterns of a time series[30, 31, 32], supporting an effective characterization of the sequence. For instance, given the same sequence [66, 45, 24, 32, 27, 33, 16, 8] mentioned above, using the top-2 frequency components can reconstruct a sequence [57, 36, 14, 33, 32, 46, 23, 10] that preserves the original trend of “decreasing fluctuating decreasing”.

For mapping a frequency $f _ { q , k }$ to a token $v _ { k }$ , one straightforward approach is to assign predefined textual vocabulary (such as “trend” and “peak”) to each frequency based on the datasets and tasks. However, this requires labor-intensive manual selection and lacks generalizability across different settings. As an alternative, we choose the first $\lfloor \frac { M } { 2 } \rfloor$ ASCII symbols (e.g., “ $@$ ”, “!”, or $" + "$ ) to describe corresponding $\lfloor \frac { M } { 2 } \rfloor$ frequencies. Although these symbols do not carry explicit semantics, LLMs can use the statistical properties learned during pretraining [33, 34, 35] to interpret them like a foreign language, associating different symbol combinations with distinguishable spectral patterns. Consequently, the mapped top- $k$ textual tokens $\{ v _ { 1 } , v _ { 2 } , \cdots , v _ { k } \}$ provides concise yet unambiguous cues that enable LLMs distinguish global time-series trends such as periodicity, volatility, or smoothness. In this paper, we implement the model using the ASCII symbol mapping scheme, while the implementation details and results of the predefined vocabulary mapping are additionally reported in the Appendix E.6.

# 3.3 Contextual Segmentation

Due to the contextual discrepancy between time series and natural language, the token-level position encoding assigns sequential indices to time-series patches (as shown in Eq. 1), which hinders LLMs from capturing temporal trend continuity, such as downward and upward movements. To address this, we propose a contextual segmentation paradigm that dynamically partitions a sequence of $Q$ patches into several blocks and assigns a positional index to each block. Regarding an input time series $\hat { \mathbf { X } } ^ { ( n ) } = \left[ \hat { \pmb { x } } _ { 1 } ^ { ( n ) } , \cdot \cdot \cdot , \hat { \pmb { x } } _ { Q } ^ { ( n ) } \right]$ , we first pass it through a GRU to get hidden embeddings $\left\{ c _ { q } ^ { ( n ) } \right\} _ { q = 1 } ^ { Q }$ , and then calculate their segment score $\pmb { s }$ through $\ell _ { 2 }$ -distance,

$$
\left\{ c _ { q } ^ { ( n ) } \right\} _ { q = 1 } ^ { Q } = \mathrm { G R U } \left( \left\{ \hat { x } _ { q } ^ { ( n ) } \right\} _ { q = 1 } ^ { Q } \right) , \quad s \left( i , j \right) = \| c _ { i } ^ { ( n ) } - c _ { j } ^ { ( n ) } \| _ { 2 } .
$$

Intuitively, the score $s \left( i , j \right)$ determines whether the patches $i$ and $j$ should belong to the same block: if $\mathbf { \boldsymbol { s } } ( i , j ) \mathbf { \boldsymbol { \check { < } } } \gamma$ , they are grouped together; otherwise, they are separated. After obtaining $B$ segments, we assign sequential positional indices $P ^ { ( n ) }$ from 1 to $B$ to the resulting segments. Here, we provide an intuitive example to illustrate the difference between our segment-level position and token-level position encoding of standard LLMs: given a time series with 6 patches, conventional token-level encoding assigns sequential indices $[ \bar { 1 } , 2 , 3 , 4 , 5 , 6 ]$ , whereas our approach may assign grouped indices like $[ 1 , 1 , 1 , 2 , 2 , 3 ]$ to better reflect structural continuity. These segment-level positions are subsequently fed into the LLMs to enhance the model’s awareness of temporal context. Notably, segmentation is used solely for reassigning positions and does not alter the input time series itself.

# 3.4 LLM-based Embedding

Given the time series $\hat { X } ^ { ( n ) }$ and learned textual abstraction $\pmb { T } ^ { ( n ) }$ , we embed them using a simple linear layer $\phi ( \cdot )$ and concatenate them with a learnable timestamp parameter $\tau$ ,

$$
\pmb { E } _ { X } ^ { ( n ) } = \phi ( \pmb { X } ^ { ( n ) } ) \oplus \pmb { \tau } , \quad \pmb { E } _ { T } ^ { ( n ) } = \phi ( \pmb { T } ^ { ( n ) } ) \oplus \pmb { \tau } .
$$

Then, inspired by success rompt engineering [36], we augment the embeddings ${ \pmb E } _ { X } ^ { ( n ) }$ and ${ \pmb E } _ { T } ^ { ( n ) }$ $\pmb { H }$ (e.g., “Predict future sequences using previous data” for forecasting task) as LLMs’ input tokens $Z _ { X } ^ { ( n ) }$ ) and Z(n)T . Regarding that an embedding $E _ { \ast } \in \{ E _ { X } , E _ { T } \} =$ $[ e _ { * , 1 } , e _ { * , 2 } , \cdot \cdot \cdot , e _ { * , B } ]$ is divided into $B$ blocks through contextual segmentation and a prompt ${ \pmb { H } } =$ $[ h _ { 1 } , h _ { 2 } , \cdots , h _ { W } ]$ has $W$ words, we split the embeddings into $G$ slices and insert the prompt at the end of each slice as follows,

$$
Z _ { * } ^ { ( n ) } = \left\{ e _ { * , g \times U + 1 } ^ { ( n ) } , \cdots , e _ { * , g \times U + U } ^ { ( n ) } , h _ { 1 } , \cdots , h _ { W } ~ | ~ g \in [ 0 , 1 , \cdots , G - 1 ] , U = \lfloor \frac { B } { G } \rfloor \right\} .
$$

The token sequences $Z _ { X } ^ { ( n ) }$ ) and Z(n)X a re processed by a shared backbone LLM with segment-level positional indices $P ^ { ( n ) }$ , yielding the output representations $O _ { X } ^ { ( n ) }$ and ${ O } _ { T } ^ { ( n ) }$ , respectively. Following common fine-tuning practices for LLMs [22], we freeze all components of the LLMs except for Layer Normalization (LN) layers, allowing time series adaptation.

# 3.5 Time-Linguistic Fusion

As the textual output ${ O } _ { T } ^ { ( n ) }$ represent frequency-domain patterns distinct from the time-domain output $O _ { X } ^ { ( n ) }$ , we treat ${ O } _ { T } ^ { ( n ) }$ as a complementary guide and dynamically integrate it with $O _ { X } ^ { ( n ) }$ via a gated residual update, ensuring that predictions remain in the time domain:

$$
{ \cal O } ^ { ( n ) } = { \cal O } _ { X } ^ { ( n ) } + A ^ { ( n ) } \odot \sigma ( { \cal O } _ { T } ^ { ( n ) } ) \odot { \cal O } _ { X } ^ { ( n ) } , \quad A ^ { ( n ) } = \frac { { \cal O } _ { T } ^ { ( n ) } { \cal O } _ { X } ^ { ( n ) } } { \| { \cal O } _ { T } ^ { ( n ) } \| \| { \cal O } _ { X } ^ { ( n ) } \| } .
$$

Here, $\sigma ( \cdot )$ denotes a sigmoid activation that nonlinearly transforms spectral features, serving as a gating signal [37] to leverage frequency information in controlling which components of the timedomain signal are preserved or suppressed. The cosine similarity $\bar { A } ^ { ( n ) }$ further modulates the fusion, emphasizing time-domain components that are semantically aligned with frequency-domain patterns. Finally, the fused outputs ${ \cal O } ^ { ( n ) }$ are processed through prefix truncation [9], flattening, and a linear projection to produce the final prediction Yˆ (n).
