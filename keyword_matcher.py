"""
关键词匹配模块
基于JSONL元数据实现query与文献的关键词匹配
"""

import json
import re
from typing import List, Dict, Tuple
from collections import Counter
import math


class KeywordMatcher:
    """
    关键词匹配器
    实现基于元数据字段的关键词匹配功能
    """
    
    def __init__(self, json_path: str):
        """
        初始化关键词匹配器
        
        Args:
            json_path: JSON元数据文件路径（支持新的实时元信息提取器格式）
        """
        self.json_path = json_path
        self.metadata_list = []
        self.load_metadata()
    
    def load_metadata(self):
        """
        加载JSON元数据文件（支持新格式）
        """
        try:
            with open(self.json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
            # 检查是否为新的JSON格式（包含papers字段）
            if 'papers' in data:
                self.metadata_list = data['papers']
                print(f"成功加载 {len(self.metadata_list)} 条文献元数据（新格式）")
            else:
                # 兼容旧的JSONL格式
                self.metadata_list = [data] if isinstance(data, dict) else data
                print(f"成功加载 {len(self.metadata_list)} 条文献元数据（兼容格式）")
                
        except Exception as e:
            print(f"加载元数据文件失败: {e}")
            self.metadata_list = []
    
    def preprocess_text(self, text: str) -> List[str]:
        """
        文本预处理：分词、去标点、转小写
        
        Args:
            text: 输入文本
            
        Returns:
            处理后的词汇列表
        """
        if not text:
            return []
        
        # 转小写
        text = text.lower()
        
        # 去除标点符号，保留字母、数字、空格和中文字符
        text = re.sub(r'[^\w\s\u4e00-\u9fff]', ' ', text)
        
        # 分词（简单按空格分割）
        words = text.split()
        
        # 过滤长度小于2的词
        words = [word for word in words if len(word) >= 2]
        
        return words
    
    def extract_keywords_from_metadata(self, metadata: Dict) -> List[str]:
        """
        从元数据中提取关键词（支持新的JSON格式）
        
        Args:
            metadata: 文献元数据
            
        Returns:
            关键词列表
        """
        keywords = []
        
        # 从标题提取
        if 'title' in metadata and metadata['title']:
            title_words = self.preprocess_text(metadata['title'])
            keywords.extend(title_words)
        
        # 从introduction提取（新格式的主要内容字段）
        if 'introduction' in metadata and metadata['introduction']:
            intro_words = self.preprocess_text(metadata['introduction'])
            keywords.extend(intro_words[:150])  # 限制词数避免过长
        
        # 兼容旧格式：从摘要提取
        if 'abstractText' in metadata and metadata['abstractText']:
            abstract_words = self.preprocess_text(metadata['abstractText'])
            keywords.extend(abstract_words[:100])
        
        # 兼容旧格式：从作者姓名提取
        if 'authors' in metadata and metadata['authors']:
            for author in metadata['authors']:
                if 'authorName' in author:
                    author_words = self.preprocess_text(author['authorName'])
                    keywords.extend(author_words)
        
        # 兼容旧格式：从期刊名称提取
        if 'sources' in metadata and metadata['sources']:
            for source in metadata['sources']:
                if 'journalName' in source:
                    journal_words = self.preprocess_text(source['journalName'])
                    keywords.extend(journal_words)
        
        return keywords
    
    def calculate_field_match_score(self, query_words: List[str], metadata: Dict) -> float:
        """
        计算查询与元数据的字段匹配分数
        
        Args:
            query_words: 查询关键词列表
            metadata: 文献元数据
            
        Returns:
            匹配分数
        """
        if not query_words:
            return 0.0
        
        # 各字段权重
        field_weights = {
            'title': 0.4,
            'abstract': 0.3,
            'authors': 0.2,
            'journal': 0.1
        }
        
        total_score = 0.0
        
        # 标题匹配
        if 'title' in metadata and metadata['title']:
            title_words = self.preprocess_text(metadata['title'])
            title_score = self.calculate_word_overlap_score(query_words, title_words)
            total_score += title_score * field_weights['title']
        
        # 摘要匹配
        if 'abstractText' in metadata and metadata['abstractText']:
            abstract_words = self.preprocess_text(metadata['abstractText'])
            abstract_score = self.calculate_word_overlap_score(query_words, abstract_words)
            total_score += abstract_score * field_weights['abstract']
        
        # 作者匹配
        if 'authors' in metadata and metadata['authors']:
            author_words = []
            for author in metadata['authors']:
                if 'authorName' in author:
                    author_words.extend(self.preprocess_text(author['authorName']))
            if author_words:
                author_score = self.calculate_word_overlap_score(query_words, author_words)
                total_score += author_score * field_weights['authors']
        
        # 期刊匹配
        if 'sources' in metadata and metadata['sources']:
            journal_words = []
            for source in metadata['sources']:
                if 'journalName' in source:
                    journal_words.extend(self.preprocess_text(source['journalName']))
            if journal_words:
                journal_score = self.calculate_word_overlap_score(query_words, journal_words)
                total_score += journal_score * field_weights['journal']
        
        return total_score
    
    def calculate_word_overlap_score(self, query_words: List[str], text_words: List[str]) -> float:
        """
        计算词汇重叠分数
        
        Args:
            query_words: 查询词汇列表
            text_words: 文本词汇列表
            
        Returns:
            重叠分数 (0-1之间)
        """
        if not query_words or not text_words:
            return 0.0
        
        query_set = set(query_words)
        text_set = set(text_words)
        
        # 计算交集
        intersection = query_set.intersection(text_set)
        
        if not intersection:
            return 0.0
        
        # 使用Jaccard相似度
        union = query_set.union(text_set)
        jaccard_score = len(intersection) / len(union)
        
        # 考虑查询覆盖率
        query_coverage = len(intersection) / len(query_set)
        
        # 综合分数
        final_score = (jaccard_score + query_coverage) / 2
        
        return final_score
    
    def search(self, query: str, top_k: int = 2) -> List[Tuple[str, float, Dict, str]]:
        """
        执行关键词匹配搜索
        
        Args:
            query: 用户查询
            top_k: 返回结果数量
            
        Returns:
            匹配结果列表，每个元素为(标题, 分数, 元数据, 原文路径)
        """
        if not query.strip():
            return []
        
        # 预处理查询
        query_words = self.preprocess_text(query)
        if not query_words:
            return []
        
        # 计算每个文献的匹配分数
        results = []
        for metadata in self.metadata_list:
            score = self.calculate_field_match_score(query_words, metadata)
            if score > 0:
                title = metadata.get('title', 'Unknown Title')
                # 获取原文路径
                original_path = metadata.get('markdown_path', '路径未知')
                results.append((title, score, metadata, original_path))
        
        # 按分数排序
        results.sort(key=lambda x: x[1], reverse=True)
        
        # 返回Top-K结果
        return results[:top_k]
    
    def get_statistics(self) -> Dict:
        """
        获取数据统计信息（支持新格式）
        
        Returns:
            统计信息字典
        """
        if not self.metadata_list:
            return {"total_papers": 0}
        
        stats = {
            "total_papers": len(self.metadata_list),
            "papers_with_title": sum(1 for m in self.metadata_list if m.get('title')),
            "papers_with_introduction": sum(1 for m in self.metadata_list if m.get('introduction')),
            "papers_with_markdown_path": sum(1 for m in self.metadata_list if m.get('markdown_path')),
            # 兼容旧格式统计
            "papers_with_abstract": sum(1 for m in self.metadata_list if m.get('abstractText')),
            "papers_with_authors": sum(1 for m in self.metadata_list if m.get('authors')),
            "papers_with_journal": sum(1 for m in self.metadata_list if m.get('sources'))
        }
        
        return stats


def main():
    """
    测试函数
    """
    # 测试用的JSONL文件路径
    jsonl_path = r"e:\cli\InterdisciplinaryAgent-mcp-giiisp\downloads\2025-08-04_00-03-59.jsonl"
    
    # 创建匹配器
    matcher = KeywordMatcher(jsonl_path)
    
    # 显示统计信息
    stats = matcher.get_statistics()
    print("数据统计信息:")
    for key, value in stats.items():
        print(f"  {key}: {value}")
    print()
    
    # 测试查询
    test_queries = [
        "machine learning",
        "neural network",
        "robotics control",
        "computer vision"
    ]
    
    for query in test_queries:
        print(f"查询: '{query}'")
        results = matcher.search(query, top_k=2)
        
        if results:
            for i, (title, score, metadata) in enumerate(results, 1):
                print(f"  {i}. 标题: {title}")
                print(f"     分数: {score:.4f}")
                print(f"     作者: {', '.join([a.get('authorName', '') for a in metadata.get('authors', [])])}")
                print()
        else:
            print("  未找到相关文献")
            print()


if __name__ == "__main__":
    main()