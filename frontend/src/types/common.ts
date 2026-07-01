/** 通用类型定义 */

export interface PaginatedResponse<T> {
  data: T[];
  pagination: {
    page: number;
    size: number;
    total: number;
    pages: number;
  };
}

export interface ApiError {
  code: string;
  message: string;
  detail?: unknown;
}

export interface HealthStatus {
  status: string;
  version: string;
  timestamp: string;
}
