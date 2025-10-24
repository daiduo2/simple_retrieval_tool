#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LLM文本分析器
使用大语言模型分析文本片段，提取与查询最相关的内容

作者: Assistant
创建时间: 2025-01-21
"""

import json
import re
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from config import config
from text_retriever import TextSnippet


@dataclass
class RelevantSnippet:
    """
    相关文本片段结果
    """
    content: str  # 提取的相关文本内容
    source_title: str  # 来源文献标题
    source_path: str  # 来源文件路径
    relevance_score: float  # LLM评估的相关性分数
    reason: str  # 相关性原因说明


class LLMTextAnalyzer:
    """
    LLM文本分析器
    
    功能:
    1. 接收查询和文本片段
    2. 使用LLM分析相关性
    3. 提取最相关的文本片段
    4. 返回带有来源信息的结果
    """
    
    def __init__(self):
        """
        初始化LLM文本分析器
        """
        self.config = config
        
        # 全文分析提示模板
        self.analysis_prompt_template = """
# 任务
你是一个专业的文献分析助手。给定一个查询和一篇完整的文献，请从文献中提取与查询最相关的文本片段。

# 查询
{query}

# 文献标题
{title}

# 文献全文
{full_text}

# 要求
1. 仔细阅读整篇文献，理解其内容
2. 找出与查询最相关的3-5个文本片段（每个片段100-500字）
3. 为每个片段提供相关性分数(0-1之间)和简短的相关性说明
4. 按相关性分数从高到低排序
5. 提取的片段应该是连续的、完整的文本，保持原文的完整性

# 输出格式
请严格按照以下JSON格式输出：
{{
    "relevant_snippets": [
        {{
            "content": "提取的完整文本片段内容...",
            "relevance_score": 0.95,
            "reason": "直接回答了查询中的核心问题"
        }},
        {{
            "content": "另一个相关的文本片段...",
            "relevance_score": 0.85,
            "reason": "提供了相关的技术细节和方法"
        }}
    ]
}}

请只返回JSON格式的结果，不要其他解释。
"""
    
    def analyze_full_text_relevance(self, query: str, literature_results: List[Tuple], 
                                  max_snippets: int = 5) -> List[RelevantSnippet]:
        """
        分析完整文献的相关性，直接从全文中提取相关片段
        
        Args:
            query: 用户查询
            literature_results: 文献搜索结果列表 [(title, score, metadata, original_path), ...]
            max_snippets: 最大返回片段数
            
        Returns:
            相关文本片段列表，按相关性排序
        """
        if not literature_results:
            return []
        
        all_relevant_snippets = []
        
        for title, search_score, metadata, original_path in literature_results:
            try:
                # 读取完整文献内容
                full_text = self._read_full_text(original_path)
                if not full_text:
                    print(f"无法读取文献: {title}")
                    continue
                
                # 限制文本长度，避免token过多（保留前20000字符）
                if len(full_text) > 20000:
                    full_text = full_text[:20000] + "..."
                
                # 构建提示
                prompt = self.analysis_prompt_template.format(
                    query=query,
                    title=title,
                    full_text=full_text
                )
                
                # 调用LLM分析
                response = self._call_llm(prompt)
                analysis_result = self._parse_llm_response(response)
                
                # 构建结果
                for item in analysis_result.get('relevant_snippets', []):
                    relevant_snippet = RelevantSnippet(
                        content=item.get('content', ''),
                        source_title=title,
                        source_path=original_path,
                        relevance_score=item.get('relevance_score', 0.0),
                        reason=item.get('reason', '未提供原因')
                    )
                    all_relevant_snippets.append(relevant_snippet)
                    
            except Exception as e:
                print(f"分析文献 '{title}' 时出错: {e}")
                continue
        
        # 按相关性分数排序
        all_relevant_snippets.sort(key=lambda x: x.relevance_score, reverse=True)
        
        return all_relevant_snippets[:max_snippets]
    
    def _read_full_text(self, file_path: str) -> str:
        """
        读取文献的完整文本内容
        
        Args:
            file_path: 文件路径
            
        Returns:
            文件内容
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            print(f"读取文件失败 {file_path}: {e}")
            return ""
    
    def _call_llm(self, prompt: str) -> str:
        """
        调用LLM API
        
        Args:
            prompt: 提示文本
            
        Returns:
            LLM响应
        """
        if not self.config.is_qwen_available():
            raise Exception("通义千问API不可用")
        
        try:
            response = self.config.qwen_client.chat.completions.create(
                model="qwen-flash",
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=3000
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            raise Exception(f"LLM API调用失败: {e}")
    
    def _parse_llm_response(self, response: str) -> Dict:
        """
        解析LLM响应
        
        Args:
            response: LLM响应文本
            
        Returns:
            解析后的字典
        """
        try:
            # 尝试直接解析JSON
            return json.loads(response)
        except json.JSONDecodeError:
            # 尝试提取JSON部分
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                try:
                    return json.loads(json_match.group())
                except json.JSONDecodeError:
                    pass
            
            # 如果都失败了，返回空结果
            print(f"无法解析LLM响应: {response}")
            return {"relevant_snippets": []}
    
    def _fallback_analysis(self, text_snippets: List[TextSnippet], 
                          max_snippets: int) -> List[RelevantSnippet]:
        """
        降级分析方法（当LLM不可用时）
        
        Args:
            text_snippets: 文本片段列表
            max_snippets: 最大返回片段数
            
        Returns:
            相关文本片段列表
        """
        relevant_snippets = []
        
        for i, snippet in enumerate(text_snippets[:max_snippets]):
            relevant_snippet = RelevantSnippet(
                content=snippet.content,
                source_title=snippet.source_title,
                source_path=snippet.source_path,
                relevance_score=snippet.relevance_score,  # 使用原始匹配分数
                reason="基于关键词匹配的相关性"
            )
            relevant_snippets.append(relevant_snippet)
        
        return relevant_snippets
    
    def analyze_single_document(self, query: str, document_content: str, 
                              source_title: str, source_path: str,
                              chunk_size: int = 1000) -> List[RelevantSnippet]:
        """
        分析单个文档的相关性
        
        Args:
            query: 用户查询
            document_content: 文档内容
            source_title: 文档标题
            source_path: 文档路径
            chunk_size: 文本片段大小
            
        Returns:
            相关文本片段列表
        """
        # 将文档分割成片段
        from text_retriever import TextRetriever
        retriever = TextRetriever("")  # 临时实例，只用于分割文本
        chunks = retriever.split_text_into_chunks(document_content, chunk_size)
        
        # 创建TextSnippet对象
        text_snippets = []
        for chunk in chunks:
            snippet = TextSnippet(
                content=chunk,
                source_title=source_title,
                source_path=source_path,
                relevance_score=1.0  # 默认分数
            )
            text_snippets.append(snippet)
        
        # 分析相关性
        return self.analyze_text_relevance(query, text_snippets)
    
    def get_statistics(self) -> Dict:
        """
        获取分析器统计信息
        
        Returns:
            统计信息字典
        """
        return {
            'llm_available': self.config.is_qwen_available(),
            'api_key_configured': bool(self.config.DASHSCOPE_API_KEY),
            'model': 'qwen-flash'
        }