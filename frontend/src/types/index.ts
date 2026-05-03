export type Sentiment = "positive" | "neutral" | "negative";
export type RiskLevel = "low" | "medium" | "high";

export interface HotTopic {
  id: number;
  topic_id: string;
  topic_name: string;
  category: string;
  summary: string;
  heat_score: number;
  note_count: number;
  sentiment_distribution: Record<string, number>;
  risk_level: RiskLevel;
  representative_image?: string | null;
  representative_image_url?: string | null;
  reason_analysis?: string | null;
  risk_explanation?: string | null;
  suggested_department?: string | null;
  action_suggestion?: string | null;
  keywords?: string[];
  llm_provider?: "mock" | "api" | "hybrid" | "mock_fallback" | string | null;
  created_at?: string | null;
}

export interface ImageAnalysis {
  image_path: string;
  scene: string;
  objects: string[];
  image_type: string;
  event_type: string;
  sentiment_hint: string;
  summary: string;
}

export interface NoteAnalysis {
  ocr_text: string;
  image_summary: string;
  image_analysis: ImageAnalysis[];
  topic: string;
  sentiment: Sentiment;
  risk_level: RiskLevel;
  campus_related: boolean;
  importance_score: number;
  multimodal_score: number;
  heat_score: number;
  summary: string;
  fused_text: string;
}

export interface Note {
  id: number;
  note_id: string;
  title: string;
  content: string;
  comments: string[];
  images: string[];
  image_urls: string[];
  like_count: number;
  comment_count: number;
  collect_count: number;
  publish_time?: string | null;
  platform: string;
  analysis?: NoteAnalysis | null;
}

export interface TopicDetail extends HotTopic {
  notes: Note[];
  ocr_texts: string[];
  image_analysis: ImageAnalysis[];
}

export interface PipelineLog {
  id: number;
  run_id: string;
  agent_name: string;
  stage?: string | null;
  status: "running" | "success" | "failed" | string;
  message: string;
  input_count?: number | null;
  output_count?: number | null;
  duration_ms?: number | null;
  created_at?: string | null;
}

export interface DailySummary {
  date: string;
  summary: string;
  overall_trend?: string;
  high_heat_topics?: string[];
  risk_overview?: string;
  action_suggestions?: string[];
  highlights: string[];
  risk_focus: string[];
  llm_provider?: string;
}

export interface LLMStatus {
  provider: string;
  api_base_configured: boolean;
  api_key_configured: boolean;
  model_name: string;
  real_llm_enabled: boolean;
}

export interface LLMTestResponse {
  status: string;
  llm_status: LLMStatus;
  result: {
    summary: string;
    reason_analysis: string;
    risk_explanation: string;
    suggested_department: string;
    action_suggestion: string;
    keywords: string[];
    llm_provider: string;
  };
}

export interface EvaluationRankingTopic {
  rank: number;
  topic_id: string;
  topic_name: string;
  score: number;
  risk_level: RiskLevel;
  note_count: number;
}

export interface EvaluationRankShiftItem {
  topic_name: string;
  baseline_rank: number;
  proposed_rank: number;
  shift: number;
  reason: string;
}

export interface EvaluationBoostTopic {
  topic_name: string;
  gain: number;
  no_multimodal_score: number;
  multimodal_score: number;
  reason: string;
}

export interface EvaluationTopicDistributionItem {
  topic_name: string;
  note_count: number;
}

export interface EvaluationSummary {
  summary: string;
  ranking_comparison: {
    baseline_top_topics: EvaluationRankingTopic[];
    proposed_top_topics: EvaluationRankingTopic[];
    overlap_at_5: number;
    overlap_at_10: number;
    rank_shift_items: EvaluationRankShiftItem[];
  };
  multimodal_gain: {
    average_multimodal_gain: number;
    topics_with_image_evidence_count: number;
    topics_with_ocr_evidence_count: number;
    boost_topics: EvaluationBoostTopic[];
  };
  clustering_stats: {
    cluster_method: string;
    topic_count: number;
    average_notes_per_topic: number;
    largest_topic: EvaluationTopicDistributionItem | null;
    smallest_topic: EvaluationTopicDistributionItem | null;
    topic_distribution: EvaluationTopicDistributionItem[];
  };
  sentiment_risk_stats: {
    total_notes: number;
    positive_count: number;
    neutral_count: number;
    negative_count: number;
    high_risk_topic_count: number;
    medium_risk_topic_count: number;
    low_risk_topic_count: number;
    negative_topic_ratio: number;
  };
}
