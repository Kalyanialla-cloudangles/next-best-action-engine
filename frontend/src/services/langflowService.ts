import type { AgentResponse } from '../types/agent';
import { fetchAgentAnalysis } from './nbaApi';

export async function runAgentAnalysis(customerId: string): Promise<{ response: AgentResponse; executionTime: number }> {
  console.log('%c======================================================================', 'color: #888');
  console.log('%c📤 FRONTEND → BACKEND  (data sent)', 'color: #2563EB; font-weight: bold; font-size: 13px');
  console.log('%c======================================================================', 'color: #888');
  console.log({ customerId });

  const result = await fetchAgentAnalysis(customerId);

  console.log('%c======================================================================', 'color: #888');
  console.log('%c📥 BACKEND → FRONTEND  (full agent response)', 'color: #16A34A; font-weight: bold; font-size: 13px');
  console.log('%c======================================================================', 'color: #888');
  console.log('%cagent1 (Executive Summary + Scores):', 'color: #7C3AED; font-weight: bold');
  console.log(result.agent1);
  console.log('%cagent2 (Offer + Channel Strategy):', 'color: #D97706; font-weight: bold');
  console.log(result.agent2);
  console.log('%cagent3 (RM Conversation Guide):', 'color: #0891B2; font-weight: bold');
  console.log(result.agent3);
  console.log('%c⏱ Execution time: ' + (result.execution_time ?? 0) + 's', 'color: #888; font-style: italic');
  console.log('%c======================================================================', 'color: #888');

  const response: AgentResponse = {
    agent1: result.agent1,
    agent2: result.agent2,
    agent3: result.agent3,
  };

  return {
    response,
    executionTime: result.execution_time ?? 0,
  };
}
