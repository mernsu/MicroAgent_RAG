"""EmbeddingService —— 向量嵌入服务，基于 LangChain 包装多 Provider 统一接口。

支持的 Provider：
  - openai: OpenAI 官方 API 或任意兼容代理
  - deepseek: DeepSeek API（OpenAI 兼容格式，base_url 不同）
  扩展新 Provider 只需传入对应的 model / api_key / base_url 三元组。
"""

from langchain_openai import OpenAIEmbeddings

from backend.core.config import settings


class EmbeddingService:
    """Embedding 生成服务。

    封装 LangChain OpenAIEmbeddings，通过替换 base_url 支持
    OpenAI / DeepSeek / 本地部署等所有 OpenAI 兼容的 Embedding 端点。
    """

    def __init__(
        self,
        model: str | None = None,
        api_key: str | None = None,
        base_url: str | None = None,
    ):
        self._model = model or settings.EMBEDDING_MODEL
        self._api_key = api_key or settings.LLM_API_KEY
        self._base_url = base_url or settings.LLM_API_BASE

    def get_embeddings(self) -> OpenAIEmbeddings:
        """获取 LangChain Embeddings 实例。

        每次调用返回新实例（LangChain Embedding 对象不可跨请求共享状态）。
        """
        kwargs = {"model": self._model}
        if self._api_key:
            kwargs["openai_api_key"] = self._api_key
        if self._base_url:
            kwargs["openai_api_base"] = self._base_url
        return OpenAIEmbeddings(**kwargs)

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """批量生成文档 Embedding 向量。

        Args:
            texts: 文本块列表。

        Returns:
            等长的浮点向量列表，每个向量的维度取决于模型配置。
        """
        embeddings = self.get_embeddings()
        return await embeddings.aembed_documents(texts)

    async def embed_query(self, query: str) -> list[float]:
        """生成查询文本的 Embedding 向量。

        Embedding 模型对 query 和 document 可能使用不同的编码策略（如 BGE 的 prefix），
        因此查询向量与文档向量分别处理。
        """
        embeddings = self.get_embeddings()
        return await embeddings.aembed_query(query)


# 全局单例 —— 使用默认配置（来自 settings）
embedding_service = EmbeddingService()
