const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export const API = {
  base: API_BASE_URL,
  chat: `${API_BASE_URL}/api/v1/chat`,
  chatHistory: (sessionId: string) => `${API_BASE_URL}/api/v1/chat/${sessionId}/history`,
  chatFeedback: `${API_BASE_URL}/api/v1/chat/feedback`,
  documents: `${API_BASE_URL}/api/v1/documents`,
  documentsUpload: `${API_BASE_URL}/api/v1/documents/upload`,
  documentsDelete: (docId: string) => `${API_BASE_URL}/api/v1/documents/${docId}`,
  employees: `${API_BASE_URL}/api/v1/hris/employees`,
  employeeDetail: (empId: string) => `${API_BASE_URL}/api/v1/hris/employees/${empId}`,
  analytics: `${API_BASE_URL}/api/v1/analytics`,
  health: `${API_BASE_URL}/api/v1/health`,
};

export interface Citation {
  id: number;
  source: string;
  section: string;
  page: number | null;
  relevance: number;
  text: string;
}

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
  category?: string | null;
  tool_used?: string | null;
  tool_result?: Record<string, unknown> | null;
  escalated?: boolean;
  processing_time?: number;
  timestamp?: string;
}

export interface ChatResponse {
  session_id: string;
  message: string;
  answer: string;
  citations: Citation[];
  category: string | null;
  tool_used: string | null;
  tool_result: Record<string, unknown> | null;
  escalated: boolean;
  processing_time: number;
  timestamp: string;
}

export interface Document {
  id: string;
  title: string;
  category: string;
  filename: string;
  upload_time: string;
  chunk_count: number;
  status: string;
  type: string;
  size_bytes?: number;
}

export interface Employee {
  id: string;
  name: string;
  department: string;
  role: string;
}

export interface Analytics {
  total_queries: number;
  queries_by_category: Record<string, number>;
  avg_response_time: number;
  escalated: number;
  resolved: number;
  feedback_positive: number;
  feedback_negative: number;
  satisfaction_rate: number;
  deflection_rate: number;
  documents_indexed: number;
  chunks_indexed: number;
  active_sessions: number;
}
