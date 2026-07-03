#!/usr/bin/env python3
"""
NBA Banking System — CLI entry point.

Usage:
    python -m nba_system.run api              # Start FastAPI server
    python -m nba_system.run train [models]   # Train models
    python -m nba_system.run score <cust_id>  # Score single customer
    python -m nba_system.run recommend <cust_id>  # Get NBA recommendation
"""
import argparse
import json
import logging
import sys
from typing import List, Optional

from nba_system.config.model_config import MODEL_CONFIGS
from nba_system.config.settings import settings
from nba_system.features.feature_cache import feature_cache
from nba_system.services.csv_loader import csv_loader
from nba_system.utils.logger import setup_logging

logger = logging.getLogger(__name__)


def cmd_api(args: argparse.Namespace):
    import uvicorn
    host = args.host or settings.api_host
    port = args.port or settings.api_port
    workers = args.workers or settings.api_workers

    logger.info("Starting API server on %s:%s with %d workers", host, port, workers)
    uvicorn.run(
        "nba_system.main:app",
        host=host,
        port=port,
        workers=workers,
        log_level=settings.log_level.lower(),
        reload=args.reload,
    )


def cmd_train(args: argparse.Namespace):
    from nba_system.training.trainer import model_trainer

    setup_logging()
    csv_loader.load_all()
    csv_loader.normalize_customer_ids()

    model_names: Optional[List[str]] = None
    if args.models:
        model_names = [m.strip() for m in args.models.split(",")]

    logger.info("Training models: %s", model_names or "ALL")
    results = model_trainer.train_all_models(
        start_date=args.start_date,
        end_date=args.end_date,
        force_retrain=args.force_retrain,
        model_names=model_names,
    )

    print("\n" + "=" * 60)
    print("TRAINING RESULTS")
    print("=" * 60)
    for name, result in results.items():
        if "error" in result:
            print(f"  {name}: FAILED - {result['error']}")
        else:
            print(f"  {name}: AUC={result['test_metrics']['roc_auc']:.4f}, "
                  f"F1={result['test_metrics']['f1_score']:.4f}, "
                  f"rows={result['training_rows']}")
    print("=" * 60)


def cmd_score(args: argparse.Namespace):
    setup_logging()
    csv_loader.load_all()
    csv_loader.normalize_customer_ids()

    from nba_system.features.feature_service import feature_service
    from nba_system.serving.scorer import model_scorer

    customer_id = args.customer_id
    features = feature_service.get_features(customer_id)
    features = feature_service.validate_features(features)
    scores = model_scorer.score_customer(customer_id, features)

    print("\n" + "=" * 60)
    print(f"MODEL SCORES FOR CUSTOMER {customer_id}")
    print("=" * 60)
    for model_name, prob in sorted(scores.items(), key=lambda x: -x[1]):
        print(f"  {model_name:20s}: {prob:.4f}")
    print("=" * 60)


def cmd_recommend(args: argparse.Namespace):
    setup_logging()
    csv_loader.load_all()
    csv_loader.normalize_customer_ids()

    from nba_system.serving.decision_engine import decision_engine

    customer_id = args.customer_id
    channel = args.channel
    top_n = args.top_n or settings.top_n_offers

    recommendation = decision_engine.recommend(
        customer_id=customer_id,
        channel=channel,
        top_n=top_n,
    )

    print("\n" + "=" * 60)
    print(f"NBA RECOMMENDATION FOR CUSTOMER {customer_id}")
    print("=" * 60)
    print(f"  Risk Segment : {recommendation.customer_risk_segment}")
    print(f"  Age Cohort   : {recommendation.customer_age_cohort}")
    print(f"  Channel      : {recommendation.recommended_channel}")
    print(f"  Evaluated    : {recommendation.total_offers_evaluated} offers")
    print(f"  Suppressed   : {recommendation.offers_suppressed} offers")
    print(f"  Time         : {recommendation.elapsed_ms:.1f}ms")
    print()
    print("  Top Offers:")
    for i, offer in enumerate(recommendation.top_offers, 1):
        print(f"    {i}. {offer.offer:20s} score={offer.score:.4f} "
              f"prob={offer.probability:.4f}")
        if offer.reason_codes:
            print(f"       reasons: {', '.join(offer.reason_codes)}")
    print("=" * 60)


def main():
    parser = argparse.ArgumentParser(
        description="NBA Banking System — ML Training + Scoring + API",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    api_parser = subparsers.add_parser("api", help="Start FastAPI server")
    api_parser.add_argument("--host", type=str, default=None, help="API host")
    api_parser.add_argument("--port", type=int, default=None, help="API port")
    api_parser.add_argument("--workers", type=int, default=None, help="Number of workers")
    api_parser.add_argument("--reload", action="store_true", help="Enable hot reload")

    train_parser = subparsers.add_parser("train", help="Train models")
    train_parser.add_argument("models", type=str, nargs="?", default=None,
                              help="Comma-separated model names (default: all)")
    train_parser.add_argument("--start-date", type=str, default=None,
                              help="Training start date (YYYY-MM-DD)")
    train_parser.add_argument("--end-date", type=str, default=None,
                              help="Training end date (YYYY-MM-DD)")
    train_parser.add_argument("--force-retrain", action="store_true",
                              help="Force retrain even if cached")

    score_parser = subparsers.add_parser("score", help="Score a single customer")
    score_parser.add_argument("customer_id", type=str, help="Customer ID")

    recommend_parser = subparsers.add_parser("recommend", help="Get NBA recommendation")
    recommend_parser.add_argument("customer_id", type=str, help="Customer ID")
    recommend_parser.add_argument("--channel", type=str, default=None,
                                  help="Communication channel")
    recommend_parser.add_argument("--top-n", type=int, default=None,
                                  help="Number of top offers to return")

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(1)

    commands = {
        "api": cmd_api,
        "train": cmd_train,
        "score": cmd_score,
        "recommend": cmd_recommend,
    }

    commands[args.command](args)


if __name__ == "__main__":
    main()
