---
license: mit
dataset_info:
  features:
  - name: title
    dtype: string
  - name: conference
    dtype: string
  - name: year
    dtype: int32
  - name: paper_url
    dtype: string
  - name: image_url
    dtype: string
  - name: qa
    dtype: string
  splits:
  - name: train
    num_bytes: 5280657
    num_examples: 100
  download_size: 1266690
  dataset_size: 5280657
configs:
- config_name: default
  data_files:
  - split: train
    path: data/train-*
task_categories:
- visual-document-retrieval
---

# 📊 Paper2Poster Dataset

[ArXiv](https://huggingface.co/papers/2505.21497) | [Project Page](https://paper2poster.github.io/) | 
[![GitHub](https://img.shields.io/badge/GitHub-Paper2Poster-black?logo=github)](https://github.com/Paper2Poster/Paper2Poster)

## 📁 Data Format

| Field               | Description |
|---------------------|-------------|
| `title`             | Paper title |
| `conference`        | Conference of the paper |
| `year`              | Year of conference |
| `paper_url`         | URL of author created poster |
| `image_url`         | URL of author created poster |
| `qa`                | JSON of PaperQuiz QA |

---
## 💡 Usage Example

You can load using the Hugging Face `datasets` library:

```python
from datasets import load_dataset
# Load from 'train' split
dataset = load_dataset("Paper2Poster/Paper2Poster", split="train")
```