# 4 VideoMAR

## Figure caption (what the figure must convey)

Figure 2: Framework of VideoMAR. (a): Training flowchart of VideoMAR. We employ frame-wise causal attention mask for temporal causality. Besides, we introduce the next-frame diffusion loss to the spatial partial-masked frame, which has complete previous frames. $( b )$ : Efficient training of VideoMAR. We apply temporal short-to-long curriculum learning and spatial progressive-resolution for reducing the training difficulty and cost of VideoMAR.

## Method section

# VideoMAR: Autoregressive Video Generation with Continuous Tokens

Hu Yu1 Biao Gong2∗ Hangjie Yuan2 DanDan Zheng2 Weilong Chai2 Jingdong Chen2 Kecheng Zheng2 Feng Zhao1†

MoE Key Lab of BIPC, University of Science and Technology of China 2 Independent researcher https://github.com/inclusionAI/Ming-VideoMAR

Figure 1: Autoregressive image-to-video samples of VideoMAR with continuous tokens.

# Abstract

Mask-based autoregressive models have demonstrated promising image generation capability in continuous space. However, their potential for video generation remains under-explored. In this paper, we propose VideoMAR, a concise and efficient decoder-only autoregressive image-to-video model with continuous tokens, composing temporal frame-by-frame and spatial masked generation. We first identify temporal causality and spatial bi-directionality as the first principle of video AR models, and propose the next-frame diffusion loss for the integration of mask and video generation. Besides, the huge cost and difficulty of long sequence autoregressive modeling is a basic but crucial issue. To this end, we propose the temporal short-to-long curriculum learning and spatial progressive resolution training, and employ progressive temperature strategy at inference time to mitigate the accumulation error. Furthermore, VideoMAR replicates several unique capacities of language models to video generation. It inherently bears high efficiency due to simultaneous temporal-wise KV cache and spatial-wise parallel generation, and presents the capacity of spatial and temporal extrapolation via

3D rotary embeddings. On the VBench-I2V benchmark, VideoMAR surpasses the previous state-of-the-art (Cosmos I2V) while requiring significantly fewer parameters $( 9 . 3 \% )$ , training data $( 0 . 5 \% )$ , and GPU resources $( 0 . { \bar { 2 } } \% )$ .

# 4 VideoMAR

# 4.1 Framework Overview

Video autoregressive model generates each frame conditioning on all the previous frames. Mask-based generation models generate the masked tokens with the remaining visible ones. Therefore, maskbased video AR model should generate the masked tokens at each frame with all the tokens in the preceding frames and the visible tokens in the current frame. To this end, we propose VideoMAR, the decoder-only mask-based autoregressive video generation model. As shown in Figure 2, VideoMAR works with continuous tokens via first compressing the video into continuous tokens with video VAE. Then, VideoMAR adopts frame-wise causal attention mask, enabling temporal causal and spatial bidirectional modeling.

Next-frame loss. To fit the temporal causal inference and mask generation properties of VideoMAR, we devise the next-frame diffusion loss as depicted in Figure 2. Specifically, we randomly mask partial tokens in certain frame $t \in [ 1 , T ]$ . For the preceding frames before frame $t$ , all the tokens are remain unchanged. For the frames after frame $t$ , all the tokens are masked. This processed video sequence maintains temporal causality with frame-wise causal attention mask. The token-wise diffusion loss optimization is only applied to the masked tokens in frame $t$ . The tokens after frame $t$ are free from loss optimization as not all tokens in the previous frames are available. During training, the frame $t$ is randomly chosen between $[ 1 , T ]$ , spanning all the frames.

$$
p \left( C , S _ { 1 } , \ldots , S _ { T } \right) = \prod _ { t } ^ { T } p \left( S _ { t } ^ { m } \mid C , S _ { 1 } , \ldots , S _ { t - 1 } , S _ { t } ^ { v } \right) .
$$

# 4.2 Training

Temporal short-to-long curriculum learning. Due to the long sequence nature of video data, it would be quite difficult and inefficient to directly model this long sequence. Different from the joint bidirectional video frames modeling of video diffusion models, video autoregressive model generates the next frame based on previous frames. This temporally sequential property highlights the priority of early frames for both training and inference.

To this end, we propose the temporal short-to-long curriculum training. Specifically, we first train on the short video clips with much shorter sequence length. In this stage, VideoMAR processes the capacity of clear visual quality and basic temporal motion modeling, with substantially reduced training cost and difficulty. When the early frames in the short clips are converged, we extend the video frame length to progressively capture larger temporal motion modeling capacity. This progressive short-to-long curriculum learning strategy successfully decompose the long sequence modeling difficulty to various phases in a very efficient way.

Spatial two-stage progressive-resolution training. In the first stage, VideoMAR trains on low resolution of $2 5 6 \times 2 5 6$ . During this stage, we adopt the above mentioned short-to-long curriculum learning. With lower resolution and curriculum learning, VideoMAR possesses basic autoregressive video generation capacity with high efficiency. In the second stage, we finetune the model with higher resolution of $4 8 0 \times 7 6 8$ to support higher resolution video generation. To deal with the significantly increased token sequence, we adopt VAE with higher compression ratio. Thanks to the employed relative positional encoding, this finetuning stage is empirically verified efficient.

# 4.3 Inference

Accumulation error. AR models inherently suffer from exposure bias problem [38]. Specifically, each token is predicted with preceding GT tokens during training. However, during inference, all preceding tokens are the corresponding predicted ones, which may be incorrect. Such exposure bias is especially obvious for video generation which has long sequence length. To solve this, we first explore the importance and error of each generated frame. We find that the early-frame is vital for motion degree and suffer from relatively small accumulated error [18], while the late-frame focuses more on keeping visual quality and motion smoothness and suffers from more accumulated error, as shown in Figure 8. Furthermore, we uncover that temperature plays a key role in error suppression, where low temperature reduces the accumulated error (Detailed analyses and ablation of temperature on generation result is available in the supplementary material). With this observation, we propose the progressive temperature strategy, applying smaller temperature to the later frames. Specifically, the temperature varies from 1 to 0.9 across frames. The lower temperature in the later frame effectively suppresses the accumulated error and thus achieves much better visual quality. Besides, the slighter lower temperature is enough to keep motion smoothness given the previous dynamic video frames.

Efficient inference. VideoMAR generates video tokens via mask-based parallelized generation, while maintaining the frame-by-frame generation. This paradigm combines the advantage of the spatial token parallel generation and temporal KV cache acceleration. As shown in Table 2, we present the inference steps comparison with NTP paradigm, where VideoMAR significantly reduces the steps $2 0 \times$ times (from 1440 to 64). Based on the spatial parallel generation, VideoMAR further reduces the inference time via enabling the KV cache (from 672s to 134s). Compared to NTP, our method achieves more than $1 0 \times$ acceleration (from 1941s to 134s).

Table 2: Efficient inference of VideoMAR. VideoMAR combines the advantage of the spatial token parallel generation and temporal KV cache acceleration. Note that the ${ \mathrm { N T P ^ { * } } }$ is listed only for inference speed comparison, and we did not train such model.   
Spatial and temporal extrapolation ability. Context token length extrapolation is a basic capacity of LLM, which can generate millions of tokens significantly longer than the training sequence length. Position encoding (PE) method plays a key role in this capacity. In this paper, we experiment with different PE methods, including the absolute cosine PE and RoPE [27] (extrapolation ability comparison between different PE methods are available in the supplementary material). In the final implementation, we apply 3D-RoPE as the only position encoding method, and for the first time simultaneously boost the spatial and temporal extrapolation ability of video autoregressive model. VideoMAR can generate videos of varying resolutions and length, while only trained on fixed resolution and aspect ratio. Visual examples are available in Figure 4. We also depict more arbitrary scaling examples in Sec. D, where our method can flexibly generate videos of varying aspect ratios.
