/** API 客户端 —— axios 实例，统一拦截器与错误处理 */

import axios from "axios";
import type { ApiError } from "@/types";

const apiClient = axios.create({
  baseURL: "/api/v1",
  timeout: 30000,
  headers: {
    "Content-Type": "application/json",
  },
});

// 响应拦截器：统一错误处理
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response) {
      const apiError: ApiError = error.response.data?.error ?? {
        code: "UNKNOWN",
        message: error.message || "未知错误",
      };
      console.error(`[API Error] ${apiError.code}: ${apiError.message}`);
      return Promise.reject(apiError);
    }
    if (error.request) {
      console.error("[API Error] 网络连接失败");
      return Promise.reject({
        code: "NETWORK_ERROR",
        message: "网络连接失败，请检查网络后重试",
      });
    }
    return Promise.reject({
      code: "REQUEST_ERROR",
      message: error.message || "请求异常",
    });
  }
);

export default apiClient;
