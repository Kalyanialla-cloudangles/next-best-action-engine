class NBASystemError(Exception):
    """Base exception for NBA system."""
    def __init__(self, message: str, code: str = "INTERNAL_ERROR", status_code: int = 500):
        self.message = message
        self.code = code
        self.status_code = status_code
        super().__init__(self.message)


class CustomerNotFoundError(NBASystemError):
    def __init__(self, customer_id: str):
        super().__init__(
            message=f"Customer {customer_id} not found or inactive",
            code="CUSTOMER_NOT_FOUND",
            status_code=404,
        )


class FeaturesNotFoundError(NBASystemError):
    def __init__(self, customer_id: str):
        super().__init__(
            message=f"Features not found for customer {customer_id}",
            code="FEATURES_NOT_FOUND",
            status_code=404,
        )


class ModelNotFoundError(NBASystemError):
    def __init__(self, model_name: str):
        super().__init__(
            message=f"Model '{model_name}' not found in registry or artifacts",
            code="MODEL_NOT_FOUND",
            status_code=500,
        )


class ModelPredictionError(NBASystemError):
    def __init__(self, model_name: str, detail: str = ""):
        super().__init__(
            message=f"Prediction failed for model '{model_name}': {detail}",
            code="MODEL_PREDICTION_ERROR",
            status_code=500,
        )


class TrainingDataError(NBASystemError):
    def __init__(self, detail: str):
        super().__init__(
            message=f"Training data error: {detail}",
            code="TRAINING_DATA_ERROR",
            status_code=500,
        )


class CacheConnectionError(NBASystemError):
    def __init__(self, detail: str = ""):
        super().__init__(
            message=f"Cache connection failed: {detail}",
            code="CACHE_CONNECTION_ERROR",
            status_code=503,
        )


class InvalidOfferError(NBASystemError):
    def __init__(self, offer_type: str):
        super().__init__(
            message=f"Invalid offer type: {offer_type}",
            code="INVALID_OFFER_TYPE",
            status_code=400,
        )


class SuppressionBlockedError(NBASystemError):
    def __init__(self, customer_id: str, reason: str):
        super().__init__(
            message=f"Customer {customer_id} suppressed: {reason}",
            code="SUPPRESSION_BLOCKED",
            status_code=200,
        )
