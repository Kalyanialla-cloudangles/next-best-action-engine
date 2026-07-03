import json
import logging
import re
import sys
import time
import urllib.request
from typing import Any, Dict, Optional

from nba_system.services.workspace_service import workspace_service

logger = logging.getLogger(__name__)

LANGFLOW_URL     = "https://demo.appdesign.mlangles.ai/api/v1/run/a8c0647e-e3a5-4899-9e63-a50852b3a939?stream=false"
LANGFLOW_API_KEY = "sk-mLQWT-yQesy6IzQqrdbdn-8_tl7HjWtcRfsFYHOO_0s"

SEP = "=" * 70


class AgentAnalysisService:

    def analyze(self, customer_id: str, force_regenerate: bool = False) -> Dict[str, Any]:
        t0 = time.time()

        workspace  = workspace_service.get_workspace(customer_id)
        full_input = self._build_full_input(workspace)

        # ── Call Langflow ─────────────────────────────────────────────────────
        input_str = json.dumps(full_input, indent=2)
        sys.stdout.write(f"\n{SEP}\n📤  SENDING TO LANGFLOW\n{SEP}\n{input_str[:500]}...\n{SEP}\n\n")
        sys.stdout.flush()

        payload = json.dumps({
            "input_value": input_str,
            "output_type": "chat",
            "input_type":  "chat",
        }).encode("utf-8")

        req = urllib.request.Request(
            LANGFLOW_URL,
            data=payload,
            headers={"Content-Type": "application/json", "x-api-key": LANGFLOW_API_KEY},
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=300) as resp:
                response_data = json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            sys.stdout.write(f"\n❌  LANGFLOW HTTP ERROR: {e}\n\n")
            sys.stdout.flush()
            raise RuntimeError(f"Langflow request failed: {e}")

        # ── Extract text ──────────────────────────────────────────────────────
        text = self._extract_text(response_data)
        sys.stdout.write(f"\n{SEP}\n📝  EXTRACTED TEXT (first 800 chars)\n{SEP}\n{str(text)[:800]}\n{SEP}\n\n")
        sys.stdout.flush()

        if not text:
            raise RuntimeError("Langflow returned no text output")

        # ── Parse JSON ────────────────────────────────────────────────────────
        parsed = self._parse_json(text)
        sys.stdout.write(f"\n{SEP}\n🔑  PARSED KEYS: {list(parsed.keys()) if parsed else None}\n{SEP}\n\n")
        sys.stdout.flush()

        if not parsed:
            raise RuntimeError("Langflow output could not be parsed as JSON")

        # ── Case A: wrapper with all 3 agents ─────────────────────────────────
        if all(k in parsed for k in ("agent1", "agent2", "agent3")):
            agent1 = parsed["agent1"]
            agent2 = parsed["agent2"]
            agent3 = parsed["agent3"]

        # ── Case B: only agent3 keys returned — derive agent1+2 from Langflow output + workspace ─
        elif any(k in parsed for k in ("opening_script", "talking_points", "objection_pairs")):
            agent3 = parsed
            agent1 = self._derive_agent1_from_langflow(parsed, workspace)
            agent2 = self._derive_agent2_from_langflow(parsed, workspace)

        # ── Case C: only agent1 keys returned ────────────────────────────────
        elif any(k in parsed for k in ("executive_summary", "recommended_product", "customer_insights")):
            agent1 = parsed
            agent2 = self._build_agent2_from_workspace(workspace, agent1)
            agent3 = self._build_agent3_stub()

        # ── Case D: only agent2 keys returned ────────────────────────────────
        elif any(k in parsed for k in ("offer_headline", "recommendation_story", "offer_description")):
            agent2 = parsed
            agent1 = self._build_agent1_from_workspace(workspace)
            agent3 = self._build_agent3_stub()

        else:
            raise RuntimeError(
                f"Langflow output did not match any agent schema. Keys: {list(parsed.keys())}"
            )

        # Normalise agent3 follow_up note/crm_note
        follow_up = agent3.get("follow_up", {})
        if isinstance(follow_up, dict):
            note = follow_up.get("note", "")
            crm  = follow_up.get("crm_note", "")
            if note and not crm:
                follow_up["crm_note"] = note
            if crm and not note:
                follow_up["note"] = crm

        elapsed = round(time.time() - t0, 1)
        sys.stdout.write(f"\n✅  DONE in {elapsed}s\n\n")
        sys.stdout.flush()

        return {"agent1": agent1, "agent2": agent2, "agent3": agent3, "execution_time": elapsed}

    # ─────────────────────────────────────────────────────────────────────────
    # Derive agent1 from Langflow agent3 output + workspace ML data
    # ─────────────────────────────────────────────────────────────────────────
    def _derive_agent1_from_langflow(self, langflow: Dict[str, Any], workspace) -> Dict[str, Any]:
        # talking_points → reason_codes use data_reference as title + point as description
        #                 → customer_insights use the point sentences only (no duplication)
        talking_points = langflow.get("talking_points", [])
        reason_codes = [
            {
                "title":       tp.get("data_reference", ""),
                "description": tp.get("point", ""),
                "confidence":  80,
            }
            for tp in talking_points if tp.get("data_reference")
        ]
        # Customer insights = the data_reference labels (short, distinct from the point sentences)
        customer_insights = [tp["data_reference"] for tp in talking_points if tp.get("data_reference")]

        # product comes from follow_up.action or top workspace action
        follow_up   = langflow.get("follow_up", {})
        action_text = follow_up.get("action", "")
        top         = workspace.top_actions[0] if workspace.top_actions else None
        product     = top.offer if top else ""
        score       = round(top.probability * 100) if top else 50

        # executive_summary from workspace (pre-computed narrative)
        exec_summary = workspace.executive_summary or action_text

        return {
            "recommended_product": product,
            "product_score":       score,
            "executive_summary":   exec_summary,
            "reason_codes":        reason_codes or [{"title": "Customer Analysis", "description": action_text, "confidence": 80}],
            "customer_insights":   customer_insights or ["Customer profile loaded successfully."],
        }

    # ─────────────────────────────────────────────────────────────────────────
    # Derive agent2 from Langflow agent3 output + workspace data
    # ─────────────────────────────────────────────────────────────────────────
    def _derive_agent2_from_langflow(self, langflow: Dict[str, Any], workspace) -> Dict[str, Any]:
        follow_up   = langflow.get("follow_up", {})
        talking_pts = langflow.get("talking_points", [])
        top         = workspace.top_actions[0] if workspace.top_actions else None
        rc          = workspace.recommended_channel

        product    = top.offer if top else ""
        score      = round(top.probability * 100) if top else 50
        channel    = follow_up.get("channel", rc.channel if rc else "Phone Call")
        timing     = follow_up.get("timing", "Within 48 hours, weekday morning")
        channel_reason = rc.reason if rc else "Personalised outreach recommended."

        # offer_headline — use product name
        offer_headline = f"Exclusive {product} Offer for You" if product else "Personalised Offer"

        # offer_description from first talking point
        offer_description = talking_pts[0]["point"] if talking_pts else (top.description if top and top.description else "")

        # recommendation_story — join all talking points as narrative
        story_sentences = [tp["point"] for tp in talking_pts if tp.get("point")]
        recommendation_story = " ".join(story_sentences) if story_sentences else (
            f"Based on your profile, {product} with a propensity score of {score} is the top recommendation."
        )

        return {
            "offer_headline":       offer_headline,
            "offer_description":    offer_description,
            "recommendation_story": recommendation_story,
            "channel_strategy": {
                "channel": channel,
                "timing":  timing,
                "reason":  channel_reason,
            },
        }

    # ─────────────────────────────────────────────────────────────────────────
    # Build agent1 from workspace data when Langflow doesn't return it
    # ─────────────────────────────────────────────────────────────────────────
    def _build_agent1_from_workspace(self, workspace) -> Dict[str, Any]:
        top    = workspace.top_actions[0] if workspace.top_actions else None
        score  = round(top.probability * 100) if top else 50
        reason_codes = [
            {
                "title":       rc.code,
                "description": rc.code,
                "confidence":  round(rc.confidence * 100),
            }
            for rc in (workspace.reason_codes or [])
        ]
        ci = workspace.customer_intelligence
        insights = []
        if ci:
            if ci.digital_engagement_score and ci.digital_engagement_score > 50:
                insights.append("Customer is a high-frequency digital user — lead with mobile-first product benefits.")
            if ci.credit_score and ci.credit_score > 700:
                insights.append("Strong credit profile indicates appetite for premium lending products.")
            if ci.avg_monthly_savings:
                insights.append(f"Savings of {ci.avg_monthly_savings}/month suggests wealth management potential.")
        return {
            "recommended_product": top.offer if top else "",
            "product_score":       score,
            "executive_summary":   workspace.executive_summary or "",
            "reason_codes":        reason_codes[:5] or [
                {"title": "Strong Digital Engagement", "description": "High digital activity detected.", "confidence": 85},
            ],
            "customer_insights": insights[:3] or ["Customer profile loaded successfully."],
        }

    # ─────────────────────────────────────────────────────────────────────────
    # Build agent2 from workspace data when Langflow doesn't return it
    # ─────────────────────────────────────────────────────────────────────────
    def _build_agent2_from_workspace(self, workspace, agent1: Dict[str, Any]) -> Dict[str, Any]:
        top     = workspace.top_actions[0] if workspace.top_actions else None
        rc      = workspace.recommended_channel
        product = agent1.get("recommended_product") or (top.offer if top else "")
        score   = agent1.get("product_score", 0)
        return {
            "offer_headline":       f"Unlock the Benefits of {product}" if product else "",
            "offer_description":    top.description if top and top.description else "",
            "recommendation_story": (
                f"Based on our analysis, this customer shows strong potential for {product} "
                f"with a propensity score of {score}. "
                f"The recommendation is grounded in the customer's financial profile and engagement signals."
            ) if product else "",
            "channel_strategy": {
                "channel": rc.channel if rc else "Phone Call",
                "timing":  "Within 48 hours, weekday morning",
                "reason":  rc.reason  if rc else "Personalised outreach recommended.",
            },
        }

    # ─────────────────────────────────────────────────────────────────────────
    # Minimal agent3 stub (only used if Langflow returns agent1 or agent2)
    # ─────────────────────────────────────────────────────────────────────────
    def _build_agent3_stub(self) -> Dict[str, Any]:
        return {
            "opening_script": "Hello, I wanted to discuss a personalised opportunity that aligns with your financial profile.",
            "talking_points": [
                {"point": "This recommendation is tailored to your financial behaviour.", "data_reference": "Customer profile analysis"},
            ],
            "objection_pairs": [
                {"objection": "I need to think about it.", "response": "Of course. Let me send you a summary to review at your convenience."},
            ],
            "follow_up": {
                "action":   "Send a product summary and schedule a follow-up call.",
                "channel":  "Phone Call",
                "timing":   "Within 48 hours, weekday morning",
                "note":     "Initial outreach planned.",
                "crm_note": "Initial outreach planned.",
            },
        }

    # ─────────────────────────────────────────────────────────────────────────
    # Extract text from Langflow response envelope
    # ─────────────────────────────────────────────────────────────────────────
    def _extract_text(self, response_data: Dict[str, Any]) -> Optional[str]:
        for group in response_data.get("outputs", []):
            for comp in group.get("outputs", []):
                msgs = comp.get("messages", [])
                if msgs and msgs[0].get("message"):
                    return msgs[0]["message"]
                msg_obj = comp.get("results", {}).get("message", {})
                if isinstance(msg_obj, dict) and msg_obj.get("text"):
                    return msg_obj["text"]
                if isinstance(msg_obj, str) and msg_obj:
                    return msg_obj
                art = comp.get("artifacts", {}).get("message")
                if art:
                    return art
        for key in ("output", "text", "result", "message"):
            if isinstance(response_data.get(key), str) and response_data[key]:
                return response_data[key]
        return None

    # ─────────────────────────────────────────────────────────────────────────
    # Parse JSON from text (plain, markdown-fenced, or embedded)
    # ─────────────────────────────────────────────────────────────────────────
    def _parse_json(self, text: str) -> Optional[Dict[str, Any]]:
        try:
            return json.loads(text)
        except Exception:
            pass
        m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
        if m:
            try:
                return json.loads(m.group(1))
            except Exception:
                pass
        start = text.find("{")
        if start == -1:
            return None
        depth, in_str, escaped = 0, False, False
        for i in range(start, len(text)):
            ch = text[i]
            if escaped:
                escaped = False; continue
            if ch == "\\":
                escaped = True; continue
            if ch == '"':
                in_str = not in_str; continue
            if not in_str:
                if ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        try:
                            return json.loads(text[start:i + 1])
                        except Exception:
                            return None
        return None

    # ─────────────────────────────────────────────────────────────────────────
    # Build the customer data payload sent to Langflow
    # ─────────────────────────────────────────────────────────────────────────
    def _build_full_input(self, workspace) -> Dict[str, Any]:
        customer = workspace.customer
        ci       = workspace.customer_intelligence
        rc       = workspace.recommended_channel
        return {
            "customer_profile": {
                "id":                 getattr(customer, "id",                 None),
                "name":               getattr(customer, "name",               None),
                "gender":             getattr(customer, "gender",             None),
                "city":               getattr(customer, "city",               None),
                "occupation":         getattr(customer, "occupation",         None),
                "income_band":        getattr(customer, "income_band",        None),
                "avg_monthly_income": getattr(customer, "avg_monthly_income", None),
                "segment":            getattr(customer, "segment",            None),
                "risk_category":      getattr(customer, "risk_category",      None),
                "relationship_value": getattr(customer, "relationship_value", None),
                "product_count":      getattr(customer, "product_count",      None),
                "customer_since":     getattr(customer, "customer_since",     None),
                "last_contact_date":  workspace.last_contact_date,
                "last_action_taken":  workspace.last_action_taken,
            },
            "ml_predictions": {
                "all_product_scores": [
                    {"product": s.name, "key": s.key, "propensity_score": round(s.probability * 100, 1), "rank": s.rank}
                    for s in (workspace.scores or [])
                ],
                "top_recommended_actions": [
                    {
                        "offer":                      a.offer,
                        "priority":                   a.priority,
                        "acceptance_probability_pct": round(a.probability * 100, 1),
                        "estimated_business_value":   a.business_value,
                        "recommended_channel":        a.channel,
                        "description":                a.description,
                    }
                    for a in (workspace.top_actions or [])
                ],
                "reason_codes": [
                    {"reason": rc_item.code, "confidence": round(rc_item.confidence * 100)}
                    for rc_item in (workspace.reason_codes or [])
                ],
            },
            "customer_intelligence": {
                "avg_monthly_income":       ci.avg_monthly_income       if ci else "",
                "avg_monthly_spend":        ci.avg_monthly_spend        if ci else "",
                "avg_monthly_savings":      ci.avg_monthly_savings      if ci else "",
                "savings_balance":          ci.savings_balance          if ci else "",
                "digital_engagement_score": ci.digital_engagement_score if ci else 0,
                "product_holding_score":    ci.product_holding_score    if ci else 0,
                "credit_score":             ci.credit_score             if ci else 0,
                "risk_score":               ci.risk_score               if ci else 0,
            },
            "recommended_channel": {
                "channel": rc.channel if rc else "",
                "reason":  rc.reason  if rc else "",
            },
            "action_history": [
                {"action": h.action, "date": h.date, "detail": h.detail}
                for h in (workspace.action_history or [])
            ],
            "executive_summary": workspace.executive_summary or "",
        }


agent_analysis_service = AgentAnalysisService()
