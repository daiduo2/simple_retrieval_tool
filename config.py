"""
配置管理模块
管理LLM API密钥和相关设置
"""

import os
from pathlib import Path
from openai import OpenAI


class Config:
    """
    配置管理类
    """
    
    def __init__(self):
        """
        初始化配置，从环境变量或.env文件读取
        """
        # 尝试从项目根目录的.env文件读取配置
        self._load_env_file()
        
        # LLM API配置 - 使用通义千问
        self.DASHSCOPE_API_KEY = os.getenv('DASHSCOPE_API_KEY', '')
        self.DASHSCOPE_BASE_URL = 'https://dashscope.aliyuncs.com/compatible-mode/v1'
        
        # 文献目录配置 - 从环境变量获取
        self.literature_root = os.getenv('LITERATURE_ROOT_DIR')
        if self.literature_root:
            self.literature_root = Path(self.literature_root)
            # 设置markdown和compression目录
            self.markdown_dir = self.literature_root / "markdown"
            self.compression_dir = self.literature_root / "compression"
        else:
            # 如果没有设置环境变量，使用默认路径
            project_root = Path(__file__).parent.parent
            self.literature_root = project_root / "data"
            self.markdown_dir = self.literature_root / "markdown"
            self.compression_dir = self.literature_root / "compression"
        
        # 输出目录配置
        self.output_dir = os.getenv('OUTPUT_DIR', str(Path(__file__).parent / "output"))
        
        # 代理配置
        self.HTTP_PROXY = os.getenv('HTTP_PROXY', '')
        self.HTTPS_PROXY = os.getenv('HTTPS_PROXY', '')
        
        # 初始化API客户端
        self._init_api_clients()
    
    def _load_env_file(self):
        """
        从.env文件加载环境变量
        """
        # 查找.env文件的路径
        current_dir = Path(__file__).parent
        env_files = [
            current_dir / '.env',  # 当前目录
            current_dir.parent / '.env'  # 项目根目录
        ]
        
        for env_file in env_files:
            if env_file.exists():
                try:
                    with open(env_file, 'r', encoding='utf-8') as f:
                        for line in f:
                            line = line.strip()
                            if line and not line.startswith('#') and '=' in line:
                                key, value = line.split('=', 1)
                                # 移除引号
                                value = value.strip('\'"')
                                os.environ[key] = value
                    break  # 找到第一个.env文件后停止
                except Exception as e:
                    print(f"警告: 读取.env文件失败: {e}")
    
    def _init_api_clients(self):
        """
        初始化API客户端
        """
        # 通义千问客户端
        if self.DASHSCOPE_API_KEY:
            try:
                self.qwen_client = OpenAI(
                    api_key=self.DASHSCOPE_API_KEY,
                    base_url=self.DASHSCOPE_BASE_URL
                )
            except Exception as e:
                print(f"警告: 通义千问客户端初始化失败: {e}")
                self.qwen_client = None
        else:
            self.qwen_client = None
    
    def get_literature_paths(self):
        """
        获取文献目录路径
        
        Returns:
            tuple: (markdown_dir, compression_dir)
        """
        return str(self.markdown_dir), str(self.compression_dir)
    
    def validate_literature_paths(self):
        """
        验证文献目录路径是否存在
        
        Returns:
            bool: 所有路径都存在返回True
        """
        paths_to_check = [
            self.literature_root,
            self.markdown_dir,
            self.compression_dir
        ]
        
        for path in paths_to_check:
            if not Path(path).exists():
                print(f"路径不存在: {path}")
                return False
        
        return True
    
    def get_proxies(self):
        """
        获取代理配置
        
        Returns:
            dict: 代理配置字典
        """
        proxies = {}
        if self.HTTP_PROXY:
            proxies['http'] = self.HTTP_PROXY
        if self.HTTPS_PROXY:
            proxies['https'] = self.HTTPS_PROXY
        return proxies
    
    def is_qwen_available(self):
        """
        检查通义千问API是否可用
        
        Returns:
            bool: 是否可用
        """
        return self.qwen_client is not None
    
    def get_stats(self):
        """
        获取配置统计信息
        
        Returns:
            dict: 配置统计信息
        """
        return {
            "literature_root": str(self.literature_root),
            "markdown_dir": str(self.markdown_dir),
            "compression_dir": str(self.compression_dir),
            "output_dir": self.output_dir,
            "qwen_base_url": self.DASHSCOPE_BASE_URL,
            "literature_paths_valid": self.validate_literature_paths()
        }


# 全局配置实例
config = Config()