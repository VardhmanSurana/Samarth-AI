export interface APISource {
  resource_id: string;
  title: string;
  description?: string;
  url: string;
  filters_used: Record<string, any>;
  record_count: number;
}

export interface Citation {
  resource_id: string;
  title: string;
  filters_used: Record<string, any>;
  record_count: number;
}

export interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
  sources?: APISource[];
  citations?: Citation[];
  errors?: string[];
}

export interface Session {
  id: string;
  query_count: number;
  created_at: string;
  last_message?: string;
  messages: Message[];
}

export interface QueryResponse {
  session_id: string;
  query: string;
  answer: string;
  api_sources: APISource[];
  citations: Citation[];
  learned_mappings: any[];
  errors: string[];
  timestamp: string;
}

export interface SessionsResponse {
  total_sessions: number;
  sessions: Array<{
    session_id: string;
    query_count: number;
  }>;
}
