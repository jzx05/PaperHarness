# 3 Methodology

## Figure caption (what the figure must convey)

Figure 2: The Overview of OWMM Agent Framework. The left panel represents the world space, including a graph of posed frames generated during the pre-mapping phase and a real-time egocentric frame captured by the robot. The right panel showcases the Agent Space, where OWMM-VLM processes task instructions, robot history, and visual inputs to perform chain-of-thought reasoning and generate high-level actions with region coordinates, which are then sent to robot planners for navigation and manipulation.

## Method section

# 3 Methodology

In this section, we introduce the definition of OWMM in section 3.1. After that, we elaborate on the agent framework in section 3.2. Finally, the training method of OWMM-VLM is presented in section 3.3. The overview of our method is shown in Figure 2.

Figure 2: The Overview of OWMM Agent Framework. The left panel represents the world space, including a graph of posed frames generated during the pre-mapping phase and a real-time egocentric frame captured by the robot. The right panel showcases the Agent Space, where OWMM-VLM processes task instructions, robot history, and visual inputs to perform chain-of-thought reasoning and generate high-level actions with region coordinates, which are then sent to robot planners for navigation and manipulation.

# 3.1 OWMM Task Definition

Following the common OVMM/OWMM problem setting [40, 19, 37], the robot needs to follow the instruction in the pattern of ¨Move 〈A〉(in 〈B〉) and place it on/in $\langle { \bf C } \rangle ^ { \because }$ , where 〈A〉〈B〉〈C〉 are novel objects/initial receptacles/goal receptacles in the unseen environment from the training data.

Following the problem setting in [19, 28], we assume a pre-mapping phase separating active exploration and the SLAM module from the OWMM task focus. This is practical, as most robotic vacuums automate room mapping before cleaning. The pre-mapping implementation details are provided in Appendix C.1.

Thus, we introduce a pose graph $G$ and associated RGB images $\mathcal { T }$ as the output of the pre-mapping stage on the basis of [40], and define our OWMM problem as follows: In an OWMM task episode of max timestep $T$ , at each timestep $t , 0 \leq t \leq T$ , an agent takes inputs composed of 1) a natural language instruction $\mathcal { L }$ ; 2) a pre-mapping camera pose graph $G \doteq \{ V , E \}$ of $n$ poses, where $V = v _ { 0 } , \ldots . v _ { n }$ edges are not used;

3) and associated RGB images $\mathcal { T } = \{ I _ { 0 } , \ldots \ldots , I _ { n } \}$ , each image $I _ { i } \in \mathbb { R } ^ { 3 \times w \times h }$ are taken at head camera view pose $v _ { i }$ in $G$ ;

4) the agent’s current head camera RGB image $I _ { t } ^ { c }$ and depth image $D _ { t } ^ { c }$ .

With these inputs, an agent needs to generate a low-level continuous action $a _ { t }$ that directly actuates the robot kinematically, including joint velocities of the robot arm and the base velocity of the robot. Let’s $F _ { a g e n t }$ note the logical function of the agent policy model, and we have

$$
\begin{array} { r } { \mathbf { a } _ { t } = F _ { a g e n t } ( \mathcal { L } , G , \mathcal { T } , I _ { t } ^ { c } , D _ { t } ^ { c } , \mathbf { x } _ { t } ) , } \end{array}
$$

where $\mathbf { x } _ { t }$ stands for the robot state at time $t$ .

# 3.2 OWMM Agent

Running large VLM models at $2 5 \mathrm { H z }$ and gathering sufficient data for training a generalist VLA model from open-set language and visual observations remain challenging. To address this latency issue in the OWMM agent, we have the large VLM to produce high-level actions. The agent employs a unified VLM model $F _ { v l m }$ to convert visual and lingual inputs into action types and positional commands, using a classical planner for navigation and a motion planner for manipulation, similar to Rekep[10]. The model’s output represents a high-level action $A _ { t }$ spanning several simulation steps, while planners resolve trajectories and low-level actions $\mathbf { a } _ { t }$ for each step.

$$
A _ { t } , \mathcal { H } _ { t } = F _ { v l m } ( \mathcal { L } , G , \mathcal { T } , I _ { t } ^ { c } , \mathcal { H } _ { t - 1 } ) ,
$$

$$
\mathbf { a } _ { t } = A _ { t } \big ( \mathbf { x } _ { t } , D _ { t } ^ { c } \big ) ,
$$

where $\mathcal { H } _ { t } , \mathcal { H } _ { t - 1 }$ are the high-level robot history, updated by the VLM model itself. $a _ { t } = A _ { t } ( \mathbf { x } _ { t } , D _ { t } ^ { c } )$ indicates that the high-level action itself can be converted to executable code with the action handle linked to different planners and positional targets. In this regard, part of the high-level action $A _ { t }$ can be seen as a special type of language model program, as proposed in [17]. Then the linked planner takes the state of the robot $\mathbf { x } _ { t }$ , and point clouds converted from depth map $D _ { t } ^ { c }$ as an additional input to calculate the low-level action $a _ { t }$ .

To translate high-level action $A _ { t }$ into low-level action $a _ { t }$ , the agent has a path planner [8] for navigation and a motion planner [32] for arm manipulation. These planners generate waypoints that satisfy mechanical constraints for base chassis and arm joints through sampling-based methods. There is also a gripper controller to grasp/ungrasp the object. The high-level actions that aim to actuate the robot will be associated with planners and controllers through predefined functions.

# 3.3 OWMM-VLM model

Figure 3: Overview of OWMM-VLM. Our model is fine-tuned on InternVL-2.5[5], comprising a ViT, a 2-layer projection MLP, and a LLM. During training, ViT parameters are frozen while the projection MLP and the LLM parameters are trainable. The model is required to generate multi-modal actions in JSON format conditioned on scene images, task instructions, and robot history.

Intuitively, a VLM model requires three core multi-modal capabilities to accomplish the OWMM task:

(1) Image Retrieval. Given the graph of posed frames and an egocentric frame, the VLM model needs to retrieve a posed frame that contains the relative objects or receptacles that the robot needs to navigate to.

(2) Ego-centric Decision-making. Given multiple posed frames and an egocentric frame, the VLM model needs to decide which action to conduct based on the task context, robot history, and current egocentric observation. This capability is closely associated with the idea of spatial intelligence[39], that VLM models should understand the spatial relationship between themselves and the scene objects in order to make decisions on actions.

(3) Affordance Grounding. If the agent decides to interact with the near surroundings perceived in the egocentric frame, it should also generate the target positions that correspond to the intention of the task.

Following this insight, we train a versatile VLM model that takes the task instruction $\mathcal { L }$ , multimodal observations I, $I _ { t } ^ { c }$ , and history $\mathcal { H } _ { t - 1 }$ , and generates all high-level actions. We design four types of high-level actions: 1) Posed image retrieval, 2) Navigate to point, 3) Pick, and 4) Place, which are associated with planners and the grip controller. However, due to the extended time horizon of the OWMM task, simply generating the executable action is insufficient. We instruct the VLM model to monitor the state through robot history and to infer the subsequent action by considering both the history and the present observations. Figure 3 demonstrates our model architecture as well as its input and output.

# 3.3.1 Chain-of-Thought Reasoning Design

To address the visual hallucination challenges faced by pre-trained VLMs in OWMM tasks, we design a structured Chain-of-Thought (CoT) reasoning framework. During our baseline evaluation, we observed three key hallucination-related failure modes: (i) Error location outputs: Base models achieve very low affordance success rates (0.05-0.18) due to incorrect object detection or mismatched bounding-box outputs; (ii) Multi-image hallucination: Models frequently hallucinate on images where target objects are absent, achieving only $1 . 2 7 \%$ accuracy on 8-image retrieval; (iii) Insufficient long-horizon reasoning: Models fall into dead loops due to limited ability to track historical context and robot state.

Our CoT reasoning approach generates structured reasoning chains that include: 1) Task instruction reasoning and summarization for decision-making; 2) Perception and grounding of current egocentricview and scene images, integrating visual information to support task decisions (e.g., determining whether the agent is close enough to an object for interaction); 3) Task decision output with execution targets/coordinates as bounding boxes; 4) Summarization of decisions and actions for next-step input.

This design allows OWMM-VLM to acquire patterns for task comprehension, scene perception, and decision-making from structured training data. Crucially, the model summarizes historical context after each decision, enabling each subsequent step to jointly reason over prior history and current observations. This structured reasoning, learned through supervised fine-tuning on CoT-annotated data, enables the model to track task progress and avoid repetitive actions or dead loops. As shown in Appendix G, removing reasoning and summarization capabilities leads to substantial performance degradation across all metrics.

For more details on model implementation, see Appendix C.
