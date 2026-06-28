# 分支策略

## 分支类型

### 1. 主分支 (Main)
- 生产环境的代码
- 只接收来自Release分支或Hotfix分支的合并
- 每次合并都必须打标签，用于版本发布

### 2. 开发分支 (Develop)
- 集成开发的主要分支
- 接收来自Feature分支的合并
- 定期从Main分支同步修复

### 3. 功能分支 (Feature/\*)
- 用于开发新功能
- 命名格式：`feature/功能名称`
- 从Develop分支创建，完成后合并回Develop分支

### 4. 发布分支 (Release/\*)
- 用于版本发布准备
- 命名格式：`release/版本号`
- 从Develop分支创建，完成后合并到Main和Develop分支

### 5. 修复分支 (Hotfix/\*)
- 用于生产环境的紧急修复
- 命名格式：`hotfix/问题描述`
- 从Main分支创建，完成后合并到Main和Develop分支

## 分支操作流程

### 创建新功能分支
```bash
git checkout develop
git pull origin develop
git checkout -b feature/新功能名称
```

### 合并功能分支
```bash
git checkout develop
git pull origin develop
git merge --no-ff feature/新功能名称
git push origin develop
git branch -d feature/新功能名称
```

### 创建发布分支
```bash
git checkout develop
git pull origin develop
git checkout -b release/v1.0.0
```

### 合并发布分支
```bash
# 合并到Main
git checkout main
git pull origin main
git merge --no-ff release/v1.0.0
git tag v1.0.0
git push origin main --tags

# 合并到Develop
git checkout develop
git pull origin develop
git merge --no-ff release/v1.0.0
git push origin develop
git branch -d release/v1.0.0
```

### 创建修复分支
```bash
git checkout main
git pull origin main
git checkout -b hotfix/紧急问题修复
```

### 合并修复分支
```bash
# 合并到Main
git checkout main
git pull origin main
git merge --no-ff hotfix/紧急问题修复
git tag v1.0.1
git push origin main --tags

# 合并到Develop
git checkout develop
git pull origin develop
git merge --no-ff hotfix/紧急问题修复
git push origin develop
git branch -d hotfix/紧急问题修复
```
