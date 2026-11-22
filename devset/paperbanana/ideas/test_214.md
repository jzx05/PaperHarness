# 4 SAVVY

## Figure caption (what the figure must convey)

Figure 3: SAVVY consists of two stages: Given a query and video with spatial audio, stage 1 extracts Egocentric Spatial Tracks with (a) “Snapshot” Descriptors via AV-LLMs, (b) Text-Guided Snapshot Segmentation, and (c) Spatial Audio Cues. Stage 2 constructs a dynamic Global Map by converting egocentric tracks to global coordinates, clustering static objects, and smoothing dynamic trajectories.

## Method section

# SAVVY: Spatial Awareness via Audio-Visual LLMs through Seeing and Hearing

Mingfei Chen ∗† Zijun Cui ∗† Xiulong Liu ∗†

Jinlin Xiang † Yang Zheng † Jingyuan Li † Eli Shlizerman ‡†§

# Abstract

3D spatial reasoning in dynamic, audio-visual environments is a cornerstone of human cognition yet remains largely unexplored by existing Audio-Visual Large Language Models (AV-LLMs) and benchmarks, which predominantly focus on static or 2D scenes. We introduce SAVVY-Bench, the first benchmark for 3D spatial reasoning in dynamic scenes with synchronized spatial audio. SAVVY-Bench is comprised of thousands of carefully curated question–answer pairs probing both directional and distance relationships involving static and moving objects, and requires fine-grained temporal grounding, consistent 3D localization, and multimodal annotation. To tackle this challenge, we propose SAVVY, a novel trainingfree reasoning pipeline that consists of two stages: (i) Egocentric Spatial Tracks Estimation, which leverages AV-LLMs as well as other audio-visual methods to track the trajectories of key objects related to the query using both visual and spatial audio cues, and (ii) Dynamic Global Map Construction, which aggregates multimodal queried object trajectories and converts them into a unified global dynamic map. Using the constructed map, a final QA answer is obtained through a coordinate transformation that aligns the global map with the queried viewpoint. Empirical evaluation demonstrates that SAVVY substantially enhances performance of stateof-the-art AV-LLMs, setting a new standard and stage for approaching dynamic 3D spatial reasoning in AV-LLMs.

# Allocentric QA

"This is (from) a Phoenix local artist."   
Egocentric QA   
Q: Imagine you are the camera wearer, when the speech topic "identifying the artist as phoenix local" comes up, relative to where you are facing, where is the other person: front-left, front-right, back-left, or back-right?   
Figure 1: 3D spatial reasoning in dynamic audio-visual environments. The task requires fine-grained 3D question answering across egocentric and allocentric frames in dynamic scenes.

A: back-right.

Q: Imagine you are a robot standing by the china cabinet and facing the TV, when the speech topic: "identifying the artist as phoenix local" ptxcomes up, relative to where you are facing, where is the speaker: left, right, or back?

A: right.

# 3 SAVVY-Bench

# 3.1 Overview

SAVVY-Bench is the first benchmark for evaluation of 3D spatial reasoning of AV-LLMs in dynamic, multi-room scenes. It builds on a manually selected subset of the Aria Everyday Activities

Figure 2: Benchmark Statistics. (a) Task distribution by type. (b) Angle distribution of egocentric queries over $3 6 0 ^ { \circ }$ . (c) Distribution of egocentric query distances. (d) Video duration distribution.

Dataset(AEA), Meta Reality Labs-R [60], which includes over 600 sound events across 58 daily-life scenarios. Each scenario provides the synchronized visual input and the spatial audio captured by 7-microphone array on Aria glasses. SAVVY-Bench poses queries spatial relations among moving and static entities in 3D space.

Task Taxonomy. SAVVY-Bench defines 4 spatial-relational QA tasks across two reference frames: egocentric (camera-centered) and allocentric (object-centered) (examples shown in Figure 1). Each question is anchored to a sound event and requires reasoning regarding the relative direction and the absolute distance between a sounding object and a reference point. In egocentric tasks, the reference is the camera wearer; In allocentric tasks, it is a hypothetical robot positioned net to a single static object and faces another object. Directional reasoning is posed as a multiple-choice question, offering 3 options (left, right, back) for simpler layouts and 4 options (front-left, front-right, back-left, back-right) for more complex ones. Distance reasoning requires to provide a numeric estimate of the distance in meters.

Statistics. Figure 2(a) shows the distribution of QA tasks: Egocentric Direction $( 3 0 . 4 \% )$ , Egocentric Distance $( 1 1 . 6 \% )$ , Allocentric Distance $( 1 8 . 4 \% )$ , and Allocentric Direction $( 3 9 . 6 \% )$ . Relative direction questions cover the full $3 6 0 ^ { \circ }$ azimuth (Figure 2(b)), including the challenging cases that involve rear angles $( 9 0 - 2 7 0 ^ { \circ } )$ )in Egocentric QA, where the target sounding object is not within the camera view. Distance values range from $< 0 . 5$ to 9 meters (Figure 2(c)). Video durations span from 30 to 300s (Figure 2(d)).

# 3.2 Benchmark Construction

We develop a systematic data pipeline to generate high-quality question–answer pairs for SAVVYBench. The pipeline includes four stages: Data Preprocessing, Annotation, QA Synthesis, and Quality Review. In Data Preprocessing, fisheye videos from the AEA dataset are undistorted to a rectilinear format for compatibility with AV-LLM inputs. Multiview videos are temporally aligned into a unified timeline, and audio is extracted into seven-channel wav file. In Annotation, we utilize proprietary AV-LLMs [41] to extract word-level transcriptions, speech topics, and sound events. Object locations are detected in 3D using EFM3D [61] and manually refined in a point-cloud interface. Human trajectories are extracted from aligned camera data, recovering both the location and the orientation for all speakers. All annotations are manually calibrated to align spatial and event data. In QA Synthesis, structured QA pairs are generated using templates applied to the annotated metadata. The Quality Review stage involves human verification to ensure that each QA pair is clear, grounded, and unambiguous. Further details are provided in Supplementary Materials.

# 4 SAVVY

# 4.1 Formulation and Overview

Given a video with $N _ { C }$ spatial audio channels and a natural language question $\mathcal { Q }$ , the goal is to predict the relative direction or absolute distance of a dynamic target object (i.e., a sounding object) during an audio event. Each question is framed from either an egocentric (camera-centered) or allocentric (object-centered) perspective (Section 3.1). To bridge multimodal input and spatial reasoning, we introduce SAVVY, a training-free plugin pipeline that augments AV-LLMs by extracting structured spatial information from visual, audio, and language inputs in two stages (Figure 3):

Figure 3: SAVVY consists of two stages: Given a query and video with spatial audio, stage 1 extracts Egocentric Spatial Tracks with (a) “Snapshot” Descriptors via AV-LLMs, (b) Text-Guided Snapshot Segmentation, and (c) Spatial Audio Cues. Stage 2 constructs a dynamic Global Map by converting egocentric tracks to global coordinates, clustering static objects, and smoothing dynamic trajectories.

Stage 1: Egocentric Spatial Track Construction. We estimate a per-frame egocentric trajectory for each object referenced by $\mathcal { Q }$ , using cues from vision, language, and spatial audio. Each trajectory is defined as $\{ ( t , \theta , r ) \}$ , where $t$ is the timestamp, $\theta \in [ - 1 8 0 ^ { \circ } , 1 8 0 ^ { \circ } ]$ is the azimuth $0 ^ { \circ }$ front, $- 9 0 ^ { \circ }$ left, $9 0 ^ { \circ }$ right), and $r$ is the distance in meters from the camera location.

Stage 2: Dynamic Global Map Construction. Egocentric tracks are projected onto a 2D $x y$ -plane using the SLAM-derived [62] camera trajectory $\begin{array} { r } { \mathbf { L } ( t ) \in \mathbb { R } ^ { 2 } \colon \mathbf { p } ( t ) = \mathbf { L } ( t ) + \left[ \mathbf { \mathcal { r } } \mathbf { \cdot } \mathbf { \mathrm { c o s } } ( \theta ) \right] , } \end{array}$

The target forms a global trajectory $\{ \mathbf { p } _ { \mathrm { s o u n d } } ( t ) \mid t \in \mathcal { T } _ { q } \}$ , while the reference and facing objects are treated as static, with global positions $\mathbf { p } _ { \mathrm { r e f } }$ and $\mathbf { p } _ { \mathrm { f a c e } }$ computed by averaging their tracks. These define the dynamic global map: $\mathcal { M } _ { q } = \{ \mathbf { p } _ { \mathrm { s o u n d } } ( t ) ~ | ~ t \in \mathcal { T } _ { q } \} \cup \{ \mathbf { p } _ { \mathrm { r e f } } , \mathbf { p } _ { \mathrm { f a c e } } \}$ . To answer $\mathcal { Q }$ , SAVVY uses $\mathcal { M } _ { q }$ to compute the direction and the distance of the target relative to the camera (egocentric) or in an object-centered frame.

# 4.2 Stage 1: Egocentric Spatial Tracks Estimation

We estimate egocentric spatial tracks with three components (Figure 3(a), (b) and (c)):

Snapshot Descriptor. Given $\mathcal { Q }$ and video, we prompt AV-LLM once to generate structured snapshot description. The model first determines the relevant time span $\mathcal { T } _ { q }$ (temporal grounding) corresponding to the query-referenced event, as well as whether the question is framed egocentrically or allocentrically. It then identifies up to three object roles: the target object (sound source), the reference object (anchor for allocentric frame), and the facing object (defines orientation). Out of the three roles, egocentric queries require the target object only, while allocentric queries require all three to define a third-party coordinate frame. Each object is represented by a descriptive textual phrase and an egocentric trajectory, given as a sequence of $( t , \theta , r )$ tuples—timestamp, direction, and distance (Figure 3(a)).

Text-Guided Snapshot Segmentation. Snapshot descriptors provide sparse spatial cues and often omit intermediate frames, resulting in incomplete trajectories — particularly for dynamic objects or static objects that are visible briefly. To address this, we use visual foundation models to recover missing egocentric trajectory segments (Figure 3(b)). We uniformly sample $N$ frames from the video and use the textual descriptions generated by the Snapshot Descriptor module as queries for text-guided segmentation. For each sampled frame, we segment the target, reference, or facing object using foundation models such as CLIPSeg [63] and SAM2 [64], following prior work [2]. From each object mask, we compute the centroid relative to the image center to estimate the azimuth angle $\theta$ with respect to the camera orientation. In parallel, we apply a monocular metric depth estimator [65] to predict the object distance $r$ . This yields an egocentric trajectory of up to $N$ points per object.

Spatial Audio Cues. Spatial audio provides spatial cues that complement visual input for robust tracking. We estimate both the direction and the distance of sound sources using multi-channel audio recorded by wearable microphone arrays. The method supports training-free, geometry-aware tracking in complex acoustic environments. Specifically, to estimate direction-of-arrival (DoA), we adopt the SRP-PHAT algorithm [66]. Let $M$ microphones at positions $\mathbf p _ { m } = ( x _ { m } , y _ { m } , z _ { m } ) ^ { \top }$ record audio sampled at $f _ { s } \ \mathrm { H z } ,$ , we compute time-domain cross-correlation $R _ { m n }$ for each microphone pair $( m , n )$ . For each candidate azimuth $\phi$ with unit direction vector $\mathbf { u } ( \phi ) = [ \cos \phi , \sin \phi , 0 ] ^ { \top }$ , the interchannel delay $\begin{array} { r } { \tau _ { m n } ( \phi ) = \frac { ( \mathbf { p } _ { m } - \mathbf { p } _ { n } ) ^ { \top } \mathbf { u } ( \phi ) } { c } } \end{array}$ is quantized into an integer lag $; \ell _ { m n } ( \phi ) = \mathrm { r o u n d } ( \tau _ { m n } ( \phi ) f _ { s } )$ DoA is estimated by maximizing the steered response power: $\hat { \phi } = \arg \operatorname* { m a x } _ { \phi } P ( \phi )$ , where $P ( \phi ) =$ PM−1m=1 PMn=m+1 Rmn [ℓmn(ϕ)].

To estimate distance, we adopt the coherent-to-diffuse ratio (CDR) approach [67]. We compute CDR at each time frame and use distance estimates from the visual-guided modules (Snapshot Descriptor and text-guided snapshot segmentation) to exploit the acoustic property that $D _ { t } ^ { 2 } \cdot \mathrm { { C D R } } _ { t }$ remains approximately constant in a given environment. We estimate this constant $K$ by computing $D _ { t } ^ { 2 } \cdot \mathrm { C D R } _ { t } ^ { }$ per frame $t$ , applying DBSCAN [68] to filter outliers, and minimizing the squared error over remaining frames: $\begin{array} { r } { \hat { d } _ { t } = \sqrt { \frac { K } { \mathrm { C D R } _ { t } } } } \end{array}$ , where $\begin{array} { r } { K = \arg \operatorname* { m i n } _ { K } \sum _ { t } \Big ( D _ { t } ^ { 2 } \cdot \widehat { \mathrm { C D R } _ { t } } - K \Big ) ^ { \widehat { 2 } } . } \end{array}$

To reduce interference from the camera wearer’s voice or front-facing background noise, we discard detections within a narrow $[ - 5 ^ { \circ } , 5 ^ { \circ } ]$ range around the forward axis. This filtering improves reliability in egocentric direction estimation. Together, these estimates of the direction and the distance yield per-frame egocentric trajectories and serve as spatial audio cues.

# 4.3 Stage 2: Dynamic Global Map Construction

For reasoning of spatial relationships, SAVVY aggregates the three egocentric trajectories from Stage 1 into a unified global map. Each per-frame track is transformed to global coordinates, resulting in a 2D spatial map representation suitable for downstream spatial reasoning.

The track aggregation process is illustrated in Figure 3(c). For static objects (e.g., reference or facing), globalized positions are clustered using DBSCAN to suppress outliers, and the centroid of the dominant cluster is used as the final location. For dynamic target objects, a time-varying trajectory $\mathbf { p } ( t )$ is constructed by filtering temporally aligned outputs from the three egocentric tracks in Stage 1 and mapping them to global coordinates. A Kalman filter [69] is applied to interpolate and smooth $\mathbf { p } ( t )$ , producing a continuous and robust path.

The final map $\mathcal { M } _ { q }$ contains a continuous trajectory for the target object and static positions for the reference and facing objects. SAVVY then resolves the target’s location based on the predicted query type from the Snapshot Descriptor: either egocentric (relative to the camera) or allocentric. In the allocentric case, the reference-to-facing vector is aligned with the positive $y$ -axis, and the map is rotated accordingly before computing the target’s relative position.

# D SAVVY-Bench Evaluation Details

# D.1 Open-Source AV-LLMs

All experiments are run in inference mode without model training. For open-source AV-LLMs at around 7B scale, we use a single A100 GPU (40GB). For 13B scale AV-LLM, we use a single 80GB VRAM A100 GPU. Evaluation follows the LMMs-Eval module [71]. We use greedy decoding with temperature set to 0, and both top-p and top-k set to 1. Following [71], we sample 32 video frames uniformly across the entire video duration. For audio, we average multiple channels to produce a compressed monaural input, with a sampling rate of 16kHz.

The input for the models is formatted as [Video Frames], [Audio Content] and [Prompt]

Prompt details:

# Relative Direction Questions - simple

# [Question]

Options: A: left B: right C: back.   
Answer in single letter or numeric format.

# Relative Direction Questions - hard

[Question] Options: A: front-left B: front-right C: back-left D: back-right. Answer in single letter or numeric format.

# Relative Distance Questions

# [Question]

Answer in single letter or numeric format.

# D.2 Proprietary Models

For Gemini-2.5-flash and Gemini-2.5-pro, we use Google Cloud Platform’s API. We upload and feed the full video with audio to the model, following API guidelines.

Prompt details:

# Prompt: Proprietary Models on SAVVY-Bench

Given the Video: [Video Frames], Question: [Question], Options: [Options]

# [Prompt]

Answer the question.

# [Format Instructions]

1. Your output must be a single, valid JSON object conforming to the schema defined below.   
2. Do NOT output any thinking steps or reasoning steps.

# [JSON Schema]

"prediction": "Your final answer (A, B, C, or A, B, C, D, or numeric value). If you can’t decide, please output a JSON with the "prediction" key’s value being null."

# D.3 Human Evaluation Guidelines

Figure 9: Direction quadrant guide for human evaluation. Egocentric directions are relative to the camera wearer’s facing direction, while allocentric directions use a fixed world frame.

Evaluation Setup. We recruited six independent evaluators to participate in the human evaluation. The question set was shuffled and evenly divided among the evaluators. Each evaluator was allowed to pause, replay, or scrub through the video clip as many times as needed before submitting their answer. For direction-based tasks, evaluators followed the quadrant chart shown in Figure 9. For distance-based tasks, the correct response corresponds to the Euclidean distance between the two referenced points projected onto the horizontal plane.

Evaluation Rules. Evaluators followed four key rules:

1. Perspective: Identify whether the question requires egocentric or allocentric reasoning, and apply the appropriate frame of reference.   
2. Exactness: Select the most accurate answer supported by visual and audio evidence, avoiding reliance on commonsense inference.   
3. Consistency: Use the labels and answer formats provided (e.g., A, B, C or numerical values in the specified format).   
4. Independence: Do not use any external tools such as object trackers or scene maps; rely solely on the provided video clip.

Ethical Statement. Participation was voluntary, involved no known physical or psychological risks, and did not collect any personal data beyond the evaluators’ responses.

# E Input Data Details

# E.1 Visual Input Settings

Original fisheye videos from the Aria-Everyday Activities (AEA) dataset [60] were undistorted to a standard rectilinear format for compatibility with common AV-LLM inputs. We also manually aligned the two camera-wearer videos for each conversation, creating a unified timeline to facilitate consistent speech sentence segmentation and speech topic generation. For all open-source AV-LLMs, we evaluated using 32 sampled video frames via uniform sampling.

# E.2 Microphone Configuration

We detail the microphone geometric configuration used in the AEA dataset. The data is collected using Meta’s Aria Glasses, which are equipped with a 7-channel $4 8 \mathrm { k H z }$ microphone array distributed around the frame. Specifically, five microphones are positioned along the front frame, and two are mounted near the rear temple arms. This configuration enables rich spatial audio capture from both forward- and backward-facing directions.

The specific microphone locations (in meters, relative to the center of the glasses) are as follows:

• Mic 0: right-front-bottom corner (0.05, −0.04, 0.00) • Mic 1: centered at the bridge of the nose (−0.005, 0.00, 0.00) • Mic 2: left-front-bottom corner $( - 0 . 0 5 , \ - 0 . 0 4 , \ 0 . 0 0 )$ • Mic 3: far-left-up along the front frame (−0.07, 0.00, 0.00) • Mic 4: far-right-up along the front frame (0.07, 0.00, 0.00) • Mic 5: rear left leg (−0.07, 0.00, −0.10) • Mic 6: rear right leg (0.07, 0.00, −0.10)

A visualization of this microphone configuration is available on the Project Aria Hardware Specifications GitHub page.

# E.3 Camera Trajectory

SAVVY uses 6DoF camera trajectories at 1kHz. These trajectories approximate the continuous motion of the egocentric observer and are computed using the foundational visual-inertial odometry (VIO) and simultaneous localization and mapping (SLAM) systems onboard the Project Aria device. In our work, we use the calibrated closed-loop trajectories, represented by 3D position and orientation in quaternion form.

# F SAVVY Details

# F.1 Snapshot Descriptor

As described in the main paper, the Snapshot Descriptor aims to: (1) identify the start and end times of the event; (2) determine whether the question requires an egocentric or allocentric view; (3) identify the target sounding object, reference object, and facing object, along with their text descriptions; and (4) track the egocentric direction and distance of each object at key frames.

To distinguish between views:

• Egocentric view refers to the camera wearer’s perspective. In this case, the reference object is the camera, and no facing object is needed. Since the camera trajectory is known, only the target sounding object needs to be identified and tracked.

# [Task]

Analyze the given video based on the question: "question". The total video length is duration seconds. Identify the Sounding Object (source of sound). Identify the start_time and end_time of the event mentioned in the question. Determine the mode:

• If I’m in the camera wearer’s view (egocentric), set mode to egocentric. • If I’m in a different perspective rather than the camera’s view (allocentric), set mode to allocentric.

#

Return a single JSON object with the following structure:

"start_time": //start time of the event asked in the question "end_time": //end time "mode": egocentric/allocentric, "sounding_object": { "description": "A detailed description of the sounding object ( source of sound). Include physical characteristics like type, color, material, and approximate size/shape.", "is_static": true/false // True if the object is generally nonmoving, false if it typically moves location }, "stand_by_object": { "object_name": "Name", //set to camera if requires_allocentric is false "description": "Description" }, "facing_direction": { "object_name": "Name", "description": "Description" } }

• Allocentric view requires a perspective other than the camera’s. A new coordinate frame is built using the reference object (as the origin) and the facing object (defining the positive y-axis from the reference). In this case, all three objects must be identified and accurately tracked.

Open-source AV-LLMs, typically at the 7B or 13B scale, often struggle to track all objects through prompt guidance. Therefore, we request these AV-LLMs to perform only the first three objectives: identifying the event time span, determining the view mode, and generating accurate object descriptions in correct object categories (target sounding / reference / facing object). For all models, we use greedy decoding with temperature set to 0, and both top-p and top-k set to 1.

Detailed prompts used for both open-source AV-LLMs and proprietary models to generate Snapshot Descriptor are provided in Figure 10 and 11 respectively.

# F.2 Text-Guided Snapshot Segmentation

We uniformly sample 128 frames from each video. For each object, we use its descriptive phrase, extracted from the Snapshot Descriptor, as input to ClipSeg [63] to generate a segmentation mask. Within the segmented region, we sample 10 keypoints and compute the average ClipSeg confidence. A detection is considered valid if the average score exceeds a threshold: 0.5 for dynamic sounding objects and 0.6 for reference and facing objects. We then use the selected keypoints and object descriptions to prompt the SAM model [64], obtaining refined segmentation masks.

# Prompt: Proprietary Models

# [Task]

Analyze the video at uploaded_obj based on the question: question

Identify the Sounding Object, the Reference Object, and the Facing Object (stand by the Reference Object and face the Facing Object).

Identify the start_time and end_time of the event mentioned in the question.

Determine the mode:

• If I am in the camera’s view (egocentric), set mode to egocentric. • If I am in a different perspective rather than the camera’s view (allocentric), set mode to allocentric.

Perform audio-visual tracking for these objects throughout the entire duration of the video.

# [Tracking Data]

• For each object, provide its estimated position over time.   
• Record positions at key moments across the full video timeline when the object is clearly visible in the frame.   
• Estimate distance in meters from the camera to the object center.   
• Estimate direction in degrees $- 9 0$ left to 90 right, 0 forward) from the camera.

#

Your complete and sole output must be a single JSON object with the following structure:

"event": "Brief description of the event from the question", "start_time": "minutes:seconds", "end_time": "minutes:seconds", "mode": egocentric/allocentric, "sounding_object": { "description": "A detailed description of the sounding object. Include physical characteristics like type, color, material, and approximate size/shape.", "is_static": true/false, // Set to true if the object is generally non-moving (like furniture, walls) and false if it typically moves location (like a person, animal, vehicle). "key_frames": { //\*entire video\* key visible frames "minutes:seconds": {"distance": "meters", "direction": "degrees "} } }, "reference_object": { // Stand by Reference Object or camera "object_name": "Name", "description": "Description", "key_frames": { //\*entire video\* key visible frames "minutes:seconds": {"distance": "meters", "direction": "degrees "} }, "facing_object": { // Facing the facing_object, empty for camera "object_name": "Name", "description": "Description", "key_frames": { // \*entire video\* key visible frames "minutes:seconds": {"distance": "meters", "direction": "degrees "} } } }

To evaluate the robustness of SAVVY with the text-guided segmentation module $\left( S e g \right)$ , we conduct ablation studies on the ClipSeg confidence threshold $( S e g t h r )$ and the number of sampled frames (N_frame). We report sounding object localization accuracy $( l o c \_ a c c )$ and QA accuracy on both egocentric and allocentric tasks from SAVVY-Bench. See the Experiments section of the main paper for detailed metric definitions.

For Seg thr, we test values 0.3, 0.5, 0.7, and 0.9, using the average ClipSeg score across keypoints, with all valid detections required to have at least one keypoint above 0.5. Results in Table 7 show stable performance across thresholds 0.3 to 0.7, with less than $3 \%$ variation. Lowering the threshold increases object recall, which improves sounding object localization accuracy $( l o c \_ a c c )$ , as SAVVY’s egotrack-based outlier filtering and aggregation can effectively leverage the additional recalled samples. For QA tasks, a 0.5 threshold yields the highest overall accuracy, while 0.3 improves distance-related QA but reduces directional accuracy.

For N_frame, we evaluate 8, 16, 32, 64, and 128 frames (Table 8). Higher sampling rates lead to more valid detections from Seg, boosting sounding object loc_acc by $6 . 6 \%$ from 8 to 128 frames and improving egocentric QA accuracy. However, for allocentric QA, segmentation on static objects may introduce noise. As a result, lower frame counts like 32 or even 8 can perform comparably to 128 frames. These findings suggest a hybrid strategy: use Seg for sounding objects and rely more on other egotrack types such as the Snapshot Descriptor for static objects.

Table 7: Ablation results on the average snapshot segmentation confidence threshold (Seg thr). We report sounding object localization accuracy (loc_acc) and accuracy on egocentric and allocentric QA tasks. Lower thresholds generally yield higher sounding object recall, improving localization and distance-related QA accuracy with SAVVY, while moderate thresholds provide balanced performance.   
Table 8: Ablation results on the number of sampled frames (N_frame) used in text-guided snapshot segmentation. Increasing the number of frames improves sounding object localization and egocentric QA accuracy. However, allocentric QA performance is less sensitive and can degrade at high frame counts due to noise in static object segmentation.

# F.3 Spatial Audio Cues

We process spatial audio signals at 0.25s per segment, with a sampling rate of $4 8 \mathrm { k H z }$ . For each segment, we estimate the direction of arrival (DoA) by evaluating candidate angles over the full azimuthal range from $- 1 8 0 ^ { \circ }$ to $1 8 0 ^ { \circ }$ , sampled at $1 ^ { \circ }$ resolution. For each candidate angle, we apply the Generalized Cross-Correlation with Phase Transform (GCC-PHAT) method on each microphone pair to compute time-difference-of-arrival (TDOA) estimates. The angle $\hat { \phi }$ that maximizes the summed GCC-PHAT responses across all pairs is selected as the most likely direction of the source.

To assess the spatial diffuseness of the sound field for the sound source distance estimation, we compute the Coherent-to-Diffuse Ratio (CDR) from the multi-channel microphone signals. The input to this process includes the raw microphone waveforms, the sampling frequency $f s$ , microphone positions, and the estimated TDOAs for each pair. The analysis is constrained to the $5 0 0 { - } 2 0 0 0 \mathrm { H z }$ frequency band for speech-related audio cues.

We estimate the power spectral densities (PSDs) and cross-spectral densities (CSDs) using Welch’s method, with a segment length of 1536 samples (around $3 2 \mathrm { m s }$ ) and $50 \%$ overlap. We clip negative values to zero and compute the mean CDR over the selected frequency band. The final CDR is averaged across all microphone pairs and serves as a global indicator of the ratio between coherent (direct-path) and diffuse (reverberant) components in the scene.

# F.4 Egocentric Track Aggregation

In the second stage of SAVVY, we aggregate three egocentric object tracks—produced by the Snapshot Descriptor, text-guided snapshot segmentation, and spatial cues—into a unified global map. Each per-frame trajectory is transformed into global coordinates, forming a global spatial map for downstream reasoning. The target object forms a time-varying global trajectory $\{ \mathbf { p } _ { \mathrm { s o u n d } } ( t ) \mid t \in \overline { { \mathcal { T } _ { q } } } \}$ , while reference and facing objects are treated as static, with global positions $\mathbf { p } _ { \mathrm { r e f } }$ and $\mathbf { p } _ { \mathrm { f a c e } }$ computed by averaging their per-frame locations. These together define the dynamic global map:

$$
\mathcal { M } _ { q } = \left\{ \mathbf { p } _ { \mathrm { s o u n d } } ( t ) ~ | ~ t \in \mathcal { T } _ { q } \right\} \cup \left\{ \mathbf { p } _ { \mathrm { r e f } } , \mathbf { p } _ { \mathrm { f a c e } } \right\} .
$$

We describe the aggregation strategies for static and dynamic objects below.

Static objects. Since the Snapshot Descriptor (SD) are better at localizing static objects (reference/- facing) after track aggregation based on our ablation results (see main paper ablations), we prioritize the SD track. If the SD captures the object, we apply DBSCAN clustering (maximum distance of $1 \mathrm { m } )$ on the SD track to determine a stable location. If the SD fails to detect the object, we fall back to the text-guided segmentation-based track (Seg), and apply DBSCAN with the same clustering threshold.

Dynamic sounding object. The Seg method is more accurate for tracking sounding objects (see main paper ablations), so we prioritize its trajectory when aggregating dynamic sound source tracks. We log Seg-tracked positions at each timestamp. For timestamps not covered by Seg, we query the SD track and filter outliers based on spatial consistency with the existing Seg trajectory. The resulting track is then extended by spatially fitting a smooth trajectory and removing outliers through the Seg-tracked points.

We then incorporate spatial audio cues to refine this trajectory. Specifically, we define a frustum-based search region for audio tracks around the target direction and distance, spanning a distance range of $\pm 1$ meter and an angular span of 45 degrees. We sample candidate points at the centers of 10 angular bins and 5 distance bins within this region. If the audio indicates that the object is located behind the camera (i.e., absolute angle $\theta > 9 0 ^ { \circ }$ ), or provides positional information for timestamps not covered by Seg or SD, we refine the track by comparing with audio-based predictions. Inconsistent points are filtered based on spatial agreement with nearby audio-informed estimates, and the trajectory is extended accordingly to produce the final track.

The aggregation process can be summarized as Algorithm 1.

# Discussion: What roles does the global mapping play in SAVVY?

Camera trajectory serves as the bridge between Stage 1 egocentric tracks and the Stage 2 dynamic global map. It can be obtained using real-time SLAM technologies [62, 60] with devices such as AR glasses or robotic sensors. Given camera pose (location and orientation), egocentric direction $\theta$ and distance $r$ can be transformed into global 3D coordinates. This transformation allows tracks from multiple modalities—Snapshot Descriptor $( S D )$ , text-guided snapshot segmentation $\left( S e g \right)$ , and spatial audio cues (Audio)—to be aligned in a shared 3D coordinate system (global mapping). Different modalities may capture object trajectories at different timestamps; by mapping them to a global frame, these partial observations can complement each other. Through outlier filtering and temporal smoothing, we obtain reliable tracks for dynamic objects and stable positions for static ones.

Table 9 compares performance with and without global mapping in terms of sounding object localization accuracy (loc_acc) and egocentric QA accuracy (direction and distance) on SAVVY-Bench. In the w/o Global Mapping setting, we directly take egocentric tracks from SD, Seg, and Audio based on the Snapshot Descriptor’s grounded time span, then vote on direction and take the median angle and

1: Input: $s , \mathcal { D } , A$ (dense segmentation, SD, audio tracks); $o$ (object type); $\mathbf L ( t )$ (camera trajectory); $\mathcal { T } _ { q }$ (query   
time range)   
2: Define: MapToGlobal $( \pmb { \tau } , \mathbf { L } ( t ) ) : = \mathbf { L } ( t ) + \left[ \pmb { r } \cdot \cos ( \theta ) \right]$ , where ${ \boldsymbol { \tau } } = ( t , \theta , r )$   
3: Initialize map $\mathcal { M } _ { q }  \mathcal { O }$   
4: if $o$ is static then   
5: for each $\tau \in \mathcal { D } , s$ do   
6: $\mathbf { p } ( t ) \gets \mathsf { M a p T o G l o b a l } ( \pmb { \tau } , \mathbf { L } ( t ) )$   
7: break   
8: end for   
9: $\bar { \mathbf { p } } $ centroid of clustered $\mathbf { p } ( t )$   
10: $\mathcal { M } _ { q }  \mathcal { M } _ { q } \cup \{ \bar { \mathbf { p } } \}$   
11: else   
12: Initialize trajectory $\mathbf { p } ( t )  \emptyset$   
13: for each $t \in \mathcal { T } _ { q }$ do   
14: for each $\tau$ in $\{ \mathcal { S } , \mathcal { D } , \mathcal { A } \}$ if $t \in \tau$ do   
15: Filter outliers near $\bar { \mathbf { p } } ( t ^ { \prime } )$   
16: $\mathbf { p } ( t ) \gets \mathsf { M a p T o G l o b a l } ( \pmb { \tau } , \mathbf { L } ( t ) )$   
17: end for   
18: end for   
19: Interpolate and smooth $\mathbf { p } ( t )$ over $\mathcal { T } _ { q }$   
20: $\mathcal { M } _ { q } \^ { \mathrm { ~ ~ } } \mathcal { N } _ { } ^ { \mathrm { ~ ~ } } \cup \{ \mathbf { p } ( t ) \}$   
21: end if   
22: return $\mathcal { M } _ { q }$

distance at the queried time. Global mapping improves single-modality performance, especially for dense tracks like Seg and Audio, which see localization accuracy $( l o c \_ a c c )$ gains of about $10 \%$ . SD, being sparse, is less sensitive to global mapping and may perform better without it. For combined modalities, global mapping not only supports self-correction within each modality but also enables cross-modality completion, yielding even greater improvements—up to $1 1 . 5 \%$ on egocentric distance accuracy and loc_acc. Full SAVVY with all three tracks shows the strongest gains: $+ 1 1 . 9 \%$ in loc_acc, $+ 1 4 . 3 \%$ in egocentric distance accuracy, and $+ 4 . 1 \%$ in direction estimation.

Table 9: Ablation study on the impact of global mapping. We evaluate combinations of egocentric track modalities—Snapshot Descriptor $( S D )$ , Spatial Audio (Audio), and Segmentation $\left( S e g \right)$ —with and without global coordinate transformation. Metrics include sounding object localization accuracy $( l o c \_ a c c )$ and egocentric QA accuracy on SAVVY-Bench (direction and distance). Global mapping consistently enhances performance, particularly when aggregating dense tracks (Seg and Audio) and integrating multiple modalities.

# G Efficiency Analysis

We report average latency and peak GPU memory for each stage over 200 test samples on a single NVIDIA A100. 1) SLAM: real-time on Aria glasses. 2) $\pmb { S D }$ : one AV-LLM forward pass per QA (latency comparable to standard AV-LLM inference). 3) Audio & Global Map: fewer than 0.1 s per sample on CPU. 4) Seg: $\approx 0 . 5 2$ s/frame at $5 1 2 \times 3 8 4$ per object; peak GPU memory $9 . 4 \mathrm { G B }$ . Depth estimation costs $\approx 0 . 4 4$ s/frame (up to 6 GB). While Seg is the primary bottleneck of the efficiency, Table 8 shows that using 32 frames per video for Seg maintains strong accuracy. Besides, removing $S e g$ (Table 6 in main paper) substantially reduces runtime while still outperforming LLMonly baselines, particularly on allocentric questions. Overall, modular design of SAVVY enables accuracy–efficiency trade-offs to meet real-time deployment constraints.

# H Blind Testing

We conduct blind testing to evaluate the contribution of the visual modality in audio-visual spatial reasoning on SAVVY-Bench, using AV-LLM baseline models. Specifically, we compare performance between two settings: Audio Only (removing visual frames, using only audio and the text query as input) and Audio $^ +$ Visual (using both modalities). We evaluate on egocentric QA tasks to assess how models infer the direction and distance of sound sources relative to the camera.

We test the top five open-source 7B models and the strongest proprietary model, Gemini-2.5-pro. As shown in Table 10, Gemini demonstrates strong grounding capabilities ( $6 7 . 4 \%$ t-mIoU, as reported in the main paper), and its performance shows a clear dependence on visual input. Under Audio Only, Gemini’s direction accuracy drops sharply by $3 2 . 4 \%$ , while distance accuracy decreases by only $2 . 8 \%$ . This aligns with observations from our reasoning process visualizations: Gemini relies heavily on visual input for spatial direction reasoning, whereas distance estimation is less affected—likely due to the role of commonsense priors from audio and language.

Other AV-LLMs exhibit similar trends: direction accuracy degrades more under Audio Only, while distance accuracy remains relatively stable or even improves for some AV-LLMs such as MiniCPM-o. However, the performance gap is smaller than with Gemini, likely because these models fail to reliably ground events in time—achieving less than $5 \%$ t-mIoU—regardless of the input modality. As a result, even with visual input, their spatial reasoning remains limited.

Table 10: Blind testing on SAVVY-Bench: comparison between Audio Only and Audio $^ +$ Visual input settings. Reported metrics are egocentric QA accuracy for direction and absolute distance. Gemini-2.5-pro shows the largest gap, indicating strong reliance on visual input for accurate direction estimation.

# I Limitations

One limitation of SAVVY is that it currently relies on a strong foundational AV-LLM—specifically Gemini—and inherits its capabilities in temporal grounding and object referral. The pipeline may underperform if the base model lacks these abilities in the initial stage. Additionally, the spatial audio tracking module uses rule-based signal processing: while effective for direction estimation, distance estimation remains challenging, particularly given the wide variance of near- and far-field cases in the current dataset. Future work could improve audio-visual track aggregation by enhancing this module through large-scale training on realistic spatial audio data.

# J Broader Impacts

This work contributes to the development of AV-LLMs capable of fine-grained spatial reasoning in dynamic 3D environments. By introducing a benchmark and training-free pipeline that enables structured spatial understanding across audio and visual modalities, our work opens new avenues for intelligent multi-modal systems in domains such as assistive robotics, AR/VR, human-computer interaction, and audio-visual navigation [72]. These capabilities have the potential to significantly enhance accessibility tools (e.g., guiding visually impaired users through complex spaces), improve AR/VR user experiences, and support more context-aware AI agents in embodied environments.

However, alongside these benefits, the increasing power of AV-LLMs introduces potential risks. Models capable of interpreting spatial relationships from audio-visual input could be misused in surveillance applications, unauthorized tracking, or context inference without user consent. Moreover, as our method builds on these foundation models, it inherits their limitations and biases, which can propagate through the pipeline and affect real-world deployments. There is also the risk that such models may make confident but incorrect spatial inferences in safety-critical settings. To mitigate these concerns, we recommend that future systems incorporating AV-LLMs for spatial reasoning include safeguards such as: (1) explicit transparency about model uncertainty and failure modes; (2) data collection and evaluation guidelines that prioritize privacy and ethical use of human-centered audio-visual data; and (3) usage restrictions for sensitive applications, especially those involving biometric data or real-time environmental monitoring. Furthermore, research into interpretability and robustness of spatial reasoning components will be critical for safe deployment.
