import logging
import time
from typing import Any, Dict, List, Optional, Tuple

from nba_system.config.model_config import MODEL_CONFIGS
from nba_system.config.settings import settings
from nba_system.features.feature_cache import feature_cache
from nba_system.features.feature_service import feature_service
from nba_system.models.schemas import NBARecommendation, OfferRecommendation
from nba_system.serving.scorer import model_scorer
from nba_system.serving.scoring_formula import scoring_formula
from nba_system.serving.suppression import suppression_engine

logger = logging.getLogger(__name__)


class DecisionEngine:
    def __init__(self):
        self._scorer = model_scorer
        self._suppression = suppression_engine
        self._formula = scoring_formula

    def recommend(
        self,
        customer_id: str,
        channel: Optional[str] = None,
        top_n: int = 3,
        features: Optional[Dict[str, Any]] = None,
    ) -> NBARecommendation:
        t0 = time.time()

        if features is None:
            features = feature_service.get_features(customer_id)

        features = feature_service.validate_features(features)

        blocked, block_reason = self._suppression.check_suppressions(customer_id, features)
        if blocked:
            logger.info("Customer %s blocked: %s", customer_id, block_reason)
            elapsed = (time.time() - t0) * 1000
            return NBARecommendation(
                customer_id=customer_id,
                recommendation_timestamp=__import__("datetime").datetime.now(),
                customer_risk_segment=str(features.get("risk_segment", "")),
                customer_age_cohort=str(features.get("age_cohort", "")),
                total_offers_evaluated=0,
                offers_suppressed=0,
                elapsed_ms=round(elapsed, 2),
            )

        logger.info("Scoring all models for customer %s", customer_id)

        cached_scores = feature_cache.get_model_scores(customer_id)
        if cached_scores is not None:
            logger.info("Using cached model scores for customer %s", customer_id)
            model_scores = cached_scores
        else:
            model_scores = self._scorer.score_customer(customer_id, features)
            feature_cache.set_model_scores(customer_id, model_scores)

        filtered_scores, suppression_reasons, suppressed_count = (
            self._suppression.filter_offers(customer_id, model_scores, features)
        )

        if channel is None:
            channel = self._recommend_channel(features)

        scored_offers: List[Tuple[str, float, float, List[str]]] = []
        for offer_type, probability in filtered_scores.items():
            final_score, reason_codes = self._formula.compute_score(
                offer_type=offer_type,
                probability=probability,
                features=features,
                channel=channel,
            )
            scored_offers.append((offer_type, final_score, probability, reason_codes))

        scored_offers.sort(key=lambda x: -x[1])

        all_offers = []
        for offer_type, final_score, probability, reason_codes in scored_offers:
            config = MODEL_CONFIGS.get(offer_type)
            all_offers.append(OfferRecommendation(
                offer=offer_type,
                score=final_score,
                probability=probability,
                profitability_weight=config.profitability_weight if config else 1.0,
                risk_adjustment=scoring_formula._compute_risk_adjustment(
                    offer_type, features, config.risk_penalty_rate if config else 0.0
                ) if config else 1.0,
                channel_affinity=scoring_formula._compute_channel_affinity(features, channel),
                fatigue_penalty=scoring_formula._compute_fatigue_penalty(features),
                reason_codes=reason_codes,
                policy_message=suppression_reasons.get(offer_type),
            ))

        top_offers = all_offers[:top_n]

        elapsed = (time.time() - t0) * 1000
        logger.info("NBA recommendation for customer %s: %s offers in %.1fms",
                    customer_id, len(top_offers), elapsed)

        return NBARecommendation(
            customer_id=customer_id,
            recommendation_timestamp=__import__("datetime").datetime.now(),
            top_offers=top_offers,
            all_offers=all_offers,
            customer_risk_segment=str(features.get("risk_segment", "")),
            customer_age_cohort=str(features.get("age_cohort", "")),
            recommended_channel=channel,
            total_offers_evaluated=len(model_scores),
            offers_suppressed=suppressed_count,
            elapsed_ms=round(elapsed, 2),
        )

    def _recommend_channel(self, features: Dict[str, Any]) -> str:
        mobile_app_pct = float(features.get("mobile_app_pct", 0))
        netbanking_pct = float(features.get("netbanking_pct", 0))

        if mobile_app_pct > 60:
            return "push"
        elif netbanking_pct > 60:
            return "netbanking"

        engagement_tier = str(features.get("engagement_tier", "low"))
        if engagement_tier == "high":
            return "email"
        elif engagement_tier == "medium":
            return "whatsapp"

        return "email"


decision_engine = DecisionEngine()
