# 3 StreamFlow

## Figure caption (what the figure must convey)

Figure 3: The Overall framework of StreamFlow.

## Method section

# StreamFlow: Streaming Audio Generation from Neural Codec Tokens via Streaming Flow Matching

Ha-Yeong Choi1

Sang-Hoon Lee2,3∗

1Gen AI Lab, KT Corp., Seoul, Korea 2Department of Software and Computer Engineering, Ajou University, Suwon, Korea 3Department of Artificial Intelligence, Ajou University, Suwon, Korea

# Abstract

Diffusion models have demonstrated remarkable generative capabilities, and Conditional Flow Matching (CFM) has improved their inference efficiency by following optimal transport paths. However, CFM-based models still require multiple iterative sampling steps, which makes them unsuitable for real-time or streaming generation scenarios. In this paper, we introduce StreamFlow, a novel streaming generative model designed for real-time audio generation from discrete tokens. StreamFlow leverages a causal noising training framework along the time axis and predicts multi-time vector fields at once on each stream, enabling streaming inference with minimal latency. To further improve generalization, we propose Scale-DiT, a Diffusion Transformer architecture that enhances robustness by modeling, normalizing, and scaling feature differences prior to skip connections. This significantly improves the robustness and performance of DiT without increasing the parameter size. We validate the effectiveness of StreamFlow through audio reconstruction tasks using discrete tokens from EnCodec and Mimi, demonstrating both high-fidelity synthesis and streaming capability. Furthermore, we successfully incorporated our model into fully-duplex streaming speech language models of Moshi by replacing the Mimi decoder. Audio samples are available at https://streamflow25.github.io/demo/.

# 3 StreamFlow

This section introduces the StreamFlow framework for high-quality real-time audio streaming generation. We begin with the fundamentals of Flow Matching (Section 3.1) and extend it to an efficient Streaming Flow Matching method (Section 3.2). We then describe the data stream, causal noising, training objective, and streaming generation process. Next, we present Scale-DiT for improved contextual learning and generalization (Section 3.3), and explore waveform transformation for efficient streaming generation (Section 3.4). Finally, we discuss adversarial training for enhanced robustness and efficiency (Section 3.5).

# 3.1 Preliminary: Flow Matching

Flow Matching (FM) [31, 33, 48] is a generative modeling method designed to transform a simple prior distribution $p _ { 0 } ( x )$ (e.g., $x _ { 0 } \sim \mathcal { N } ( \bar { 0 } , I ) )$ into a target data distribution $p _ { 1 } ( x ) \approx q ( x )$ by learning a time-dependent velocity field $v _ { t } ( x )$ . This transformation is governed by the following ordinary differential equation (ODE):

$$
\frac { d \phi _ { t } ( x ) } { d t } = v _ { t } ( \phi _ { t } ( x ) ; \theta ) , \quad \phi _ { 0 } ( x ) = x , x \sim p _ { 0 } ,
$$

where $\phi _ { t } ( x )$ represents the state of the system at time $t$ as it evolves under the velocity field $v _ { t }$ . The FM objective aims to align the learned velocity field $v _ { t } ( x ; \theta )$ with an ideal vector field $u _ { t } ( x )$ that

generates the desired probability path $p _ { t } ( x )$ . This alignment is achieved by minimizing the following training objective:

$$
L _ { \mathrm { F M } } ( \theta ) = \mathbb { E } _ { t \sim [ 0 , 1 ] , x \sim p _ { t } ( x ) } \left\| v _ { t } ( x ; \theta ) - u _ { t } ( x ) \right\| ^ { 2 } .
$$

To define the probability path $p _ { t } ( x )$ , a common approach is to employ linear interpolation between the prior sample $x _ { 0 }$ and the target data point $x _ { 1 }$ :

$$
x _ { t } = ( 1 - t ) x _ { 0 } + t x _ { 1 } .
$$

The corresponding ideal vector field $\boldsymbol { u } _ { t } ( \boldsymbol { x } _ { t } \mid \boldsymbol { x } _ { 1 } )$ that drives the transformation along this path is given by:

$$
u _ { t } ( x _ { t } \mid x _ { 1 } ) = x _ { 1 } - x _ { 0 } .
$$

This method effectively learns a smooth and computationally efficient mapping from $p _ { 0 }$ to $p _ { 1 }$

# 3.2 Streaming Flow Matching

We introduce Streaming Flow Matching (SFM), a novel approach designed for real-time streaming inference by simultaneously estimating multi-time vector fields. Unlike traditional FM, which processes entire sequences simultaneously, SFM utilizes dynamically structured streaming sequences and jointly optimizes local and global vector fields. Notably, by estimating multiple vector fields across multiple time axes, SFM provides not only the global consistency inherited from classical FM but also satisfies real-time constraints in streaming scenarios.

Data Streams SFM partitions the input sequence $\mathbf { x }$ into multiple data streams, each characterized by a streaming window size $L _ { \mathrm { s } }$ and a context prompt ratio $\gamma$ . The total length is thus $L = L _ { \mathrm { c } } + L _ { \mathrm { s } }$ , where $L _ { \mathrm { c } } = \gamma \cdot L _ { \mathrm { s } }$ . Specifically, each data stream $\{ \mathbf { x } _ { 1 } ^ { ( k ) } , \ldots , \mathbf { x } _ { L } ^ { ( k ) } \}$ simultaneously provides contextual information (i.e., the context prompt) and performs streaming inference (i.e., the streaming window). To achieve this, SFM defines two separate timestep sequences. The first sequences corresponds to the past context segment, which remains fixed at $t = 1$ . The second sequences handles the streaming segment, where $t$ decreases linearly as $t = 1 - \lambda , \lambda \in [ 0 , 1 ]$ along to the $L _ { s }$ .

Causal Noising To ensure causality, the SFM introduces the causal noising technique, selectively masking the streaming window while retaining context prompt for in-context learning. This approach imposes temporal constraints, preventing information leakage from future data. For each stream $k$ , let the initial state $\mathbf { x } _ { 0 } ^ { ( k ) }$ follow a Gaussian distribution $\mathcal { N } ( 0 , I )$ , and let $\mathbf { x } _ { 1 } ^ { ( k ) }$ be the target data point. Then, the following interpolation path is defined for $t \in [ 0 , 1 ]$ :

$$
\mathbf { x } _ { t } ^ { ( k ) } = ( 1 - t ) \mathbf { x } _ { 0 } ^ { ( k ) } + t \mathbf { x } _ { 1 } ^ { ( k ) } .
$$

Within this path, the streaming window is monotonically reduced from $t = 1$ to 0, effectively reducing the range of actively learned stream. The context prompt, however, remains fixed throughout training, ensuring that the model retains past context information while progressively refining the newly generated output. In a streaming scenario, the context prompt is dynamically updated to integrate newly generated frames while preserving historical context. Meanwhile, the model iteratively refines its predictions through causal noising, wherein structured noise is introduced at each step and progressively reduced over time. Furthermore, newly generated frames are incorporated via a causal shift operation, ensuring a smooth transition between past and present content. As a result, this process not only preserves temporal coherence and stabilizes streaming generation but also prevents information leakage and enhances robustness.

Training Objective The training objective of SFM is to predict the ideal velocity field $\mathbf { u } _ { t } ^ { ( k ) }$ . This velocity field is derived via the temporal derivative of the interpolated path $\mathbf { x } _ { t } ^ { ( k ) }$ , which simplifies to

$$
\mathbf { u } _ { t } ^ { ( k ) } = \frac { d \mathbf { x } _ { t } ^ { ( k ) } } { d t } = \mathbf { x } _ { 1 } ^ { ( k ) } - \mathbf { x } _ { 0 } ^ { ( k ) } .
$$

We define the following loss function to minimize the difference between the predicted ${ \bf v } _ { t } ^ { ( k ) } ( \theta )$ and the ideal $\mathbf { u } _ { t } ^ { ( k ) }$ :

$$
\begin{array} { r l r } {  { L _ { \mathrm { S F M } } ( \theta ) = \sum _ { k = 1 } ^ { K } \mathbb { E } _ { t , \mathbf { x } _ { 0 } ^ { ( k ) } , \mathbf { x } _ { 1 } ^ { ( k ) } } } } \\ & { } & { \quad [ \| \mathbf { v } _ { t } ^ { ( k ) } \big ( \tilde { \mathbf { x } } _ { t } ^ { ( k ) } ; \mathbf { c } ^ { ( k - 1 ) } ; \theta \big ) - \big ( \mathbf { x } _ { 1 } ^ { ( k ) } - \mathbf { x } _ { 0 } ^ { ( k ) } \big ) \| ^ { 2 } ] , } \end{array}
$$

where $\tilde { \mathbf { x } } _ { t } ^ { ( k ) }$ is the causally noised interpolation state, $\mathbf { c } ^ { ( k - 1 ) }$ represents context prompt providing temporal consistency and in-context streaming generation ability.

Streaming Generation Thanks to in-context learning ability of Transformer, the model can learn the long-term dependency during streaming generation. To emerge this ability, we train the model by applying causal noising to the data stream, and estimating the multi-time vector fields at once according to the level of noising. Following [24], we also utilize condition drop for prompt and tokens during training. During inference, we prepend the generated samples at the front of the sequence as a prompt to in-context learn from the generated data. Furthermore, $\mathbf { x } _ { t }$ can be refined by reflecting the next token stream during generation.

# 3.3 Scale-DiT

Inspired by [34], we introduce Scale-DiT, a novel architecture designed to enhance training stability and improve model performance. We aim to preserve the scalability of existing DiT while addressing limitations in optimization and feature representation. This approach allows the model to regulate feature more effectively during training, leading to more stable optimization within Multi-Head Self-Attention (MHSA) and Feed-Forward Network (FFN) layers. Specifically, Adaptive Layer Normalization (AdaLN) is integrated with a dynamic scaling mechanism to regularize the feature space effectively. Given an input sequence $x \in \mathbb { R }$ , we first apply AdaLN to obtain a normalized representation $\hat { x }$ along with trainable scaling and shifting parameters $\gamma _ { 1 } , \beta _ { 1 } , \gamma _ { 2 } , \beta _ { 2 }$ , and gating factors $\alpha _ { 1 } , \alpha _ { 2 }$ . The MHSA output is computed as:

$$
\hat { x } = \sigma ( x ) \cdot ( 1 + \gamma _ { 1 } ) + \beta _ { 1 } ,
$$

where $\sigma ( \cdot )$ denotes the layer normalization (LN) function.

$$
\mathbf { A } = \alpha _ { 1 } \cdot \mathbf { M H S A } ( \hat { x } ) .
$$

Unlike vanilla DiT residual connections, we introduce an learnable adaptive scaling rate $\rho _ { 1 }$ , which is restricted between $1 0 ^ { - 4 }$ and 1 before applying it for robust training. This adaptive rate modulates the residual update with the difference:

$$
x  x + \rho _ { 1 } \cdot \sigma ( \mathbf { A } - x ) ,
$$

where we utilize additional LN, ensuring controlled information flow and stable optimization for the difference. Following the MHSA computation, we apply an AdaLN as:

Figure 4: Scale-DiT architecture of StreamFlow.

$$
\hat { x } = \sigma ( x ) \cdot ( 1 + \gamma _ { 2 } ) + \beta _ { 2 }
$$

before passing it through the FFN, which is further scaled by $\alpha _ { 2 }$ leading to

$$
\mathbf { F } = \alpha _ { 2 } \cdot \mathbf { F F N } ( \hat { x } ) .
$$

To maintain training stability and prevent extreme gradient updates,   
we introduce a separate adaptive scaling rate $\rho _ { 2 }$ for the FFN layer. Finally, the residual connection is   
updated as:

$$
x  x + \rho _ { 2 } \cdot \sigma ( \mathbf { F } - x ) .
$$

By scale layer normalization, Scale-DiT improves training stability, optimizes representation learning efficiency, and enhances overall optimization dynamics.

Table 1: Objective evaluation results from EnCodec tokens using universal speech test samples. RFWave uses CFG2.   
# 3.4 Waveform Transformation

STFT/iSTFT Conventional waveform generation models used high-resolution features with transposed convolutional layer. However, increasing the resolution of features significantly increases the inference speed. Vocos [46] introduced iSTFT head to directly transform the feature into waveform signals on the low-resolution features. Unlike one-step generation models, we utilize multi-step generation frameworks using CFM so we first extract the STFT-based features of an input $\mathbf { x } _ { t }$ and prompt and iSTFT-based vector field estimation. However, we found that STFT and iSTFT require additional computation cost for each sampling step, and larger receptive field (window size) than the quantization size of the token (hop size) so it is not proper for the streaming generation system because it is essential to use future tokens for robust waveform generation.

Linear-Reshape Transformation To reduce this problem, we adopt a linear reshape transformation proposed in WaveNeXt [36]. We first reshape the 1d waveform-level input $\mathbf { x } _ { t }$ and prompt of length $T$ into 2d data of height $T / h$ and width $h$ , where $h$ denotes hop size like STFT. After reshaping the data, we apply the linear projection to map it into the feature space for Scale-DiT. For vector field prediction, we also utilize linear projection to the data space, and reshape 2d data into 1d original reshape for loss calculation. It is worth noting that it does not require additional future frames and reshape function during sampling steps unlike STFT-based models, resulting in better efficient and faster streaming generation. Specifically, we reshape the waveform signal by $h$ of 160.2

# 3.5 Fine-tuning with Adversarial Training

For high-fidelity waveform generation, many works utilize adversarial training by introducing welldesigned discriminators. Although leveraging multi-scale of various discriminator could improve the performance of waveform generation models, it requires too much time to train the models and it is difficult to optimize their losses together. To reduce the entire training time, we first train the StreamFlow using the proposed SFM objective, and fine-tune the pre-trained StreamFlow with adversarial training following [28]. For adversarial training, we utilized the multi-period discriminator (MPD) of HiFi-GAN [20] to reflect the different periodic features, multi-scale short time Fourier transform discriminator (MS-STFTD) of [9] to reflect the magnitude and phase from different STFTs, and multi-scale sub-band constant-Q transform (MS-SB-CQTD) of [13] to reflect the detailed frequency features. Furthermore, we also utilize multi-scale STFT losses of BigVGAN-v2 together.

# C Additional Experiments on Pre-trained StreamFlow

Table 9 provides additional objective evalutation results of the pre-trained StreamFlow on the LibriTTS-dev dataset without adversarial fine-tuning. We evaluate both non-streaming with different sampling steps and classifier-free guidance values. Notably, comparable performance to the 16-step setting is achieved even with only 4 sampling steps, demonstrating the efficiency in both offline and streaming scenarios.

Table 9: Objective Evaluation for the pre-trained StreamFlow without adversarial fine-tuning on the LibriTTS-dev subsets.   
# D Implementation Details for Baselines

EnCodec We utilize an official implementation of EnCodec [9], which is the popular neural audio codec using RVQ and adversarial training.4 They utilize causal convolutional layer for streaming application, and train the model with 32 quantizer of RVQ. However, most application utilized eight quantizer as target tokens so we train the model with eight tokens to reconstruct the waveform signal.

Vocos We utilize an official implementation of Vocos [46], which is an iSTFT-based waveform generation model with adversarial training.5 They utilize an EnCodec as an input representation to reconstruct the waveform signal. We also generate the waveform signal by chunk-wise generation using Vocos to compare the streaming generation performance. For a fair comparision, we utilize the same previous and delayed tokens for chunk-wise generation for robust generation of Vocos.

MBD We utilize an official implementation of Multi-band Diffusion (MBD) [45] as a strong baseline for EnCodec token reconstruction.6 MBD consists of four models for each band, and has large-scale parameters of 411M. Then, they utilize 10 sampling steps for each band so it takes a lot of time to generate the waveform signal even with parallel generation.

RFWave We utilize an official implementation of RFWave [32], which a strong baseline using conditional flow matching for multi-band parallel generation.7 We utilize 20 sampling steps for better performance and CFG of 2 which is suggested by official implementation.

Mimi We utilize an official implementation of $\mathrm { M i m i ^ { 8 } }$ from Moshi [7]. They utilize causal convolutional layer for streaming generation, and train the model with 32 quantizer of RVQ and compressed high-resolution waveform signal of $2 4 { , } 0 0 0 \ : \mathrm { H z }$ into $1 2 . 5 \ : \mathrm { H z }$ for efficient speech language models. Moshi only utilizes eight quantizer of RVQ for target tokens by delayed prediction so we also train the model with eight tokens.

# E Societal Negative Impact

Although our method and model do not directly contribute to malicious use or ethical concerns, they can be misused when combinded with text-to-speech or voice conversion models to deceive people. Therefore, it is crucial to explore fake audio detection and voice phishing detection models alongside our research. In the future, we aim to develop speech language models capable of identifying fake audio based on its content.

# F Evaluation Details

M-STFT We employed the multi-resolution Short-Time Fourier Transform (M-STFT) distance implemented in the open-source Auraloss [47].9 Originally proposed in Parallel WaveGAN [54], the M-STFT quantifies the distances between ground-truth and generated audio samples across multiple STFT resolutions, thereby capturing both fine and coarse spectral details.

PESQ For evaluating reproduction quality, we utilized the wide-band (WB) Perceptual Evaluation of Speech Quality (PESQ) metric 10. The audio signals were downsampled to a sampling rate of $1 6 { , } 0 0 0 \ \mathrm { H z }$ before calculating the PESQ scores to ensure consistency with standard evaluation protocols. Furthermore, we normalize the downsampled waveform signal to avoid overflow.

Periodicity, V/UV F1, and Pitch Following the observations of CarGAN [35] regarding the perceptual degradation caused by periodicity artifacts, we measured periodicity errors using the Periodicity Root Mean Square Error (RMSE)11. Additionally, we evaluated the Voice/Unvoice (V/UV) classification performance using the F1 score to assess the accuracy of voiced and unvoiced regions in the generated audio. Also, we calculated pitch errors using the pitch Root Mean Square Error (RMSQ). All metrics utilize pitch predicted by CREPE [17]. We used the pytorch implementation of CREPE.12

UTMOS To assess the naturalness of the generated samples, we utilized the open-source Mean Opinion Score (MOS) prediction model, UTMOS [44].13 UTMOS has demonstrated consistent MOS prediction performance on neutral English speech datasets, providing a reliable measure of the perceived naturalness of the synthesized audio without reference samples.

# Audio Quality Evaluation Test

Please read these instructions carefully before starting!

·It is strongly recommended tolisten to the audio using a headset orearphones in an environment freefrom background nois

Figure 5: Details of the MOS evaluation interface provided to crowdsourcing participants

Figure 6: Details of the CMOS evaluation interface provided to crowdsourcing participants

# G Crowdsourcing Details

We conducted Mean Opinion Score (MOS) evaluations using a 5-point scale to assess the quality of speech. The perceptual quality of each model was evaluated through a crowdsourced listening test using Amazon Mechanical Turk (MTurk)14. A total of 20 native English speakers from the United States participated, each rating 300 samples per model on a scale from 1 to 5. We paid $\$ 180$ for each MOS experiment. To ensure the reliability of responses, we established strict participant eligibility criteria: only individuals with a prior task approval rate of at least $50 \%$ and a minimum of 100 approved HITs were permitted to take part in this evaluation. Additionally, we included Gaussian noise fake samples as control samples to enhance evaluation robustness, and we give the instruction which noise samples should be assigned as N/A sample (0 point). Listener responses were excluded from the final analysis if they met either of the following conditions: (1) assigning a score over 1 to the noise augmented samples, or (2) spending less than half the duration of an audio sample on the evaluation. These measures were implemented to filter out inattentive participants and maintain the integrity of the collected ratings. The user interface used for the evaluation is illustrated in Figure 5 and Figure 6.

Figure 7: Inference pipeline comparing the Mimi decoder and the proposed StreamFlow, given identical Moshi output.

Table 10: Comparison of real-time decoding performance for full duplex spoken dialogue system, Moshi using the Mimi decoder and the proposed StreamFlow   
# H Replacing Mimi with StreamFlow in a Full-duplex Streaming Model

We replaced the original Mimi decoder in Moshi with StreamFlow, successfully integrating it into Moshi’s fully-duplex streaming speech language model. For this integration, we utilized the official Moshi code15, and conducted experiments using question audio from HeySQuAD $[ 5 2 ] ^ { 1 6 }$ dataset as input. We upsampled the dataset, originally at $1 6 \mathrm { k H z }$ sampling rate, to $2 4 \mathrm { k H z }$ using Librosa and used it as input to Moshi. The outputs of the Moshi were kept identical across all conditions, allowing for a controlled comparison between the original Mimi decoder and our streaming StreamFlow. We evaluated both speech quality and speech intelligibility, using UTMOS, CER, and WER respectively as metrics. As shown in Table 10, our proposed StreamFlow consistently outperformed the Mimi decoder.

As shown in Figure 7, the pipeline of [Question Audio Mimi Encoder $ \mathrm { L L M }  S$ electable Decoder] demonstrates that improvements at the decoder stage can lead to substantial gains in speech generation quality. These experiments support the effectiveness of the proposed decoder in streamingbased speech generation scenarios and highlight its practical potential as a viable alternative to the original architecture.

# NeurIPS Paper Checklist
