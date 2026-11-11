# GitHub 推送指南

## 当前状态

有 **4 个提交**准备推送到 GitHub：

```
a009f96 feat(M2): complete API implementation and pipeline integration
fb44a20 design: redesign Dashboard with academic aesthetics
3d7a8f5 feat(M2): add Dashboard MVP with FastAPI + SSE
a7ec67a feat: migrate to Linux native, remove Docker dependency
```

## 问题说明

使用 HTTPS 推送时遇到权限问题：
```
! [remote rejected] main -> main (refusing to allow an OAuth App to create 
or update workflow `.github/workflows/lint.yml` without `workflow` scope)
```

**原因**: 第一个提交 (a7ec67a) 修改了 `.github/workflows/` 文件，需要特殊的 `workflow` scope 权限。

## 解决方案

### 方案 1: 使用 SSH 推送（推荐）

您已经有 SSH 密钥，可以改用 SSH 推送：

```bash
# 1. 修改远程仓库地址为 SSH
git remote set-url origin git@github.com:jzx05/PaperHarness.git

# 2. 验证修改
git remote -v

# 3. 推送
git push origin main
```

### 方案 2: 在 GitHub 网页手动更新 Workflow

1. 访问 GitHub 仓库
2. 手动编辑以下文件：
   - `.github/workflows/lint.yml`
   - `.github/workflows/unittest.yml`
3. 将 `runs-on: windows-latest` 改为 `runs-on: ubuntu-latest`
4. 在 `unittest.yml` 添加 Playwright 安装步骤：
   ```yaml
   - name: Install Playwright browsers
     run: playwright install chromium --with-deps
   ```
5. 然后使用 HTTPS 推送其他提交

### 方案 3: 更新 GitHub Token

1. 访问 https://github.com/settings/tokens
2. 生成新 token，勾选 `workflow` scope
3. 更新本地 token 配置

## 推荐执行步骤

**使用方案 1（最简单）**：

```bash
cd /home/xin/codes/PaperHarness

# 改用 SSH
git remote set-url origin git@github.com:jzx05/PaperHarness.git

# 推送
git push origin main
```

## 推送内容摘要

### 提交 1: Linux 原生化
- 移除 Docker 和 Windows 依赖
- 浏览器改用 Chromium
- CI 改用 Linux
- 16 文件修改，-296/+117 行

### 提交 2: Dashboard MVP
- FastAPI 后端 + SSE
- 现代 Web UI
- 8 文件新增，+919 行

### 提交 3: 设计重构
- 学术风格设计
- 纸白背景 + 深蓝灰文字
- 移除装饰元素
- 2 文件修改，+238/-100 行

### 提交 4: API 和 Pipeline
- 完整的 REST API
- 文件上传和任务管理
- SSE 事件系统
- Pipeline 集成框架
- 代码规范文档
- 3 文件新增/修改，+560 行

## 验证推送成功

推送后检查：

```bash
# 查看远程分支状态
git log origin/main --oneline -5

# 访问 GitHub 查看
# https://github.com/jzx05/PaperHarness
```

## 如果遇到其他问题

### SSH 密钥未添加到 GitHub
```bash
# 复制公钥
cat ~/.ssh/id_ed25519.pub

# 添加到 GitHub: Settings → SSH and GPG keys → New SSH key
```

### 推送超时
```bash
# 增加 Git 缓冲区
git config --global http.postBuffer 524288000
```

### 分支冲突
```bash
# 先拉取远程更改
git pull --rebase origin main

# 解决冲突后
git push origin main
```

---

**总结**: 建议使用 SSH 推送（方案 1），这是最简单且最可靠的方法。

推送成功后，所有工作都会在 GitHub 上可见！
