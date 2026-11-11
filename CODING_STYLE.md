# PaperHarness 代码规范

## 核心原则

**美观 · 优雅 · 简洁**

代码是给人读的，机器只是执行它。每一行都应该清晰表达意图，没有冗余。

## 代码风格

### 1. 命名

**清晰胜于简短**
```python
# ✓ 好
def create_task(input_file: UploadFile) -> JSONResponse:
    task_id = str(uuid.uuid4())[:8]
    
# ✗ 差
def ct(f: UploadFile) -> JSONResponse:
    tid = str(uuid.uuid4())[:8]
```

**一致性**
- 函数: `snake_case`
- 类: `PascalCase`  
- 常量: `UPPER_CASE`
- 私有: `_leading_underscore`

### 2. 函数

**单一职责**
```python
# ✓ 好：一个函数做一件事
def save_file(path: Path, content: bytes) -> None:
    path.write_bytes(content)

def create_temp_dir(prefix: str) -> Path:
    return Path(tempfile.mkdtemp(prefix=prefix))

# ✗ 差：函数做太多事
def save_and_process(file, options):
    # 保存文件
    # 处理文件
    # 验证结果
    # 发送通知
    pass
```

**简短**
- 函数 < 50 行
- 嵌套 < 3 层
- 参数 < 5 个

### 3. 类型注解

**始终使用**
```python
# ✓ 好
def list_packs() -> dict[str, Any]:
    packs: list[dict] = []
    return {"packs": packs}

# ✗ 差
def list_packs():
    packs = []
    return {"packs": packs}
```

### 4. 导入

**分组排序**
```python
# 1. 标准库
import asyncio
import json
from pathlib import Path

# 2. 第三方库
from fastapi import FastAPI
from sse_starlette.sse import EventSourceResponse

# 3. 本地模块
from paperharness.pack import Pack
from paperharness.utils.config import home_dir
```

### 5. 文档字符串

**简洁明了**
```python
# ✓ 好
def create_task(input_file: UploadFile) -> JSONResponse:
    """Create a new figure generation task."""
    
# ✗ 差
def create_task(input_file: UploadFile) -> JSONResponse:
    """
    This function creates a new figure generation task by accepting
    an uploaded file, processing it, creating a unique task ID,
    storing the task information in the active tasks dictionary,
    and returning a JSON response with the task details.
    """
```

**何时详细**
- 复杂逻辑
- 公共 API
- 非显而易见的行为

```python
def edge_anchors(obj: SceneObject, scene: Scene) -> tuple[Point, Point] | None:
    """Find where an edge's path starts and ends.
    
    Returns the first and last point of the edge's geometry in canvas
    coordinates, or None if the edge has no measurable path.
    """
```

### 6. 错误处理

**明确失败**
```python
# ✓ 好
if task_id not in active_tasks:
    return JSONResponse({"error": "Task not found"}, status_code=404)

# ✗ 差
try:
    task = active_tasks[task_id]
except KeyError:
    return JSONResponse({"error": "Something went wrong"})
```

### 7. 返回值

**早返回**
```python
# ✓ 好
def process(data: dict) -> str:
    if not data:
        return ""
    if "error" in data:
        return "error"
    return data["result"]

# ✗ 差
def process(data: dict) -> str:
    result = ""
    if data:
        if "error" not in data:
            result = data["result"]
        else:
            result = "error"
    return result
```

### 8. 注释

**代码即注释**
```python
# ✓ 好：代码自解释
active_tasks[task_id]["status"] = "stopped"

# ✗ 差：多余注释
# Set the status of the task to stopped
active_tasks[task_id]["status"] = "stopped"
```

**何时注释**
- 为什么（Why），不是什么（What）
- 非显而易见的逻辑
- 临时解决方案（加 TODO）

```python
# TODO: Start pipeline in background
# asyncio.create_task(_run_pipeline(task_id))
```

## 模块组织

### 文件结构
```
paperharness/
├── dashboard/          # 功能模块
│   ├── __init__.py    # 简洁的导出
│   ├── server.py      # 主逻辑
│   ├── static/        # 静态资源
│   └── templates/     # 模板
```

### 模块大小
- 文件 < 500 行
- 超过则拆分

## Python 特定

### 使用标准库
```python
# ✓ 好
path.write_bytes(content)

# ✗ 差
with open(path, "wb") as f:
    f.write(content)
```

### 列表推导
```python
# ✓ 好：简单清晰
[x * 2 for x in range(10)]

# ✗ 差：太复杂
[x * 2 for x in range(100) if x % 3 == 0 and x > 10 and some_func(x)]
```

### 字典推导
```python
# ✓ 好
{k: v for k, v in items if v is not None}

# ✗ 差：多行嵌套
{k: {
    "x": v["x"] * 2,
    "y": v["y"] + 1
} for k, v in items if condition(v)}
```

## Git 提交

### 消息格式
```
<type>(<scope>): <subject>

<body>

<footer>
```

**类型**
- `feat`: 新功能
- `fix`: 修复
- `refactor`: 重构
- `docs`: 文档
- `style`: 格式
- `test`: 测试
- `chore`: 构建/工具

**示例**
```
feat(dashboard): add task creation API

- Implement file upload endpoint
- Add task status tracking
- Create SSE event stream

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
```

## 检查清单

提交前问自己：

- [ ] 代码是否清晰易读？
- [ ] 函数是否单一职责？
- [ ] 命名是否见名知意？
- [ ] 是否有类型注解？
- [ ] 是否有必要的文档？
- [ ] 是否移除了调试代码？
- [ ] 是否遵循项目风格？

## 工具

**Ruff** - 代码检查和格式化
```bash
ruff check .
ruff format .
```

**Pytest** - 测试
```bash
pytest tests/ -v
```

---

记住：**代码是写给人看的，顺便让机器执行。**

优秀的代码应该像一篇好文章，流畅、清晰、直达主题。
