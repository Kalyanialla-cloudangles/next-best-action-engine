export interface CustomerInfo {
  id: string;
  name: string;
  segment: string;
  relationship_value: string;
  risk_category: string;
  customer_since: number;
  product_count: number;
  gender?: string | null;
  city?: string | null;
  occupation?: string | null;
  income_band?: string | null;
  avg_monthly_income?: string | null;
}

export interface ScoreItem {
  name: string;
  key: string;
  probability: number;
  rank: number;
}

export interface TopAction {
  offer: string;
  priority: string;
  probability: number;
  business_value: number;
  channel: string;
  description?: string;
}

export interface ReasonCode {
  code: string;
  confidence: number;
}

export interface CustomerIntelligence {
  avg_monthly_income: string;
  avg_monthly_spend: string;
  avg_monthly_savings: string;
  savings_balance: string;
  digital_engagement_score: number;
  product_holding_score: number;
  credit_score: number;
  risk_score: number;
}

export interface RecommendedChannel {
  channel: string;
  reason: string;
}

export interface ActionHistoryItem {
  action: string;
  date: string;
  detail: string;
}

export interface WorkspaceResponse {
  customer: CustomerInfo;
  executive_summary: string;
  scores: ScoreItem[];
  top_actions: TopAction[];
  reason_codes: ReasonCode[];
  customer_intelligence: CustomerIntelligence;
  recommended_channel: RecommendedChannel;
  action_history: ActionHistoryItem[];
  last_contact_date: string;
  last_action_taken: string;
}

export interface CustomerRow {
  customer_id: string;
  name: string;
  segment: string;
  relationship_value: string;
  risk: string;
  product_count: number;
}

export interface CustomersResponse {
  customers: CustomerRow[];
  total: number;
}

export interface RecentAction {
  customer_id: string;
  customer_name: string;
  action: string;
  probability: number;
  priority: string;
}

export interface DashboardStats {
  total_customers: number;
  high_value_customers: number;
  recommendations_generated: number;
  models_loaded: number;
  top_recommended_product: string;
  average_opportunity_score: number;
  recent_actions: RecentAction[];
}

export interface ActionLogEntry {
  action_id: string;
  customer_id: string;
  action_type: string;
  action_date: string;
  rm_name: string;
  notes: string;
  status: string;
}

export interface RecentRecommendation {
  customer_id: string;
  customer_name: string;
  top_offer: string;
  probability: number;
  timestamp: string;
}

export interface OutcomeEntry {
  outcome_id: string;
  customer_id: string;
  product: string;
  recommended_date: string;
  recommended_score: number;
  action_taken: string;
  outcome_status: string;
  conversion_date: string;
  revenue_generated: number;
  rm_name: string;
  last_updated: string;
}

export interface ConversionMetrics {
  total_recommendations: number;
  pending: number;
  contacted: number;
  interested: number;
  rejected: number;
  no_response: number;
  converted: number;
  conversion_rate: number;
  revenue_generated: number;
  top_converting_product: string;
  top_rm: string;
}
