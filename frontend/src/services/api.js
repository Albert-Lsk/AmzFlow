import axios from "axios";

const API_BASE_URL = process.env.REACT_APP_API_BASE_URL || "http://localhost:8000";

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
});

export async function fetchCompetitors(keyword, numCompetitors = 10) {
  try {
    const response = await apiClient.post("/api/competitors", {
      keyword: keyword.trim(),
      num_competitors: numCompetitors,
    });

    return response.data;
  } catch (error) {
    throw normalizeApiError(error);
  }
}

export async function generateRuleCopy(recordId, style = "balanced") {
  try {
    const response = await apiClient.post("/api/copy", {
      record_id: recordId,
      style,
    });

    return response.data;
  } catch (error) {
    throw normalizeApiError(error);
  }
}

export async function fetchSearchHistory(limit = 12) {
  try {
    const response = await apiClient.get("/api/history", {
      params: { limit },
    });

    return response.data;
  } catch (error) {
    throw normalizeApiError(error);
  }
}

export async function fetchHistoryRecord(recordId) {
  try {
    const response = await apiClient.get(`/api/history/${recordId}`);
    return response.data;
  } catch (error) {
    throw normalizeApiError(error);
  }
}

export async function generateImageBrief(recordId) {
  try {
    const response = await apiClient.post("/api/image-brief", {
      record_id: recordId,
    });
    return response.data;
  } catch (error) {
    throw normalizeApiError(error);
  }
}

function normalizeApiError(error) {
  if (error.response?.data?.error) {
    const { code, message, details = {} } = error.response.data.error;
    return {
      status: error.response.status,
      code,
      message,
      details,
    };
  }

  if (error.request) {
    return {
      status: 0,
      code: "NETWORK_ERROR",
      message: "无法连接后端服务，请确认服务已启动",
      details: {},
    };
  }

  return {
    status: 0,
    code: "UNKNOWN_ERROR",
    message: "请求失败，请稍后重试",
    details: {
      reason: error.message,
    },
  };
}
