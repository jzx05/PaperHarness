# 3.2 UrbanDiT

## Figure caption (what the figure must convey)

Figure 2: Illustration of the whole framework of UrbanDiT, including four key components: a) Unifying different urban spatio-temporal data types; b) The diffusion pipeline of our UrbanDiT; c) Different masking strategies to specify different tasks; d) Unified prompt learning with data-driven and task-specific prompts to enhance the denoising process.

## Method section

# 3.2 UrbanDiT

Figure 2 illustrates the overall framework of UrbanDiT, which is based on diffusion transformers.   
This framework seamlessly integrates various data types and tasks into a cohesive model.

Unification of Data and Tasks. We convert data, characterized by a three-dimensional structure (2D spatial and 1D temporal dimensions), into a unified sequential format. For the temporal dimension, we employ patching techniques commonly used in foundational models for time series [32]. For gridbased data, we apply 2D patching methods, which are widely utilized in image processing, to organize the data. This allows us to rearrange the three-dimensional grid data into a one-dimensional sequential format. For graph-based data, we use Graph Convolutional Networks (GCN) [55] to process each node and integrate it with the temporal dimension to reshape the data into a one-dimensional format as well. More details of data unification can be found in Appendix B.1

To adapt to various tasks, we employ a unified masking strategy. These tasks can be framed as reconstructing missing parts of the data, with distinct masking strategies tailored to each task. For Forward Prediction, we mask future time steps while utilizing past and present data points to predict the missing values. Conversely, for Backward Prediction, we mask past time steps to estimate historical values based on current and future observations. In the case of temporal interpolation tasks, we apply masks to specific time points within a continuous series, allowing the model to fill in these gaps. For spatio-temporal imputation, we randomly mask missing values across both spatial and temporal dimensions, enabling the model to leverage surrounding context for accurate estimations. Finally, in spatial extrapolation tasks, we mask areas outside the observed spatial domain to predict values for unobserved regions based on existing spatial patterns. Consequently, the input of the denoising network $X ^ { t }$ is represented as the concatenation of noise features and unmasked spatio-temporal data (conditional observations):

$$
X ^ { t } = X ^ { t } * ( 1 - M ) + X ^ { 0 } * M
$$

where $X ^ { t }$ denotes the noise features, $M$ is the mask that controls the availability of values for downstream tasks, and $X ^ { 0 }$ represents the clean values of the spatio-temporal data. In this way, we can modulate different masks $M$ to facilitate various urban spatio-temporal applications.

Sequential Input of Spatio-Temporal Data. We first apply temporal patching to process time series data at each spatial location, represented as $X ^ { N \times T ^ { \prime } \times D } = \mathbf { C } \mathbf { O } \mathbf { N } \mathbf { V } { \left( X ^ { N \times T \times D } \right) }$ , where $\begin{array} { r } { T ^ { \prime } = \frac { T } { p _ { t } } } \end{array}$ and $p _ { t }$ is the temporal patch size. Next, for grid-based data, we implement 2D spatial patching, resulting in $X _ { p } = \mathbf { C o N V } _ { 2 D } \big ( X ^ { H \times W \times T ^ { \prime } \times D } \big )$ , where $\begin{array} { r } { X _ { p } \in \mathbb { R } ^ { L \times D } , L = \frac { H \times W \times T } { p _ { s } \times p _ { s } \times p _ { t } } } \end{array}$ In this way, we effectively reorganize the data into a format well-suited for transformers.

Spatio-Temporal Transformer Block. The overall model is composed of multiple spatio-temporal transformer blocks. Each block employs both temporal attention and spatial attention, with spatial and temporal attention mechanisms operating independently. This design choice is made to enhance computational efficiency, as the complexity of attention scales with the square of the sequence length.

Diffusion Transformer. We adopt the diffusion transformer model, which integrates a denoising network designed to process complex inputs effectively. The inputs to the denoising network consist of three key components: the noisy spatio-temporal data, the timestep, and the prompt. For the timestep $t$ , we utilize them for layer normalization following previous practices [33, 28], which helps stabilize and standardize the input features at each timestep. The prompt, which provides contextual information or guidance for the model, is concatenated with the input data to enhance the model’s understanding of the data and task at hand. This concatenation is straightforward due to the transformer’s capability to manage variable sequence lengths, providing flexibility in processing diverse inputs. By incorporating these elements, the diffusion transformer model effectively learns to denoise and generate robust desired results in spatio-temporal contexts.

# 3.3 Unified Prompt Learning

Data-Driven Prompt. The data-driven prompt is crucial for training a unified model with multiple and diverse datasets, as such datasets often exhibit significant variations in patterns and distributions. In this context, the prompt acts as a guiding mechanism, helping the model to effectively navigate these differences and generate accurate results. Similar to retrieval-augmented generation, prompts retrieve the most relevant information, enhancing the model’s ability to contextualize and interpret spatio-temporal data. By aligning the model’s learning process with the specific characteristics of various spatio-temporal patterns, data prompts ensure that UrbanDiT can adaptively respond to a

wide range of urban spatio-temporal scenarios.

To achieve this goal, we employ memory networks, specifically utilizing three memory pools designed to capture the time-domain, frequencydomain and spatial patterns of spatio-temporal dynamics. For different input data, the prompt network retrieves prompts from these memory pools based on the respective time-domain, frequencydomain, and spatial patterns. As shown in Figure 3, each memory pool is structured as a key-value store $( K _ { t } , V _ { t } ) \ = \ \mathsf { \bar { \{ } }  ( k _ { t } ^ { 1 } , v _ { t } ^ { 1 } ) , . . . , ( k _ { t } ^ { N } , v _ { t } ^ { N } ) \}$ , $\mathsf { \Gamma } ( K _ { f } , V _ { f } ) \ =$ $\{ ( k _ { f } ^ { 1 } , v _ { f } ^ { 1 } ) , . . . , ( k _ { f } ^ { N } , v _ { f } ^ { N } ) \}$ , $( K _ { s } , V _ { s } ) = \{ ( k _ { s } ^ { 1 } , v _ { s } ^ { 1 } ) , . . . , ( k _ { s } ^ { N } , v _ { s } ^ { N } ) \}$ , where both keys and values are learnable embeddings and randomly initialized. The data-driven prompts are generated as follows:

Figure 3: Structure of memory pools.

$$
\begin{array} { r l } & { \alpha _ { t } = \mathrm { s O F T M A X } ( X _ { t } , K _ { t } ) , \quad P _ { t } = \displaystyle \sum \alpha _ { t } \cdot V _ { t } , } \\ & { \alpha _ { f } = \mathrm { s O F T M A X } ( X _ { f } , K _ { f } ) , \quad P _ { f } = \displaystyle \sum \alpha _ { f } \cdot V _ { f } , } \\ & { \alpha _ { f } = \mathrm { s O F T M A X } ( X _ { s } , K _ { s } ) , \quad P _ { s } = \displaystyle \sum \alpha _ { s } \cdot V _ { s } , } \\ & { X = \mathrm { C O N C A T } ( P _ { t } , P _ { f } , X ) . } \end{array}
$$

Task-Specific Prompt. We design task-specific prompts to enhance the model’s performance across different tasks. These prompts are generated from the mask, and we employ attention mechanisms to obtain the mask prompt $P _ { m }$ from the mask map as $P _ { m } = \mathrm { A T T E N T I O N } \big ( \mathrm { F L A T T E N } ( M ) \big )$ . The learned pattern $P _ { m }$ is then concatenated with the input sequence, resulting in $X = \mathrm { C o N C A T } ( P _ { m } , X )$ . This enables the model to effectively incorporate task-specific information. We provide details of data-driven and task-specific prompts in Appendix B.2

# 3.4 Training and Inference

The training process alternates between multiple datasets and tasks. In each iteration, we randomly select a dataset and a corresponding task to perform gradient descent training. This approach enhances the model’s robustness by exposing it to diverse scenarios and helps prevent overfitting by ensuring the model learns from a wide range of inputs and objectives. Let $\bar { D } \stackrel { - } { = } \{ D _ { 1 } , D _ { 2 } , . . . , \bar { D _ { m } } \}$ represent the set of datasets, and $T = \{ \bar { T } _ { 1 } , T _ { 2 } , \ldots , T _ { k } \}$ denote the set of tasks. Let $\mathcal { L } ( d _ { i } , t _ { i } )$ be the loss function for the chosen dataset $d _ { i }$ and task $t _ { i }$ , with the model parameters denoted as $\theta$ . Overall, the training process is summarized as follows:

$$
\begin{array} { r l } & { \mathrm { F o r } i = 1 \mathrm { t o } N : \quad d _ { i } \sim \mathrm { U n i f o r m } ( D ) , \quad t _ { i } \sim \mathrm { U n i f o r m } ( T ) } \\ & { \qquad \Rightarrow \quad \theta  \theta - \eta \nabla \mathcal { L } ( d _ { i } , t _ { i } ; \theta ) } \end{array}
$$

where $N$ is the total number of training iterations and $\eta$ is the learning rate.

For the training of the UrbanDiT model, we adopt a novel diffusion training approach proposed by the InstaFlow [26], which significantly improves the efficiency of spatio-temporal data generation. By employing rectified flow, it is an ordinary differential equation (ODE)-based framework that aligns the noise and data distributions through a straightened trajectory, as opposed to the curved paths often seen in traditional models.
