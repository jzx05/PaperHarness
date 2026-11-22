# 3.3 Targeted Strategies

## Figure caption (what the figure must convey)

Figure 3: Training pipeline of EverybodyDance. We only construct the IMG during training. We additionally input the IEG of the reference image. ReferenceNet binds character identity by fusing the reference image’s appearance to create identity-aware features that guide the DenoisingNet.

## Method section

# 3.3 Targeted Strategies

Identity-Embedded Guidance Existing methods rely solely on pose guidance without incorporating explicit identity information [54; 55; 35; 56], which complicates multi-character animation by lacking reliable identity cues for correct Identity Correspondence (IC). To resolve this, we introduce IdentityEmbedded Guidance (IEG), which embeds identity into DWPose [54] by color-coding each skeleton (see Appendix for details). The IEG from each reference frame is also injected into its feature space.

These colored skeletons serve to mark reference characters and guide the placement of corresponding characters during generation, thereby enabling the model to differentiate identities during training and inference. We provide explicit input cues (IEG) and a matching loss (IMG). Both originate from the same segmentation masks to ensure alignment between guidance and supervision.

Multi-Scale Matching To improve training robustness and ensure correct IC across different feature spaces, we perform Multi-Scale Matching (MSM) at $N$ selected UNet [51] layers $\{ \ell \} _ { \ell = 1 } ^ { N }$ . At each layer $\ell$ we construct its IMG $B _ { \mathrm { I D } } ^ { ( \ell ) }$ and compute layer-level IC score according to Equation 2:

Table 1: Quantitative comparison on the ICE benchmark. Arrows indicate optimal direction $\downarrow { = } 1$ ower better, $\uparrow =$ higher better). AnimateAnyone\* denotes the model fine-tuned on our dataset.   
$$
\mathcal { C } ^ { ( \ell ) } = \frac { \sum _ { ( r _ { i } , g _ { j } ) \in \mathcal { M } ^ { * } } w ^ { ( \ell ) } ( r _ { i } , g _ { j } ) } { \sum _ { ( r _ { i } , g _ { j } ) \in \hat { \mathcal { E } } ^ { ( \ell ) } } w ^ { ( \ell ) } ( r _ { i } , g _ { j } ) } ~ \in ~ [ 0 , 1 ] ,
$$

where $w ^ { ( \ell ) } ( r _ { i } , g _ { j } )$ are the edge weights at layer $\ell$ , $\mathcal { M } ^ { * }$ are the ground-truth correspondences, and $\hat { \mathcal { E } } ^ { ( \ell ) }$ is the full bipartite edge set at that layer. We then use the average of $\{ - \mathcal { C } ^ { \ell } \} ^ { 1 : N }$ over all $N$ layers to be the matching loss ${ \mathcal { L } } _ { \mathrm { m a t c h } }$ . Minimizing ${ \mathcal { L } } _ { \mathrm { m a t c h } }$ thus encourages the model to maximize IC correctness across all chosen scales, yielding more robust multi-character generation with accurate IC. The full pipeline is illustrated in Figure 3. The final training objective consists of standard diffusion reconstruction loss ${ \mathcal { L } } _ { \mathrm { d i f f } }$ and ${ \mathcal { L } } _ { \mathrm { m a t c h } }$ , denoted as:

$$
\mathcal { L } = \mathcal { L } _ { \mathrm { d i f f } } ~ + ~ \lambda \mathcal { L } _ { \mathrm { m a t c h } } , ~ \lambda > 0 ,
$$

where $\lambda$ balances the frame quality against IC correctness.

Pre-Classified Sampling Existing methods [11; 9; 10] typically select reference–target frame pairs randomly from a training video. However, in multi-character scenarios, challenging sample pairs, such as those involving position swaps, are relatively rare. To address this, we extract the position of each character. Then, with probability $\rho$ we draw from the pre-classified challenging swap pairs, and with probability $1 - \rho$ we conduct random sampling.
