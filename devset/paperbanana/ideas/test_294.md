# 3 PEVA

## Figure caption (what the figure must convey)

Figure 2: Design of PEVA. To train on an input video, we choose a random subset of frames and encode them via a fixed encoder (a). They are then fed to a CDiT that is trained autoregressively with teacher forcing (b). During the denoising process, each token attends to same-image tokens and cross-attends to clean tokens from past image(s). Action conditioning is done via AdaLN layers.

## Method section

# 3 PEVA

In this section we describe our whole-body-conditioned ego-centric video prediction model. We start by describing how to represent human actions (Section 3.1), then move on to describe the model and the training objective (Section 3.2). Finally, we describe the model architecture in Section 3.3.

Figure 2: Design of PEVA. To train on an input video, we choose a random subset of frames and encode them via a fixed encoder (a). They are then fed to a CDiT that is trained autoregressively with teacher forcing (b). During the denoising process, each token attends to same-image tokens and cross-attends to clean tokens from past image(s). Action conditioning is done via AdaLN layers.

# 3.1 Structured Action Representation from Motion Data

To effectively capture the relationship between human motion and egocentric visual perception, we define each action as a high-dimensional vector encoding both global body dynamics (global translation via the root joint) and detailed joint articulations structured by the kinematic tree. We synchronize motion capture data with egocentric video frames using timestamps and convert global coordinates into a local frame centered at the pelvis, ensuring invariance to initial position and orientation. Global positions are converted to local coordinates, quaternions to relative Euler angles, and joint relationships are preserved using the kinematic hierarchy. We normalize all motion parameters for stable learning: positions are scaled to $[ - 1 , 1 ]$ and rotations bounded within $[ - \pi , \pi ]$ . Each action reflects the change between consecutive frames, allowing the model to learn how physical movements produce visual outcomes. Our motion representation follows the Xsens skeleton (Movella, 2021; Ma et al., 2024), which shares the kinematic tree of SMPL (Loper et al., 2023) but differs in joint set and ordering, and omits body shape parameters.

# 3.2 Ego-Centric Video Prediction for Whole-Body Control

Next, we describe our formulation of PEVA from the perspective of an embodied agent. Intuitively, the model is an autoregressive diffusion model that receives an input video and a corresponding sequence of actions describing how the agent moves and acts. Given any prefix of frames and actions, the model predicts the resulting state of the world after applying the last action and considering other environment dynamics.

More formally, we are given a dataset $D = \{ ( x _ { 0 } , a _ { 0 } , . . . , x _ { T } , a _ { T } ) \} _ { i = 1 } ^ { n }$ of agents videos from egocentric view and their associated body controls, such that every $x _ { j } \ \in \ \bar { \mathbb { R } } ^ { H \times W \times 3 }$ is a video frame and $a _ { j } \in \mathbb { R } ^ { d _ { a c t } }$ an action in the Xsens skeleton ordering (Movella, 2021) for the upper body (everything above the pelvis), representing the change in translation, together with the delta rotation of all joints relative to the previous joint rotation. We represent motion in 3D space, thus we have 3 degrees of freedom for root translation, 23 joints for the body and represent relative joint rotations as Euler angles in 3D space leaving $d _ { a c t } = 3 + 2 3 \times 3 = 7 2$ .

We start by encoding each individual frame $s _ { i } = \operatorname { e n c } ( x _ { i } )$ into a corresponding state representation, through a pre-trained VAE encoder (Rombach et al., 2022). Given a sequence of controls $a _ { 0 } , \dots a _ { T }$ , our goal is to build a generative model that captures the dynamics of the environment:

$$
P ( s _ { T } , \dots s _ { 0 } | a _ { T } , \dots a _ { 0 } ) = P ( s _ { 0 } ) \prod _ { t = 0 } ^ { T - 1 } P ( s _ { t + 1 } | s _ { t } , \dots , s _ { 0 } , a _ { T } , \dots a _ { 0 } )
$$

To simplify the model, we factorize the distribution and make a Markov assumption that the next state is dependent on the last $k$ states and a single past action:

$$
P ( s _ { t + 1 } | s _ { t } , \dots , s _ { 0 } , a _ { T } , \dots a _ { 0 } ) = P ( s _ { t + 1 } | s _ { t } , \dots , s _ { t - k + 1 } , a _ { t - 1 } )
$$

We aim to train a model parametrized by $\theta$ that minimizes the negative log-likelihood:

$$
\hat { \theta } = \arg \operatorname* { m i n } _ { \theta } \left[ - \log P _ { \theta } ( s _ { 0 } ) - \sum _ { t = 0 } ^ { T - 1 } \log P _ { \theta } ( s _ { t + 1 } | s _ { t } , \dots , s _ { t - k + 1 } , a _ { t } ) \right]
$$

We model each transition $P _ { \theta } ( s _ { t + 1 } | s _ { t } , \dotsc , s _ { t - k + 1 } , a _ { t } )$ using a Denoising Diffusion Probabilistic Model (DDPM) (Ho et al., 2020), which maximizes the (reweighted) evidence lower bound (ELBO) of the log-likelihood. For each transition, we define the forward diffusion process $q ( z _ { \tau } \mid s _ { t + 1 } ) =$ $\mathcal { N } ( z _ { \tau } ; \sqrt { \bar { \alpha } _ { \tau } } s _ { t + 1 } , ( 1 - \bar { \alpha } _ { \tau } ) \mathbf { I } )$ , where $z _ { \tau }$ is the noisy version of $s _ { t + 1 }$ at noise timestep $\tau$ , and $\bar { \alpha } _ { \tau }$ is the cumulative product of noise scales. The reverse process is learned by training a neural network $\epsilon _ { \theta }$ to predict the noise given $z _ { \tau }$ and the conditioning context $c _ { t } = ( s _ { t } , \ldots , s _ { t - k + 1 } , a _ { t } )$ .

Then denoising loss term for a transition is given by:

$$
\mathcal { L } _ { \mathrm { s i m p l e , t } } = \mathbb { E } _ { \tau , \epsilon \sim \mathcal { N } ( 0 , I ) } \left[ \left| \left| \epsilon - \epsilon _ { \theta } \left( \sqrt { \bar { \alpha } _ { \tau } } s _ { t + 1 } + \sqrt { 1 - \bar { \alpha } _ { \tau } } \epsilon , c _ { t } , \tau \right) \right| \right| ^ { 2 } \right]
$$

Where $\mathcal { L } _ { \mathrm { s i m p l e } , 0 }$ is the loss term corresponding to the unconditional generation of $s _ { 0 }$ . Additionally, we also predict the covariances of the noise, and supervise them using the full variational lower bound loss $\mathcal { L } _ { \mathrm { v l b , t } }$ as proposed by (Nichol and Dhariwal, 2021).

Hence the final objective yields a (weighted) version of the ELBO for each term in the sequence:

$$
\mathcal { L } = \sum _ { t = 0 } ^ { T - 1 } \mathcal { L } _ { s i m p l e , t } + \lambda \mathcal { L } _ { v l b , t }
$$

Despite not being a lower bound of the log-likelihood, the reweighted ELBO works well in practice for image generation with transformers (Nichol and Dhariwal, 2021; Peebles and Xie, 2023).

The advantage of our formulation is that it allows training in parallelized fashion using causal masking. Given a sequence of frames and actions, we can train on every prefix of the sequence in a single forward-backward pass. Next, we elaborate on the architecture of our model.

# 3.3 Autoregressive Conditional Diffusion Transformer

While prior work in navigation world models (Bar et al., 2025) focuses on simple control signals like velocity and heading, modeling whole-body human motion presacents significantly greater challenges. Human activities involve complex, coordinated movements across multiple degrees of freedom, with actions that are both temporally extended and physically constrained. This complexity necessitates architectural innovations beyond standard CDiT approaches.

To address these challenges, we extend the Conditional Diffusion Transformer (CDiT) architecture with several key modifications that enable effective modeling of whole-body motion:

Random Timeskips. Human activities often span long time horizons with actions that can take several seconds to complete. At the same time, videos are a raw signal which requires vast amounts of compute to process. To handle video more efficiently, we introduce random timeskips during training (see Figure 2a), and include the timeskip as an action to inform the model’s prediction. This allows the model to learn both short-term motion dynamics and longer-term activity patterns. Learning long-term dynamics is particularly important for modeling activities like reaching, bending, or walking, where the full motion unfolds over multiple seconds. In practice, we sample 16 video frames from a 32 second window.

Sequence-Level Training. Unlike NWM which predicts single frames, we model the entire sequence of motion by applying the loss over each prefix of frames following Eq. 4. We include an example of this in Figure 2b. This is crucial because human activities exhibit strong temporal dependencies - the way someone moves their arm depends on their previous posture and motion. We enable efficient training by parallelizing across sequence prefixes through spatial-only attention in the current frame and past-frame-only attention for historical context (Figure 2c). In practice we train models with sequences of 16 frames.

Action Embeddings. The high-dimensional nature of whole-body motion (joint positions, rotations, velocities) requires careful handling of the action space. We take the most simple strategy: we concatenate all actions in time $t$ into a $1 D$ tensor which is fed to each AdaLN layer for conditioning (see Figure 2c).

These architectural innovations are essential for modeling the rich dynamics of human motion. By training on sequence prefixes and incorporating timeskips, our model learns to generate temporally coherent motion sequences that respect both short-term dynamics and longer-term activity patterns. The specialized action embeddings further enable precise control over the full range of human movement, from subtle adjustments to complex coordinated actions.

# 3.4 Inference and Planning with PEVA

Sampling procedure at test time. Given a set of context frames $( x _ { t } , . . . , x _ { t - k + 1 } )$ , we encode these frames to get $( s _ { t } , . . . , s _ { t - k + 1 } )$ and pass the encoded context as the clean tokens in Figure 2b and pass in randomly sampled noise as the last frame. We then follow the DPPM sampling process to denoise the last frame conditioning on our action. For faster inference time, we employ special attention masks where we change the mask in Figure $2 \mathrm { c }$ for within image attention to only be applied on the tokens of the last frame and change the mask for cross attention to context so that cross attention is only applied for the last frame.

Autoregressive rollout strategy. To follow a set of actions we use an autoregressive rollout strategy. Given an initial set of context frames we $( x _ { t } , . . . , x _ { t - k + 1 } )$ we start by encoding each individual frame to get $\left( { { s } _ { t } } , . . . , { { s } _ { t - k + 1 } } \right)$ and add the current action to create the conditioning context $c _ { t } =$ $( s _ { t } , . . . , s _ { t - k + 1 } , a _ { t } )$ . We then sample from our model parameterized by $\theta$ to generate the next state: $\boldsymbol { s } _ { t + 1 } = P _ { \boldsymbol \theta } ( \boldsymbol { s } _ { t + 1 } | \boldsymbol { c } _ { t } )$ . We then discard the first encoding and append the generated $s _ { t + 1 }$ and add the next action to produce the next context $c _ { t + 1 } = \left( s _ { t + 1 } , s _ { t } , . . . , s _ { t - k + 1 } , a _ { t + 1 } \right)$ . We then repeat the process for our entire set of actions. Finally, to visualize the predictions, we decode the latent states to pixels using the VAE decoder (Rombach et al., 2022).

# 9 Some planning attempts with PEVA

Here we describe how to use a trained PEVA to plan action sequences to achieve a visual target. We formulate planning as an energy minimization problem and perform standalone planning in the same way as NWM (Bar et al., 2025) using the Cross-Entropy Method (CEM) (Rubinstein, 1997) besides minor modifications in the representation and initialization of the action.

For simplicity, we conduct two experiments where we only predict moving either the left or right arm controlled by predicting the relative joint rotations represented as euler angles. For each respective arm we control only the shoulder, upper arm, forearm, and hand leaving our actions space as $4 \times 3 = 1 2$ where we have $( \Delta \phi _ { \mathrm { s h o u l d e r } } , \Delta \theta _ { \mathrm { s h o u l d e r } } , \Delta \psi _ { \mathrm { s h o u l d e r } } , . . . , \Delta \phi _ { \mathrm { f o r e a r m } } , $ $\Delta \theta _ { \mathrm { f o r e a r m } }$ , $\Delta \psi _ { \mathrm { f o r e a r m } } ,$ ). (σ2∆ϕshoulder , $( \sigma _ { \Delta \phi _ { \mathrm { s h o u l d e r } } } ^ { 2 } , \sigma _ { \Delta \theta _ { \mathrm { s h o u l d e r } } } ^ { 2 } , \sigma _ { \Delta \psi _ { \mathrm { s h o u l d e r } } } ^ { 2 } , . . . , \sigma _ { \Delta \phi _ { \mathrm { f o r e a m } } } ^ { 2 } , \sigma _ { \Delta \theta _ { \mathrm { f o r e a m } } } ^ { 2 } , \sigma _ { \Delta \psi _ { \mathrm { f o r e a m } } } ^ { 2 } )$ $( \mu _ { \Delta \phi _ { \mathrm { s h o u l d e r } } } , \mu _ { \Delta \theta _ { \mathrm { s h o u l d e r } } } , \mu _ { \Delta \psi _ { \mathrm { s h o u l d e r } } } , . . . , \mu _ { \Delta \phi _ { \mathrm { f o r e a r m } } } ,$ $\mu _ { \Delta \theta _ { \mathrm { f o r e a r m } } }$ , µ∆ψforearm ) and variancen and variance of the next action across the training dataset for these segments.

Table 6: Mean and Variance of relative rotation as euler angles $( \phi , \theta , \psi )$ for arm segments computed across the training dataset.   
We assume the action is a straight continuous motion. Thus we repeat this action for our sequence length, in our case $T = 8$ and optimize the delta actions. The time interval between steps is fixed at $k = 0 . 2 5$ seconds. All other hyperparameters remain the same as in NWM (Bar et al., 2025).

# 9.1 Qualitative Results

Due to time constraints, we focus our investigation on arm movements—arguably the most complex among body actions. While this remains an open problem, we present preliminary results using PEVA with CEM for standalone planning. This setting simplifies the high-dimensional control space while still capturing key challenges of full-body coordination.

Figure 8: In this case, we are able to predict a sequence of actions that pulls our left arm in, similar to the goal.

Figure 9: In this case, we are able to predict a sequence of actions that lowers our left arm, but not the same amount as the groundtruth sequence as we can see in the pose and hand at the bottom of our rollout.

Figure 10: In this case, we are able to predict a sequence of actions that lowers our left arm that lowers the tissue. However, the goal image still has the tissue visible.

Figure 11: In this case, we are able to predict a sequence of actions that raises our right arm to the mixing stick. We see a limitation with our method as we only predict the right arm so we do not predict to move the left arm down accordingly.
