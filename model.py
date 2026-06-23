import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.metrics import accuracy_score
import joblib
import os

def detect_target_column(df):
    keywords = ['attrition', 'churn', 'target', 'class', 'status', 'label', 'left']
    for kw in keywords:
        for col in df.columns:
            if kw in col.lower():
                return col
    return df.columns[-1]

def process_and_train(df):
    df = df.copy()
    target_col = detect_target_column(df)
    
    cols_to_drop = []
    for col in df.columns:
        if col == target_col: continue
        num_unique = df[col].nunique()
        if num_unique == len(df) or num_unique <= 1:
            cols_to_drop.append(col)
            
    df = df.drop(columns=cols_to_drop)
    df = df.ffill().bfill()
    
    encoders = {}
    for col in df.columns:
        if df[col].dtype == "object" or df[col].dtype.name == "category":
            le = LabelEncoder()
            df[col] = df[col].astype(str)
            df[col] = le.fit_transform(df[col])
            encoders[col] = le
            
    X = df.drop(target_col, axis=1)
    y = df[target_col]
    
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    model = GradientBoostingClassifier(random_state=42)
    model.fit(X_train, y_train)
    
    pred = model.predict(X_test)
    accuracy = accuracy_score(y_test, pred)
    
    return model, encoders, X.columns.tolist(), accuracy, target_col, cols_to_drop

def train_and_save_model():
    print("Loading data...")
    dfs = []
    
    if os.path.exists("data/dataset.xlsx"):
        print("Found dataset.xlsx")
        dfs.append(pd.read_excel(r"data/dataset.xlsx"))
    if os.path.exists("data/dataset.csv"):
        print("Found dataset.csv")
        dfs.append(pd.read_csv(r"data/dataset.csv"))
    if os.path.exists("data/train.csv"):
        print("Found train.csv")
        dfs.append(pd.read_csv(r"data/train.csv"))
        
    if not dfs:
        print("No default dataset found.")
        return
        
    df = pd.concat(dfs, ignore_index=True)
    model, encoders, feature_names, accuracy, target_col, cols_to_drop = process_and_train(df)
    
    print("Saving model and encoders...")
    joblib.dump(model, "model.pkl")
    joblib.dump(encoders, "encoders.pkl")
    joblib.dump(feature_names, "feature_names.pkl")
    joblib.dump(accuracy, "accuracy.pkl")
    joblib.dump(target_col, "target_col.pkl")
    joblib.dump(cols_to_drop, "cols_to_drop.pkl")
    print("Done! Files saved successfully.")

if __name__ == "__main__":
    train_and_save_model()
