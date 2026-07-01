"""自定义异常体系，统一错误码和 HTTP 状态码映射。"""

from typing import Any


class AppException(Exception):
    """应用异常基类。"""

    code: str = "INTERNAL_ERROR"
    message: str = "服务器内部错误"
    status_code: int = 500
    detail: Any = None

    def __init__(self, message: str | None = None, detail: Any = None):
        if message:
            self.message = message
        if detail is not None:
            self.detail = detail
        super().__init__(self.message)


class NotFoundError(AppException):
    code = "NOT_FOUND"
    message = "请求的资源不存在"
    status_code = 404


class AgentNotFoundError(NotFoundError):
    code = "AGENT_NOT_FOUND"
    message = "未找到指定的 Agent"


class DocumentNotFoundError(NotFoundError):
    code = "DOCUMENT_NOT_FOUND"
    message = "未找到指定的文档"


class ConversationNotFoundError(NotFoundError):
    code = "CONVERSATION_NOT_FOUND"
    message = "未找到指定的对话"


class InvalidInputError(AppException):
    code = "INVALID_INPUT"
    message = "输入参数无效"
    status_code = 422


class LLMAPIError(AppException):
    code = "LLM_API_ERROR"
    message = "LLM 服务调用失败"
    status_code = 502


class EmbeddingError(AppException):
    code = "EMBEDDING_ERROR"
    message = "向量嵌入服务异常"
    status_code = 502


class ChromaDBError(AppException):
    code = "CHROMA_DB_ERROR"
    message = "向量数据库操作异常"
    status_code = 502


class TaskNotFoundError(NotFoundError):
    code = "TASK_NOT_FOUND"
    message = "未找到指定的任务"


class KnowledgeBaseNotFoundError(NotFoundError):
    code = "KNOWLEDGE_BASE_NOT_FOUND"
    message = "未找到指定的知识库"


class KnowledgeBaseDuplicateError(AppException):
    code = "KNOWLEDGE_BASE_DUPLICATE"
    message = "知识库名称已存在"
    status_code = 409
