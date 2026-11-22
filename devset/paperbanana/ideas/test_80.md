# 3.2 Confidence-Driven Stereo Matching

## Figure caption (what the figure must convey)

Figure 3: Pipeline of the Confidence-Driven Stereo Matching strategy.

## Method section

# 3.2 Confidence-Driven Stereo Matching

Our proposed confidence-driven stereo matching strategy is illustrated in Fig. 3. The inputs of the network are three rectified stereo pairs: the left frames are three event frames produced by the multi-contrast coding, and the right frames are corresponding projected reference frames. The Energy-Guided Confidence Estimation (ECE) processes each left image together with its energy map to predict a per-frame confidence map. These confidence maps, combined with the features from both views, are subsequently fused to construct the Confidence Propagation Volume (CPV) that underpins the final disparity-estimation stage.

# 3.2.1 Energy-Guided Confidence Estimation

Our design of the Energy-Guided Confidence Estimation (ECE) module is motivated by two key observations. On the one hand, as shown in Fig. 2(a), overexposed and underexposed areas carry no reliable coding information. When the three pairs are directly used to compute the cost as in [22], overexposed and underexposed regions not only fail to provide valid matching cues, but also contaminate the correct cost computed from well-exposed regions during multi-frame cost fusion, ultimately leading to reconstruction failure. We refer to this phenomenon as inter-frame interference. To alleviate this, low-quality areas should contribute less to cost fusion or to the construction of the matching feature, which calls for a frame-wise confidence estimation mechanism. On the other hand, low- and high-reflectance regions tend to exhibit event absence and event clutter, respectively, leading to overly low or high local energy responses. Moreover, our binary event frames contain only the projected speckles without background interference, making the local energy distribution a meaningful prior for speckle quality. This motivates us to estimate the confidence maps using both the speckle pattern and its corresponding energy map.

Figure 4: The overview of the proposed ECE (a) and CPV (b). (a) illustrates how the ECE module processes the low-contrast input. MC and HC stand for medium contrast and high contrast, respectively. $F _ { \mathrm { S E 1 } }$ , $F _ { \mathrm { S E 2 } }$ , and $F _ { \mathrm { S E 3 } }$ are the fused features estimated from the low-, medium-, and high-contrast branches.

Based on these insights, we propose ECE, as shown in Fig. 4(a). For each left frame, features of the energy map $F _ { E }$ and the raw speckle data $F _ { S }$ are processed using deformable convolution (DCNv4), which adaptively adjusts sampling positions to accommodate the diverse and spatially irregular random speckles caused by extreme reflectance variations in HDR scenes. This flexibility improves the network’s ability to assess speckle quality, leading to more accurate confidence estimation compared to conventional CNNs with fixed sampling grids. Next, we modulate the energy map features through element-wise multiplication to enhance the raw speckle features, resulting in the fused feature $F _ { S E 1 }$ . This operation leverages the complementary nature of the two inputs, where the raw speckle provides fine-grained pixel-level details and the energy map offers noise-robust confidence priors. Finally, since the confidence reflects the relative quality among the three frames, the confidence estimation for each frame is made jointly based on all three fused features through a residual structure. We visualize the learned confidence maps, as shown in Fig. 2(b). The visualizations show a strong correspondence with the raw input data, demonstrating clear interpretability: regions suffering from overexposure or underexposure exhibit low confidence, while well-exposed areas yield high confidence values.

# 3.2.2 Confidence Propagation Volume Construction

Leveraging the estimated confidence maps, we propose a cost-volume construction strategy as shown in Fig. 4(b). For each spatial location $( x , y )$ , the scalar confidences $\{ C _ { 0 } ( x , y ) , C _ { 1 } ( x , y ) , C _ { 2 } ( x , y ) \}$ of the three input frames are individually expanded along the channel dimension to match the channel number of each frame’s feature. These expanded vectors are then concatenated to form the fusion weight vector $\mathbf { C } ( x , y )$ . The confidence-weighted feature is computed by element-wise multiplication with the corresponding frame features:

$$
\tilde { \mathbf { F } } _ { L } ( x , y ) = \mathbf { F } _ { L } ( x , y ) \odot \mathbf { C } ( x , y ) .
$$

This process weights the features of each frame according to the quality of the projected speckle. In this way, the resulting feature can minimize interference caused by suboptimal imaging regions.

Although the right features are extracted from reference frames that are free from under- or overexposure, it is still necessary to impose fusion weights on them in order to maintain consistency

with the confidence-weighted left features during disparity searching. Therefore, during the disparity search of ${ \mathbf { F } } _ { L } ( x , y )$ , we propagate the fusion weight $C ( x , y )$ along the disparity dimension to weight the right features within the disparity searching range:

$$
\tilde { \mathbf { F } } _ { R } ( d ; x , y ) = C ( x , y ) \odot \mathbf { F } _ { R } ( x + d , y ) ,
$$

where $\mathbf { F } _ { R } ( x + d , y )$ denotes the right feature sampled at $( x + d , y )$ , and ${ \bf F } _ { R } ( d ; x , y )$ denotes the corresponding confidence-weighted right feature. This ensures that both left and right features are modulated by the same fusion weights, enabling consistent and confidence-aware stereo matching.

The confidence-weighted features from both views are further refined by two independent feature fusion modules, each consisting of $1 \times 1$ convolutions, to reorganize information along the channel dimension, enhancing feature representation ability while reducing redundancy. Finally, the enhanced left feature is matched with the right features in disparity searching range to assemble the CPV. By integrating the proposed confidence-driven strategy into IGEV [11], we derive our final method for HDR 3D reconstruction.

# 4.6 Universality of Confidence-Driven Stereo Matching

We further validate the universality of our confidence-driven stereo matching strategy. Quantitative results are shown in Table 3. Specifically, we observe a reduction in EPE from 0.7112 to 0.4983 on FastACV, and from 0.4136 to 0.3248 on RAFT-Stereo, corresponding to performance gains of $2 9 . 9 \%$ and $2 1 . 5 \%$ , respectively. Similar improvements are consistently observed across all Bad $\tau$ rates and

D1 metric. It has been proved that incorporating our strategy can significantly improve the accuracy of stereo matching across models with different paradigms. See also the qualitative results in the supplement.
