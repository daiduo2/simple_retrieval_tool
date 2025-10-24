"""
关键词扩展模块
基于LLM的智能关键词扩展功能
"""

import json
import ast
import re
from typing import List, Dict, Optional
from config import config


class KeywordExpander:
    """
    关键词扩展器
    使用LLM对查询语句进行关键词扩展
    """
    
    def __init__(self):
        """
        初始化关键词扩展器
        """
        self.config = config
        
        # 关键词扩展提示模板
        self.expansion_prompt_template = """
# 任务定义
给定查询语句 '{query}'，请生成5个简洁、技术性强、创新的英文关键词或解决方案，这些关键词应该与查询主题直接相关。

# 要求
1. 关键词必须是英文，不允许中文
2. 关键词应该是学术术语或专业概念
3. 优先选择名词和名词短语
4. 避免过于通用的词汇
5. 关键词应该有助于文献检索
6. 使用标准的英文学术术语

# 输出格式
["keyword1", "keyword2", "keyword3", "keyword4", "keyword5"]

# 示例
输入: "机器学习在医疗诊断中的应用"
输出: ["machine learning", "medical diagnosis", "deep learning", "artificial intelligence", "clinical decision support"]

请只返回JSON数组格式的英文关键词，不要其他解释。
"""
    
    def expand_keywords_with_llm(self, query: str, max_keywords: int = 5) -> List[str]:
        """
        使用LLM扩展关键词
        
        Args:
            query: 用户查询语句
            max_keywords: 最大关键词数量
            
        Returns:
            扩展后的关键词列表
        """
        if not query.strip():
            return []
        
        try:
            # 使用通义千问
            if self.config.is_qwen_available():
                return self._call_qwen(query, max_keywords)
            else:
                print("警告: 未配置可用的LLM API，使用基础关键词提取")
                return self._extract_keywords_fallback(query, max_keywords)
                
        except Exception as e:
            print(f"LLM关键词扩展失败: {e}")
            return self._extract_keywords_fallback(query, max_keywords)
    
    def _call_qwen(self, query: str, max_keywords: int) -> List[str]:
        """
        调用通义千问API进行关键词扩展
        
        Args:
            query: 查询语句
            max_keywords: 最大关键词数量
            
        Returns:
            关键词列表
        """
        prompt = self.expansion_prompt_template.format(query=query)
        
        messages = [
            {"role": "system", "content": "你是一个专业的学术研究助手，擅长从查询语句中提取和扩展关键词。"},
            {"role": "user", "content": prompt}
        ]
        
        response = self.config.qwen_client.chat.completions.create(
            model="qwen-flash",
            messages=messages,
            temperature=0.7,
            max_tokens=200
        )
        
        result = response.choices[0].message.content.strip()
        
        # 解析JSON格式的关键词
        try:
            # 尝试直接解析JSON
            keywords = json.loads(result)
            if isinstance(keywords, list):
                return [kw.strip() for kw in keywords if kw.strip()][:max_keywords]
        except json.JSONDecodeError:
            pass
        
        # 尝试使用ast.literal_eval解析
        try:
            keywords = ast.literal_eval(result)
            if isinstance(keywords, list):
                return [str(kw).strip() for kw in keywords if str(kw).strip()][:max_keywords]
        except (ValueError, SyntaxError):
            pass
        
        # 如果解析失败，尝试从文本中提取关键词
        return self._extract_from_text(result, max_keywords)
    
    def _extract_from_text(self, text: str, max_keywords: int) -> List[str]:
        """
        从文本中提取关键词（备用方法）
        
        Args:
            text: 包含关键词的文本
            max_keywords: 最大关键词数量
            
        Returns:
            关键词列表
        """
        # 尝试匹配引号内的内容
        quoted_matches = re.findall(r'["\']([^"\']+)["\']', text)
        if quoted_matches:
            return quoted_matches[:max_keywords]
        
        # 尝试匹配逗号分隔的内容
        comma_separated = [item.strip() for item in text.split(',')]
        if len(comma_separated) > 1:
            return comma_separated[:max_keywords]
        
        # 最后尝试按行分割
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        return lines[:max_keywords]
    
    def _extract_keywords_fallback(self, query: str, max_keywords: int) -> List[str]:
        """
        备用关键词提取方法（基于规则）
        
        Args:
            query: 查询语句
            max_keywords: 最大关键词数量
            
        Returns:
            关键词列表
        """
        # 基础的关键词提取：分词并过滤
        words = re.findall(r'\b[\u4e00-\u9fff]+\b|\b[a-zA-Z]+\b', query)
        
        # 过滤停用词和短词
        stop_words = {'的', '在', '和', '与', '或', '及', '等', '中', '上', '下', '前', '后', 
                     'the', 'in', 'and', 'or', 'of', 'to', 'for', 'with', 'on', 'at'}
        
        keywords = []
        for word in words:
            if len(word) > 1 and word.lower() not in stop_words:
                keywords.append(word)
        
        # 去重并限制数量
        unique_keywords = list(dict.fromkeys(keywords))
        return unique_keywords[:max_keywords]
    
    def expand_with_synonyms(self, keywords: List[str]) -> List[str]:
        """
        基于同义词映射扩展关键词
        
        Args:
            keywords: 原始关键词列表
            
        Returns:
            扩展后的关键词列表
        """
        # 基础同义词映射
        synonym_map = {
            '机器学习': ['machine learning', 'ML', '人工智能', 'AI'],
            'machine learning': ['机器学习', 'ML', '人工智能'],
            '深度学习': ['deep learning', 'DL', '神经网络'],
            'deep learning': ['深度学习', 'DL', '神经网络'],
            '人工智能': ['artificial intelligence', 'AI', '机器学习'],
            'artificial intelligence': ['人工智能', 'AI', '机器学习'],
            '神经网络': ['neural network', 'NN', '深度学习'],
            'neural network': ['神经网络', 'NN', '深度学习'],
            '自然语言处理': ['natural language processing', 'NLP', '文本处理'],
            'natural language processing': ['自然语言处理', 'NLP', '文本处理'],
            '计算机视觉': ['computer vision', 'CV', '图像处理'],
            'computer vision': ['计算机视觉', 'CV', '图像处理'],
            '数据挖掘': ['data mining', '数据分析', 'data analysis'],
            'data mining': ['数据挖掘', '数据分析', 'data analysis'],
            '算法': ['algorithm', 'algorithms', '方法'],
            'algorithm': ['算法', 'algorithms', '方法'],
            '模型': ['model', 'models', '建模'],
            'model': ['模型', 'models', '建模'],
            '优化': ['optimization', 'optimize', '改进'],
            'optimization': ['优化', 'optimize', '改进']
        }
        
        expanded_keywords = set(keywords)
        
        for keyword in keywords:
            keyword_lower = keyword.lower()
            if keyword_lower in synonym_map:
                expanded_keywords.update(synonym_map[keyword_lower])
            elif keyword in synonym_map:
                expanded_keywords.update(synonym_map[keyword])
        
        return list(expanded_keywords)
    
    def process_query(self, query: str, use_llm: bool = True, use_synonyms: bool = True) -> Dict[str, List[str]]:
        """
        处理查询语句，返回扩展后的关键词
        
        Args:
            query: 用户查询语句
            use_llm: 是否使用LLM扩展
            use_synonyms: 是否使用同义词扩展
            
        Returns:
            包含不同类型关键词的字典
        """
        result = {
            'original_query': query,
            'llm_keywords': [],
            'synonym_keywords': [],
            'all_keywords': []
        }
        
        # LLM关键词扩展
        if use_llm:
            result['llm_keywords'] = self.expand_keywords_with_llm(query)
        
        # 基础关键词提取
        basic_keywords = self._extract_keywords_fallback(query, 10)
        
        # 同义词扩展
        if use_synonyms:
            all_keywords = result['llm_keywords'] + basic_keywords
            result['synonym_keywords'] = self.expand_with_synonyms(all_keywords)
        
        # 合并所有关键词并去重
        all_keywords = result['llm_keywords'] + basic_keywords + result['synonym_keywords']
        result['all_keywords'] = list(dict.fromkeys(all_keywords))  # 保持顺序的去重
        
        return result