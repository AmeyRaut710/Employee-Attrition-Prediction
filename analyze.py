import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.metrics import accuracy_score, classification_report
import os

def detect_target_column(df):
    keywords = ['attrition', 'churn', 'target', 'class', 'status', 'label', 'left']
    for col in df.columns:
        if any(kw in col.lower() for kw in keywords):
            return col
    return df.columns[-1]

df = pd.read_csv("data/train.csv")
target_col = 'Attrition'

print(f"Target Column: {target_col}")
print(f"Target Distribution:\n{df[target_col].value_counts(normalize=True)}")

cols_to_drop = []
for col in df.columns:
    if col == target_col: continue
    num_unique = df[col].nunique()
    if num_unique == len(df) or num_unique <= 1:
        cols_to_drop.append(col)
        
df = df.drop(columns=cols_to_drop)
df = df.ffill().bfill()

for col in df.columns:
    if df[col].dtype == "object" or df[col].dtype.name == "category":
        le = LabelEncoder()
        df[col] = df[col].astype(str)
        df[col] = le.fit_transform(df[col])
        
X = df.drop(target_col, axis=1)
y = df[target_col]

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

models = {
    "RF Default": RandomForestClassifier(n_estimators=100, random_state=42),
    "RF Balanced": RandomForestClassifier(n_estimators=100, class_weight="balanced", random_state=42),
    "GB Default": GradientBoostingClassifier(random_state=42),
}

for name, model in models.items():
    model.fit(X_train, y_train)
    pred = model.predict(X_test)
    acc = accuracy_score(y_test, pred)
    print(f"\n--- {name} ---")
    print(f"Accuracy: {acc:.4f}")
    print(classification_report(y_test, pred))
