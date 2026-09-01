import os
import sys
import json
import sqlite3
import pandas as pd
import numpy as np
import joblib
from datetime import datetime
from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (precision_score, recall_score, f1_score, 
                             roc_auc_score, average_precision_score, confusion_matrix)

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'risolve.db')
ML_DIR = os.path.join(os.path.dirname(__file__), '..', 'backend', 'app', 'ml')

# Allowed features
NUMERIC_FEATURES = [
    'amount',
    'hour_of_day',
    'customer_transaction_count',
    'customer_success_count',
    'customer_failed_count',
    'customer_dispute_count',
    'customer_average_amount',
    'customer_tenure_days',
    'previous_success_rate',
    'previous_transaction_count',
    'previous_dispute_count',
    'historical_behavior_consistency',
    'historical_risk_rate',
    'merchant_average_amount',
    'merchant_historical_risk_rate',
    'merchant_customer_relationship_days',
    'transaction_velocity_10m',
    'transaction_velocity_1h',
    'amount_deviation_ratio',
    'device_age_days',
    'location_distance_km',
    'device_risk_indicator',
    'location_anomaly_score',
    'payment_instrument_risk',
    'behavior_change_score'
]

CATEGORICAL_FEATURES = [
    'payment_method'
]

BOOLEAN_FEATURES = [
    'is_unusual_hour',
    'is_new_device',
    'is_new_payment_instrument',
    'known_device',
    'known_payment_instrument'
]

FORBIDDEN_FEATURES = [
    'id', 'transaction_id', 'merchant_id', 'customer_id',
    'timestamp', 'status', 'was_refunded', 'was_chargebacked',
    'scenario_type', 'risk_reason_codes', 'risk_label'
]

def load_data():
    conn = sqlite3.connect(DB_PATH)
    query = "SELECT * FROM transactions ORDER BY timestamp ASC"
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df

def temporal_split(df):
    n = len(df)
    train_end = int(n * 0.7)
    val_end = int(n * 0.85)
    
    train_df = df.iloc[:train_end]
    val_df = df.iloc[train_end:val_end]
    test_df = df.iloc[val_end:]
    
    return train_df, val_df, test_df

def prepare_features(df):
    X = df[NUMERIC_FEATURES + CATEGORICAL_FEATURES + BOOLEAN_FEATURES].copy()
    y = df['risk_label'].values
    
    # Convert booleans to int just in case
    for col in BOOLEAN_FEATURES:
        X[col] = X[col].astype(int)
        
    return X, y

def evaluate_model(y_true, y_prob, threshold):
    y_pred = (y_prob >= threshold).astype(int)
    
    if len(np.unique(y_true)) > 1:
        roc_auc = roc_auc_score(y_true, y_prob)
        pr_auc = average_precision_score(y_true, y_prob)
    else:
        roc_auc = 0.0
        pr_auc = 0.0
        
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    if cm.shape == (2,2):
        tn, fp, fn, tp = cm.ravel()
    else:
        # Handle edge case where only one class is present
        tn, fp, fn, tp = (0,0,0,0)
    
    metrics = {
        'precision': precision_score(y_true, y_pred, zero_division=0),
        'recall': recall_score(y_true, y_pred, zero_division=0),
        'f1': f1_score(y_true, y_pred, zero_division=0),
        'roc_auc': roc_auc,
        'pr_auc': pr_auc,
        'tn': int(tn),
        'fp': int(fp),
        'fn': int(fn),
        'tp': int(tp),
        'total': len(y_true),
        'risky_count': int(sum(y_true)),
        'legit_count': int(len(y_true) - sum(y_true)),
        'false_positive_rate': float(fp / (tn + fp)) if (tn + fp) > 0 else 0.0,
        'false_negative_rate': float(fn / (tp + fn)) if (tp + fn) > 0 else 0.0
    }
    return metrics

def tune_threshold(y_val, y_prob_val):
    thresholds = [0.3, 0.4, 0.5, 0.6, 0.7, 0.8]
    best_f1 = -1
    best_t = 0.5
    results = {}
    
    print("\n--- Threshold Tuning on Validation Set ---")
    for t in thresholds:
        m = evaluate_model(y_val, y_prob_val, t)
        results[t] = m
        print(f"Threshold: {t:.1f} -> Precision: {m['precision']:.3f}, Recall: {m['recall']:.3f}, F1: {m['f1']:.3f}, FP: {m['fp']}, FN: {m['fn']}")
        
        if m['f1'] > best_f1:
            best_f1 = m['f1']
            best_t = t
            
    print(f"Selected Threshold: {best_t:.1f}")
    return best_t, results[best_t]

def main():
    print("Loading data chronologically...")
    df = load_data()
    print(f"Total rows: {len(df)}")
    
    train_df, val_df, test_df = temporal_split(df)
    print(f"Train size: {len(train_df)}, Val size: {len(val_df)}, Test size: {len(test_df)}")
    
    # Store demo and anomaly cases from test set for later evaluation
    test_demos = test_df[test_df['transaction_id'].str.startswith("DEMO-")]
    
    legit_anomalies = test_df[(test_df['risk_label'] == 0) & (test_df['scenario_type'] != 'normal')]
    
    X_train, y_train = prepare_features(train_df)
    X_val, y_val = prepare_features(val_df)
    X_test, y_test = prepare_features(test_df)
    
    preprocessor = ColumnTransformer(
        transformers=[
            ('num', StandardScaler(), NUMERIC_FEATURES + BOOLEAN_FEATURES),
            ('cat', OneHotEncoder(handle_unknown='ignore'), CATEGORICAL_FEATURES)
        ])
        
    print("\nTraining Baseline Models...")
    
    # Model 1: Logistic Regression
    print("Training Logistic Regression (class_weight='balanced')...")
    lr = LogisticRegression(class_weight='balanced', max_iter=1000, random_state=42)
    lr_pipeline = __import__('sklearn.pipeline').pipeline.Pipeline(steps=[
        ('preprocessor', preprocessor),
        ('classifier', lr)
    ])
    lr_pipeline.fit(X_train, y_train)
    lr_val_prob = lr_pipeline.predict_proba(X_val)[:, 1]
    
    # Model 2: Random Forest
    print("Training Random Forest (class_weight='balanced')...")
    rf = RandomForestClassifier(n_estimators=100, class_weight='balanced', random_state=42, n_jobs=-1)
    rf_pipeline = __import__('sklearn.pipeline').pipeline.Pipeline(steps=[
        ('preprocessor', preprocessor),
        ('classifier', rf)
    ])
    rf_pipeline.fit(X_train, y_train)
    rf_val_prob = rf_pipeline.predict_proba(X_val)[:, 1]
    
    # Compare basic AUC on Validation
    lr_auc = roc_auc_score(y_val, lr_val_prob)
    rf_auc = roc_auc_score(y_val, rf_val_prob)
    print(f"Val ROC-AUC -> LR: {lr_auc:.3f}, RF: {rf_auc:.3f}")
    
    # Select best model
    if rf_auc >= lr_auc:
        print("Selected Model: Random Forest")
        best_pipeline = rf_pipeline
        val_prob = rf_val_prob
        model_type = "RandomForestClassifier"
    else:
        print("Selected Model: Logistic Regression")
        best_pipeline = lr_pipeline
        val_prob = lr_val_prob
        model_type = "LogisticRegression"
        
    # Threshold Tuning
    best_threshold, val_metrics = tune_threshold(y_val, val_prob)
    
    # Final Test Evaluation
    print("\n--- Final Test Evaluation ---")
    test_prob = best_pipeline.predict_proba(X_test)[:, 1]
    test_metrics = evaluate_model(y_test, test_prob, best_threshold)
    
    print(f"Test Precision: {test_metrics['precision']:.3f}")
    print(f"Test Recall: {test_metrics['recall']:.3f}")
    print(f"Test F1: {test_metrics['f1']:.3f}")
    print(f"Test ROC-AUC: {test_metrics['roc_auc']:.3f}")
    print(f"Test PR-AUC: {test_metrics['pr_auc']:.3f}")
    print(f"Confusion Matrix: TP={test_metrics['tp']}, TN={test_metrics['tn']}, FP={test_metrics['fp']}, FN={test_metrics['fn']}")
    
    # Legitimate Anomaly Analysis
    print("\n--- Legitimate Anomaly Performance (Test Set) ---")
    anomaly_results = {}
    if len(legit_anomalies) > 0:
        X_anom, _ = prepare_features(legit_anomalies)
        anom_prob = best_pipeline.predict_proba(X_anom)[:, 1]
        legit_anomalies_pred = (anom_prob >= best_threshold).astype(int)
        
        for idx, (_, row) in enumerate(legit_anomalies.iterrows()):
            scen = row['scenario_type']
            pred = legit_anomalies_pred[idx]
            if scen not in anomaly_results:
                anomaly_results[scen] = {'total': 0, 'flagged': 0}
            anomaly_results[scen]['total'] += int(1)
            anomaly_results[scen]['flagged'] += int(pred)
            
        for scen, res in anomaly_results.items():
            rate = res['flagged'] / res['total']
            print(f"{scen}: Flagged {res['flagged']}/{res['total']} ({rate:.1%})")
    else:
        print("No legitimate anomalies found in the test set.")
        
    # Demo Transaction Evaluation (If present in DB overall, evaluate them all)
    print("\n--- Demo Cases Evaluation ---")
    demo_df = df[df['transaction_id'].str.startswith("DEMO-")]
    demo_preds = []
    if len(demo_df) > 0:
        X_demo, y_demo = prepare_features(demo_df)
        d_probs = best_pipeline.predict_proba(X_demo)[:, 1]
        
        for i, (_, row) in enumerate(demo_df.iterrows()):
            is_flagged = int(d_probs[i] >= best_threshold)
            print(f"{row['transaction_id']} | GroundTruth: {row['risk_label']} | Pred: {is_flagged} | Prob: {d_probs[i]:.3f} | Scenario: {row['scenario_type']}")
            demo_preds.append({
                'id': row['transaction_id'],
                'truth': int(row['risk_label']),
                'pred': int(is_flagged),
                'prob': float(d_probs[i]),
                'scenario': row['scenario_type']
            })
            
    # Feature Importances (if RF)
    feature_importances = {}
    if model_type == "RandomForestClassifier":
        cat_features = best_pipeline.named_steps['preprocessor'].named_transformers_['cat'].get_feature_names_out(CATEGORICAL_FEATURES)
        all_features = NUMERIC_FEATURES + BOOLEAN_FEATURES + list(cat_features)
        importances = best_pipeline.named_steps['classifier'].feature_importances_
        sorted_idx = np.argsort(importances)[::-1]
        print("\n--- Top 10 Feature Importances ---")
        for i in range(10):
            idx = sorted_idx[i]
            feature_importances[all_features[idx]] = float(importances[idx])
            print(f"{all_features[idx]}: {importances[idx]:.4f}")
            
    # Save Artifacts
    print("\nSaving model artifacts...")
    os.makedirs(ML_DIR, exist_ok=True)
    model_path = os.path.join(ML_DIR, 'risk_model.joblib')
    joblib.dump(best_pipeline, model_path)
    
    metadata = {
        'model_type': model_type,
        'training_timestamp': datetime.now().isoformat(),
        'dataset_size': len(df),
        'train_size': len(train_df),
        'val_size': len(val_df),
        'test_size': len(test_df),
        'train_time_range': [train_df['timestamp'].min(), train_df['timestamp'].max()],
        'val_time_range': [val_df['timestamp'].min(), val_df['timestamp'].max()],
        'test_time_range': [test_df['timestamp'].min(), test_df['timestamp'].max()],
        'features': NUMERIC_FEATURES + BOOLEAN_FEATURES + CATEGORICAL_FEATURES,
        'excluded_features': FORBIDDEN_FEATURES,
        'class_distribution': {
            'train_risky': int(sum(y_train)), 'train_total': len(y_train),
            'val_risky': int(sum(y_val)), 'val_total': len(y_val),
            'test_risky': int(sum(y_test)), 'test_total': len(y_test)
        },
        'chosen_threshold': best_threshold,
        'validation_metrics': val_metrics,
        'test_metrics': test_metrics,
        'random_seed': 42,
        'preprocessing': 'StandardScaler + OneHotEncoder',
        'anomaly_performance': anomaly_results,
        'demo_performance': demo_preds,
        'feature_importances': feature_importances
    }
    
    meta_path = os.path.join(ML_DIR, 'model_metadata.json')
    with open(meta_path, 'w') as f:
        json.dump(metadata, f, indent=4)
        
    print(f"Saved pipeline to {model_path}")
    print(f"Saved metadata to {meta_path}")

if __name__ == "__main__":
    main()
