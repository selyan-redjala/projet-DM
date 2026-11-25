from pathlib import Path
import pandas as pd

raw_path = Path("data/raw/credit_card_balance.csv")
output_path = Path("data/processed/credit_card_monthly_rebuilt.parquet")

selected_features = [
    "AMT_BALANCE", "AMT_CREDIT_LIMIT_ACTUAL",
    "AMT_RECEIVABLE_PRINCIPAL", "AMT_DRAWINGS_CURRENT",
    "AMT_DRAWINGS_ATM_CURRENT", "AMT_DRAWINGS_OTHER_CURRENT",
    "AMT_DRAWINGS_POS_CURRENT", "AMT_INST_MIN_REGULARITY",
    "AMT_PAYMENT_CURRENT", "AMT_PAYMENT_TOTAL_CURRENT",
    "CNT_DRAWINGS_CURRENT", "CNT_DRAWINGS_ATM_CURRENT",
    "CNT_DRAWINGS_OTHER_CURRENT", "CNT_DRAWINGS_POS_CURRENT",
    "CNT_INSTALMENT_MATURE_CUM", "NAME_CONTRACT_STATUS",
    "SK_DPD", "SK_DPD_DEF"
]

usecols = ["SK_ID_CURR", "MONTHS_BALANCE"] + selected_features

print("Loading original CSV...")
credit_work = pd.read_csv(raw_path, usecols=usecols)
print("Loaded:", credit_work.shape)

print("Creating missingness indicators...")
installment_features = [
    "AMT_INST_MIN_REGULARITY",
    "CNT_INSTALMENT_MATURE_CUM"
]

for col in installment_features:
    credit_work[col + "_MISSING"] = credit_work[col].isna().astype(int)

drawing_features = [
    "AMT_DRAWINGS_ATM_CURRENT",
    "AMT_DRAWINGS_OTHER_CURRENT",
    "AMT_DRAWINGS_POS_CURRENT",
    "CNT_DRAWINGS_ATM_CURRENT",
    "CNT_DRAWINGS_OTHER_CURRENT",
    "CNT_DRAWINGS_POS_CURRENT"
]

credit_work[drawing_features] = credit_work[drawing_features].fillna(0)
credit_work["AMT_PAYMENT_CURRENT"] = credit_work["AMT_PAYMENT_CURRENT"].fillna(0)

print("Encoding contract statuses...")
status_encoded = pd.get_dummies(
    credit_work["NAME_CONTRACT_STATUS"],
    prefix="STATUS",
    dtype=int
)

credit_work = credit_work.drop(columns=["NAME_CONTRACT_STATUS"])
credit_work = pd.concat([credit_work, status_encoded], axis=1)

sum_features = [
    "AMT_BALANCE", "AMT_CREDIT_LIMIT_ACTUAL",
    "AMT_RECEIVABLE_PRINCIPAL", "AMT_DRAWINGS_CURRENT",
    "AMT_DRAWINGS_ATM_CURRENT", "AMT_DRAWINGS_OTHER_CURRENT",
    "AMT_DRAWINGS_POS_CURRENT", "AMT_INST_MIN_REGULARITY",
    "AMT_PAYMENT_CURRENT", "AMT_PAYMENT_TOTAL_CURRENT",
    "CNT_DRAWINGS_CURRENT", "CNT_DRAWINGS_ATM_CURRENT",
    "CNT_DRAWINGS_OTHER_CURRENT", "CNT_DRAWINGS_POS_CURRENT",
    "CNT_INSTALMENT_MATURE_CUM"
]

max_features = [
    "SK_DPD", "SK_DPD_DEF",
    "AMT_INST_MIN_REGULARITY_MISSING",
    "CNT_INSTALMENT_MATURE_CUM_MISSING",
    "STATUS_Active", "STATUS_Approved", "STATUS_Completed",
    "STATUS_Demand", "STATUS_Refused",
    "STATUS_Sent proposal", "STATUS_Signed"
]

aggregation_rules = {
    **{col: "sum" for col in sum_features if col not in installment_features},
    "AMT_INST_MIN_REGULARITY": lambda x: x.sum(min_count=1),
    "CNT_INSTALMENT_MATURE_CUM": lambda x: x.sum(min_count=1),
    **{col: "max" for col in max_features}
}

print("Aggregating monthly records. This may take a while...")
monthly_data = (
    credit_work
    .groupby(["SK_ID_CURR", "MONTHS_BALANCE"], sort=False)
    .agg(aggregation_rules)
    .reset_index()
    .sort_values(["SK_ID_CURR", "MONTHS_BALANCE"])
    .reset_index(drop=True)
)

print("Rebuilt shape:", monthly_data.shape)
print("Unique applicants:", monthly_data["SK_ID_CURR"].nunique())
print("Duplicate applicant-months:",
      monthly_data.duplicated(["SK_ID_CURR", "MONTHS_BALANCE"]).sum())
print("Columns:", len(monthly_data.columns))

print("Saving to a separate file...")
monthly_data.to_parquet(output_path, index=False)
print("Saved successfully:", output_path)
print("File size (MB):", round(output_path.stat().st_size / (1024**2), 2))
