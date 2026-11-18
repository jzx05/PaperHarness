# CCF-A 会议主题领域与统一主题分类法（2026-11）

目的：为方法图库的每张图打主题标签，供检索时按主题过滤。方法：取 CCF 推荐目录中人工智能及相邻领域 A 类会议的官方 track / subject area / primary area，合并成一套 17 个顶层主题。本文只陈述事实并标注未能核实之处；`docs/design.md` 仍是设计决策的依据。

## 1. 会议范围

### 1.1 CCF 目录版本

- 最新版是《中国计算机学会推荐国际学术会议和期刊目录》第七版（2026 年版）。ccf.atom.im 的镜像页写明"第七版（2026），2026 年 3 月经 CCF 批准，2026-04-01 更新"。
- 上一版是 2022 年版（第六版），镜像见 ccf.atom.im/v6/。
- 未能核实：没有取得 CCF 官网（ccf.org.cn）的原始 PDF；以上均来自镜像页和第三方博客。第三方博客称第七版新增 ICLR 为 A 类、IJCAI 由 A 降为 B，镜像页的 A 类列表与此一致，但官方文件本身未核对。

### 1.2 人工智能领域 A 类

| 版本 | A 类会议 |
| --- | --- |
| 2022（第六版） | AAAI, NeurIPS, ACL, CVPR, ICCV, ICML, IJCAI |
| 2026（第七版） | AAAI, NeurIPS, ACL, CVPR, ICCV, ICML, ICLR（IJCAI 降为 B，ICLR 新增为 A） |

### 1.3 相邻领域 A 类（两版相同，取自镜像页）

- 计算机图形学与多媒体：ACM MM, SIGGRAPH, VR, IEEE VIS。与方法图相关的只有 ACM MM；其余偏图形学与可视化，不纳入。
- 数据库/数据挖掘/内容检索：SIGKDD, SIGMOD, ICDE, SIGIR, VLDB。纳入 SIGKDD（数据挖掘）与 SIGIR（检索与推荐）；SIGMOD, ICDE, VLDB 偏数据库系统，不纳入。
- 本次覆盖的会议共 10 个：AAAI, NeurIPS, ICML, ICLR, CVPR, ICCV, ACL, IJCAI, ACM MM, KDD（外加 SIGIR 作为检索与推荐的补充）。

### 1.4 常被当作顶会但不是 CCF-A 的会议

| 会议 | CCF 等级 | 是否纳入 |
| --- | --- | --- |
| ICLR | 2022 版未收录；2026 版 A（来源见 1.1，未核对官方文件） | 纳入 |
| IJCAI | 2022 版 A；2026 版 B（同上） | 纳入：论文量大、领域广，且 2022 版为 A |
| ECCV | 2022 版为 B；2026 版等级未能核实 | 不单独取 topic 表：与 CVPR/ICCV 的主题表基本一致（同属 CVF 系，未逐条核对 ECCV 官方页），映射上视同 CVPR/ICCV |
| EMNLP | 2022 版为 B；2026 版等级未能核实 | 不单独取表：领域划分与 ACL 同源（未核对 EMNLP 官方页），映射上视同 ACL |
| AISTATS, COLT 等 | B/C | 不纳入 |

## 2. 各会议官方领域表（近期一届）

下表只记录取到的页面事实，来源 URL 见第 6 节。抓取工具对页面做了摘要，个别名称可能经过转述；用于映射时按语义对待，不要当作逐字引用。

### 2.1 NeurIPS 2025（Call for Papers 的主题列表）

页面称这些是"包括但不限于"的主题，并没有标成 "primary areas"。OpenReview 投稿表单里的正式 primary area 下拉列表未能取得。

Applications; Deep learning; Evaluation; General machine learning; Infrastructure; Machine learning for sciences; Neuroscience and cognitive science; Optimization; Probabilistic methods; Reinforcement learning; Social and economic aspects of machine learning; Theory。

### 2.2 ICML 2025（Call for Papers 的主题列表）

General Machine Learning; Deep Learning; Evaluation; Theory of Machine Learning; Machine Learning Systems; Optimization; Probabilistic Methods; Reinforcement Learning; Trustworthy Machine Learning; Application-Driven Machine Learning。（括号内的例子未逐条记录。）

### 2.3 ICLR 2026（Call for Papers 的 Subject Areas）

页面称是"非穷尽"的主题列表，不叫 "primary areas"。OpenReview 投稿表的 primary area 下拉列表未能取得（ReviewerGuide 页也不含）。因此 ICLR 的映射基于下列 Subject Areas：

representation learning（无/自/半监督与监督）; transfer, meta, lifelong learning; reinforcement learning; representation learning for vision, audio, language and other modalities; metric learning, kernel learning; probabilistic methods; generative models; causal reasoning; optimization; learning theory; learning on graphs and other geometries & topologies; societal considerations (fairness, safety, privacy); visualization or interpretation of learned representations; datasets and benchmarks; infrastructure, software libraries, hardware; neurosymbolic & hybrid AI systems; applications to robotics, autonomy, planning; applications to neuroscience & cognitive science; applications to physical sciences; general machine learning。

### 2.4 CVPR 2026 与 ICCV 2025（Call for Papers 的 Topics）

两届列表内容相同，只有 "Computer Vision for Robotics" 的排序位置不同。共 37 项：

3D from multi-view and sensors; 3D from single images; Adversarial attack and defense; Autonomous driving; Biometrics; Computational imaging; Computer vision for robotics; Computer vision for social good; Computer vision theory; Datasets and evaluation; Deep learning architectures and techniques; Document analysis and understanding; Efficient and scalable vision; Embodied vision: Active agents, simulation; Event-based cameras; Explainable computer vision; Humans: Face, body, pose, gesture, movement; Image and video synthesis and generation; Low-level vision; Machine learning (other than deep learning); Medical and biological vision, cell microscopy; Multimodal learning; Optimization methods (other than deep learning); Photogrammetry and remote sensing; Physics-based vision and shape-from-X; Recognition: Categorization, detection, retrieval; Representation learning; Scene analysis and understanding; Segmentation, grouping and shape analysis; Self-, semi-, meta- and unsupervised learning; Transfer/low-shot/continual/long-tail learning; Transparency, fairness, accountability, privacy and ethics in vision; Video: Action and event understanding; Video: Low-level analysis, motion, and tracking; Vision + graphics; Vision, language, and reasoning; Vision applications and systems。

### 2.5 ACL 2025（Main Conference 的 Submission Topics）

Computational Social Science and Cultural Analytics; Dialogue and Interactive Systems; Discourse and Pragmatics; Efficient/Low-Resource Methods for NLP; Ethics, Bias, and Fairness; Generation; Human-Centered NLP; Information Extraction; Information Retrieval and Text Mining; Interpretability and Analysis of Models for NLP; Language Modeling; Linguistic theories, Cognitive Modeling and Psycholinguistics; Machine Learning for NLP; Machine Translation; Multilinguality and Language Diversity; Multimodality and Language Grounding to Vision, Robotics and Beyond; NLP Applications; Phonology, Morphology and Word Segmentation; Question Answering; Resources and Evaluation; Semantics: Lexical and Sentence-Level; Sentiment Analysis, Stylistic Analysis, and Argument Mining; Speech recognition, text-to-speech and spoken language understanding; Summarization; Syntax: Tagging, Chunking and Parsing。另有 Theme Track "Generalization of NLP Models"。（ACL 2026 的页面未取。）

### 2.6 AAAI-26（Keywords 页，即投稿时的 primary 关键词组）

Tracks（Main Technical Track Call）：Main Track; AI for Social Impact; AI Alignment。

关键词组共 16 个：APP（Application Domains）, CMS（Cognitive Modeling & Cognitive Systems）, CV（Computer Vision）, CSO（Constraint Satisfaction and Optimization）, DMKM（Data Mining & Knowledge Management）, GTEP（Game Theory and Economic Paradigms）, HAI（Humans and AI）, ROB（Intelligent Robotics）, KRR（Knowledge Representation and Reasoning）, ML（Machine Learning）, MAS（Multiagent Systems）, PEAI（Philosophy and Ethics of AI）, PRS（Planning, Routing, and Scheduling）, RU（Reasoning under Uncertainty）, SO（Search and Optimization）, NLP（Natural Language Processing）。

各组下有数十个子关键词，取得的列表经过摘要，且部分条目在源页被截断；例如 CV 下含 Large Vision Models, Diffusion Models for Vision, Multi-modal Vision, Language and Vision；ML 下含 Deep Neural Architectures and Foundation Models, Deep Generative Models & Autoencoders, Multimodal Learning, Reinforcement Learning, Large Multimodal Models, Mixture of Experts, Efficient ML / Green AI；NLP 下含 (Large) Language Models, Generation, Conversational AI/Dialog Systems, Prompt Engineering, Code Generation；ROB 下含 Embodied AI；MAS 下含 Multiagent Learning, Agent Communication。部分子关键词（如 "Large Vision Models"、"Prompt Engineering / Prompting"）是否确为官方原文，因为抓取经过摘要，未能完全核实。AAAI 另据其评审更新页，CV、ML、NLP 为投稿量最大的三个 primary 关键词。

### 2.7 IJCAI 2025

- Special Tracks：AI4Tech: AI Enabling Critical Technologies; AI and Social Good; AI, the Arts and Creativity; Human-Centred AI。其他 track：Main, Survey, Sister Conferences, Journal, Demo。
- 未能核实：Main Track 的关键词/area 列表。Call for Papers 页只说明"任何 AI 方面"，完整关键词表在投稿系统里。作为替代，映射时参考 AAAI 的关键词组（两者领域划分相近，但这是推断）。

### 2.8 ACM MM 2025（Topics of Interest）

- Multimedia in the Generative AI Era：Multimedia Foundation Models; Generative Multimedia; Social Aspects of Generative AI
- Engaging Users with Multimedia：Emotional and Social Signals; Multimedia Search and Recommendation; Summarization, Analytics, and Storytelling
- Experience：Interactions and Quality of Experience; Art and Culture; Multimedia Applications
- Multimedia Systems：Systems and Middleware; Transport and Delivery; Data Systems Management and Indexing
- Multimedia Content Understanding：Multimodal Fusion; Vision and Language; Multimedia Interpretation

页面导语称"四个主题"但列了五组，以实际列出的五组为准。

### 2.9 KDD 2025（Research Track）

Research Track 页没有 track 名称式的 area 表，只给出三组主题描述：(1) 数据科学方法与应用（社交网络、时间序列、序列、流、文本、网络、图、规则、模式、日志、IoT、时空、生物、科学与商业数据；推荐系统、计算广告、多媒体、金融、生物信息）；(2) 大数据（大规模数据分析与学习系统、并行分布式、联邦学习、高效算法、数据集成）；(3) 基础（模型与算法、降维、关系/结构化学习、矩阵张量方法、概率统计方法、深度/迁移/表示/元/强化学习、分类聚类回归、半监督/自监督/小样本/无监督、个性化、安全隐私、可视化、公平性、可解释、伦理、鲁棒性）。KDD 另有 Applied Data Science Track，未取。

### 2.10 SIGIR 2025（Full Papers 的 areas）

Search and Ranking; System, Efficiency and Scalability; Recommender Systems; Machine Learning for IR; Natural Language Processing for IR（含 LLM for IR, RAG, QA）; Conversational IR and Intelligent Agents; Humans and Interfaces; Datasets, Benchmarks, and Evaluation; FATE in IR; Multi Modal IR; Domain-specific Applications; Other IR Topics。

## 3. 统一主题分类法（17 项）

设计原则：面向"方法图"的内容，而不是论文的学科归属；一张图可以有多个主题标签，其中取一个作为 primary。划分依据是图里画的方法对象（模型族、数据形态、任务），并保证每个会议的每个 area 至少落入一个主题。

| id | 中文名 | 范围（一句话） |
| --- | --- | --- |
| `foundation_models_llm` | 大语言模型与基础模型 | LLM/基础模型的架构、预训练、后训练、对齐训练、提示与上下文方法、Transformer 与序列架构。 |
| `agents_reasoning` | 智能体与推理 | LLM 智能体、工具调用、多智能体、推理链、规划、知识表示与推理、神经符号。 |
| `multimodal_vlm` | 多模态与视觉语言 | 视觉语言模型、多模态融合与对齐、跨模态检索、语言对视觉的 grounding、音频与语音的多模态。 |
| `vision_recognition` | 视觉感知与识别 | 分类、检测、分割、跟踪、视频理解、人体与人脸、文档与场景理解。 |
| `low_level_imaging` | 低层视觉与计算成像 | 去噪、超分、复原、HDR、事件相机、计算成像、物理视觉。 |
| `vision_3d_embodied` | 3D 视觉、具身与机器人 | 三维重建、NeRF/3DGS、点云、SLAM、自动驾驶感知、机器人操作与导航、具身智能。 |
| `generative_models` | 生成模型 | 扩散、GAN、VAE、自回归与流模型，图像、视频、3D、音频与文本的生成与编辑。 |
| `nlp_tasks` | 自然语言处理任务 | 信息抽取、问答、摘要、翻译、对话、情感、句法语义、语音语言理解等具体 NLP 任务。 |
| `learning_paradigms` | 学习范式与表示学习 | 自监督、半监督、迁移、元学习、持续学习、小样本、联邦学习、多任务、主动学习、对比学习。 |
| `reinforcement_decision` | 强化学习与决策 | 强化学习、模仿学习、Bandits、序贯决策、规划与调度、博弈论与机制设计。 |
| `graph_structured_data` | 图与结构化数据 | 图神经网络、知识图谱、时间序列、时空数据、表格与结构化数据。 |
| `retrieval_recsys_mining` | 检索、推荐与数据挖掘 | 信息检索、RAG 的检索侧、推荐系统、异常检测、聚类、模式挖掘、数据挖掘流水线。 |
| `efficient_systems` | 高效模型与系统 | 压缩、量化、蒸馏、MoE、高效注意力、分布式训练与推理、硬件感知、ML 基础设施。 |
| `trustworthy_ai` | 可信与安全 | 鲁棒性、对抗攻击与防御、公平、隐私、可解释性、安全与对齐评估、伦理。 |
| `theory_optimization` | 理论、优化与概率方法 | 学习理论、凸与非凸优化、贝叶斯与变分推断、因果推断、不确定性、约束求解与搜索。 |
| `science_applications` | 科学与领域应用 | AI for Science、医疗与生物医学、遥感与地理、化学材料、气候、金融、教育、软件工程与代码等领域应用。 |
| `human_ai_creative` | 人机交互与创意 | 人机协作、交互界面、情感计算、创意与艺术、游戏、社会计算、认知与脑科学。 |

注：`datasets and benchmarks`、`evaluation` 类 area 不单列主题，因为它们描述的是论文类型而非方法对象；方法图中的评测流程图归入被评测对象所在的主题，另可在图的元数据里加 `figure_kind: benchmark_pipeline` 之类的字段（属提议，尚未实现）。

## 4. 各会议 area 到统一主题的映射

记号：`a / b` 表示该 area 拆分到多个主题（第一个为 primary）。

### 4.1 NeurIPS 2025

| area | 主题 |
| --- | --- |
| Applications | multimodal_vlm / vision_recognition / generative_models / nlp_tasks / science_applications（按图内容拆） |
| Deep learning | foundation_models_llm / generative_models / learning_paradigms |
| Evaluation | 随被评测对象（见第 3 节注） |
| General machine learning | learning_paradigms |
| Infrastructure | efficient_systems |
| Machine learning for sciences | science_applications |
| Neuroscience and cognitive science | human_ai_creative |
| Optimization | theory_optimization |
| Probabilistic methods | theory_optimization |
| Reinforcement learning | reinforcement_decision |
| Social and economic aspects of machine learning | trustworthy_ai / human_ai_creative |
| Theory | theory_optimization |

### 4.2 ICML 2025

| area | 主题 |
| --- | --- |
| General Machine Learning | learning_paradigms |
| Deep Learning | foundation_models_llm / generative_models |
| Evaluation | 随被评测对象 |
| Theory of Machine Learning | theory_optimization |
| Machine Learning Systems | efficient_systems |
| Optimization | theory_optimization |
| Probabilistic Methods | theory_optimization |
| Reinforcement Learning | reinforcement_decision |
| Trustworthy Machine Learning | trustworthy_ai |
| Application-Driven Machine Learning | science_applications / 其他应用主题 |

### 4.3 ICLR 2026（Subject Areas）

| area | 主题 |
| --- | --- |
| 各类 representation learning；transfer / meta / lifelong learning | learning_paradigms |
| reinforcement learning | reinforcement_decision |
| representation learning for vision, audio, language, other modalities | multimodal_vlm / foundation_models_llm |
| metric learning, kernel learning | learning_paradigms |
| probabilistic methods；causal reasoning；optimization；learning theory | theory_optimization |
| generative models | generative_models |
| learning on graphs and other geometries & topologies | graph_structured_data |
| societal considerations；visualization or interpretation of representations | trustworthy_ai |
| datasets and benchmarks | 随被评测对象 |
| infrastructure, software libraries, hardware | efficient_systems |
| neurosymbolic & hybrid AI systems | agents_reasoning |
| applications to robotics, autonomy, planning | vision_3d_embodied / reinforcement_decision |
| applications to neuroscience & cognitive science | human_ai_creative |
| applications to physical sciences | science_applications |
| general machine learning | learning_paradigms |

### 4.4 CVPR 2026 / ICCV 2025

| topic | 主题 |
| --- | --- |
| 3D from multi-view and sensors; 3D from single images; Photogrammetry and remote sensing（遥感侧）; Physics-based vision and shape-from-X; Vision + graphics | vision_3d_embodied（Photogrammetry and remote sensing 同时 science_applications） |
| Adversarial attack and defense; Transparency, fairness, accountability, privacy and ethics in vision; Explainable computer vision | trustworthy_ai |
| Autonomous driving; Computer vision for robotics; Embodied vision: Active agents, simulation | vision_3d_embodied |
| Biometrics; Humans: Face, body, pose, gesture, movement; Recognition: Categorization, detection, retrieval; Scene analysis and understanding; Segmentation, grouping and shape analysis; Video: Action and event understanding; Video: Low-level analysis, motion, and tracking; Document analysis and understanding | vision_recognition |
| Computational imaging; Low-level vision; Event-based cameras | low_level_imaging |
| Computer vision for social good; Medical and biological vision, cell microscopy; Vision applications and systems | science_applications |
| Computer vision theory; Optimization methods (other than deep learning); Machine learning (other than deep learning) | theory_optimization |
| Datasets and evaluation | 随被评测对象 |
| Deep learning architectures and techniques; Representation learning | foundation_models_llm / learning_paradigms |
| Efficient and scalable vision | efficient_systems |
| Image and video synthesis and generation | generative_models |
| Multimodal learning; Vision, language, and reasoning | multimodal_vlm（Vision, language, and reasoning 同时 agents_reasoning） |
| Self-, semi-, meta- and unsupervised learning; Transfer/low-shot/continual/long-tail learning | learning_paradigms |

### 4.5 ACL 2025

| area | 主题 |
| --- | --- |
| Language Modeling; Machine Learning for NLP; Efficient/Low-Resource Methods for NLP | foundation_models_llm（Efficient/Low-Resource 同时 efficient_systems） |
| Generation; Question Answering; Summarization; Information Extraction; Machine Translation; Multilinguality and Language Diversity; Semantics; Syntax; Phonology, Morphology and Word Segmentation; Discourse and Pragmatics; Sentiment Analysis, Stylistic Analysis, and Argument Mining; NLP Applications | nlp_tasks |
| Dialogue and Interactive Systems | nlp_tasks / agents_reasoning / human_ai_creative |
| Information Retrieval and Text Mining | retrieval_recsys_mining |
| Interpretability and Analysis of Models for NLP; Ethics, Bias, and Fairness | trustworthy_ai |
| Multimodality and Language Grounding to Vision, Robotics and Beyond | multimodal_vlm |
| Speech recognition, text-to-speech and spoken language understanding | nlp_tasks / multimodal_vlm |
| Human-Centered NLP; Computational Social Science and Cultural Analytics; Linguistic theories, Cognitive Modeling and Psycholinguistics | human_ai_creative |
| Resources and Evaluation | 随被评测对象 |
| Theme Track: Generalization of NLP Models | foundation_models_llm |

### 4.6 AAAI-26（关键词组）

| 关键词组 | 主题 |
| --- | --- |
| APP | science_applications（APP: Social Networks 同时 graph_structured_data；APP: Misinformation 同时 trustworthy_ai；APP: Mobility, Driving & Flight 同时 vision_3d_embodied） |
| CMS | human_ai_creative / agents_reasoning（Agent Architectures） |
| CV | 子关键词分流：Diffusion, GANs, Synthesis 到 generative_models；3D, Vision for Robotics & Autonomous Driving, Motion 到 vision_3d_embodied；Low Level & Physics-based 到 low_level_imaging；Language and Vision, Multi-modal Vision 到 multimodal_vlm；Adversarial, Bias, Interpretability 到 trustworthy_ai；Medical, Remote Sensing 到 science_applications；Large Vision Models, Representation Learning 到 foundation_models_llm / learning_paradigms；其余到 vision_recognition |
| CSO, SO | theory_optimization |
| DMKM | retrieval_recsys_mining（Graph Mining, Knowledge Graphs 到 graph_structured_data；Mining of Visual, Multimedia 到 multimodal_vlm） |
| GTEP | reinforcement_decision |
| HAI | human_ai_creative |
| ROB | vision_3d_embodied |
| KRR | agents_reasoning |
| ML | 子关键词分流：Deep Neural Architectures and Foundation Models, MoE 到 foundation_models_llm；Deep Generative Models 到 generative_models；Multimodal Learning, LMMs 到 multimodal_vlm；Reinforcement Learning, Imitation Learning, Online Learning & Bandits 到 reinforcement_decision；Graph-based, Time-Series 到 graph_structured_data；Efficient ML, Model Compression, Hardware-aware, Distributed/Federated, Scalability 到 efficient_systems；Adversarial, Fairness, Privacy, Interpretable, Calibration 到 trustworthy_ai；Optimization, Learning Theory, Bayesian, Causal, Kernel, Information Theory 到 theory_optimization；Neuro-Symbolic 到 agents_reasoning；其余到 learning_paradigms |
| MAS | agents_reasoning（Mechanism Design, Multiagent Learning 同时 reinforcement_decision） |
| PEAI | trustworthy_ai |
| PRS | reinforcement_decision（Planning with Language Models 同时 agents_reasoning） |
| RU | theory_optimization（Sequential Decision Making 到 reinforcement_decision） |
| NLP | nlp_tasks（(Large) Language Models, Prompt Engineering, Code Generation 到 foundation_models_llm；Language Grounding & Multi-modal NLP 到 multimodal_vlm；Safety and Robustness, Ethics 到 trustworthy_ai；Conversational AI 到 agents_reasoning） |
| Special Tracks: AI Alignment | trustworthy_ai |
| Special Tracks: AI for Social Impact | science_applications |

### 4.7 IJCAI 2025

因 Main Track 关键词表未取到，按 AAAI 的关键词组映射（推断）。Special Tracks：

| track | 主题 |
| --- | --- |
| AI4Tech: AI Enabling Critical Technologies | science_applications |
| AI and Social Good | science_applications / trustworthy_ai |
| AI, the Arts and Creativity | human_ai_creative / generative_models |
| Human-Centred AI | human_ai_creative |

### 4.8 ACM MM 2025

| area | 主题 |
| --- | --- |
| Multimedia Foundation Models | multimodal_vlm / foundation_models_llm |
| Generative Multimedia | generative_models |
| Social Aspects of Generative AI | trustworthy_ai |
| Emotional and Social Signals | human_ai_creative |
| Multimedia Search and Recommendation | retrieval_recsys_mining |
| Summarization, Analytics, and Storytelling | multimodal_vlm / nlp_tasks |
| Interactions and Quality of Experience; Art and Culture | human_ai_creative |
| Multimedia Applications | science_applications |
| Systems and Middleware; Transport and Delivery; Data Systems Management and Indexing | efficient_systems |
| Multimodal Fusion; Vision and Language; Multimedia Interpretation | multimodal_vlm |

### 4.9 KDD 2025

| 主题描述 | 主题 |
| --- | --- |
| 社交网络、图、时间序列、时空数据 | graph_structured_data |
| 推荐系统、计算广告、规则与模式挖掘 | retrieval_recsys_mining |
| 多媒体 | multimodal_vlm |
| 金融、生物信息、科学与商业数据 | science_applications |
| 大规模系统、并行分布式、联邦学习、高效算法 | efficient_systems |
| 模型选择、降维、矩阵张量、概率统计方法 | theory_optimization |
| 深度、迁移、表示、元、半监督、自监督、小样本学习 | learning_paradigms |
| 强化学习 | reinforcement_decision |
| 安全隐私、公平、可解释、伦理、鲁棒性 | trustworthy_ai |
| 可视化、个性化 | human_ai_creative / retrieval_recsys_mining |

### 4.10 SIGIR 2025

| area | 主题 |
| --- | --- |
| Search and Ranking; Recommender Systems; Datasets, Benchmarks, and Evaluation（随被评测对象）; Other IR Topics | retrieval_recsys_mining |
| System, Efficiency and Scalability | efficient_systems |
| Machine Learning for IR | learning_paradigms / retrieval_recsys_mining |
| Natural Language Processing for IR（LLM, RAG, QA） | foundation_models_llm / retrieval_recsys_mining |
| Conversational IR and Intelligent Agents | agents_reasoning |
| Humans and Interfaces | human_ai_creative |
| FATE in IR | trustworthy_ai |
| Multi Modal IR | multimodal_vlm / retrieval_recsys_mining |
| Domain-specific Applications | science_applications |

## 5. PaperBanana-Bench 四类到统一主题的映射

PaperBanana-Bench 的四个类别是 agent_reasoning, vision_perception, generative_learning, science_applications。各类别的具体范围描述本次没有重新抓取，下表按类别名称和 PaperHarness 现有用法做的对应，属于推断，需要用该基准的样例抽样校对。

| PaperBanana 类别 | primary 主题 | 可能出现的其他主题 |
| --- | --- | --- |
| agent_reasoning | agents_reasoning | foundation_models_llm, reinforcement_decision, nlp_tasks, retrieval_recsys_mining |
| vision_perception | vision_recognition | multimodal_vlm, vision_3d_embodied, low_level_imaging |
| generative_learning | generative_models | learning_paradigms, foundation_models_llm, theory_optimization |
| science_applications | science_applications | graph_structured_data, human_ai_creative |

覆盖缺口：统一分类中的 efficient_systems, trustworthy_ai, theory_optimization, graph_structured_data 在四类里没有对应的 primary 类别，要靠统一主题新增；反过来，PaperBanana 四类里没有类别天然对应 nlp_tasks 与 retrieval_recsys_mining，它们大概率分散在 agent_reasoning 里。

## 6. 来源

CCF 目录
- 中国计算机学会推荐国际学术会议和期刊目录（2026，第七版）镜像：https://ccf.atom.im/
- 同目录（2022，第六版）镜像：https://ccf.atom.im/v6/
- 第三方说明（ICLR 升 A、IJCAI 降 B，非官方）：https://blog.csdn.net/weixin_47196664/article/details/159933836
- 官方原文 PDF（ccf.org.cn）：未取得，未核对。

各会议官方页
- NeurIPS 2025 Call for Papers：https://neurips.cc/Conferences/2025/CallForPapers
- ICML 2025 Call for Papers：https://icml.cc/Conferences/2025/CallForPapers
- ICLR 2026 Call for Papers：https://iclr.cc/Conferences/2026/CallForPapers（ReviewerGuide 页 https://iclr.cc/Conferences/2026/ReviewerGuide 不含 primary areas；AuthorGuide 页未取）
- CVPR 2026 Call for Papers：https://cvpr.thecvf.com/Conferences/2026/CallForPapers
- ICCV 2025 Call for Papers：https://iccv.thecvf.com/Conferences/2025/CallForPapers
- ACL 2025 Main Conference Papers：https://2025.aclweb.org/calls/main_conference_papers/
- AAAI-26 Main Technical Track Call：https://aaai.org/conference/aaai/aaai-26/main-technical-track-call/
- AAAI-26 Keywords：https://aaai.org/conference/aaai/aaai-26/keywords/
- IJCAI 2025 Call for Papers：https://2025.ijcai.org/call-for-papers/ ；Main Track 页 https://2025.ijcai.org/call-for-papers-main-track/（不含 area 表）
- ACM MM 2025 Call for Papers：https://acmmm2025.org/call-for-papers/ ；Topics of Interest：https://acmmm2025.org/topics-of-interest/
- KDD 2025 Research Track：https://kdd.org/kdd2025/research-track-call-for-papers/
- SIGIR 2025 Call for Full Papers：https://sigir2025.dei.unipd.it/call-full-papers.html

## 7. 未能核实或有限制的事项

- CCF 官方 PDF 没有取到，第七版的变动（ICLR 升 A、IJCAI 降 B）来自镜像页与博客。ECCV、EMNLP、KDD 在 2026 版中的具体等级未核实（KDD 在镜像页的数据挖掘类 A 列表中，写作 SIGKDD）。
- NeurIPS 与 ICLR 的 OpenReview primary area 下拉列表没有取得，用的是 Call for Papers 里的主题列表。
- IJCAI 主赛道的关键词表没有取得；ACL 2026、CVPR 2025、NeurIPS 2026 等更新一届未逐一取。
- 抓取工具返回的是页面摘要，不是原文；AAAI 子关键词中有少数条目是否为官方原文、是否被截断，无法完全确认。
- ECCV、EMNLP 的官方领域页没有抓取，映射上视同 CVPR/ICCV 和 ACL。
- PaperBanana-Bench 四类的范围未重新抓取，第 5 节映射为推断。
- 第 3 节的 17 个主题是本文的设计提议，尚未被代码或 `docs/` 采用。
