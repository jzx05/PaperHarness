# 3 Stitch and Tell

## Figure caption (what the figure must convey)

Figure 2: An Overview of Stitch and Tell

## Method section

# Stitch and Tell: A Structured Multimodal Data Augmentation Method for Spatial Understanding

Hang $\mathbf { Y i n } ^ { 1 }$ , Xiaomin $\mathbf { H e } ^ { 2 }$ , PeiWen $\mathbf { V u a n } ^ { 1 }$ , Yiwei $\mathbf { L i } ^ { 1 }$ , Jiayi $\mathbf { S h i } ^ { 1 }$ , Wenxiao $\mathbf { F a n } ^ { 1 }$ , Shaoxiong Feng3, Kan Li1† 1 School of Computer Science, Beijing Institute of Technology 2 School of Software and Microelectronics, Peking University 3 Xiaohongshu Inc {yh,peiwenyuan,liyiwei,shijiayi,wenxiaofan,likan}@bit.edu.cn {2401210613}@stu.pku.edu.cn, {shaoxiongfeng2023}@gmail.com

# Abstract

Existing vision-language models often suffer from spatial hallucinations, i.e., generating incorrect descriptions about the relative positions of objects in an image. We argue that this problem mainly stems from the asymmetric properties between images and text. To enrich the spatial understanding ability of vision-language models, we propose a simple, annotation-free, plug-and-play method named Stitch and Tell (abbreviated as SiTe), which injects structured spatial supervision into multimodal data. It constructs stitched image–text pairs by stitching images along a spatial axis and generating spatially-aware captions or question answer pairs based on the layout of stitched image, without relying on costly advanced models or human involvement. We evaluate SiTe across three architectures including LLaVA-v1.5-7B, LLaVA-Qwen2-1.5B and HALVA-7B, two training datasets, and thirteen benchmarks. Experiments show that SiTe improves spatial understanding tasks such as MMEPosition $( + 5 . 5 0 \% )$ and Spatial-MM $( + 4 . 1 9 \% )$ , while maintaining or improving performance on general vision-language benchmarks. Our findings suggest that explicitly injecting spatially-aware structure into training data offers an effective way to mitigate spatial hallucinations and improve spatial understanding, while preserving general vision-language capabilities.

# 3 Stitch and Tell

In this section, we present Stitch and Tell, a structured multimodal data augmentation method that injects spatial knowledge by stitching images and telling their spatial layout information through structured text. We begin by introducing how images are spatially stitched to form structured visual information. We then describe how spatial relations are explicitly injected into both captions and question answer formats, allowing the model to learn spatial reasoning from weakly structured but naturally aligned supervision. Finally, we discuss how SiTe can be effectively integrated into the model’s training process.

IMAGE-SPATIAL STITCHING: Given two image– caption pairs $( I _ { 1 } , T _ { 1 } )$ and $( I _ { 2 } , T _ { 2 } )$ from the dataset, we first construct a stitched image by spatially stitching the two input images along a specific axis. Concretely, we create a blank canvas based on the larger height (for horizontal stitching) or width (for vertical stitching) of the input images, and paste $I _ { 1 }$ and $I _ { 2 }$ onto the canvas following a layout mode. For example, in the horizontal setting, we produce a left–right stitched image via ILRStitch = I1 ⊕horizontal I2. This construction introduces an explicit spatial information compaerd to the original images, helping the model acquire a grounded sense of spatial. The pseudocode of image stitching process is illustrated in Algorithm 1.

We design two image pairing strategies for constructing composite samples in the SiTe framework: (1) $\mathrm { S i T e } _ { \mathrm { r a n d } }$ randomly selects two images from the dataset for horizontal concatenation, without considering their geometric proportions. This introduces diverse visual combinations but may lead to uneven scaling or excessive blank areas in the merged image. (2) $\mathrm { S i T e } _ { \mathrm { r a t i o } }$ first filters

# Algorithm 1 Image Stitch Algorithm

1: function STITCH(I1, I2, mode)   
2: $( w _ { 1 } , h _ { 1 } ) \gets \mathtt { G e t S i z e } ( I _ { 1 } )$   
3: $( w _ { 2 } , h _ { 2 } ) \gets \mathtt { G e t S i z e } ( I _ { 2 } )$   
4: if mode $=$ horizontal then   
5: H ← max(h1, h2)   
6: W ← w1 + w2   
7: $I _ { \mathrm { c a n v a s } } \gets \mathbb { N e w I m a g e } ( W , H )$   
8: Paste $I _ { 1 }$ at $( 0 , 0 )$ onto $I _ { \mathrm { { c a n v a s } } }$   
9: Paste $I _ { 2 }$ at $( w _ { 1 } , 0 )$ onto $I _ { \mathrm { c a n v a s } }$   
10: else if mode $=$ vertical then   
11: W ← max(w1, w2)   
12: H ← h1 + h2   
13: $I _ { \mathrm { c a n v a s } } \gets \mathbb { N e w I m a g e } ( W , H )$   
14: Paste $I _ { 1 }$ at $( 0 , 0 )$ onto $I _ { \mathrm { { c a n v a s } } }$   
15: Paste $I _ { 2 }$ at $( 0 , h _ { 1 } )$ onto $I _ { \mathrm { { c a n v a s } } }$   
16: else   
17: return Error: Invalid mode   
18: end if   
19: return $I _ { \mathrm { { c a n v a s } } }$   
20: end function

vertically dominant images with a height-to-width ratio greater than 1.2, then groups them into buckets according to similar aspect ratios, and pairs images within each bucket. This ensures that the two halves of the composite image have comparable geometric structures, thereby improving spatial balance and reducing blank or redundant regions. Compared with the random pairing baseline, $\mathrm { S i T e } _ { \mathrm { r a t i o } }$ increases the proportion of effective visual tokens and yields higher information density in the visual encoder’s representation.

TEXT-SPATIAL TELLING. After performing imagecombining two images, we obtain a new image $I _ { \mathrm { S t i t c h } } ^ { \underline { { \mathrm { L R } } } }$ al stitching, such as horizontallywith an explicit spatial layout.

• Tell the Caption.The semantic content from the original captions $T _ { 1 }$ and $T _ { 2 }$ is naturally aligned with the left and right regions of the stitched image. Based on the stitching mode (e.g., left–right or top–down), we select a spatial template from repository and stitch a structured caption $T _ { \mathrm { S t i t c h } }$ by inserting $T _ { 1 }$ and $T _ { 2 }$ into the corresponding placeholders. For example, the template “The left part shows $T _ { 1 }$ , and the right part displays $\overline { { T _ { 2 } } }$ .” explicitly injects spatial information through the underlined spatial phrases. These spatial information help the model associate textual semantics with the visual layout more effectively. This process does not require any additional annotation, and re

Figure 3: A construction process of spatial visual question answering data

tains the original semantics while explicitly encoding spatial relationships, encouraging the model better align visual content with spatial language.

• Tell the Question and Answer. Guided by the SiTe method, we further extend our method to generate spatial question–answer pairs. As shown in Figure 3, for each stitched sample, we corresponding to the left and right regions of the image extract noun lists from the original captions: $N _ { L } = [ o _ { L , 1 } , . . . , o _ { L , m } ]$ $I _ { \mathrm { S t i t c h } } ^ { \mathrm { L R } }$ . To reduce ambiguity, we remove and $N _ { R } = [ o _ { R , 1 } , \dotsc , o _ { R , n } ]$ , overlapping nouns shared by both sides. We then sample entity pairs $\left( o _ { L } , o _ { R } \right)$ from the disjoint noun sets and generate questions such as “Is the $O _ { L }$ on the left of the $o _ { R }$ ?”

Since the spatial position of each entity is predetermined by construction, the answer to such questions can be automatically inferred based on the object’s region (e.g., $o _ { L } \in N _ { L }$ implies a “Yes” answer). This provides a lightweight way to generate weakly supervised spatial reasoning signals without the need for manual annotation. Compared to object detection or image-level classification, extracting entities from captions is significantly more efficient and reliable. It avoids visual ambiguity and reduces computational cost. These question-answering pairs provide the model with a lightweight but effective signal for learning spatial understanding.

The data generated by SiTe can be effectively applied across multiple stages of multimodal training. The structured captions $T _ { \mathrm { S t i t c h } }$ provide spatially grounded supervision during pretraining, facilitating the alignment between visual representations and spatial language without additional annotation. The constructed spatial question–answer pairs are suited for instruction tuning, where they serve as explicit prompts to strengthen the model’s spatial understanding abilities. Furthermore, by modifying spatial expressions in $T _ { \mathrm { S t i t c h } }$ (e.g., exchanging “left” and “right”), we can generate hard negative samples that maintain the global semantics while introducing localized spatial inconsistencies. These samples can be used in contrastive learning settings to improve the model’s sensitivity to spatial contradictions. Overall, SiTe offers a unified and extensible method for spatial data augmentation, supporting both generative and discriminative learning objectives with minimal supervision.
