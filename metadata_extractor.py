#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
实时元信息提取器
从markdown原文中提取标题，从压缩文件中提取introduction，
并将其与文件路径一起结构化保存到JSON文件中。

作者: Assistant
创建时间: 2025-01-21
"""

import os
import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from datetime import datetime


class MetadataExtractor:
    """
    文献元信息提取器
    
    功能:
    1. 从markdown原文中提取标题
    2. 从压缩文件中提取introduction部分
    3. 建立原文与压缩文件的映射关系
    4. 将元信息结构化保存为JSON格式
    """
    
    def __init__(self, markdown_dir: str, compression_dir: str, output_dir: str = None):
        """
        初始化元信息提取器
        
        Args:
            markdown_dir: markdown原文目录路径
            compression_dir: 压缩文件目录路径
            output_dir: 输出目录路径，默认为当前工作目录下的metadata文件夹
        """
        self.markdown_dir = Path(markdown_dir)
        self.compression_dir = Path(compression_dir)
        self.output_dir = Path(output_dir) if output_dir else Path("metadata")
        
        # 确保输出目录存在
        self.output_dir.mkdir(exist_ok=True)
        
        # 验证输入目录
        if not self.markdown_dir.exists():
            raise FileNotFoundError(f"Markdown目录不存在: {self.markdown_dir}")
        if not self.compression_dir.exists():
            raise FileNotFoundError(f"压缩文件目录不存在: {self.compression_dir}")
    
    def extract_title_from_markdown(self, markdown_path: Path) -> Optional[str]:
        """
        从markdown文件中提取标题
        
        提取规则:
        1. 查找第一个以 # 开头的行作为标题
        2. 去除 # 符号和多余的空格
        3. 去除可能的特殊字符（如 * 等）
        
        Args:
            markdown_path: markdown文件路径
            
        Returns:
            提取的标题字符串，如果未找到则返回None
        """
        try:
            with open(markdown_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line.startswith('# '):
                        # 提取标题，去除 # 和多余空格
                        title = line[2:].strip()
                        # 去除末尾的特殊字符（如 *）
                        title = re.sub(r'[*]+$', '', title).strip()
                        return title
            return None
        except Exception as e:
            print(f"提取标题时出错 {markdown_path}: {e}")
            return None
    
    def extract_introduction_from_compression(self, compression_path: Path) -> Optional[str]:
        """
        从压缩文件中提取introduction部分
        
        提取规则:
        1. 查找 ## Introduction 标题
        2. 提取该标题下到下一个 ## 标题之间的所有内容
        3. 去除多余的空行和格式字符
        
        Args:
            compression_path: 压缩文件路径
            
        Returns:
            提取的introduction内容，如果未找到则返回None
        """
        try:
            with open(compression_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 使用正则表达式提取Introduction部分
            # 匹配 ## Introduction 到下一个 ## 标题之间的内容
            pattern = r'## Introduction\s*\n(.*?)(?=\n## |\n---|\Z)'
            match = re.search(pattern, content, re.DOTALL | re.IGNORECASE)
            
            if match:
                introduction = match.group(1).strip()
                # 清理多余的空行
                introduction = re.sub(r'\n\s*\n', '\n\n', introduction)
                return introduction
            
            return None
        except Exception as e:
            print(f"提取introduction时出错 {compression_path}: {e}")
            return None
    
    def create_file_mapping(self) -> Dict[str, Tuple[Path, Path]]:
        """
        创建markdown原文与压缩文件的映射关系
        
        基于文件名（不包含扩展名）进行匹配
        
        Returns:
            字典，键为文件ID，值为(markdown_path, compression_path)元组
        """
        mapping = {}
        
        # 获取所有markdown文件
        markdown_files = {f.stem: f for f in self.markdown_dir.glob("*.md")}
        
        # 获取所有压缩文件
        compression_files = {f.stem: f for f in self.compression_dir.glob("*.md")}
        
        # 建立映射关系
        for file_id in markdown_files:
            if file_id in compression_files:
                mapping[file_id] = (markdown_files[file_id], compression_files[file_id])
            else:
                print(f"警告: 未找到对应的压缩文件: {file_id}")
        
        return mapping
    
    def extract_single_metadata(self, file_id: str, markdown_path: Path, compression_path: Path) -> Dict:
        """
        提取单个文献的元信息
        
        Args:
            file_id: 文件ID
            markdown_path: markdown原文路径
            compression_path: 压缩文件路径
            
        Returns:
            包含元信息的字典
        """
        title = self.extract_title_from_markdown(markdown_path)
        introduction = self.extract_introduction_from_compression(compression_path)
        
        metadata = {
            "file_id": file_id,
            "title": title,
            "introduction": introduction,
            "markdown_path": str(markdown_path.absolute()),
            "compression_path": str(compression_path.absolute()),
            "extracted_at": datetime.now().isoformat(),
            "status": {
                "title_extracted": title is not None,
                "introduction_extracted": introduction is not None
            }
        }
        
        return metadata
    
    def extract_all_metadata(self) -> List[Dict]:
        """
        批量提取所有文献的元信息
        
        Returns:
            包含所有文献元信息的列表
        """
        file_mapping = self.create_file_mapping()
        all_metadata = []
        
        print(f"开始处理 {len(file_mapping)} 个文献文件...")
        
        for i, (file_id, (markdown_path, compression_path)) in enumerate(file_mapping.items(), 1):
            print(f"处理 {i}/{len(file_mapping)}: {file_id}")
            
            metadata = self.extract_single_metadata(file_id, markdown_path, compression_path)
            all_metadata.append(metadata)
            
            # 显示提取状态
            status = []
            if metadata["status"]["title_extracted"]:
                status.append("标题✓")
            else:
                status.append("标题✗")
            
            if metadata["status"]["introduction_extracted"]:
                status.append("简介✓")
            else:
                status.append("简介✗")
            
            print(f"  -> {' '.join(status)}")
        
        return all_metadata
    
    def save_metadata_to_json(self, metadata_list: List[Dict], filename: str = None) -> Path:
        """
        将元信息保存到JSON文件
        
        Args:
            metadata_list: 元信息列表
            filename: 输出文件名，默认使用时间戳
            
        Returns:
            保存的文件路径
        """
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"literature_metadata_{timestamp}.json"
        
        output_path = self.output_dir / filename
        
        # 创建输出数据结构
        output_data = {
            "metadata": {
                "total_papers": len(metadata_list),
                "extracted_at": datetime.now().isoformat(),
                "source_directories": {
                    "markdown": str(self.markdown_dir.absolute()),
                    "compression": str(self.compression_dir.absolute())
                }
            },
            "papers": metadata_list
        }
        
        # 保存到JSON文件
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2)
        
        print(f"元信息已保存到: {output_path}")
        return output_path
    
    def generate_summary_report(self, metadata_list: List[Dict]) -> Dict:
        """
        生成提取结果摘要报告
        
        Args:
            metadata_list: 元信息列表
            
        Returns:
            摘要报告字典
        """
        total_papers = len(metadata_list)
        title_extracted = sum(1 for m in metadata_list if m["status"]["title_extracted"])
        introduction_extracted = sum(1 for m in metadata_list if m["status"]["introduction_extracted"])
        both_extracted = sum(1 for m in metadata_list 
                           if m["status"]["title_extracted"] and m["status"]["introduction_extracted"])
        
        report = {
            "总文献数": total_papers,
            "成功提取标题": title_extracted,
            "成功提取简介": introduction_extracted,
            "完整提取": both_extracted,
            "标题提取率": f"{title_extracted/total_papers*100:.1f}%" if total_papers > 0 else "0%",
            "简介提取率": f"{introduction_extracted/total_papers*100:.1f}%" if total_papers > 0 else "0%",
            "完整提取率": f"{both_extracted/total_papers*100:.1f}%" if total_papers > 0 else "0%"
        }
        
        return report
    
    def run_extraction(self, output_filename: str = None) -> Tuple[Path, Dict]:
        """
        运行完整的元信息提取流程
        
        Args:
            output_filename: 输出文件名
            
        Returns:
            (保存的文件路径, 摘要报告)
        """
        print("=" * 60)
        print("文献元信息提取器")
        print("=" * 60)
        
        # 提取所有元信息
        metadata_list = self.extract_all_metadata()
        
        # 保存到JSON文件
        output_path = self.save_metadata_to_json(metadata_list, output_filename)
        
        # 生成摘要报告
        report = self.generate_summary_report(metadata_list)
        
        print("\n" + "=" * 60)
        print("提取结果摘要:")
        print("=" * 60)
        for key, value in report.items():
            print(f"{key}: {value}")
        
        return output_path, report


def main():
    """
    主函数 - 命令行接口
    """
    # 默认路径配置 - 相对于项目根目录
    project_root = Path(__file__).parent.parent  # 回到literature_workflow目录
    markdown_dir = project_root / "data" / "markdown"
    compression_dir = project_root / "data" / "compression"
    
    # 如果默认目录不存在，提示用户
    if not markdown_dir.exists() or not compression_dir.exists():
        print("=" * 60)
        print("默认数据目录不存在，请手动指定路径或创建以下目录:")
        print(f"  Markdown原文目录: {markdown_dir}")
        print(f"  压缩文件目录: {compression_dir}")
        print("=" * 60)
        
        # 尝试使用已知的测试数据路径
        test_data_dir = project_root / "tests" / "test_data"
        if test_data_dir.exists():
            markdown_dir = test_data_dir / "markdown"
            compression_dir = test_data_dir / "compression"
            print(f"尝试使用测试数据目录: {test_data_dir}")
        else:
            print("请确保数据目录存在后重新运行程序")
            return 1
    
    try:
        # 创建提取器实例
        extractor = MetadataExtractor(markdown_dir, compression_dir)
        
        # 运行提取流程
        output_path, report = extractor.run_extraction()
        
        print(f"\n✅ 元信息提取完成！")
        print(f"📁 输出文件: {output_path}")
        
    except Exception as e:
        print(f"❌ 提取过程中出现错误: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())