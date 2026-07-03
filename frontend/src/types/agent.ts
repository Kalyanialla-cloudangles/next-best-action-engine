export interface Agent1Output {
  recommended_product: string;
  product_score: number;
  executive_summary: string;
  reason_codes: { title?: string; code?: string; description?: string; confidence: number }[];
  customer_insights: string[];
}

export interface Agent2Output {
  offer_headline: string;
  offer_description: string;
  recommendation_story: string;
  channel_strategy: {
    channel: string;
    timing: string;
    reason: string;
  };
}

export interface Agent3Output {
  opening_script: string;
  talking_points: { point: string; data_reference: string }[];
  objection_pairs: { objection: string; response: string }[];
  follow_up: {
    action: string;
    channel: string;
    timing: string;
    crm_note: string;
  };
}

export interface AgentResponse {
  agent1: Agent1Output;
  agent2: Agent2Output;
  agent3: Agent3Output;
}
