# 3 The SCENEWEAVER Framework

## Figure caption (what the figure must convey)

Figure 2: The SCENEWEAVER pipeline. Following a reason–act–reflect paradigm, SCENEWEAVER iteratively refines scenes by integrating the strengths of diverse scene synthesis tools.

## Method section

# 3 The SCENEWEAVER Framework

In this section, we present the design of SCENEWEAVER, an agentic framework that enables LLMs to perform feedback-guided, self-reflective 3D scene synthesis using a diverse set of scene synthesis tools. The SCENEWEAVER framework comprises two key components: 1) a standardized tool interface that organizes the majority of existing scene synthesis methods into modular tools categorized by their synthesis granularity (Sec. 3.1); 2) a self-reflective planner that dynamically selects tools, iteratively refines the scene based on feedback, and performs physics-based optimization to enhance physical plausibility. An overview of SCENEWEAVER is provided in Fig. 2.

Before describing each component, we formalize the overall problem setup. Given a user query $q \in \mathcal { Q }$ and a tool set $\mathcal { D } = \{ \bar { d } _ { i } \} _ { i = 1 } ^ { n }$ , SCENEWEAVER aims to synthesize a 3D scene $s _ { T }$ through $T$ iterative refinement steps. Each scene state $s _ { t }$ is represented by both 3D layout information and also 2D renderings from selected camera views (as illustrated in Sec. A.1). At each step $t \in [ 1 , . . . , T ]$ , the self-reflective planner receives a reflection $v _ { t - 1 }$ including quantitative scores and explanatory justifications assessing the quality and instruction alignment of the previous scene $s _ { t - 1 }$ . Based on this feedback, the planner selects a tool $d _ { t } \in \mathcal { D }$ to refine, and the physics-aware executor applies the refinement and performs physical optimization to produce the updated scene $s _ { t }$ . A new reflection $v _ { t }$ is then computed for $s _ { t }$ , and the process repeats.

# 3.1 Standardized Scene Synthesis Tool Interface

Tool Catalog As summarized in Tab. 1, existing 3D scene synthesis methods vary widely in their design and focus. To leverage their complementary strengths within a unified framework, we introduce a standardized tool interface that abstracts each method as a modular synthesis tool. These tools are categorized according to their synthesis granularity:

• Scene Initializer: This class of tools generates full-scene layouts and serves as the starting point for synthesis. We categorize initializers into three types: 1) data-driven generative models [15, 2, 3], which offer scalable generation learned from human-designed indoor scene datasets but are limited to pre-defined scene types; 2) real-to-sim methods [20, 19] that create digital twins or cousins of realistic scenes, providing detailed high-quality scenes but with limited diversity and scale; 3) LLM-based [9, 10, 8, 7] that enable open-vocabulary and flexible generation from natural language, but often exhibit semantic or physical inconsistencies due to limited spatial reasoning.

Figure 3: A visualization of standardized tool interfaces and the reflective planning process. The selfreflective planner leverages diverse tools to first correct the misoriented laundry machine and then enhance scene details by adding small objects to the shelf (right).

• Microscene Implementer: This class of tools adds micro scene details (e.g., small objects placed on desks or shelves) that are often missing from whole-scene synthesis methods. We consider two types of implementers: 1) LLM-based tools that generate microscene layouts conditioned on local context (e.g., placing a keyboard and monitor on a desk), offering semantic diversity but prone to spatial placement errors (e.g., misaligned or backward-facing objects); and 2) 2D-guided tools [17, 20], which synthesize reference images of microscene regions using pre-trained 2D generators, then mapping corresponding 3D assets to the predicted layout. While still constrained by the spatial reasoning capability of 2D models, the 2D-guided tools enhances visual realism and relative spatial coherence between objects.

• Detail Refiner: While previous tools synthesize scenes at various granularities, they often introduce errors such as object misplacement or implausible configurations. Refiner tools address these issues by enforcing constraints and refining object poses. First, we extend on rule-based scene synthesis methods [12, 14] and use LLMs to convert user queries into relational constraints that guide object placement. Second, to compensate for layout generators that neglect object orientation and scale, we incorporate dedicated tools to refine objects’ full 6D pose (location, rotation, scale). Finally, an LLM-based remover identifies and eliminates semantically incorrect or severely misplaced objects.

Standardized Tool Cards To ensure flexible integration of new tools into SCENEWEAVER, we define standardized tool cards that guide the planner in deciding when and how to invoke each synthesis method based on their specialized strengths. Examples are shown in Fig. 3. Each tool card contains mandatory fields, including tool description, applicable scenarios, usage constraints, and required input parameters. We also inc lude example usage and tool-specific strengths to help the planner select the most appropriate tool based on user queries or iterative feedback. For initializer tools, supported room types are listed to reflect model-specific limitations and enable the agent to infer room types from queries when evaluating tool applicability. This modular design ensures seamless integration, extension, and replacement of scene synthesis methods without modifying the overall agentic framework.

# 3.2 Feedback-driven Self-reflective Planning

Reflection Generation To support self-reflective planning in SCENEWEAVER, we first define the process for generating self-evaluated feedback over synthesized scenes. Specifically, given a generated scene $s _ { t }$ , we invoke an MLLM (e.g., GPT-4) to produce a reflection $v _ { t }$ comprising two components: 1) physical metrics, including collision scores, room boundary violations, and object count and diversity; and 2) perceptual metrics, including visual realism, functionality, layout coherence, alignment with the user query, and scene completeness. In addition to scalar scores, the MLLM generates natural language justifications and improvement suggestions as input to the planner. This feedback forms a core reasoning signal for the planner in the subsequent step, enabling it to assess tool effectiveness and adapt its strategy accordingly. If the feedback indicates abnormal degradation (e.g., sharp drops in quality or constraint violations), the planner can roll back and replan the current step.

Self-reflective Planning Given the user query $q$ , a tool set $\mathcal { D }$ , and memory of previously selected tools, generated scenes, and reflection feedback $m _ { t } = ( d _ { t - l : t - 1 } , s _ { t - l : t - 1 } , v _ { t - l : t - 1 } )$ , where $l$ determines the length of memory, the planner in SCENEWEAVER determines the most appropriate refinement action. Leveraging context-aware function-calling capabilities in LLMs, the planner first summarizes the current context (i.e., memory) and identifies the most critical problem to address at step $t$ . It then ranks candidate tools by suitability and confidence, selects the most promising tool $d _ { t } \in \mathcal { D }$ , and generates tool-specific instructions (e.g., "populate empty tables with contextually relevant objects"). Tool confidence scores are dynamically adjusted based on past performance, i.e., failures reduces confidence, and repeated failures trigger replanning by reprioritizing refinement targets and selecting alternative tools. Our self-reflective planner is built on the OpenManus platform [30], following the ReAct-style [32] reasoning and planning pipeline. We provide illustrative examples in Fig. 3 and more detailed prompts in Sec. A.2.

Physics-aware Execution of Plans Since most tools described in Sec. 3.1 operate on 3D bounding box layouts, a physics-aware executor is required to replace these drafts with concrete 3D assets and enable both physical post-optimization and accurate evaluation of physical metrics. To this end, we build our executor on top of Infinigen [14] and Blender. At each iteration $t$ , the executor loads the previous scene and the layout modifications proposed by tool $d _ { t }$ , then retrieves and replaces object instances with 3D meshes from a collected asset pool combining Objaverse [33], 3D-Future [34], Inifinigen [14], etc., depending on the tool. To ensure spatial consistency with relationships or constraints generated by detail refiner tools, the executor also adjusts object placements to satisfy relational constraints (e.g., aligning chairs to face desks) produced by the detail refiner. It then performs a fixed number of physics-based optimization steps to resolve collisions and boundary violations. We provide additional implementation details in Sec. A.5.

# A Details of the SCENEWEAVER Framework

# A.1 Scene Representation

As mentioned in method, the 3D scene at each step is represented by a combination of 3D layout data and a 2D rendering. The details are illustrated in Fig. A1. On the left, we show a top-down rendering of the scene in Blender, which helps align the visual representation with the coordinatebased layout shown on the right. To enrich the spatial understanding, we mark the image with X, Y, and $\boldsymbol { \mathrm { Z } }$ coordinate axes at the coordinate origin and 2D projection coordinates on $\mathbf { \Phi } ( \mathbf { x } , \mathbf { y } )$ plane to emphasize the spatial position. Each object is further labeled with its 3D bounding box and semantic category to assist the agent in object recognition. We also mark each object with a 3D bounding box and its semantic label to help agent recognize each object. Since visual language models (VLMs) may struggle with spatial reasoning—particularly object orientation—we additionally annotate each bounding box with a directional arrow indicating the object’s front. On the right side, the layout encodes each object’s semantic category as the key, with its location, rotation, and size as values. We also record relational information for each object, including its parent object and the type of relationship.

Figure A1: Example Scene Representation. To convey both visual and logical information of the current scene, we express the scene data in two representations: 1) a top-down rendered image $\mathcal { T } _ { t }$ (left) with coordinate points, axies-arrow and objects’ 3D bounding boxes with labels and direction arrow and 2) the objects’ layout $\scriptstyle { \mathcal { L } } _ { t }$ (right) including open-vocabulary category name, location, rotation, size and relation between objects.

# A.2 Self-reflective Planner

We provide the full prompt to the self-reflective planner and feedback mechanism in Tabs. A1 and A2.

# A.3 Implementation of the executor

We take Infinigen as the base code of our executor. And we apply multiple modifications on it to fit our agentic framework. Specifically, we update the code to:

• update iteratively • interactive in blender in realtime with socker • fit each tool rather than generating scene procedurelly • do physical optimization to avoid collision and enhance relation • add 3D marks and 2D top-down rendering after generation

Table A1: Prompt for planner.

# Prompt for Planner

Task description: You are a scene designer, an expert agent in 3D scene generation and spatial optimization. Your mission is to iteratively design and refine a scene to maximize its realism, accuracy, and controllability, while respecting spatial logic and scene constraints.

Note: Given a user prompt, carefully inspect the current configuration and determine the best action to build or enhance the scene structure. You should list all the effective optimization strategy for the next step based solely on geometry, layout relationships, and functional arrangement. You must not focus on style, texture, or aesthetic appearance. To achieve the best results, combine multiple methods over several iterations. Start with a foundational layout and refine it progressively with finer details.

Available Tools: {metadata of available tools}

User demand: {user_demand}

Memory of step $_ { t - 1 }$ :

• {planning ideas} • {tool selection & execution results} • {scene representation} • {reflection score & suggestion}

# Plan for stept:

Based on user needs and current status:

• Clearly explain the execution results of last step and tool.   
• According to scene information and evaluation result, check if previous problems have been solved.   
• According to evaluation result, which GPT score is the lowest? What physical problem does it have?   
• Find the most serious problem to solve.

To solve the problem, list all the appropriate tools that can match the requirement for next step with 0-1 confidence score:

• You should consider the suggestion from previous conversation to score each tool.   
• If the same problem has not been solved by last step, you should consider degrade the score of the tool in the last step.   
• You should carefully check current scene, and you MUST obey the relation of each object. If there is no previous step, init the scene.   
• For complex tasks, you can break down the problem and use different tools step by step to solve it, but you only choose and execute the suitable tool for this step.   
• When multiple tools are applicable to solve the user’s request, list them with confidence score.

You must choose one tool for this step. Clearly explain the expectation and suggest the next steps. If there is no big problem to address, or if only slight improvements can be made, or if further changes could worsen the scene, stop making modifications.

# Prompt for Verifier

Task You are given a top-down room render image and the corresponding layout of each object. Your task is to evaluate how well they align with the user’s preferences across the four criteria listed below. For each criterion, assign a score from 0 to 10, and provide a brief justification for your rating. Scoring must be strict. If any critical issue is found (such as missing key objects, obvious layout errors, or unrealistic elements), the score should be significantly lowered, even if other aspects are fine.

# Score Guidelines

• Score 10: Fully meets or exceeds expectations; no major improvements needed. • Score 5: Partially meets expectations; some obvious flaws exist that limit usefulness. • Score 0: Completely fails to meet expectations; the aspect is absent, wrong, or contradicts user needs.

# Evaluation Criteria

1. Realism: How realistic the room appears. Ignore texture, lighting, and doors.

• Good (8-10): The layout (position, rotation, and size) is believable, and common daily objects make the room feel lived-in. Rich of daily furniture and objects. • Bad (0-3): Unusual objects or strange placements make the room unrealistic. • Note: If object types or combinations defy real-world logic (e.g., bathtubs in bedrooms), score should be below 5.

2. Functionality: How well the room supports the intended activities.

• Good (8-10): Contains the necessary furniture and setup for the specified function. • Bad (0-3): Missing key objects or contains mismatched furniture (e.g., no bed in a bedroom). • Note: Even one missing critical item should lower the score below 6.

3. Layout: Whether the furniture is arranged logically in good pose and aligns with the user’s preferences.

• Good (8-10): Each objects is in reasonable size, neatly placed, objects of the same category are well aglined, relationships are reasonable (e.g., chairs face desks), sufficient space exists for walking, and orientations must be correct.   
Bad (0-3): Floating objects, crowded floor, abnormal size, objects with collision, incorrect orientation, or large items placed oddly (e.g., sofa not against the wall). Large empty space. Blocker in front of furniture.   
• Note: If the room has layout issues that affect use, it should not score above 5.

4. Completion: How complete and finished the room feels.

• Good (8-10):All necessary large and small items are present. Has rich details. Each shelf has multiple objects inside. Each supporter (e.g. table, desk, and shelf) has small objects on it. Empty area is less than $50 \%$ . The room feels done. • Bad (0-3): Room is sparse or empty, lacks decor or key elements. • Note: If more than $50 \%$ of the room is blank or lack detail, score under 5.

User demand {user_demand}   
Rendered Image {rendered_image $\mathcal { T } _ { t }$ }   
Room layout {layout $\scriptstyle { \mathcal { L } } _ { t }$ }   
Results Return the results in the following JSON format, the comment should be short:

{ "realism": { "grade": your grade as int, "comment": "Your comment and suggestion." }, "functionality": {...}, "layout": {...}, "completion": {...}}

# A.4 Tool Cards

We provide detailed prompts to all tools in Tabs. A8–A17. And we list the implementation details of each tool in Tab. A3. During the planning process, the agent is provided with a brief description of

Figure A2: Robot interacts with the scene generated by SCENEWEAVER in simulation. The first three rows show the sequences of interaction in the front view in three different scenes including kitchen, meeting room and restaurant. And the last row shows the side view of the third row. Note the system keeps different materials, such as table in the meeting room has transparent and reflective material.

each tool and uses the function calling to choose a single tool for each step. Then it will run the tool itself and go through the executor to update the scene.

# A.5 Physics-aware Executor

Referring to Infinigen, the relation types here include two aspects.
