#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文本召回器
从markdown文献原文中读取内容，结合查询和LLM分析，返回最相关的文本片段

作者: Assistant
创建时间: 2025-01-21
"""

import os
import json
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass


@dataclass
class TextSnippet:
    """
    文本片段数据类
    """
    content: str  # 文本内容
    source_title: str  # 来源文献标题
    source_path: str  # 来源文件路径
    relevance_score: float = 0.0  # 相关性分数


class TextRetriever:
    """
    文本召回器
    
    功能:
    1. 读取markdown文献原文
    2. 将文本分割成合适的片段
    3. 为后续LLM分析准备数据
    """
    
    def __init__(self, metadata_path: str):
        """
        初始化文本召回器
        
        Args:
            metadata_path: 元数据文件路径
        """
        self.metadata_path = metadata_path
        self.papers_metadata = self._load_metadata()
    
    def _load_metadata(self) -> List[Dict]:
        """
        加载文献元数据
        
        Returns:
            文献元数据列表
        """
        try:
            with open(self.metadata_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get('papers', [])
        except Exception as e:
            print(f"加载元数据失败: {e}")
            return []
    
    def read_markdown_file(self, file_path: str) -> Optional[str]:
        """
        读取markdown文件内容
        
        Args:
            file_path: 文件路径
            
        Returns:
            文件内容，如果读取失败返回None
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            print(f"读取文件失败 {file_path}: {e}")
            return None
    
    def split_text_into_chunks(self, text: str, chunk_size: int = 1000, overlap: int = 200) -> List[str]:
        """
        将文本分割成重叠的片段
        
        Args:
            text: 原始文本
            chunk_size: 每个片段的大小（字符数）
            overlap: 片段间的重叠大小
            
        Returns:
            文本片段列表
        """
        if not text:
            return []
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + chunk_size
            chunk = text[start:end]
            
            # 如果不是最后一个片段，尝试在句号处断开
            if end < len(text):
                last_period = chunk.rfind('。')
                last_newline = chunk.rfind('\n')
                break_point = max(last_period, last_newline)
                
                if break_point > chunk_size * 0.7:  # 如果断点位置合理
                    chunk = chunk[:break_point + 1]
                    end = start + break_point + 1
            
            chunks.append(chunk.strip())
            start = end - overlap
            
            if start >= len(text):
                break
        
        return [chunk for chunk in chunks if chunk]  # 过滤空片段
    
    def get_literature_content(self, paper_ids: List[str] = None) -> List[Tuple[str, str, str]]:
        """
        获取指定文献的内容
        
        Args:
            paper_ids: 文献ID列表，如果为None则获取所有文献
            
        Returns:
            (标题, 内容, 文件路径) 的列表
        """
        results = []
        
        for paper in self.papers_metadata:
            # 如果指定了paper_ids，只处理指定的文献
            if paper_ids and paper.get('file_id') not in paper_ids:
                continue
            
            title = paper.get('title', '未知标题')
            markdown_path = paper.get('markdown_path')
            
            if not markdown_path or not os.path.exists(markdown_path):
                print(f"警告: 文件不存在或路径无效: {markdown_path}")
                continue
            
            content = self.read_markdown_file(markdown_path)
            if content:
                results.append((title, content, markdown_path))
        
        return results
    
    def prepare_text_snippets(self, literature_results: List[Tuple[str, float, Dict, str]], 
                            chunk_size: int = 1000) -> List[TextSnippet]:
        """
        为匹配的文献准备文本片段
        
        Args:
            literature_results: 文献匹配结果 [(title, score, metadata, path), ...]
            chunk_size: 文本片段大小
            
        Returns:
            文本片段列表
        """
        snippets = []
        
        for title, score, metadata, original_path in literature_results:
            markdown_path = metadata.get('markdown_path')
            
            if not markdown_path or not os.path.exists(markdown_path):
                continue
            
            content = self.read_markdown_file(markdown_path)
            if not content:
                continue
            
            # 分割文本
            chunks = self.split_text_into_chunks(content, chunk_size)
            
            # 创建文本片段对象
            for chunk in chunks:
                snippet = TextSnippet(
                    content=chunk,
                    source_title=title,
                    source_path=markdown_path,
                    relevance_score=score
                )
                snippets.append(snippet)
        
        return snippets
    
    def get_statistics(self) -> Dict:
        """
        获取文本召回器统计信息
        
        Returns:
            统计信息字典
        """
        total_papers = len(self.papers_metadata)
        papers_with_markdown = sum(1 for p in self.papers_metadata 
                                 if p.get('markdown_path') and os.path.exists(p.get('markdown_path', '')))
        
        return {
            'total_papers': total_papers,
            'papers_with_markdown': papers_with_markdown,
            'papers_without_markdown': total_papers - papers_with_markdown
        }