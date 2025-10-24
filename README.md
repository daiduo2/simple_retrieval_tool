# 简化文本召回工具

基于JSONL元数据的关键词匹配系统，实现快速文献检索功能。

## 功能特点

- **直接字段匹配**: 基于JSONL元数据进行关键词匹配，无需构建复杂索引
- **多字段权重**: 支持标题、摘要、作者、期刊等多字段加权匹配
- **实时查询**: 交互式命令行界面，支持实时查询
- **高效算法**: 使用Jaccard相似度和查询覆盖率的综合评分

## 项目结构

```
simple_retrieval_tool/
├── __init__.py          # 包初始化文件
├── keyword_matcher.py   # 核心关键词匹配模块
├── main.py             # 主程序入口
└── README.md           # 项目说明文档
```

## 核心算法

### 字段权重分配
- 标题 (title): 40%
- 摘要 (abstractText): 30%
- 作者 (authors): 20%
- 期刊 (journal): 10%

### 匹配算法
1. **文本预处理**: 分词、去标点、转小写
2. **词汇重叠**: 计算查询词与文档词的交集
3. **Jaccard相似度**: intersection / union
4. **查询覆盖率**: intersection / query_words
5. **综合评分**: (Jaccard + 覆盖率) / 2 × 字段权重

## 使用方法

### 1. 直接运行主程序
```bash
cd simple_retrieval_tool
python main.py
```

### 2. 作为模块使用
```python
from keyword_matcher import KeywordMatcher

# 初始化匹配器
matcher = KeywordMatcher("path/to/metadata.jsonl")

# 执行搜索
results = matcher.search("machine learning", top_k=2)

# 处理结果
for title, score, metadata in results:
    print(f"标题: {title}")
    print(f"分数: {score}")
```

## 数据格式

支持的JSONL元数据格式：
```json
{
    "doi": "文献DOI",
    "title": "文献标题",
    "publicationDate": "发表日期",
    "type": "文献类型",
    "citedByCount": "引用次数",
    "abstractText": "摘要内容",
    "authors": [{"authorName": "作者姓名"}],
    "sources": [{"journalName": "期刊名称"}]
}
```

## 示例查询

- "machine learning" - 机器学习相关文献
- "neural network" - 神经网络相关文献
- "robotics control" - 机器人控制相关文献
- "computer vision" - 计算机视觉相关文献

## 性能特点

- **时间复杂度**: O(n)，n为文献数量
- **空间复杂度**: O(n)，仅存储原始数据
- **响应时间**: < 1秒（不含大模型调用）
- **内存占用**: 约几十MB（取决于数据量）

## 扩展计划

1. **第二阶段**: 集成大模型语义重排序
2. **缓存机制**: 添加查询结果缓存
3. **批量处理**: 支持批量查询处理
4. **配置文件**: 支持自定义权重和参数