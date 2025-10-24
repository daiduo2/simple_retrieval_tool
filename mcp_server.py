"""
MCP服务器包装
使用FastMCP将文本检索工具包装为MCP服务
"""

import asyncio
from typing import List, Dict, Any, Optional
from pathlib import Path
import json

from fastmcp import FastMCP
from config import Config
from keyword_matcher import KeywordMatcher
from keyword_expander import KeywordExpander
from text_retriever import TextRetriever
from llm_text_analyzer import LLMTextAnalyzer
from metadata_extractor import MetadataExtractor

# 创建FastMCP应用
app = FastMCP("Literature Retrieval Tool")

# 全局变量存储组件实例
_config = None
_keyword_matcher = None
_keyword_expander = None
_text_retriever = None
_llm_analyzer = None
_metadata_extractor = None

def _initialize_components():
    """
    初始化所有组件，支持实时元信息构建
    """
    global _config, _keyword_matcher, _keyword_expander, _text_retriever, _llm_analyzer, _metadata_extractor
    
    try:
        # 初始化配置
        _config = Config()
        
        # 验证文献路径
        if not _config.validate_literature_paths():
            raise ValueError("文献目录路径无效，请检查环境变量 LITERATURE_ROOT_DIR 设置")
        
        # 获取文献路径
        markdown_dir, compression_dir = _config.get_literature_paths()
        
        # 使用正确的元数据文件路径
        metadata_json_path = Path(markdown_dir).parent / "metadata.json"
        
        # 检查元数据文件是否存在，如果不存在则实时构建
        if not metadata_json_path.exists():
            print(f"元数据文件不存在: {metadata_json_path}")
            print("正在实时构建元信息...")
            
            # 初始化元数据提取器
            _metadata_extractor = MetadataExtractor(
                _config.markdown_dir,
                _config.compression_dir,
                str(metadata_json_path.parent)  # 输出目录
            )
            
            # 执行元数据提取
            metadata_list = _metadata_extractor.extract_all_metadata()
            
            # 保存到指定路径
            _metadata_extractor.save_metadata_to_json(metadata_list, "metadata.json")
            
            print(f"元信息构建完成，共处理 {len(metadata_list)} 个文献")
            
            # 验证文件是否成功创建
            if not metadata_json_path.exists():
                raise FileNotFoundError(f"元数据文件构建失败: {metadata_json_path}")
        
        # 初始化各个组件 - 使用与原始main.py相同的方式
        _keyword_matcher = KeywordMatcher(str(metadata_json_path))
        _keyword_expander = KeywordExpander()
        _text_retriever = TextRetriever(str(metadata_json_path))
        _llm_analyzer = LLMTextAnalyzer()
        
        # 如果元数据提取器还未初始化，则初始化它
        if _metadata_extractor is None:
            _metadata_extractor = MetadataExtractor(
                _config.markdown_dir,
                _config.compression_dir,
                str(metadata_json_path.parent)
            )
        
        return True
        
    except Exception as e:
        print(f"组件初始化失败: {e}")
        return False

def _search_literature_impl(query: str, max_results: int = 10) -> Dict[str, Any]:
    """
    文献搜索的实现函数，支持实时元信息构建
    
    Args:
        query: 搜索查询
        max_results: 最大返回结果数
    
    Returns:
        dict: 搜索结果
    """
    global _keyword_matcher, _text_retriever, _config, _metadata_extractor
    
    if not _initialize_components():
        return {"error": "组件初始化失败"}
    
    try:
        # 检查关键词匹配器是否可用
        if _keyword_matcher is None:
            return {"error": "关键词匹配器未初始化"}
            
        # 使用关键词匹配器搜索文献
        results = _keyword_matcher.search(query, top_k=max_results)
        
        # 如果没有搜索结果，可能是元数据过时，尝试重新构建
        if not results:
            print("未找到搜索结果，检查是否需要重新构建元信息...")
            
            # 获取文献路径
            markdown_dir, compression_dir = _config.get_literature_paths()
            metadata_json_path = Path(markdown_dir).parent / "metadata.json"
            
            # 检查是否有新的文献文件
            markdown_files = list(Path(markdown_dir).glob("*.md"))
            compression_files = list(Path(compression_dir).glob("*.md"))
            
            if markdown_files or compression_files:
                print(f"发现 {len(markdown_files)} 个markdown文件和 {len(compression_files)} 个压缩文件")
                print("正在重新构建元信息...")
                
                # 重新提取元数据
                metadata_list = _metadata_extractor.extract_all_metadata()
                
                # 保存到指定路径
                _metadata_extractor.save_metadata_to_json(metadata_list, "metadata.json")
                
                print(f"元信息重新构建完成，共处理 {len(metadata_list)} 个文献")
                
                # 重新初始化关键词匹配器
                _keyword_matcher = KeywordMatcher(str(metadata_json_path))
                _text_retriever = TextRetriever(str(metadata_json_path))
                
                # 重新搜索
                results = _keyword_matcher.search(query, top_k=max_results)
        
        # 格式化结果
        formatted_results = []
        for title, score, metadata, original_path in results:
            formatted_results.append({
                "title": title,
                "relevance_score": float(score),
                "file_id": metadata.get('file_id', ''),
                "introduction": metadata.get('introduction', ''),
                "markdown_path": metadata.get('markdown_path', ''),
                "compression_path": metadata.get('compression_path', '')
            })
        
        return {
            "query": query,
            "total_results": len(formatted_results),
            "results": formatted_results
        }
    
    except Exception as e:
        return {"error": f"搜索失败: {str(e)}"}


@app.tool()
def search_literature(query: str, max_results: int = 10) -> Dict[str, Any]:
    """
    搜索相关文献，支持实时元信息构建
    
    Args:
        query: 搜索查询
        max_results: 最大返回结果数
    
    Returns:
        dict: 搜索结果
    """
    return _search_literature_impl(query, max_results)


def _smart_text_retrieval_impl(query: str, max_snippets: int = 5) -> Dict[str, Any]:
    """
    智能文本检索的实现函数，支持实时元信息构建
    
    Args:
        query: 搜索查询
        max_snippets: 最大返回片段数
    
    Returns:
        dict: 检索结果
    """
    global _keyword_matcher, _text_retriever, _config, _metadata_extractor, _llm_analyzer
    
    if not _initialize_components():
        return {"error": "组件初始化失败"}
    
    try:
        # 检查关键词匹配器是否可用
        if _keyword_matcher is None:
            return {"error": "关键词匹配器未初始化"}
        
        # 扩展关键词 - 使用正确的方法
        expansion_result = _keyword_expander.process_query(query, use_llm=True, use_synonyms=True)
        expanded_keywords = expansion_result['all_keywords']
        
        # 使用LLM分析获取更多关键词 - 移除重复逻辑，已在expansion_result中包含
        # llm_keywords = []
        # if _config.is_qwen_available():
        #     llm_keywords = _llm_analyzer.extract_keywords(query)
        
        # 合并所有关键词 - 使用expansion_result中的关键词
        all_keywords = expanded_keywords + [query]
        
        # 搜索相关文献
        literature_results = _keyword_matcher.search(" ".join(all_keywords), top_k=20)
        
        # 如果没有搜索结果，尝试重新构建元信息
        if not literature_results:
            print("智能检索未找到结果，检查是否需要重新构建元信息...")
            
            # 获取文献路径
            markdown_dir, compression_dir = _config.get_literature_paths()
            metadata_json_path = Path(markdown_dir).parent / "metadata.json"
            
            # 检查是否有新的文献文件
            markdown_files = list(Path(markdown_dir).glob("*.md"))
            compression_files = list(Path(compression_dir).glob("*.md"))
            
            if markdown_files or compression_files:
                print(f"发现 {len(markdown_files)} 个markdown文件和 {len(compression_files)} 个压缩文件")
                print("正在重新构建元信息...")
                
                # 重新提取元数据
                metadata_list = _metadata_extractor.extract_all_metadata()
                
                # 保存到指定路径
                _metadata_extractor.save_metadata_to_json(metadata_list, "metadata.json")
                
                print(f"元信息重新构建完成，共处理 {len(metadata_list)} 个文献")
                
                # 重新初始化组件
                _keyword_matcher = KeywordMatcher(str(metadata_json_path))
                _text_retriever = TextRetriever(str(metadata_json_path))
                
                # 重新搜索
                literature_results = _keyword_matcher.search(" ".join(all_keywords), top_k=20)
        
        # 使用LLMTextAnalyzer进行智能文本分析 - 修复核心错误
        relevant_snippets = _llm_analyzer.analyze_full_text_relevance(
            query, 
            literature_results,  # 直接传递文献搜索结果
            max_snippets
        )
        
        # 格式化结果 - 适配LLMTextAnalyzer返回的RelevantSnippet对象
        formatted_snippets = []
        for snippet in relevant_snippets:
            formatted_snippets.append({
                "source_title": snippet.source_title,
                "relevance_score": float(snippet.relevance_score),
                "reason": snippet.reason,
                "content": snippet.content
            })
        
        return {
            "query": query,
            "expanded_keywords": expanded_keywords,
            "llm_keywords": expansion_result.get('llm_keywords', []),
            "total_literature": len(literature_results),
            "total_snippets": len(formatted_snippets),
            "relevant_snippets": formatted_snippets
        }
    
    except Exception as e:
        return {"error": f"智能检索失败: {str(e)}"}


@app.tool()
def smart_text_retrieval(query: str, max_snippets: int = 5) -> Dict[str, Any]:
    """
    智能文本检索，支持实时元信息构建
    
    Args:
        query: 搜索查询
        max_snippets: 最大返回片段数
    
    Returns:
        dict: 检索结果
    """
    return _smart_text_retrieval_impl(query, max_snippets)


def _extract_metadata_impl() -> Dict[str, Any]:
    """
    元信息提取的实现函数
    
    Returns:
        dict: 提取结果
    """
    if not _initialize_components():
        return {"error": "组件初始化失败"}
    
    try:
        # 提取所有元数据
        metadata_list = _metadata_extractor.extract_all_metadata()
        
        # 获取提取统计信息 - 使用正确的方法
        stats = _metadata_extractor.generate_summary_report(metadata_list)
        
        # 返回结果，包含元数据样本
        sample_metadata = metadata_list[:3] if metadata_list else []
        
        return {
            "total_files": len(metadata_list),
            "extraction_stats": stats,
            "sample_metadata": sample_metadata,
            "message": f"成功提取 {len(metadata_list)} 个文献的元信息"
        }
    
    except Exception as e:
        return {"error": f"元信息提取失败: {str(e)}"}


@app.tool()
def extract_metadata() -> Dict[str, Any]:
    """
    提取文献元信息
    
    Returns:
        dict: 提取结果
    """
    return _extract_metadata_impl()


@app.tool()
def get_system_status() -> Dict[str, Any]:
    """
    获取系统状态信息
    
    Returns:
        dict: 系统状态
    """
    if not _initialize_components():
        return {"error": "组件初始化失败"}
    
    try:
        # 获取配置统计
        config_stats = _config.get_stats()
        
        # 获取文献统计
        literature_stats = _keyword_matcher.get_statistics()
        
        # 获取文本检索器统计
        retriever_stats = _text_retriever.get_statistics()
        
        return {
            "system_ready": True,
            "config": config_stats,
            "literature_database": literature_stats,
            "text_retriever": retriever_stats,
            "qwen_api_available": _config.is_qwen_available()
        }
    
    except Exception as e:
        return {"error": f"获取系统状态失败: {str(e)}"}


@app.tool()
def expand_keywords(query: str) -> Dict[str, Any]:
    """
    扩展查询关键词
    
    Args:
        query: 原始查询
    
    Returns:
        dict: 关键词扩展结果
    """
    if not _initialize_components():
        return {"error": "组件初始化失败"}
    
    try:
        # 处理查询并扩展关键词
        result = _keyword_expander.process_query(query)
        
        return {
            "original_query": result['original_query'],
            "llm_keywords": result['llm_keywords'],
            "synonym_keywords": result['synonym_keywords'],
            "all_keywords": result['all_keywords']
        }
    
    except Exception as e:
        return {"error": f"关键词扩展失败: {str(e)}"}

# 启动函数
def main():
    """
    启动MCP服务器
    """
    print("启动文献检索工具MCP服务器...")
    
    # 初始化组件
    if _initialize_components():
        print("组件初始化成功")
        print(f"文献根目录: {_config.literature_root}")
        print(f"Markdown目录: {_config.markdown_dir}")
        print(f"压缩文件目录: {_config.compression_dir}")
    else:
        print("组件初始化失败，请检查配置")
        return
    
    # 运行服务器
    app.run()

if __name__ == "__main__":
    main()