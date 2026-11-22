# 3 Methodology

## Figure caption (what the figure must convey)

Figure 2: Schematic diagram of the proposed TIR enhancement framework. In subfigure (a), we first illustrate the TIR degradation process, including low contrast, blur, and noise across single and composite degradation scenarios. Subfigures (b) and (c) present details of the PPFN integrated with the image restoration model. Lastly, we depict our SPT in subfigure (d).

## Method section

# 3 Methodology

# 3.1 Problem Formulation

Infrared imaging systems, especially those using CMOS-based sensors, are prone to additional Fixed-Pattern Noise (FPN) alongside random noise types common in RGB imaging, such as Gaussian and salt-and-pepper noise. Additionally, unlike visible images, which contain detailed visual content and high-quality representation, infrared images capture only thermal distributions, making them particularly vulnerable to atmospheric conditions and temperature differences. As illustrated in Figure 1, this degradation pipeline is affected by several factors, including low contrast due to minimal temperature differences, blurring from environmental radiation effects, and sensor-induced noise, which collectively reduce image clarity and quality. We categorize TIR degradation into three primary types: low contrast, blurring, and noise. The degradation process unfolds in a specific sequence: low contrast occurs first, followed by blurring, and ending with noise.

Figure 2: Schematic diagram of the proposed TIR enhancement framework. In subfigure (a), we first illustrate the TIR degradation process, including low contrast, blur, and noise across single and composite degradation scenarios. Subfigures (b) and (c) present details of the PPFN integrated with the image restoration model. Lastly, we depict our SPT in subfigure (d).

Therefore, given an observed clean image $\mathbf { I } _ { c }$ , the degraded image $\mathbf { I } _ { d }$ can be formulated as:

$$
\mathbf { I } _ { d } = \left( \underbrace { \mathbf { n } _ { s } \circ \mathbf { n } _ { \varrho } } _ { \mathrm { F P N } } \circ \underbrace { \mathcal { K } } _ { \mathrm { B l u r } } \circ \underbrace { \mathcal { C } } _ { \mathrm { L o w } \mathrm { C o n t r a s t } } \right) ( \mathbf { I } _ { c } ) + \mathbf { n } _ { r } ,
$$

where ${ \mathcal C } , { \mathcal K } , { \bf n } _ { o } , { \bf n } _ { s }$ , and ${ \bf n } _ { r }$ represent the degradation with low contrast, blur kernel, optics, stripe, and additive random noise, respectively. $\circ$ denotes the composition operation.

As shown in Eq. (1), TIR degradation encompasses multiple types that strongly impact TIR images. To enable the base enhancement model to address various degradations in both complex composite and single degradation scenarios, we propose a prompt fusion learning strategy, as described in Sec. 3.2. Furthermore, to improve the model’s stability in addressing composite degradations, we introduce the Selective Progressive Training strategy, as described in Sec. 3.3.

# 3.2 Prompt Fusion Learning

The primary challenge in infrared image enhancement is the diverse range of degradation types, which single models cannot effectively address. Existing networks typically target specific degradations and struggle with complex composite ones. Although all-in-one restoration frameworks aim to remove multiple degradation types, they often falter with intricate composite degradations. To overcome this, we introduce the Progressive Prompt Fusion Network (PPFN), which enhances image restoration models for more effective infrared enhancement in complex scenarios. As shown in Figure 2(b) and (c), our PPFN comprises a dual-prompt processing module and a prompt fusion module.

In dual prompt processing, we introduce type-specific and degradation-specific prompts. The degradation-specific prompt ${ \bf P } _ { d e g } : = \{ { \bf p } _ { d e g } ^ { n } , { \bf p } _ { d e g } ^ { b } , { \bf p } _ { d e g } ^ { c } \}$ guides the model to adapt degradation types, while the type-specific prompt $\mathbf { P } _ { t y p e } : = \{ \mathbf { p } _ { t y p e } ^ { s } , \mathbf { p } _ { t y p e } ^ { h } \}$ is utilized to enable the model to distinguish the difference between single and composite degradation scenarios. Here, $n , b$ , and $c$ represent noise, blurring, and contrast degradation, respectively, while $s$ and $h$ denote single and composite degradation scenarios. The degraded images processed by each step in either single or composite degradation scenarios with specific prompts ${ \bf p } _ { d e g } ^ { i } \in \dot { \bf P } _ { d e g }$ , $i \in \{ n , b , c \}$ and $\mathbf { p } _ { t y p e } ^ { j } \in \mathbf { P } _ { t y p e }$ $j \in \{ s , h \}$ . To extract prompt feate-specific prompt feature we first obtain the degradation-specificusing two lightweight prompt encoders, ${ \bf F } _ { d e g } ^ { p }$ $\mathbf { F } _ { t y p e } ^ { p }$

${ \bf E } _ { d e g }$ and $\mathbf { E } _ { t y p e }$ , which are expressed as:

$$
\begin{array} { r l } & { \mathbf { F } _ { d e g } ^ { p } = \mathbf { E } _ { d e g } ( \mathbf { p } _ { d e g } ^ { i } ) , \ i \in \{ n , b , c \} , } \\ & { \mathbf { F } _ { t y p e } ^ { p } = \mathbf { E } _ { t y p e } ( \mathbf { p } _ { t y p e } ^ { j } ) , \ j \in \{ s , h \} . } \end{array}
$$

To represent the prompt more efficiently and guarantee subsequent injection being a conventional modulation manner [27, 22], a prompt fusion module is introduced. Specifically, we concatenate the two prompt features and then apply a linear layer $\mathcal { W } _ { f u s i o n }$ , followed by a non-linear activation $\phi ( \cdot )$ , to obtain the final prompt feature $\mathbf { F } _ { p }$ , as expressed below:

$$
\mathbf { F } _ { p } = \phi ( \mathcal { W } _ { f u s i o n } ( \mathsf { C a t } ( \mathbf { F } _ { d e g } ^ { p } , \mathbf { F } _ { t y p e } ^ { p } ) ) ) ,
$$

where the operator $\mathtt { C a t } ( \cdot , \cdot )$ denotes concatenate operation. To integrate the prompt into the model’s feature space and enable adaptability across degradation and scenario type, we calculate two channelwise modulation parameters with suitable dimension, $\gamma$ and $\beta$ , by applying a linear layer $\mathcal { W } _ { p }$ ,

$$
\gamma , \beta = \mathcal { W } _ { p } ( \mathbf { F } _ { p } ) .
$$

Given the $l$ -th layer feature $\mathbf { F } _ { l } \in \mathbb { R } ^ { h _ { i } \times w _ { i } \times c _ { i } }$ in restoration model, with calculated modulation parameters $\gamma _ { l } \in \dot { \mathbb { R } } ^ { 1 \times 1 \times c _ { i } }$ and $\beta _ { l } \in \mathbb { R } ^ { 1 \times 1 \times c _ { i } }$ , this adaptation process can be expressed as follows:

$$
\tilde { \mathbf { F } } _ { l } = \mathbf { F } _ { l } \otimes ( 1 + \gamma _ { l } ) + \beta _ { l } ,
$$

where $\tilde { \mathbf { F } } _ { l }$ is the updated model feature that will be passed to the next model block. By integrating PPFN module, the model enables more effective handling of composite degradations.

Figure 3: Example images from our HM-TIR benchmark include: (a) skyscraper, (b) seaside, (c) mountain, (d) cross-sea bridge, (e) pendulum, (f) tower, (g) camping area, (h) commercial street, (i) mansion, (j) square, (k) Ferris wheel, (l) boats, and $\mathrm { ( m ) }$ tourist attraction. More examples are provided in the Supplementary Material A.3.

# 3.3 Selective Progressive Training

To address the distinct challenges of composite and single degradations in TIR enhancement, we introduce the Selective Progressive Training (SPT) mechanism, as described in Figure 2(d). SPT refines the degradation process by progressively enhancing each iteration through feedback loops. For composite degradations, where steps are applied sequentially, each iteration’s output feeds into the next, enabling the model to learn and adapt to complex, interdependent degradation patterns. In contrast, for single degradations, where one type of degradation is present, a standard training framework is employed. Given a degradation process with $N$ steps, we generate a sequence degraded images $\mathbf { I } _ { D } : = \{ \bar { \mathbf { I } _ { d } ^ { 1 } } , \bar { \mathbf { I } _ { d } ^ { 2 } } , \cdot \cdot \cdot , \mathbf { I } _ { d } ^ { N } \}$ by using clean image $\mathbf { I } _ { c }$ with corresponding to degradation-specific prompts $\mathbf { P } _ { d e g } : = \{ \mathbf { p } _ { d e g } ^ { 1 } , \mathbf { p } _ { d e g } ^ { 2 } , \cdot \cdot \cdot , \mathbf { p } _ { d e g } ^ { N } \}$ . As shown in Figure 2(a), for single degradation scenario, each degraded image is generated by using specific degradation to $\mathbf { I } _ { c }$ . While for composite scenario, the $k$ -th degraded image $\mathbf { I } _ { d } ^ { k }$ is generated by specific degradation to $k - 1$ -th degraded image $\mathbf { I } _ { d } ^ { k - 1 }$ When training network, we set the initial input ${ \bf I } _ { i n } ^ { N } = { \bf I } _ { d } ^ { N }$ because the $N$ -th degraded image contains all degradations in composite scenarios. Then network removes each degradation step in reverse order, enhancing the degraded images accordingly. For the $k$ -th iteration of degradation removal training, given the input image $\mathbf { I } _ { i n } ^ { k }$ , the restored output image $\mathbf { I } _ { r e s t } ^ { k }$ is produced by the restoration model $\mathcal { N } _ { \theta }$ . GT for this iteration of the restoration model is defined as follows:

$$
\mathbf { I } _ { g t } ^ { k } = \left\{ \mathbf { I } _ { c } , \quad \mathrm { ~ f o r ~ s i n g l e ~ s c e n a r i o } , \right.
$$

This setup ensures that only the $i$ -th specific degradation is removed for both single and composite scenarios. Then we calculate the model loss gradient parameters. This approach prevents the model fro $\nabla _ { \theta } \mathcal { L } ( \mathbf { I } _ { r e s t } ^ { k } , \mathbf { I } _ { g t } ^ { k } )$ but do not update the networkssively on any single type of degradation while potentially neglecting others, and ensures that the training sequence does not interfere with single scenario training. For the next iteration’s input, if we use $\bar { \mathbf { I } } _ { d } ^ { k - \bar { 1 } }$ directly in the composite scenario, the model will be affected by the removal of residual degradation from the previous iteration, leading to a significant drop in performance. To prevent this, we set the input for the enhancement model in the next iteration (if it exists) as: $\mathbf { I } _ { i n } ^ { k - 1 }$

$$
\mathbf { I } _ { i n } ^ { k - 1 } = \binom { \mathbf { I } _ { d } ^ { k - 1 } , \quad \mathrm { ~ f o r ~ s i n g l e ~ s c e n a r i o , } } { \mathrm { s g } ( \mathbf { I } _ { r e s t } ^ { k } ) , \quad \mathrm { f o r ~ c o m p o s i t e ~ s c e n a r i o , } }
$$

where $\operatorname { s g } ( \cdot )$ denotes stop gradient operation to reduce training cost. After all iterations are completed, we update the model parameters using the sum of gradients computed across all iterations. In our TIR Enhancement setting, we define a three-step degradation process: noise, blur, and contrast. In the training phase, the degradations are added sequentially for composition scenarios: noise, blurring, and contrast. In the inference phase, we reverse this order to progressively remove the degradation: denoising, deblurring, and decontrast. The procedure is given in Alg. 1.

# 3.4 High-quality Multi-scenarios TIR Benchmark

Considering that limited diverse data has hindered the development of TIR domain, we establish a high-quality multi-scenario TIR benchmark, HM-TIR. It includes 1,503 TIR images encompassing various object types across different scenarios, as detailed in the last row of Table 1.

Each TIR image has a standard resolution of $6 4 0 \times 5 1 2$ and a wavelength range of 8 to 14 micrometers. To enhance thermal imaging performance by minimizing blur and increasing contrast, we individually adjusted the focus for each scene and secured the settings with mechanical tools before capturing. As shown in Figure 3, the HM-TIR benchmark includes a diverse structured environments, such as skyscrapers and Ferris wheels; unstructured settings like

# Algorithm 1 Selective Progressive Training.

Require: Clean infrared images with $\left\{ \mathbf { I } _ { c } \right\}$ , a restoration Network $\mathcal { N } _ { \theta }$ and other necessary hyperparameters. 1: while not converged do 2: Generate $\mathbf { I } _ { D }$ and $\mathbf { P } _ { d e g }$ by randomly $\mathbf { p } _ { t y p e }$ ; 3: ${ \bf I } _ { i n } ^ { N } = { \bf I } _ { d } ^ { N }$ ; 4: for $k = N , \ldots , 1$ do   
5: $\mathbf { I } _ { r e s t } ^ { k } = \mathcal { N } _ { \pmb { \theta } } \big ( \mathbf { I } _ { i n } ^ { k } , \mathbf { p } _ { d e g } ^ { k } , \mathbf { p } t y p e \big ) ;$ ;   
6: Set GT image $\mathbf { I } _ { g t } ^ { k }$ according to Eq. (6);   
7: Calculate gradient $\nabla _ { \theta } \mathcal { L } ( \mathbf { I } _ { r e s t } ^ { k } , \mathbf { I } _ { g t } ^ { k } )$ ;   
8: Set next input Ik−1 according to Eq. (7);   
9: end for   
10: Update parameter $\pmb \theta$ by gradient descent;   
11: end while   
12: return $\pmb { \theta } ^ { * }$ .

forests; and challenging scenarios like densely populated areas and small targets. We also incorporated various viewing angles, including aerial, eye-level, and low-angle. Additional data collection process and sensor equipment are provided in Supplementary Material A.3.
