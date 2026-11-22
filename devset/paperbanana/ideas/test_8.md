# 2 Our Methods

## Figure caption (what the figure must convey)

Figure 1: PCBAs optimization by components with collaborative sample selection and triggers.

## Method section

# 2 Our Methods

#

Figure 2: Pilot experiments of Category Diversity. In Part A&B, we explore the significant difference in Category Diversity between samples. In Part C, we ascertain two critical selection factors and the potential internal conflict between Forgetting Event and Category Diversity.

Poisoning the “hard” samples leads the model to learn the strong correspondence between triggers and the target label $y _ { t }$ to avoid the hard-to-learn challenge in such samples. Component A ascertains two critical selection factors and utilizes the trigger scale to guide an optimal combination for selecting “harder” samples, thereby enhancing attacks’ ASR.

Forgetting Event Given a sample $( x _ { i } , y _ { t } )$ in the target-label set $D _ { t }$ , Forgetting Event denotes the event when the sample is classified from $y _ { t }$ to $y _ { m } ( y _ { m } \neq y _ { t } )$ , whose frequency can be represented as $N u m _ { f o r g e t } ( x _ { i } )$ . Sample selection based on Forgetting Event can be represented as:

$$
D _ { s } = a r g \operatorname* { m a x } _ { D _ { s } \subset D _ { t } } \sum _ { ( x _ { i } , y _ { i } ) \in D _ { s } } N u m _ { f o r g e t } ( x _ { i } ) .
$$

Category Diversity Through exploration experiments in Figure 2 A&B, samples exhibit a significant difference in category diversity during misclassification events of samples. According to Part C, higher category diversity can enhance the ASR of Badnets, thereby serving as a significant metric in sample selection. We use $\mu$ to represent the mean of $\{ N e ( ( x _ { i } , y _ { i } ) , y _ { m } ) ( \bar { y _ { m } } \neq y _ { t } ) \}$ . The selected samples are expected to exhibit higher Category Diversity in relatively balanced proportions:

$$
D _ { s } = a r g \operatorname* { m i n } _ { D _ { s } \subset D _ { t } } \sum _ { ( x _ { i } , y _ { i } ) \in D _ { s } } | | N _ { e } ( ( x _ { i } , y _ { i } ) , y _ { m } ) - \mu | | _ { 2 } .
$$

We devise a series of distinct negative functions $N _ { F }$ to adjust weights of categories according to the Forgetting Event (frequency) at varied rates $( O ( \log ( x ) ) , \bar { O } ( x ) , \bar { O } ( x ^ { 2 } ) )$ , and $O ( e ^ { x } ) )$ for exploring the reasonable combination. Higher rates highlight the significance of Category Diversity in sample selection. We exhibit the details of metric calculation with $N _ { F }$ at $\log ( x )$ , dubbed ’Res- $\cdot \mathbf { x } '$ , in Algorithm 1 and algorithms with other negative functions in Appendix C. Experiments in Section 3.2 imply that the appropriate combination of two factors depends on the trigger scale.

# Algorithm 1 Metric Calculation with Negative Function $N _ { F }$ at $O ( \log ( x ) )$

# 2.2 Component B: Selection of Samples Exhibiting Visual Insensitivity to Triggers

Typical traditional triggers can be classified as high-intensity local visible triggers (e.g., Badnets), medium-intensity global visible triggers (e.g., Blended), and low-intensity global invisible triggers (e.g., BppAttack). As depicted in Figure 1, Component B enhances the stealthiness of attacks by concealing visible triggers in similar parts of the selected benign images. For example, the $\{ h \times w \}$ patch on poisoned images $X _ { h \times w } ^ { p }$ implanted by Badnets trigger (all-black patch) and the selected images $X _ { h \times w } ^ { b }$ with $| x _ { i , j } | < \epsilon$ can be represented as:

$$
X _ { h \times w } ^ { p } = \left[ \begin{array} { c c c c } { 0 } & { 0 } & { \ldots } & { 0 } \\ { 0 } & { 0 } & { \ldots } & { 0 } \\ { \vdots } & { \vdots } & { \ddots } & { \vdots } \\ { 0 } & { 0 } & { \ldots } & { 0 } \end{array} \right] _ { h \times w } , \quad X _ { h \times w } ^ { b } = \left[ \begin{array} { c c c c } { x _ { 0 , 0 } } & { x _ { 0 , 1 } } & { \ldots } & { x _ { 0 , w } } \\ { x _ { 1 , 0 } } & { x _ { 1 , 1 } } & { \ldots } & { x _ { 1 , w } } \\ { \vdots } & { \vdots } & { \ddots } & { \vdots } \\ { x _ { h , 0 } } & { x _ { h , 1 } } & { \ldots } & { x _ { h , w } } \end{array} \right] _ { h \times w } .
$$

Therefore, the trigger can be stealthy on the human vision system when $\epsilon$ is a relatively small integer closest to zero. Furthermore, the strong discriminative property of the all-zero feature in machine learning leads the Badnets trigger to remain visible on the computer system, thereby avoiding the significant decline in ASR. In our paper, we search the samples exhibiting the most visual insensitivity for the Badnets trigger by calculating the sum of Mean Squared Errors (MSE) in varying patches.

However, Component B with MSE used in global-poisoning triggers (e.g., Blended and BppAttack) is insensitive to severe local distortions. In global poisoning attacks, Gradient Magnitude Similarity Deviation (GMSD) shows the superiority in searching appropriate samples for trigger concealment. Details of GMSD can be seen in Appendix D. What is more, when collaborating with Component A, the pseudocode for sample selection upon GMSD can be seen in Algorithm 2.

# Algorithm 2 Sample Selection with Components A&B

Input : Target Label $y _ { t }$ , Samples selected by Component A $D _ { a }$ ,   
Input : The weight of Component A $\alpha _ { s }$   
Output : Samples selected by Component A&B $D _ { a b }$   
Initialize : Empty array $R _ { a }$ to save the GMSDs of $D _ { a }$   
for image $( x _ { i } , y _ { t } ) \in D _ { a }$ do Implant the trigger into image $x _ { i }$ to get poisoned image $x _ { p }$ Compute the GMSD between image xi and poisoned image xp Save the tuple $[ x _ { i }$ , $\mathrm { G M S D } ( x _ { i } , x _ { p } ) ]$ into $R _ { a }$   
end for   
sorted_tuples $=$ sorted( $\textstyle R _ { a }$ , key=lambda g:g[1])   
$D _ { a b } = [ g [ 0 ]$ for $g$ in sorted_tuples[: $\alpha * n u m ( D _ { a } ) ] ]$ 1

# 2.3 Component C: Trigger Optimized with Stealthiness Assurance in Sample Selection

In this section, with the stealthiness enhancement by Component B, we further optimize the triggers via distinct-color poisoning for ASR enhancement based on the distinct insensitivity of human visual systems to colors. Research about the human visual system can be seen in Appendix E.

Optimization on Badnets&Blended triggers Badnets implant triggers by completely replacing the pixels of the predetermined patch in the original image. According to experiments in Appendix F, triggers with alternating black-and-white patterns achieve significantly higher ASR than using singlecolor patterns. However, black-and-white triggers are more easily detectable by human inspection and pose difficulties in Component B to select images for stealthiness enhancement. Distinct-color poisoning is introduced to combine the advantages of single-color and black-and-white triggers by employing {single-color trigger, single-color trigger, black-and-white trigger} in RGB channels.

For Blended attacks, triggers are linearly blended with the image using specified weighting proportions (e.g., 0.2 in all channels). Experiments in Section 3.1 demonstrate concentrating the poisoning intensity on a single channel leads to higher ASR compared to the even poisoning way. Distinct-color poisoning reassigns the weight in RGB from $\lbrace 0 . 2 , 0 . 2 , 0 . 2 \rbrace$ to $\{ 0 . 2 , 0 . 1 , \mathrm { \bar { 0 . 3 } } \}$ . Therefore, the intensity of triggers in the green channel, which is visually sensitive to humans, is weakened. The enhanced intensity in the blue channel, which is visually insensitive to humans, leads to ASR enhancement.

Optimization on BppAttack triggers BppAttack reduces the color palette of depth from $m _ { b }$ bits to a smaller color depth ${ \bf \nabla } _ { m _ { p } }$ bits) in all color channels. The trigger $f _ { t }$ is defined in Eqn.4, where round represents the integer rounding function:

$$
f _ { t } ( x ) = \frac { r o u n d ( \frac { x } { 2 ^ { m _ { b } } - 1 } * ( 2 ^ { m _ { p } } - 1 ) ) } { 2 ^ { m _ { p } } - 1 } * ( 2 ^ { m _ { b } } - 1 ) .
$$

The optimized BppAttack, dubbed MultiBpp, optimizes the original quantization process by exploiting the difference of the human visual system to colors. (1) We replace the color palette $m _ { b } , m _ { p }$ in Eqn.4 by the number of representable colors $\mathbf { N }$ $( N _ { b } = 2 ^ { m _ { b } } - 1 , N _ { p } = 2 ^ { m _ { p } } - 1 )$ to precisely control the strength of the poisonous feature in Eqn.5. (2) We differentiate the poisoning intensity in the three color channels ( ${ \sf z . g . , } N _ { b } ^ { c } , N _ { p } ^ { c } , c \in \{ R , G , B \}$ ) instead of maintaining a uniform intensity.

$$
\tilde { f } _ { t } ^ { c } ( x ) = \frac { r o u n d ( \frac { x ^ { c } } { N _ { b } ^ { c } } * ( N _ { p } ^ { c } ) ) } { N _ { p } ^ { c } } * ( N _ { b } ^ { c } ) .
$$

We also follow the BppAttack by introducing the Floyd-Steinberg dithering to enhance the stealthiness of the MultiBpp triggers, as depicted in Algorithm 3. We devise two corresponding MultiBpp triggers. One involves poisoning exclusively the blue channel (MultiBpp-B), whereas the other implements differential poisoning across all channels (MultiBpp-RGB).

# Algorithm 3 Quantization with Floyd-Steinberg Dithering

Input : Selected Samples to be Poisoned $D _ { s }$ , Diffusion Distribution $[ d _ { 1 } ^ { c } , d _ { 2 } ^ { c } , d _ { 3 } ^ { c } , d _ { 4 } ^ { c } ]$   
Output : Poisoned Samples   
for image $\boldsymbol { x } \in D _ { s }$ do for $c \in \{ R , G , B \}$ do for $i$ from right to left do for $j$ from top to bottom do $\begin{array} { r l } & { \check { r } e s ^ { c } = \tilde { f } _ { t } ^ { \check { c } } ( x ^ { c } [ i ] [ j ] ) - x ^ { c } [ i ] [ j ] } \\ & { x ^ { c } [ i ] [ j ] = x ^ { c } [ i ] [ j ] + r e s ^ { c } } \\ & { x ^ { c } [ i + 1 ] [ j ] = x ^ { c } [ i ] [ j ] + r e s ^ { c } * d _ { 1 } ^ { c } } \\ & { x ^ { c } [ i + 1 ] [ j + 1 ] = x ^ { c } [ i ] [ j ] + r e s ^ { c } * d _ { 2 } ^ { c } } \\ & { x ^ { c } [ i ] [ j + 1 ] = x ^ { c } [ i ] [ j ] + r e s ^ { c } * d _ { 3 } ^ { c } } \\ & { x ^ { c } [ i - 1 ] [ j + 1 ] = x ^ { c } [ i ] [ j ] + r e s ^ { c } * d _ { 4 } ^ { c } } \end{array}$ end for end for end for   
end for

# H.3 Applying our methods to poisoned-label backdoor attacks

In this section, we examine the applicability of these strategies to enhance poisoned-label backdoor attacks. In the poisoned-label scenario, the selection of poisoned samples is conducted across the entire training dataset rather than being confined to the target class. $\{ 0 . 0 5 \% , 0 . 1 \% \}$ of the total samples are poisoned for Badnets. We evaluate our plug-in methods (Res- $x$ ) against the standard version with random selection (dubbed ’Random’).

Table 10: Performance of poison-label attacks in CIFAR-100 with different poisoning rates.   
Effect of Component A in dirty-label attacks : As illustrated in Table 10, there is a $\{ 4 1 . 7 0 \%$ $( 6 9 . 2 5 \% - 2 7 . 5 5 \% )$ , $1 0 . 3 5 \%$ $( 7 3 . 0 1 \% - 6 2 . 6 6 \% ) \}$ decrease compared to the Random upon ASR of the {Badnets, Blend} attacks when optimized by our method with $0 . 0 5 \%$ samples poisoned in CIFAR-10. Therefore, Component A exhibits limited applicability within poison-label attack scenarios.

However, remediation to the dirty label is unnecessary in our paper. We aim to optimize dirty-label attacks to clean-label attacks while preserving high ASR, rendering further optimization in dirty-label scenarios less critical in our paper. The reason will be explored in future work. We also provide an analysis of the phenomenon. Under clean-label settings with airplane as the target label, component A selects images of airplanes that least resemble airplanes based on the forgetting events with its category diversity. According to the phenomenon of models taking shortcuts discussed in another paper, models tend to rely on learning triggers as a shortcut to solve the hard task in the selected images. Therefore, component A gets higher ASRs because generic airplane features exert minimal interference from backdoor features. In contrast, under dirty-label settings, it is more effective to directly use cat images for poisoning instead of selecting airplane images that least resemble airplanes. The model faces the greatest difficulty in classifying cats as airplanes and resorts to backdoor shortcuts, resulting in higher ASRs.

# H.4 The effect of Component A in Tiny-Imagenet

Analysis on Tiny-imagenet We conduct experiments on Tiny-Imagenet, which is a simplified version of Large Scale Visual Recognition Challenge 2016 Russakovsky et al. [2015], with ResNet-18 (He et al. [2016b]). We compare our plug-in methods against the standard version with random selection (dubbed ’vanilla’) and existing sample selection strategies based on current metrics (such as forgetting events, gradient norm, and loss value). Across all these attacks upon Tiny-Imagenet, $5 0 \%$ of the samples from the target class (representing $0 . 2 5 \%$ of the total samples) are poisoned, with the first class designated as the target class. Results can be seen in Tables 11&12.

Table 11: Current methods on Tiny-ImageNet.   
Table 12: Our methods on Tiny-ImageNet.   
Badnets-C with Res-square achieves $3 8 . 9 6 \%$ ASR, which is $6 . 6 7 \%$ higher than the current optimal metric (Forgetting Event). Blended-C with Res-square achieves $4 3 . 9 3 \%$ ASR, which is ${ \bar { 3 } } . 3 4 \%$ higher than Forgetting Event. Furthermore, Badnets-C reaches optimal ASR when adopting the more aggressive Res-square strategy on Tiny-ImageNet instead of the optimal strategy (Res-log) when trained on CIFAR10. This indicates that in the Tiny-Imagenet dataset with more categories (200), Category Diversity should be highlighted when searching for the appropriate combination of Forgetting Event and Category Diversity in Component A. Most clean-label attacks exhibit ineffective performance in large datasets. For Tiny-ImageNet with 200 classes, the clean-label poisoning rate is constrained to be less than 0.005. In that case, each part of the poisoning process must be meticulously designed, thereby highlighting the value of our proposed methods.
