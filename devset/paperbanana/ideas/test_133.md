# 2 Method

## Figure caption (what the figure must convey)

Figure 2: Overview of our framework. (a) Our model takes the current RGB-D observation, action, and 3D memory as input and synthesizes an RGB-D video. (d) The memory is incrementally updated after each video generation. (b, c) We train the memory blocks only and freeze DiT blocks of the video models in the second training stage.

## Method section

# 2 Method

In this section, we present our proposed method in detail. We first give some formulations about world models with memory and action-driven video generation models in Section 2.1. We then propose our 3D memory approach, which introduces the capability of 3D spatial understanding and

Figure 2: Overview of our framework. (a) Our model takes the current RGB-D observation, action, and 3D memory as input and synthesizes an RGB-D video. (d) The memory is incrementally updated after each video generation. (b, c) We train the memory blocks only and freeze DiT blocks of the video models in the second training stage.

3D map features into the video models in Section 2.2. Finally, we describe the training pipeline and potential applications of our model for robotics in Section 2.3.

# 2.1 Formulation

World Models with Memory. We formulate our proposed model as action-guided video generation models with a 3D feature map memory. Specifically, our model takes the current image observations $O _ { t }$ , agent actions $A _ { t }$ and 3D feature map memory $M$ as input, and then predicts the future observations $\{ O _ { t + 1 } , \cdot \cdot \cdot , O _ { t + H } \}$ that the agent will see if it executes the given action $A _ { t }$ . In this paper, the observations $O _ { t }$ refer to RGB images and depths. Agent’s actions $A _ { t }$ refer to the navigation commands (e.g., move forward/backward, turn left/right) and interaction commands (e.g., pick objects, move objects). The 3D feature map memory $M$ is initialized to all zero values, and then is incrementally updated given the observations of the agent. The memory $M$ enables our model to not only imagine unknown areas but also maintain consistent generations in previously seen areas.

Action Representation. In this paper, we convert action commands $A _ { t }$ into a corresponding relative camera pose transformation $C ^ { * }$ . We then explicitly condition video generation on the computed relative camera pose of each action. Each relative camera pose is represented as the intrinsic matrix $\mathbf { K }$ and extrinsic matrix $\mathbf { E } = [ \mathbf { R } | \mathbf { t } ]$ . However, some works [14] indicate that direct conditioning video generation on the raw camera poses complicates the correlation between these values and image pixels, restricting the ability to control visual details precisely. To more accurately condition on relative camera transform, we use the Plücker embedding [29] to represent each camera transform (more details in Appendix A.2).

Action-Driven Video Generation. To leverage the pre-trained generation abilities, we use CogVideoX [39] as the backbone of our model. Previous works [14] mostly utilize cross-attention for the action-driven and camera-control. However, we found that directly concatenating Plücker camera embeddings with input image channels is better for precise pixel-wise control for CogVideoX.

Given a video of shape $T \times H \times W$ , 3D VAE of CogVideoX will compress the video and generate the video latent of shape $\textstyle { \frac { T } { q } } \times { \frac { H } { p } } \times { \frac { W } { p } }$ . We also downsample the Plücker camera embeddings with the same compression rate using UnPixelShuffle layers [28]. We concatenate the downsampled camera embeddings with video latent and extend the original patch embeddings to accept new channels.

# 2.2 Video Generation with 3D Map

To enhance the representation of scene information, we create a volumetric memory representation by filling 3D grids with DINO features [22]. Constructing a 3D map from one or several images includes several steps: (1) feature extraction, (2) feature unprojection, (3) aggregation. We first extract image features $F$ via DINO-v2 [22], a pre-trained image encoder, for each image I. Then, we lift 2D image feature $F$ into the 3D space. We unproject each pixel to a 3D grid in the world coordinate space using depth, intrinsic and extrinsic matrix. Finally, we aggregate each grid in the DINO-Map through max-pooling. For efficiency, we extract the meaningful grids from the 3D map. To maintain 3D spatial relations, we then concatenate each grid with corresponding 3D sinusoidal absolute position embeddings.

A key challenge in combining video models with the 3D spatial feature map is that most video models are limited in the abilities of 3D spatial understanding. In order to accurately model such relationships, we inject depth information into the video models. We generate RGB-D videos instead of only RGB videos to introduce 3D-aware information into the video latent. With generating and processing depth information, our model can maintain the 3D geometry and spatial information. Drawing from TesserAct [42], we separately encode RGB and depth with 3D VAE. We concatenate RGB and depth and extend the input and output layers to accept and output depth channels.

To inject DINO-Map into the video diffusion models, we design the cross-attention expert block as our memory block. We additionally concatenate camera embeddings $C$ to the video hidden states $H$ such that the model has the information of both camera pose and depth. Thus, the model is able to correlate the hidden states with the corresponding 3D feature grids. Drawing from the CogVideoX, we use expert adaptive layernorms to improve the alignment across two feature spaces. We regress the different scale and shift parameters $\alpha$ , $\beta$ , and $\gamma$ from the time embeddings $t$ for the video latent and map latent separately. Specifically, we define our memory blocks as:

$$
\begin{array} { r l } & { H _ { n o r m } , M _ { n o r m } , \alpha _ { H } , \alpha _ { M } = \tt n o r m _ { 1 } ( H , M , t ) } \\ & { H = H + \alpha _ { M } \tt A t t n ( H _ { n o r m } , M _ { n o r m } ) } \\ & { H = H + \alpha _ { H } \tt f f ( n o r m _ { 2 } ( H ) ) } \end{array}
$$

where $\mathtt { n o r m } _ { 1 }$ is expert adaptive layernorm, $\mathtt { n o r m } _ { 2 }$ is layernorm, Attn is the cross-attention layer and ff is the feed forward layer. As illustrated in Figure 2, we inject the memory blocks after each original transformer block.

# 2.3 Training and Application

Training. Training large video diffusion models directly on 3D feature maps is computationally prohibitive. To address this, our approach involves two training stages. We begin by fine-tuning CogvideoX without the memory block on our dataset. The training objective of this stage is:

$$
\mathcal { L } = \mathbb { E } _ { z ^ { i } , i , \epsilon } [ \| \epsilon _ { \theta } ( z ^ { i } , i | o _ { t } , a _ { t } , c ) - \epsilon \| ^ { 2 } ]
$$

where $\epsilon _ { \theta }$ is video models, $z ^ { i }$ is video latents, and $o _ { t }$ , $a _ { t }$ , $c$ represent observation, action and camera pose. We use superscripts $i \in [ 0 , N ]$ to denote diffusion steps (for example, $z ^ { i }$ ) and $\epsilon$ as the added noise. The aim of this training stage is threefold: 1) Adapt pre-trained video models to the specific domain of our dataset. 2) Integrate action-conditioned controls to enable precise guidance over the generated video. 3) Optimize video models to generate RGB-D videos, producing both color (RGB) and depth (D) frames simultaneously, which is critical for further map construction.

Next, in the second training stage, we train the memory blocks only and freeze other parameters. The training objective of this stage is formulated as:

$$
\mathcal { L } = \mathbb { E } _ { z ^ { i } , i , \epsilon } [ \| \epsilon _ { \theta } ( z ^ { i } , i | o _ { t } , a _ { t } , c , M ) - \epsilon \| ^ { 2 } ]
$$

where $M$ is the 3D feature map. This process teaches the model to exploit the information in maps but also maintains the generation abilities of the original model.

Applications in Embodied Domains. We next describe how to leverage our model in downstream embodied applications such as model predictive control (Algorithm 1 (c)) or policy training. Overall, our model with memory serves as a temporally consistent dynamics model to simulate agentenvironment interactions.

To enable an agent to accurately choose actions in an environment, we can combine our model with model predictive control. Given a reward function $R ( V )$ that the agent is optimizing, we can optimize an action

$$
a ^ { * } = \arg \operatorname* { m a x } _ { a } R ( V ) ,
$$

Table 1: Video Generation Results. Our model outperforms baselines in both visual quality and consistency.   
Figure 3: Qualitative Comparison of Ours with baselines. Given 3D memory and camera trajectory, the videos generated by our model are high-quality and closely match the ground truth, while NWM [2], without the memory mechanism, generates new contents that conflict with the ground truth. We use green boxes to show consistency and red boxes to show conflict.

which we then execute in the environment. The above optimization objective searches for sequences of actions $a$ so that the image observations in the generated video $V$ from our method maximizes the reward function $r ( s )$ . When optimizing Equation 4, we can either use sampled action chunks from a pre-trained policy [23] or directly search in the space of the actions using optimization methods such as the cross entropy method [9]. In comparison to directly learning a policy, using MPC to obtain actions enables the agent to more precisely select actions subject to the dynamics of the world, where the addition of memory in our model enables more faithful optimization in partially observable embodied environments.

Alternatively, our model can also be used as a grounded simulator to generate data for policy learning in unseen environments. In this setting, we initialize the map $M$ from a few-shot images of the unseen environment we wish to adapt to. We can then simulate trajectories of interaction in this environment by repeatedly using the policy to generate actions, using our video model to generate future observations given these actions, and then updating the map $M$ with these observed future observations. We can then use hindsight relabeling [36] to label trajectories with goals and rewards, and use the downstream data to train and improve the policy iteratively.
