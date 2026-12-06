"""蒸馏知识库：加载、确定性校验、规则表推理（只用于测试用例）和给模型的知识摘要。

知识库只是参考资料：不接 on_bar、不产生 OrderIntent、不读运行库和行情。
"""
from .loader import DEFAULT_DIR, KnowledgeBase, LoadError, load, load_default
from .validate import Finding, validate

__all__ = ["DEFAULT_DIR", "KnowledgeBase", "LoadError", "load", "load_default", "Finding", "validate"]
