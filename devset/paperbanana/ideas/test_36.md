# 3 TriView2CAD: Benchmarking orthographic projection reasoning

## Figure caption (what the figure must convey)

Figure 2: Constraint-driven synthesis pipeline for TriView2CAD.

## Method section

# 3 TriView2CAD: Benchmarking orthographic projection reasoning

As previously noted, a critical barrier in CAD research is the absence of an open-source dataset with high-fidelity annotations for orthographic projection reasoning. Existing benchmarks focus on 3D reconstruction from rasterized 2D views, yet diverge from real-world engineering drawing interpretation in three key aspects:

Lack of precise dimensional annotations. Existing orthographic projection benchmarks provide only rasterized drawings without precise dimension annotations. This causes models to prioritize relative scale over exact measurements, and pixel-level errors in rasterized images can easily propagate into the reconstructed 3D model, resulting in inaccuracies. Additionally, the limited editability of reconstructed 3D models prevents corrective adjustments during design and simulation.

Lack of explicit logical reasoning tasks. Existing datasets do not evaluate a model’s inferential capabilities within or across orthographic views. Consequently, models trained on these benchmarks learn pixel-level reconstruction skills but fail to handle real-world challenges such as inferring omitted annotations or leveraging structural symmetries.

Lack of essential CAD modalities. Most datasets contain only one or two modalities—typically raster images and, at best, a single 3D format (meshes or point clouds). This limited coverage omits critical data representations (e.g., parameter tables, vector CAD files, executable commands, STEP/B-Rep) required for end-to-end CAD design, manufacturing, and simulation pipelines.

# 3.1 Dataset construction

In this work, we focus on prefabricated bridge piers owing to their inherently modular structure—composed of repeated, standardized components—that enables a compact yet expressive parameter space for dataset synthesis. Moreover, prefabricated piers are ubiquitous in modern infrastructure and backed by extensive CAD drawing and manufacturing documentation archives.

Figure 2: Constraint-driven synthesis pipeline for TriView2CAD.

TriView2CAD comprises 200,000 synthetic samples and 3,000 real-world samples. The synthetic data are split 80/20 into training and test sets; due to the scarcity of real-world engineering drawings, all 3,000 real-world samples are reserved exclusively for testing. The synthetic test set evaluates in-domain performance. As shown in Fig. 3, real-world images typically feature more complex structures—primarily due to redundant annotation lines (causing occlusions and overlaps with other components) and the inclusion of non-numeric annotations. These samples thus assess out-ofdistribution (OOD) generalization in authentic CAD scenarios. To align with end-to-end industrial workflows, TriView2CAD provides six interconnected data modalities per sample: structured parameter tables (JSON), vector CAD drawings (DXF), raster images (PNG), executable modeling scripts, and two standard 3D formats (STEP and B-Rep). This comprehensive modality suite supports tasks spanning early design to downstream manufacturing and simulation. As shown in Fig. 5, we adopt a constraint-driven synthesis pipeline, with detailed steps outlined below:

Step 1: Constraint-Guided Parameter Sampling We first analyze real-world CAD drawings to define a 15- dimensional parameter space, governed by two constraint classes. Intra-View Constraints enforce topological closure and physical validity within each projection: every component must form gap- and overlap-free contours, and paired dimensions adhere to domain-specific engineering constraints (e.g., “Cross-Bridge Pier Spacing” $<$ “Cap Beam Cross-Bridge Dimension”). Inter-View Constraints ensure cross-projection consistency by requiring measurements annotated in one view to exactly match their counterparts (height, width, depth) in other views. By embedding these constraints into the sampling pipeline, we ensure all synthetic designs are geometrically coherent and compliant with real-world engineering standards.

Step 2: 2D Drawing and Raster Image Generation We use the ezdxf library to convert each sampled parameter vector into a vectorized 2D CAD drawing (DXF format), mapping numeric dimensions to geometric primitives (e.g., lines, circles, arcs) to form coherent orthographic projections. We utilize ezdxf’s layer separation functionality to partition primitives into semantic layers, enhancing the editability of the resulting CAD drawings. Each DXF file is then imported into FreeCAD [33], where high-resolution screenshots are captured to generate three orthographic views (front, top, side).

Figure 3: Examples of Real-World Orthographic Projections and its 3D model.

Step 3: 3D Model Generation We utilize the FreeCAD Python API to reconstruct a 3D model from its corresponding parameter vector. Consistent with our 2D generation pipeline, we decompose the model into discrete entities and generate scripted commands to precisely position each primitive in compliance with the intra- and inter-view constraints defined in Step 1. Executing these scripts automatically produces industry-standard STEP and B-Rep files, closing the loop from parameter sampling to editable, simulation-ready CAD geometries.

Figure 4: Diagram design of three tasks in curriculum-driven reinforcement fine-tuning.

# 3.2 Evaluation of TriView2CAD

We benchmark seven leading vision–language models on TriView2CAD to assess their high-precision orthographic projection reasoning capabilities. The evaluation results are presented in Sec. 3.2. Aligning with real-world CAD workflows, we design three complementary evaluation tasks to rigorously test a model’s ability to extract precise dimension annotations from rasterized orthographic projections and infer the underlying geometric relationships: (i) Dimension recognition and pairing Models identify each annotated dimension in a single orthographic view and map it to its associated geometric feature. (ii) Primitive counting Models count instances of specified CAD elements (e.g., number of pier columns), assessing their ability to parse structural composition. (iii) Composite Parameter Computation Models compute engineering-critical derived quantities—for example, Cross-Bridge Pier Spacing is calculated as the sum of Pier Column Cross-Bridge Dimension and Pile Spacing. Collectively, we define a 15-dimensional parameter space consisting of 6 recognition parameters, 3 counting parameters, and 6 composite calculation parameters. In evaluation, each parameter is treated as an independent prediction target. Overall accuracy is computed as the total number of correctly predicted parameters divided by the total number of parameters across all test samples. This evaluation suite reveals the strengths and weaknesses of each model in addressing the tightly coupled semantic and quantitative requirements of orthographic projection CAD reasoning.
