# 2 Methods

## Figure caption (what the figure must convey)

Figure 2: An architecture for generalizable, real-time neural decoding. POSSM combines individual spike tokenization [12] and input-output cross-attention [22] with a recurrent SSM backbone. In this paper, we typically consider $k = 3$ and $T _ { c } = 5 0 \mathrm { m s }$ .

## Method section

# 2 Methods

We focus on decoding neuronal spiking activity, which consists of discrete events triggered when excitatory input to a neuron exceeds a certain threshold. The timing and frequency of spikes encode information conveyed to other neurons throughout the brain, underlying a communication system that is central to all neural function [24, 25]. However, their sparse nature [26] requires an effective input representation that can handle their temporal irregularity. Furthermore, there exists no direct mapping between the neurons of one living organism to another, highlighting the non-triviality of the alignment problem when training across multiple individuals. In this section, we describe how POSSM is designed to sequentially process sub-second windows of these spikes for the online prediction of behaviour, while maintaining a flexible input framework that allows it to efficiently generalize to an entirely new set of neurons during finetuning.

# 2.1 Input processing

Streaming neural activity as input. Our focus is on real-time performance, which requires minimal latency between the moment that neural activity is observed and when a corresponding prediction is generated. This constraint significantly limits the time duration, and consequently the amount of data, that a model can use for each new prediction. To this end, POSSM maintains a hidden state as data is streamed in, allowing it to incorporate past information without reprocessing previous inputs. In each chunk, the number of spikes varies, meaning each input is represented as a variable-length sequence of spikes. While POSSM generally uses contiguous $5 0 ~ \mathrm { m s }$ time chunks here, we also demonstrate strong performance with $2 0 \mathrm { m s }$ chunks (see Section D.1). In theory, these windows could even be shorter or longer (and even overlapping) depending on the task, with the understanding that there would be some trade-off between temporal resolution and computational complexity.

Spike tokenization. We adopt the tokenization scheme from the original POYO model, where each neuronal spike is represented using two pieces of information: (1) the identity of the neural unit which it came from and (2) the timestamp at which it occurred (see Figure 2). The former corresponds to a unique learnable unit embedding for each neuron, while the latter is encoded with a rotary position embedding (RoPE) [27] that allows the tokens to be processed based on their relative timing rather than their absolute timestamps. For example, a spike from some neuron with integer ID $i$ that occurs at time $t _ { \mathrm { s p i k e } }$ would be represented as a $D$ -dimensional token $\mathbf { x }$ , given by:

$$
\mathbf { x } = \left( \mathrm { U n i t E m b } ( i ) , t _ { \mathrm { s p i k e } } \right) ,
$$

where $\mathrm { U n i t E m b : } \mathbb { Z } \to \mathbb { R } ^ { D }$ is the unit embedding map and $D$ is a hyperparameter. As tokenization is an element-wise operation, a time chunk with $N$ spikes will yield $N$ spike tokens. We opt to use the general term “neural unit”, as spikes could be assigned at a coarser specificity than an individual neuron (e.g., multi-unit activity on a single electrode channel) depending on the dataset and task at hand. This flexibility, coupled with the model’s ability to handle a variable number of units, facilitates both training and efficient finetuning (see Section 2.3) on multiple sessions and even across datasets.

# 2.2 Architecture

Input cross-attention. We employ the original POYO [12] encoder, where a cross-attention module inspired by the PerceiverIO architecture [22] compresses a variable-length sequence of input spike tokens into a fixed-size latent representation. Unlike POYO, however, the encoder is applied on short $5 0 \mathrm { m s }$ time chunks, each of which is mapped to a single latent vector. This is achieved by setting the spike tokens as the attention keys and values, and using a learnable query vector $\mathbf { q } \in \mathbb { R } ^ { 1 \times M }$ , where $M$ is a hyperparameter. Given a sequence $\mathbf { X } _ { t } = [ \mathbf { x } _ { 0 } , \mathbf { x } _ { 1 } , . . . , \mathbf { x } _ { N } ] ^ { \top } \in \mathbf { \bar { \mathbb { R } } } ^ { N \times D }$ of $N$ spike tokens from some chunk of time indexed by $t$ , the latent output of the cross-attention module is computed as such:

$$
\mathbf { z } ^ { ( t ) } = \mathrm { s o f t m a x } \left( \frac { \mathbf { q } \mathbf { K } _ { t } ^ { \top } } { \sqrt { D } } \right) \mathbf { V } _ { t } ,
$$

where $\mathbf { K } _ { t } = \mathbf { X } _ { t } \mathbf { W } _ { k }$ and $\mathbf { V } _ { t } = \mathbf { X } _ { t } \mathbf { W } _ { v }$ , with $\mathbf { W } _ { k } , \mathbf { W } _ { v } \in \mathbb { R } ^ { D \times M }$ , are the projections of the input token sequence, following standard Transformer notation. Following POYO, our implementation also uses the standard Transformer block with pre-normalization layers and feed-forward networks.

Recurrent backbone. The output of the cross-attention $\mathbf { z } ^ { ( t ) }$ is then fed to an SSM (or another variety of RNN), which we refer to as the recurrent backbone. The hidden state of the recurrent backbone is updated as follows:

$$
\mathbf { h } ^ { ( t ) } = f _ { \mathrm { S S M } } ( \mathbf { z } ^ { ( t ) } , \mathbf { h } ^ { ( t - 1 ) } ) .
$$

While the input cross-attention captures local temporal structure (i.e., within the $5 0 \mathrm { m s }$ chunk), the SSM integrates this information with historical context through its hidden state, allowing POSSM to process information at both local and global timescales. We run experiments with three different backbone architectures: diagonal structured state-space models (S4D) [15], GRU [14], and Mamba [16]. However, we wish to note that this method is compatible with any other type of recurrent model. Specifics regarding each of these backbone architectures can be found in Section B.2.

Output cross-attention and readout. To decode behaviour, we select the $k$ most recent hidden states $\{ \mathbf { h } ^ { ( t - k + 1 ) : ( t ) } \}$ ( $k = 3$ in our experiments), and use a cross-attention module to query them for behavioural predictions. For a given time chunk $t$ , we generate $P$ queries, one for each timestamp at which we wish to predict behaviour. Each query encodes the associated timestamp (using RoPE), along with a learnable session embedding that captures latent factors of the recording session. The design of our output module enables flexibility in several ways: (1) we can predict multiple outputs per time chunk, enabling a denser and richer supervision signal, (2) we are not required to precisely align behaviour to chunk boundaries, and (3) we can predict behaviour beyond the current chunk, allowing us to account for lags between neural activity and behavioural action (see Section D.5).

# 2.3 Generalizing to unseen data with pretrained models

Given a pretrained model, we outline two strategies for adapting it to a new set of neural units, with a trade-off between efficiency and decoding accuracy.

Unit identification. To enable efficient generalization to previously unseen neural units, we adopt unit identification (UI), a finetuning strategy enabled by the spike tokenization scheme adopted from POYO [12]. In UI, new neural units can be processed by a model simply by learning new embeddings. Using this approach, we freeze the model weights, initialize new unit and session embeddings, and then train them on the data from the new session while the rest of the model is kept unchanged. This allows us to preserve the neural dynamics learned during pretraining, resulting in an efficient generalization strategy that typically updates less than $1 \%$ of the model’s total parameters.

Figure 3: Task schematics and outputs. (a) Centre-out (CO) task with a manipulandum. (b) Random target (RT) task with a manipulandum. (c) RT task with a touchscreen. (d) Maze task with a touchscreen. (e) Ground truth vs. predicted behaviour outputs from a held-out CO session. (f) Same as (e) but for an RT session. (g) Human handwriting decoding task. (h) Human speech decoding task.

Full finetuning. While unit identification is an efficient finetuning method, it does not reliably match the performance of models trained end-to-end on individual sessions. To address this, we also explored full finetuning $( F T )$ , a complementary approach which uses a gradual unfreezing strategy. We begin by only doing UI for some number of epochs before unfreezing the entire model and training end-to-end. This allows us to retain the benefits of pretraining while gradually adapting to the new session. As shown below, full finetuning consistently outperforms both single-session training and unit identification across all tasks explored, demonstrating effective transfer to new animals, tasks, and remarkably, across species.
