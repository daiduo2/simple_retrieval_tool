# 文献检索工具 MCP 服务

本项目已包装为 MCP (Multi-Component Protocol) 服务，可以通过 MCP 客户端调用文献检索功能。

## 安装依赖

```bash
pip install -r requirements.txt
```

## 环境变量配置

1. 复制环境变量示例文件：
```bash
copy .env.example .env
```

2. 编辑 `.env` 文件，设置以下环境变量：

```env
# 文献根目录 - 包含markdown和compression子目录的根目录
LITERATURE_ROOT_DIR=e:\cli\scispark\AstroInsight-main\temp\mcp_user\147de8a1-e282-4c3c-8647-e093fa2509c0\agentic RAG\Paper

# 通义千问API密钥
QWEN_API_KEY=your_qwen_api_key_here
```

## 文献目录结构

文献根目录应包含以下子目录：
```
LITERATURE_ROOT_DIR/
├── markdown/          # 文献全文markdown文件
└── compression/       # 文献压缩摘要文件
```

## MCP 服务启动

### 方式1：直接启动
```bash
python mcp_server.py
```

### 方式2：通过MCP客户端配置

在MCP客户端配置文件中添加：

```json
{
  "mcpServers": {
    "literature-retrieval": {
      "command": "python",
      "args": ["mcp_server.py"],
      "cwd": "path/to/simple_retrieval_tool",
      "env": {
        "LITERATURE_ROOT_DIR": "your_literature_root_directory",
        "QWEN_API_KEY": "your_qwen_api_key"
      }
    }
  }
}
```

## 可用工具

### 1. search_literature
搜索相关文献，基于关键词匹配返回相关文献列表。

**参数：**
- `query` (string): 搜索查询关键词
- `max_results` (integer, 可选): 最大返回结果数，默认10

**返回：**
```json
{
  "query": "搜索查询",
  "total_results": 5,
  "results": [
    {
      "title": "文献标题",
      "relevance_score": 0.85,
      "file_id": "文件ID",
      "introduction": "文献简介",
      "markdown_path": "markdown文件路径",
      "compression_path": "压缩文件路径"
    }
  ]
}
```

### 2. smart_text_retrieval
智能文本召回模式，使用LLM扩展关键词并分析全文相关性。

**参数：**
- `query` (string): 搜索查询
- `max_snippets` (integer, 可选): 最大返回文本片段数，默认5

**返回：**
```json
{
  "query": "搜索查询",
  "expanded_keywords": ["扩展关键词列表"],
  "llm_keywords": ["LLM生成关键词"],
  "total_literature": 10,
  "total_snippets": 3,
  "relevant_snippets": [
    {
      "source_title": "来源文献标题",
      "relevance_score": 0.92,
      "reason": "相关性原因",
      "content": "相关文本内容"
    }
  ]
}
```

### 3. extract_metadata
提取文献元数据，扫描文献目录并提取所有文献的元数据信息。

**参数：** 无

**返回：**
```json
{
  "extraction_completed": true,
  "total_papers": 150,
  "statistics": {
    "successful_extractions": 145,
    "failed_extractions": 5
  },
  "metadata_sample": [...]
}
```

### 4. get_system_status
获取系统状态信息。

**参数：** 无

**返回：**
```json
{
  "system_ready": true,
  "config": {...},
  "literature_database": {...},
  "text_retriever": {...},
  "qwen_api_available": true
}
```

### 5. expand_keywords
扩展查询关键词。

**参数：**
- `query` (string): 原始查询

**返回：**
```json
{
  "original_query": "原始查询",
  "llm_keywords": ["LLM生成关键词"],
  "synonym_keywords": ["同义词关键词"],
  "all_keywords": ["所有关键词"]
}
```

## 故障排除

1. **组件初始化失败**
   - 检查环境变量 `LITERATURE_ROOT_DIR` 是否正确设置
   - 确认文献目录下存在 `markdown` 和 `compression` 子目录
   - 验证 `QWEN_API_KEY` 是否有效

2. **文献搜索无结果**
   - 确认文献目录中有相关文件
   - 检查元数据是否已正确提取
   - 尝试使用 `extract_metadata` 工具重新提取元数据

3. **LLM调用失败**
   - 验证通义千问API密钥是否有效
   - 检查网络连接
   - 确认API配额是否充足

## 注意事项

- 首次使用前建议先调用 `extract_metadata` 提取文献元数据
- 智能文本召回功能需要有效的通义千问API密钥
- 文献目录路径必须使用绝对路径
- 支持中文和英文查询