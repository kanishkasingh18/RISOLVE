import os
import json
import joblib
import pandas as pd
from app.models.transaction import Transaction

ML_DIR = os.path.join(os.path.dirname(__file__), '..', 'ml')
MODEL_PATH = os.path.join(ML_DIR, 'risk_model.joblib')
META_PATH = os.path.join(ML_DIR, 'model_metadata.json')

class RiskScoringService:
    def __init__(self):
        self.model = None
        self.metadata = None
        self._load_model()

    def _load_model(self):
        if os.path.exists(MODEL_PATH) and os.path.exists(META_PATH):
            self.model = joblib.load(MODEL_PATH)
            with open(META_PATH, 'r') as f:
                self.metadata = json.load(f)
        else:
            # Not initialized yet, can happen in tests if model is not mocked or generated
            pass

    def predict_transaction(self, transaction: Transaction) -> dict:
        """
        Predicts the risk probability and label for a given transaction.
        """
        if not self.model or not self.metadata:
            raise RuntimeError("Model or metadata not found. Train the model first.")

        # Convert transaction to a dataframe row for the pipeline
        data = {
            'amount': transaction.amount,
            'hour_of_day': transaction.hour_of_day,
            'customer_transaction_count': transaction.customer_transaction_count,
            'customer_success_count': transaction.customer_success_count,
            'customer_failed_count': transaction.customer_failed_count,
            'customer_dispute_count': transaction.customer_dispute_count,
            'customer_average_amount': transaction.customer_average_amount,
            'customer_tenure_days': transaction.customer_tenure_days,
            'previous_success_rate': transaction.previous_success_rate,
            'previous_transaction_count': transaction.previous_transaction_count,
            'previous_dispute_count': transaction.previous_dispute_count,
            'historical_behavior_consistency': transaction.historical_behavior_consistency,
            'historical_risk_rate': transaction.historical_risk_rate,
            'merchant_average_amount': transaction.merchant_average_amount,
            'merchant_historical_risk_rate': transaction.merchant_historical_risk_rate,
            'merchant_customer_relationship_days': transaction.merchant_customer_relationship_days,
            'transaction_velocity_10m': transaction.transaction_velocity_10m,
            'transaction_velocity_1h': transaction.transaction_velocity_1h,
            'amount_deviation_ratio': transaction.amount_deviation_ratio,
            'device_age_days': transaction.device_age_days,
            'location_distance_km': transaction.location_distance_km,
            'device_risk_indicator': transaction.device_risk_indicator,
            'location_anomaly_score': transaction.location_anomaly_score,
            'payment_instrument_risk': transaction.payment_instrument_risk,
            'behavior_change_score': transaction.behavior_change_score,
            'payment_method': transaction.payment_method,
            'is_unusual_hour': int(transaction.is_unusual_hour),
            'is_new_device': int(transaction.is_new_device),
            'is_new_payment_instrument': int(transaction.is_new_payment_instrument),
            'known_device': int(transaction.known_device),
            'known_payment_instrument': int(transaction.known_payment_instrument)
        }
        
        df = pd.DataFrame([data])
        
        prob = self.model.predict_proba(df)[0, 1]
        threshold = self.metadata['chosen_threshold']
        
        return {
            'risk_probability': float(prob),
            'predicted_label': int(prob >= threshold),
            'model_name': self.metadata['model_type'],
            'threshold': threshold
        }

risk_scoring_service = RiskScoringService()
