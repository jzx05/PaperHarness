# 3.1 Proposed Framework

## Figure caption (what the figure must convey)

Figure 2: ı˙Finder overview. The proposed pipeline transforms key scene properties such as object detection, lane detection, depth estimation, and ego-state estimation, into structured data, which, combined with peer-generated insights, enables the LLM to perform accurate and interpretable driving scenario analysis.

## Method section

# 3.1 Proposed Framework

ı˙Finder pipeline. Our pipeline is shown in Figure 2. Let a front-view dash-cam video be represented as a sequence of T frames as V = (Id1, Id2, · · · , IdT ), where each frame Idt ∈ RH×W ×3 is the $t$ -th distorted or unrectified image of height $H$ and width $W$ . We define a unified function $\mathcal { F }$ that maps input video $V$ to structured data $\mathcal { D }$ for grounding the LLM.

$$
\mathcal { F } : \underbrace { \mathbb { R } ^ { T \times H \times W \times 3 } } _ { \sim }  \mathcal { D }
$$

| {z }space of all front-view dash-cam videos

Figure 2: ı˙Finder overview. The proposed pipeline transforms key scene properties such as object detection, lane detection, depth estimation, and ego-state estimation, into structured data, which, combined with peer-generated insights, enables the LLM to perform accurate and interpretable driving scenario analysis.

Finally, the structured data $\mathcal { D }$ is passed to an LLM, denoted $\mathcal { F } _ { \mathrm { L L M } }$ , along with a prompt $P _ { \mathrm { L L M } }$ , to generate the final response $\pmb { R }$ to the user’s query. Next, we describe the function $\mathcal { F }$ that aims to extract $_ { D }$ in an LLM-friendly manner. In practice, $\mathcal { F }$ is decomposed into multiple specialized modules: 2D/3D object detection, lane localization, distance estimation, attribute estimation, egostate estimation, and scene understanding. Each of the modules is instantiated with popular pretrained open-source models, requiring no fine-tuning when used within ı˙Finder’s pipeline.

# 3.1.1 Visual Information Extraction

Step 1: Undistorting frames. Front-view dash-cam videos often exhibit distortions due to the characteristics of front-facing cameras [61]. To address this and ensure optimal performance for perception models to follow, ı˙Finder begins by correcting these distortions through the estimation of camera intrinsics $\kappa$ (focal length and principal point), and distortion coefficients, including radial distortion $[ k _ { 1 } , k _ { 2 } , k _ { 3 } ]$ and tangential distortion $[ p _ { 1 } , p _ { 2 } ]$ coefficients. To correct for lens distortion, we compute a mapping function $\mathcal { R }$ that transforms coordinates in the rectified (undistorted) image $\pmb { I }$ to corresponding coordinates in the distorted image $\mathbf { \delta } _ { I _ { d } }$ . The rectified image is obtained by:

$$
I ( x , y ) = I _ { d } ( \mathcal { R } ^ { - 1 } ( x , y ) ) ,
$$

where $\mathcal { R } ^ { - 1 } ( x , y )$ computes the corresponding distorted coordinates for each undistorted pixel location $( x , y )$ using the estimated camera intrinsic matrix and distortion coefficients.

Step 2: Scene understanding. This step captures general environment details, such as weather conditions, road structure, and whether it is daytime or nighttime. We also extract a caption describing the events in the video.

Intuition. High-level scene understanding, including weather, traffic conditions, and time of day, along with video event descriptions, helps the LLM reason about vehicle movements, pedestrian actions, and traffic interactions.

Method. To extract this surrounding environment information $D _ { \mathrm { s c e n e } }$ , we leverage an image-based VLM $\overline { { \mathcal { F } } } _ { \mathrm { I - V L M } }$ to enable a precise and reliable interpretation of the video. Now, image-based VLMs lack the ability to capture the evolution of events over time. To capture temporal dynamics, a V-VLM $\mathcal { F } _ { \mathrm { V . V L M } }$ is used to generate a detailed event description $D _ { \mathrm { v i d e o } }$ .

$$
\mathcal { F } _ { \mathrm { I - V L M } } : ( V , P _ { I } ) \to D _ { \mathrm { s c e n e } } , \mathcal { F } _ { \mathrm { V - V L M } } : ( V , P _ { V } ) \to D _ { \mathrm { v i d e o } }
$$

Step 3: Ego-vehicle state estimation. This step captures the ego-vehicle’s motion (moving/stopped) and turn (left/right/straight) action.

Intuition. Understanding the ego-vehicle’s motion is crucial for reasoning in front-view dash-cam videos where the vehicle’s perspective defines the driving scene. Given that we are using front-view dash-cam videos, estimating the camera pose will directly provide the ego-vehicle’s motion pattern in the input video. However, these numerical pose outputs are not inherently interpretable by an LLM. To bridge this gap, we transform the raw pose data into human-interpretable driving states by estimating the vehicle’s turning behavior and motion status.

Method. We use a camera-pose estimation model ${ \mathcal { F } } _ { \mathrm { c a m - p o s e } }$ to map video frames $V$ to a sequence of translation vectors $\{ \pmb { T } _ { t } \} _ { t = 1 } ^ { T }$ , where $\pmb { T } _ { t } = ( X _ { t } , Y _ { t } , Z _ { t } ) \in \mathbb { R } ^ { 3 }$ denotes the camera position at time $t$ . $( A )$ Vehicle turning estimation. With $( X _ { t } , Z _ { t } ) \forall t \in \{ 1 , \cdot \cdot \cdot , T \}$ , we estimate the heading angle of the camera $\Delta \theta _ { i }$ as

$$
\Delta \theta _ { t } = \tan ^ { - 1 } \left( \boldsymbol { Z } _ { t + 1 } - \boldsymbol { Z } _ { t } \Big / \boldsymbol { X } _ { t + 1 } - \boldsymbol { X } _ { t } \right) - \tan ^ { - 1 } \left( \boldsymbol { Z } _ { t } - \boldsymbol { Z } _ { t - 1 } \Big / \boldsymbol { X } _ { t } - \boldsymbol { X } _ { t - 1 } \right) ,
$$

$$
D _ { \mathrm { t u r n } } = \mathrm { \ddot { \Omega } } S t r a i g h t ^ { \mathrm { 9 } } \mathrm { i f } \left| \Delta \theta _ { t } \right| < \tau _ { a } ,
$$

Vehicle motion estimation. We compute the vehicle’s motion over a temporal window $g$ using

$$
s _ { t } = \Vert T _ { t + g } - T _ { t } \Vert _ { / g } , \quad \forall t \in \{ 1 , \cdots , T - g \} ,
$$

here $s _ { t }$ denotes the approximate speed at time $t$ , used to classify the vehicle’s motion state as

$$
D _ { \mathrm { m o t i o n } } = \phantom { + } ^ { \ast } S t o p p e d ^ { \ast \ast } \mathrm { i f } s _ { t } < \tau _ { s } ,
$$

where $\tau _ { s }$ represents the speed threshold for detecting a stopped vehicle. By incorporating both turning and motion status, we structure the ego-vehicle state as

$$
\mathcal { F } _ { \mathrm { e g o } } : \{ ( I _ { t } , \mathbf { T } _ { t } ) \} _ { t = 1 } ^ { T } \to ( D _ { \mathrm { m o t i o n } } , D _ { \mathrm { t u r n } } ) .
$$

While video-level cues provide essential global understanding, many critical driving events, such as pedestrian crossings, vehicle interactions, and traffic signal changes, occur at the frame level. To fully comprehend the driving scenario, we extract frame-level information in Step 4-7, ensuring that the model can reason about both long-term motion trends and momentary scene dynamics.

Step 4: 2D Object detection and tracking. This step captures and tracks the objects in the video.

Intuition. To accurately analyze dynamic interactions of objects with the ego-vehicle in a driving scene, it is necessary to not only detect objects in individual frames but also track them over time using a unique identity. Furthermore, this step provides the necessary foundation for identifying attributes of the objects, such as their lane location, distance, and attributes.

Method. For each video frame $\scriptstyle { I _ { t } }$ , we apply a 2D object detection model $\mathcal { F } _ { \mathrm { 2 D - d e t } }$ as $\mathscr { F } _ { 2 \mathrm { D - d e t } } : ( I _ { t } ) \to$ $\overline { { \{ ( b _ { t , i } , c _ { t , i } ) \} _ { i = 1 } ^ { n _ { t } } } }$ . Here, $b _ { t , i } = ( x _ { \operatorname* { m i n } } , y _ { \operatorname* { m i n } } , x _ { \operatorname* { m a x } } , y _ { \operatorname* { m a x } } ) \in \mathbb { R } ^ { 4 }$ is the bounding box and $c _ { t , i }$ is the class label for ith object. $n _ { t }$ is the number of objects detected in frame $t$ . Then, we add a tracker on the detections in order to assign a unique ID $\gamma _ { t , i }$ to each detected object $\boldsymbol { B } _ { t } = ( b _ { t , i } , c _ { t , i } )$ using a multi-object tracking model $\mathcal { F } _ { \mathrm { 2 D - t r a c k } }$ as $\mathcal { F } _ { \mathrm { 2 D - t r a c k } } : ( B _ { t } , K _ { t - 1 } )  K _ { t }$ . Finally, for each video frame $\mathbf { } I _ { t }$ , this step provides

$$
\mathcal { F } _ { \mathrm { 2 D - d e t - t r a c k } } : ( I _ { t } ) \to \{ \gamma _ { t , i } , b _ { t , i } , c _ { t , i } \} _ { i = 1 } ^ { n _ { t } } .
$$

Step 5: Object lane location. This step assigns the lane location of the object in the scene.

Intuition. The ego-vehicle’s driving decisions are influenced by the lane positions of surrounding objects. Therefore, it is crucial that the data structure $\mathcal { D }$ encodes lane information for each detected object, particularly for vehicles and pedestrians. Similar to Step 3, the numerical outputs of lane detection models are not inherently interpretable by an LLM. To bridge this gap, we transform the raw lane marking data into human-interpretable states by estimating the vehicle’s lane location.

Method. Once the objects are detected from Step 4, we perform the lane assignment as follows. We use a lane detection model $\mathcal { F } _ { \mathrm { l a n e } } ( I _ { t } ) : ( I _ { t } ) \to \{ l _ { t , j } \} _ { j = 1 } ^ { m _ { t } }$ . Here, d lane $\mathcal { F } _ { \mathrm { l a n e } }$ $l _ { t , j }$ and first obtain the predicted lane markings in each frame represents the set of rkings. Next, we divi $j$ -th lane markie the road into dinates, and number of l $\mathbf { } I _ { t }$ $m _ { t }$ as $m _ { t } + 1$ sections formed by the lane markings. Each lane section is now defined as

$$
s _ { t , k } = \{ ( x , y ) \mid x _ { l _ { t , j } } \leq x \leq x _ { l _ { t , j + 1 } } , y = [ y _ { \operatorname* { m a x } , L _ { t } } , H ] \} ,
$$

where $x _ { l _ { t , k } }$ is the $x$ -coordinate of the $k$ -th lane marking, $y _ { \mathrm { m a x } , L _ { t } } = \operatorname* { m i n } _ { j } y _ { l _ { t , j } }$ is the highest point of all lane markings (assuming image coordinates have the origin at the top-left).

Figure 3: Lane location estimation. Detected objects are assigned a lane by mapping the bottom midpoint of the corresponding bounding box (bottom middle point of image for ego) to sections identified by the lane detection model.

Figure 4: Distance estimation. Each object’s distance is determined by averaging the depth values within its segmented region.

(A) Object lane estimation. For each ith object in frame $t$ , we compute the midpoint $p _ { t , i }$ of its bounding box bottom edge as $p _ { t , i } = ( x _ { \mathrm { m i n } } + x _ { \mathrm { m a x } } / 2 , y _ { \mathrm { m a x } } )$ . Then, its lane $\lambda _ { t , i }$ is estimated as

$$
\lambda _ { t , i } = k \quad \mathrm { s u c h t h a t } \quad p _ { t , i } \in s _ { t , k } .
$$

We estimate the ego-vehicle’s lane $\lambda _ { t , \mathrm { e g o } }$ using the bottom-center pixel $p _ { t , \mathrm { e g o } } ~ = ~ ( W / 2 , H )$ as a reference. The resulting lane data is then added to $\mathcal { D }$ for each frame.

$$
\mathcal { F } _ { \mathrm { l a n e } } : ( I _ { t } , \boldsymbol { K } _ { t } )  ( \{ \lambda _ { t , i } \} _ { i = 1 } ^ { n _ { t } } , \lambda _ { t , e g o } ) .
$$

Step 6: Object distance estimation. This step estimates the distance of the objects in the scene w.r.t. the ego-vehicle from the video.

Intuition. Distance-awareness of each object will allow the LLM to analyze collisions, ego-vehicle navigation, and object interaction.

Method. Given an input frame $\scriptstyle { I _ { t } }$ , a depth estimation model $\mathcal { F } _ { \mathrm { d e p t h } }$ predicts a metric depth map $\overline { { \mathcal { F } _ { \mathrm { d e p t h } } : } } \left( I _ { t } \right) \to D _ { t }$ where, $\pmb { D } _ { t } \in \mathbb { R } ^ { H \times W }$ is the estimated depth map for frame $t$ . For ith object’s bounding box $b _ { t , i } = ( x _ { \operatorname* { m i n } } , y _ { \operatorname* { m i n } } , x _ { \operatorname* { m a x } } , y _ { \operatorname* { m a x } } )$ , the cropped depth region corresponding to the object is $D _ { t , i } = D _ { t } [ x _ { \operatorname* { m i n } } : x _ { \operatorname* { m a x } } , y _ { \operatorname* { m i n } } : y _ { \operatorname* { m a x } } ]$ . Next, to make the region of the object more precise and eliminate any background pixel, a segmentation model $\mathcal { F } _ { \mathrm { s e g } }$ predicts a binary mask $M _ { t , i }$ for the object within $b _ { t , i }$ . The final distance $d _ { t , i }$ of the object from the ego-vehicle is computed as the mean distance of the masked region. $d _ { t , i } = \operatorname * { m e a n } ( D _ { t , i } \odot M _ { t , i } )$ , where $\odot$ denotes the element-wise multiplication. Finally, the distance information per object per frame is added to $\mathcal { D }$ as follows.

$$
\mathcal { F } _ { \mathrm { d i s t } } : ( I _ { t } , K _ { t } )  \{ d _ { t , i } \} _ { i = 1 } ^ { n _ { t } } .
$$

A qualitative illustration of Step 5 and Step ${ \bf 6 }$ is shown in Figure 3 and Figure 4, respectively.

Step 7: Object attributes. This step generates object attributes like color to help the LLM distinguish the objects in an interpretable manner.

Intuition. Object attributes enhance perception with human-like reasoning, useful for scene interpretation and understanding high-level decision-making.

Method. With $b _ { t , i } = ( x _ { \operatorname* { m i n } } , y _ { \operatorname* { m i n } } , x _ { \operatorname* { m a x } } , y _ { \operatorname* { m a x } } )$ , we use $\mathcal { F } _ { \mathrm { I - V L M } }$ to extract object attributes e.g., color of vehicles, traffic light color, etc. using prompt $P _ { d }$ . See Supplementary Material for details on $P _ { d }$ .

$$
\mathcal { F } _ { \mathrm { I - V L M } } : ( I _ { t } [ x _ { \operatorname* { m i n } } : x _ { \operatorname* { m a x } } , y _ { \operatorname* { m i n } } : y _ { \operatorname* { m a x } } ] , P _ { d } ) \to \{ A _ { t , i } \} _ { i = 1 } ^ { n _ { t } }
$$

Step 8: 3D detection for object orientation. This step captures the object orientation from the 3D information of objects in the scene w.r.t. the ego-vehicle.

Intuition. From Step 4-8, all extracted information was from a 2D perspective. However, a critical aspect of the objects missing is their orientation as per the ego-vehicle’s view.

Method. Using a 3D detection model $\mathcal { F } _ { \mathrm { 3 D - d e t } }$ , we predict $p _ { t }$ 3D bounding boxes and extract the yaw $\overline { { \theta _ { t , i } \in \left[ - \pi , \pi \right] } }$ for each object. as $\mathcal { F } _ { \mathrm { 3 D - d e t } } : ( I _ { t } ) \to \{ \theta _ { t , i } \} _ { i = 1 } ^ { p _ { t } }$ . Next, we project each 3D bounding box into 2D image space using the camera intrinsic matrix $\kappa$ from Step 1. We then apply the Hungarian algorithm [62] to match projected boxes with detected objects and transfer $\theta _ { t , i }$ to the corresponding local object.

# 3.1.2 Proposed Data Structure and Prompt

Incorporating Peer V-VLM Reasoning. While structured visual information provides a strong foundation for precise reasoning, we also incorporate a general-purpose V-VLM as a peer module. The peer V-VLM serves two complementary purposes: $( l )$ it provides an initial, high-level response to the user query based on raw visual input, and (2) it exposes limitations in generic models leading to incorrect explanations. To this end, we query the peer V-VLM using the original video $V$ and extract its response $D _ { \mathrm { p e e r } }$ . This response is treated as a first-pass hypothesis, which is later refined by the LLM using structured evidence $\mathcal { D }$ . By comparing $D _ { \mathrm { p e e r } }$ with structured scene information, our framework encourages the LLM to ground or correct its reasoning based on verifiable cues. We now describe how the structured data $\mathcal { D }$ is used to guide the final reasoning stage.

Hierarchical data structure. $\mathcal { D }$ is designed to organize information in a hierarchical manner, distinguishing between video-level and frame-level details. This structure is particularly intuitive for an LLM because it aligns with how reasoning typically occurs over temporal sequences. Note that the structured representation is provided to the LLM in JSON format.

$$
\begin{array} { r l } { \mathcal { D } = \{ \mathrm { V i d e o \mathrm { - } L e v e l \mathrm { - } I n f o r m a t i o n } ; \quad \{ } & { r e s p o n s e : D _ { \mathrm { p e r } } \} , } \\ { s u r r o u n d i n g - i n f o : D _ { \mathrm { s c e n v } } , } & { \mathrm { F r a m e \mathrm { - } L e v e l \mathrm { - } I n f o r m a t i o n } ; \quad \mathrm { ( } } \\ { e g o \mathrm { - } c a r \mathrm { - } i n f o r m a t i o n : D _ { \mathrm { m o i s o n } } , D _ { \mathrm { u m } } , } & { f r a m e \mathrm { - } i n d e x : t , d e t e c t e d \mathrm { - } o b j e c t s : } \\ { d e s c r i p t i o n : D _ { \mathrm { v i d e o } } , } & { \left\{ \gamma _ { t , i } , b _ { t , i } , c _ { t , i } , d _ { t , i } , A _ { t , i } , \theta _ { t , i } , \lambda _ { t , i } , \lambda _ { t , i } , \lambda _ { t , \mathrm { e g o } } \right\} _ { i = 1 } ^ { n _ { t } } . } \end{array}
$$

Three-block prompt. The prompt $P _ { \mathrm { L L M } }$ is designed as a three-block structure to optimize the model’s grounded reasoning. The first component, Key Explanation, provides a precise and explicit interpretation of the scene representation $\mathcal { D }$ , reducing ambiguity in the model’s input. Prior work shows that LLMs benefit from well-disambiguated inputs when handling symbolic data [63, 64]. The second component, Step Instructions, decomposes the reasoning task into explicit sub-goals. This design is motivated by findings in cognitive science and neural model alignment, where stepby-step prompting improves reasoning accuracy and consistency [65, 66]. The third component, Peer Instruction, informs the model that peer-generated answers may be unreliable and explicitly encourages independent reasoning. Together, these three components operationalize input grounding, procedural reasoning, and epistemic caution—three necessary conditions for robust and generalizable performance in tasks involving multi-step inference from structured dynamic scenes. Our prompt has been provided in the Supplementary Material.

Note on efficiency. While ı˙Finder involves multiple pretrained modules, each step is executed independently and requires no retraining or gradient updates. Inference is parallelizable across modules. Our focus is not on real-time deployment, but on enabling interpretable, post-hoc analysis pipelines—where accuracy is the primary objective.
