# 贡献指南

感谢你对 AI智能助教系统 的关注！我们欢迎任何形式的贡献。

## 如何贡献

### 报告问题

如果你发现了 bug 或有功能建议，请：

1. 在 [Issues](https://github.com/yourusername/ai-teacher/issues) 中搜索是否已有相关问题
2. 如果没有，创建新的 Issue，并提供：
   - 清晰的标题和描述
   - 复现步骤（如果是 bug）
   - 期望的行为
   - 实际的行为
   - 截图或错误日志（如果适用）
   - 环境信息（操作系统、Python/Node.js 版本等）

### 提交代码

1. **Fork 项目**
   ```bash
   # 点击 GitHub 页面右上角的 Fork 按钮
   ```

2. **克隆你的 Fork**
   ```bash
   git clone https://github.com/your-username/ai-teacher.git
   cd ai-teacher
   ```

3. **创建特性分支**
   ```bash
   git checkout -b feature/amazing-feature
   # 或
   git checkout -b fix/bug-fix
   ```

4. **进行开发**
   - 遵循项目的代码规范
   - 编写清晰的提交信息
   - 添加必要的测试
   - 更新相关文档

5. **提交更改**
   ```bash
   git add .
   git commit -m "feat: add amazing feature"
   ```

6. **推送到你的 Fork**
   ```bash
   git push origin feature/amazing-feature
   ```

7. **创建 Pull Request**
   - 在 GitHub 上打开你的 Fork
   - 点击 "New Pull Request"
   - 填写 PR 描述，说明你的更改
   - 等待代码审查

## 代码规范

### Python 代码规范

- 遵循 [PEP 8](https://www.python.org/dev/peps/pep-0008/) 风格指南
- 使用 4 个空格缩进
- 函数和变量使用 snake_case
- 类名使用 PascalCase
- 添加类型注解
- 编写文档字符串

示例：
```python
from typing import List, Optional

def calculate_similarity(text1: str, text2: str) -> float:
    """
    计算两个文本的相似度
    
    Args:
        text1: 第一个文本
        text2: 第二个文本
        
    Returns:
        相似度分数 (0.0-1.0)
    """
    # 实现代码
    pass
```

### JavaScript/Vue 代码规范

- 使用 2 个空格缩进
- 使用 ESLint 和 Prettier
- 组件名使用 PascalCase
- 变量和函数使用 camelCase
- 使用 ES6+ 语法

示例：
```javascript
// 组件
export default {
  name: 'ChatMessage',
  props: {
    message: {
      type: String,
      required: true
    }
  },
  methods: {
    handleClick() {
      // 实现代码
    }
  }
}
```

### 提交信息规范

使用 [Conventional Commits](https://www.conventionalcommits.org/) 格式：

```
<type>(<scope>): <subject>

<body>

<footer>
```

**Type 类型：**
- `feat`: 新功能
- `fix`: Bug 修复
- `docs`: 文档更新
- `style`: 代码格式（不影响代码运行）
- `refactor`: 重构
- `perf`: 性能优化
- `test`: 测试相关
- `chore`: 构建过程或辅助工具的变动

**示例：**
```
feat(chat): add message streaming support

- Implement SSE for real-time message streaming
- Add loading indicator during streaming
- Handle connection errors gracefully

Closes #123
```

## 开发环境设置

### 后端开发

1. 安装依赖
   ```bash
   cd backed
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. 配置环境变量
   ```bash
   cp .env.example .env
   # 编辑 .env 文件，填入你的配置
   ```

3. 初始化数据库
   ```bash
   mysql -u root -p
   CREATE DATABASE ai_teacher;
   EXIT;
   mysql -u root -p ai_teacher < ../database/init.sql
   ```

4. 启动开发服务器
   ```bash
   python main.py
   ```

### 前端开发

1. 安装依赖
   ```bash
   cd front
   npm install
   ```

2. 启动开发服务器
   ```bash
   npm run dev
   ```

3. 代码检查
   ```bash
   npm run lint
   ```

## 测试

### 后端测试

```bash
cd backed
pytest tests/
```

### 前端测试

```bash
cd front
npm run test
```

### RAG 评估测试

```bash
cd backed
python evaluation/run_eval.py --config all
```

## 文档

- 更新 README.md（如果添加了新功能）
- 更新 API 文档（如果修改了 API）
- 添加代码注释和文档字符串
- 更新部署指南（如果修改了部署流程）

## 代码审查

所有的 Pull Request 都需要经过代码审查。审查者会检查：

- 代码质量和可读性
- 是否遵循项目规范
- 是否有足够的测试
- 是否更新了文档
- 是否有潜在的安全问题

## 社区准则

- 尊重他人
- 保持友好和专业
- 接受建设性的批评
- 关注对项目最有利的事情
- 对社区成员表示同理心

## 许可证

通过贡献代码，你同意你的贡献将在 MIT 许可证下发布。

## 问题？

如果你有任何问题，可以：

- 在 [Issues](https://github.com/yourusername/ai-teacher/issues) 中提问
- 发送邮件到 contact@aiteacher.com
- 加入我们的讨论组

感谢你的贡献！🎉
