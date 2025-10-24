"""简化文本召回工具主程序
提供命令行接口进行文献检索和元信息提取
"""

import sys
import os
from pathlib import Path
from keyword_matcher import KeywordMatcher
from metadata_extractor import MetadataExtractor
from keyword_expander import KeywordExpander
from text_retriever import TextRetriever
from llm_text_analyzer import LLMTextAnalyzer


def show_menu():
    """
    显示主菜单
    """
    print("\n" + "=" * 60)
    print("文献召回与元信息提取工具")
    print("=" * 60)
    print("请选择功能:")
    print("1. 提取文献元信息 (从原文和压缩文件)")
    print("2. 文献关键词检索")
    print("3. 智能查询 (LLM关键词扩展)")
    print("4. 文本召回 (LLM原文分析)")
    print("5. 查看现有元数据统计")
    print("6. 退出")
    print("=" * 60)


def extract_metadata_mode():
    """
    元数据提取模式
    """
    print("=" * 60)
    print("元数据提取模式")
    print("=" * 60)
    
    # 使用配置中的路径
    config = Config()
    
    # 验证路径
    if not config.validate_literature_paths():
        print("错误: 文献目录路径无效，请检查环境变量 LITERATURE_ROOT_DIR 设置")
        return False
    
    markdown_dir, compression_dir = config.get_literature_paths()
    
    print(f"Markdown目录: {markdown_dir}")
    print(f"压缩文件目录: {compression_dir}")
    
    try:
        # 创建提取器并运行
        extractor = MetadataExtractor(markdown_dir, compression_dir)
        output_path, report = extractor.run_extraction()
        
        print(f"\n✅ 元信息提取完成！")
        print(f"📁 输出文件: {output_path}")
        
        # 更新全局JSON路径
        global current_json_path
        current_json_path = str(output_path)
        
        return True
        
    except Exception as e:
        print(f"❌ 提取过程中出现错误: {e}")
        return False


def search_literature():
    """
    文献检索功能
    """
    # 检查是否有可用的元数据文件
    if not current_json_path or not os.path.exists(current_json_path):
        print("\n错误: 找不到元数据文件")
        print("请先运行元信息提取功能 (选项1) 或确保元数据文件存在")
        return
    
    print("\n" + "=" * 50)
    print("文献关键词检索")
    print("=" * 50)
    
    # 初始化匹配器
    print("正在加载元数据...")
    try:
        matcher = KeywordMatcher(current_json_path)
    except Exception as e:
        print(f"加载元数据失败: {e}")
        return
    
    # 显示统计信息
    stats = matcher.get_statistics()
    print(f"\n数据统计:")
    print(f"  总文献数: {stats['total_papers']}")
    print(f"  有标题的文献: {stats['papers_with_title']}")
    print(f"  有简介的文献: {stats['papers_with_introduction']}")
    print(f"  有原文路径的文献: {stats['papers_with_markdown_path']}")
    
    # 显示兼容性统计（如果有旧格式数据）
    if stats.get('papers_with_abstract', 0) > 0:
        print(f"  有摘要的文献: {stats['papers_with_abstract']}")
    if stats.get('papers_with_authors', 0) > 0:
        print(f"  有作者的文献: {stats['papers_with_authors']}")
    if stats.get('papers_with_journal', 0) > 0:
        print(f"  有期刊信息的文献: {stats['papers_with_journal']}")
    
    print("\n" + "=" * 50)
    print("开始交互式查询 (输入 'back' 返回主菜单)")
    print("=" * 50)
    
    while True:
        try:
            # 获取用户输入
            query = input("\n请输入查询关键词: ").strip()
            
            if not query:
                continue
            
            if query.lower() in ['back', '返回']:
                break
            
            # 执行搜索
            results = matcher.search(query, top_k=5)
            
            # 显示结果
            if results:
                print(f"\n找到 {len(results)} 篇最相关的文献:")
                print("-" * 80)
                
                for i, (title, score, metadata, original_path) in enumerate(results, 1):
                    print(f"\n{i}. 标题: {title}")
                    print(f"   匹配分数: {score:.4f}")
                    
                    # 显示原文路径（新功能）
                    print(f"   原文路径: {original_path}")
                    
                    # 显示文件ID
                    if metadata.get('file_id'):
                        print(f"   文件ID: {metadata['file_id']}")
                    
                    # 显示提取时间
                    if metadata.get('extracted_at'):
                        print(f"   提取时间: {metadata['extracted_at']}")
                    
                    # 兼容旧格式：显示作者信息
                    authors = metadata.get('authors', [])
                    if authors:
                        author_names = [a.get('authorName', '') for a in authors if a.get('authorName')]
                        if author_names:
                            print(f"   作者: {', '.join(author_names)}")
                    
                    # 兼容旧格式：显示期刊信息
                    sources = metadata.get('sources', [])
                    if sources and sources[0].get('journalName'):
                        print(f"   期刊: {sources[0]['journalName']}")
                    
                    # 兼容旧格式：显示发表日期
                    if metadata.get('publicationDate'):
                        print(f"   发表日期: {metadata['publicationDate']}")
                    
                    # 兼容旧格式：显示引用次数
                    if metadata.get('citedByCount'):
                        print(f"   引用次数: {metadata['citedByCount']}")
                    
                    # 兼容旧格式：显示DOI
                    if metadata.get('doi'):
                        print(f"   DOI: {metadata['doi']}")
                
                print("-" * 80)
            else:
                print("\n未找到相关文献，请尝试其他关键词")
                
        except KeyboardInterrupt:
            print("\n\n检索已中断")
            break
        except Exception as e:
            print(f"\n搜索过程中出现错误: {e}")


def smart_search_literature():
    """
    智能文献检索功能 (使用LLM关键词扩展)
    """
    # 检查是否有可用的元数据文件
    if not current_json_path or not os.path.exists(current_json_path):
        print("\n错误: 找不到元数据文件")
        print("请先运行元信息提取功能 (选项1) 或确保元数据文件存在")
        return
    
    print("\n" + "=" * 50)
    print("智能文献检索 (LLM关键词扩展)")
    print("=" * 50)
    
    # 初始化匹配器和关键词扩展器
    print("正在加载元数据和LLM配置...")
    try:
        matcher = KeywordMatcher(current_json_path)
        expander = KeywordExpander()
    except Exception as e:
        print(f"初始化失败: {e}")
        return
    
    # 显示统计信息
    stats = matcher.get_statistics()
    print(f"\n数据统计:")
    print(f"  总文献数: {stats['total_papers']}")
    print(f"  有标题的文献: {stats['papers_with_title']}")
    print(f"  有简介的文献: {stats['papers_with_introduction']}")
    print(f"  有原文路径的文献: {stats['papers_with_markdown_path']}")
    
    print("\n" + "=" * 50)
    print("智能查询模式 (输入 'back' 返回主菜单)")
    print("提示: 可以输入完整的查询语句，系统会自动扩展关键词")
    print("=" * 50)
    
    while True:
        try:
            # 获取用户输入
            query = input("\n请输入查询语句: ").strip()
            
            if not query:
                continue
            
            if query.lower() in ['back', '返回']:
                break
            
            print("\n正在进行关键词扩展...")
            
            # 使用LLM扩展关键词
            expansion_result = expander.process_query(query, use_llm=True, use_synonyms=True)
            
            # 显示扩展结果
            print(f"\n原始查询: {expansion_result['original_query']}")
            
            if expansion_result['llm_keywords']:
                print(f"LLM扩展关键词: {', '.join(expansion_result['llm_keywords'])}")
            
            if expansion_result['synonym_keywords']:
                print(f"同义词扩展: {', '.join(expansion_result['synonym_keywords'][:5])}...")  # 只显示前5个
            
            print(f"总关键词数: {len(expansion_result['all_keywords'])}")
            
            # 使用扩展后的关键词进行搜索
            print("\n正在搜索相关文献...")
            
            # 对每个关键词进行搜索并合并结果
            all_results = {}
            
            for keyword in expansion_result['all_keywords'][:10]:  # 限制关键词数量避免过多查询
                try:
                    results = matcher.search(keyword, top_k=3)
                    for title, score, metadata, original_path in results:
                        # 使用标题作为唯一标识符，累加分数
                        if title in all_results:
                            all_results[title] = (
                                title,
                                all_results[title][1] + score * 0.5,  # 后续匹配权重降低
                                metadata,
                                original_path
                            )
                        else:
                            all_results[title] = (title, score, metadata, original_path)
                except Exception as e:
                    print(f"搜索关键词 '{keyword}' 时出错: {e}")
                    continue
            
            # 按分数排序并显示结果
            if all_results:
                sorted_results = sorted(all_results.values(), key=lambda x: x[1], reverse=True)[:5]
                
                print(f"\n找到 {len(sorted_results)} 篇最相关的文献:")
                print("-" * 80)
                
                for i, (title, score, metadata, original_path) in enumerate(sorted_results, 1):
                    print(f"\n{i}. 标题: {title}")
                    print(f"   综合匹配分数: {score:.4f}")
                    
                    # 显示原文路径
                    print(f"   原文路径: {original_path}")
                    
                    # 显示文件ID
                    if metadata.get('file_id'):
                        print(f"   文件ID: {metadata['file_id']}")
                    
                    # 显示提取时间
                    if metadata.get('extracted_at'):
                        print(f"   提取时间: {metadata['extracted_at']}")
                    
                    # 兼容旧格式：显示作者信息
                    authors = metadata.get('authors', [])
                    if authors:
                        author_names = [a.get('authorName', '') for a in authors if a.get('authorName')]
                        if author_names:
                            print(f"   作者: {', '.join(author_names)}")
                    
                    # 兼容旧格式：显示期刊信息
                    sources = metadata.get('sources', [])
                    if sources and sources[0].get('journalName'):
                        print(f"   期刊: {sources[0]['journalName']}")
                    
                    # 兼容旧格式：显示发表日期
                    if metadata.get('publicationDate'):
                        print(f"   发表日期: {metadata['publicationDate']}")
                    
                    # 兼容旧格式：显示DOI
                    if metadata.get('doi'):
                        print(f"   DOI: {metadata['doi']}")
                
                print("-" * 80)
            else:
                print("\n未找到相关文献，请尝试其他查询语句")
                
        except KeyboardInterrupt:
            print("\n\n智能检索已中断")
            break
        except Exception as e:
            print(f"\n智能搜索过程中出现错误: {e}")


def text_retrieval_search():
    """
    文本召回功能 (基于智能查询的LLM原文分析)
    整合了关键词扩展、文献检索和原文分析的完整工具
    """
    # 检查是否有可用的元数据文件
    if not current_json_path or not os.path.exists(current_json_path):
        print("\n错误: 找不到元数据文件")
        print("请先运行元信息提取功能 (选项1) 或确保元数据文件存在")
        return
    
    print("\n" + "=" * 50)
    print("文本召回 (智能查询 + LLM原文分析)")
    print("=" * 50)
    
    # 初始化所有组件
    print("正在加载元数据和LLM配置...")
    try:
        matcher = KeywordMatcher(current_json_path)
        expander = KeywordExpander()  # 关键词扩展器
        retriever = TextRetriever(current_json_path)
        analyzer = LLMTextAnalyzer()
    except Exception as e:
        print(f"初始化失败: {e}")
        return
    
    # 显示统计信息
    stats = matcher.get_statistics()
    retriever_stats = retriever.get_statistics()
    analyzer_stats = analyzer.get_statistics()
    
    print(f"\n系统状态:")
    print(f"  总文献数: {stats['total_papers']}")
    print(f"  有原文的文献: {retriever_stats['papers_with_markdown']}")
    print(f"  LLM可用性: {'是' if analyzer_stats['llm_available'] else '否'}")
    
    if not analyzer_stats['llm_available']:
        print("\n警告: LLM不可用，将使用基础匹配模式")
    
    print("\n" + "=" * 50)
    print("智能文本召回模式 (输入 'back' 返回主菜单)")
    print("提示: 输入查询，系统会自动扩展关键词，找到相关文献，然后从原文中提取最相关的文本片段")
    print("=" * 50)
    
    while True:
        try:
            # 获取用户输入
            query = input("\n请输入查询: ").strip()
            
            if not query:
                continue
            
            if query.lower() in ['back', '返回']:
                break
            
            print("\n第一步: 智能关键词扩展...")
            
            # 使用LLM扩展关键词
            expansion_result = expander.process_query(query, use_llm=True, use_synonyms=True)
            
            if expansion_result['all_keywords']:
                print(f"原始查询: {query}")
                print(f"LLM关键词: {', '.join(expansion_result['llm_keywords'])}")
                print(f"扩展关键词: {', '.join(expansion_result['all_keywords'])}")
                print(f"总关键词数: {len(expansion_result['all_keywords'])}")
            else:
                print("关键词扩展失败，使用原始查询")
            
            print("\n第二步: 搜索相关文献...")
            
            # 使用扩展后的关键词搜索文献
            all_results = {}
            keywords_to_search = expansion_result['all_keywords'] if expansion_result['all_keywords'] else [query]
            
            for keyword in keywords_to_search:
                try:
                    results = matcher.search(keyword, top_k=5)
                    for title, score, metadata, original_path in results:
                        if title in all_results:
                            # 累积分数
                            existing_score = all_results[title][1]
                            all_results[title] = (title, existing_score + score, metadata, original_path)
                        else:
                            all_results[title] = (title, score, metadata, original_path)
                except Exception as e:
                    print(f"搜索关键词 '{keyword}' 时出错: {e}")
                    continue
            
            if not all_results:
                print("未找到相关文献，请尝试其他查询")
                continue
            
            # 按分数排序并取前3篇
            sorted_results = sorted(all_results.values(), key=lambda x: x[1], reverse=True)[:3]
            literature_results = sorted_results
            
            print(f"找到 {len(literature_results)} 篇相关文献")
            for i, (title, score, metadata, original_path) in enumerate(literature_results, 1):
                print(f"  {i}. {title} (分数: {score:.4f})")
            
            print("\n第三步: LLM分析全文相关性...")
            
            # 直接使用LLM分析完整文献
            relevant_snippets = analyzer.analyze_full_text_relevance(query, literature_results, max_snippets=5)
            
            # 显示结果
            if relevant_snippets:
                print(f"\n找到 {len(relevant_snippets)} 个最相关的文本片段:")
                print("=" * 80)
                
                for i, snippet in enumerate(relevant_snippets, 1):
                    print(f"\n{i}. 来源: {snippet.source_title}")
                    print(f"   相关性分数: {snippet.relevance_score:.3f}")
                    print(f"   相关性原因: {snippet.reason}")
                    print(f"   文本内容:")
                    print(f"   {'-' * 60}")
                    # 显示文本内容，限制长度
                    content = snippet.content[:800] + "..." if len(snippet.content) > 800 else snippet.content
                    print(f"   {content}")
                    print(f"   {'-' * 60}")
                
                print("=" * 80)
            else:
                print("\n未找到相关的文本片段")
                
        except KeyboardInterrupt:
            print("\n\n检索已中断")
            break
        except Exception as e:
            print(f"\n搜索过程中出现错误: {e}")


def show_metadata_stats():
    """
    显示元数据统计信息
    """
    if not current_json_path or not os.path.exists(current_json_path):
        print("\n错误: 找不到元数据文件")
        print("请先运行元信息提取功能 (选项1)")
        return
    
    print("\n" + "=" * 50)
    print("元数据统计信息")
    print("=" * 50)
    
    try:
        matcher = KeywordMatcher(current_json_path)
        stats = matcher.get_statistics()
        
        print(f"元数据文件: {current_json_path}")
        print(f"总文献数: {stats['total_papers']}")
        print(f"有标题的文献: {stats['papers_with_title']}")
        print(f"有简介的文献: {stats['papers_with_introduction']}")
        print(f"有原文路径的文献: {stats['papers_with_markdown_path']}")
        
        # 显示兼容性统计
        if stats.get('papers_with_abstract', 0) > 0:
            print(f"有摘要的文献: {stats['papers_with_abstract']}")
        if stats.get('papers_with_authors', 0) > 0:
            print(f"有作者的文献: {stats['papers_with_authors']}")
        if stats.get('papers_with_journal', 0) > 0:
            print(f"有期刊信息的文献: {stats['papers_with_journal']}")
            
    except Exception as e:
        print(f"加载统计信息失败: {e}")


# 全局变量：当前使用的JSON文件路径
current_json_path = None


def main():
    """
    主程序入口
    """
    global current_json_path
    
    # 检查是否存在现有的元数据文件
    project_root = Path(__file__).parent.parent
    metadata_dir = project_root / "metadata"
    
    if metadata_dir.exists():
        # 查找最新的元数据文件
        json_files = list(metadata_dir.glob("literature_metadata_*.json"))
        if json_files:
            # 按修改时间排序，取最新的
            latest_file = max(json_files, key=lambda f: f.stat().st_mtime)
            current_json_path = str(latest_file)
            print(f"发现现有元数据文件: {latest_file.name}")
    
    while True:
        try:
            show_menu()
            choice = input("请选择功能 (1-6): ").strip()
            
            if choice == '1':
                extract_metadata()
            elif choice == '2':
                search_literature()
            elif choice == '3':
                smart_search_literature()
            elif choice == '4':
                text_retrieval_search()
            elif choice == '5':
                show_metadata_stats()
            elif choice == '6':
                print("\n感谢使用文献召回与元信息提取工具！")
                break
            else:
                print("\n无效选择，请输入 1-6")
                
        except KeyboardInterrupt:
            print("\n\n程序已中断")
            break
        except Exception as e:
            print(f"\n程序运行出现错误: {e}")


if __name__ == "__main__":
    main()