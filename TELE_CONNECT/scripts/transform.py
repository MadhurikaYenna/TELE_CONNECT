import os
import pandas as pd
 
# Purpose: Clean and transform Titanic dataset
def transform_data(raw_path):
    # Ensure the path is relative to project root
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # go up one level
    staged_dir = os.path.join(base_dir, "data", "staged")
    os.makedirs(staged_dir, exist_ok=True)
 
    df = pd.read_csv(raw_path)
    df['TotalCharges']=pd.to_numeric(df['TotalCharges'],errors='coerce')
    # --- 1️⃣ Handle missing values ---
    df['TotalCharges']=df['TotalCharges'].fillna(df['TotalCharges'].median())
    
    # --- 2️⃣ Feature engineering ---
    def tenure_gp(x):
        if(0<=x<=12):
            return 'New'
        elif(13<=x<=36):
            return 'Regular'
        elif(37<=x<=60):
            return 'Loyal'
        else:
            return "Champion"

    df['tenure_group']=df['tenure'].apply(tenure_gp)
    df['MonthlyCharges'] = pd.to_numeric(df['MonthlyCharges'], errors='coerce')
    def monthly_charge(x):
        if(x<30):
            return 'Low'
        elif(30<=x<=70):
            return 'Medium'
        else:
            return 'High'

    df['monthly_charge_segment']=df['MonthlyCharges'].apply(monthly_charge)


    def inter(x):
        if(x=='DSL' or x=='Fiber optic'):
            return 1
        else:
            return 0


    df['has_internet_service']=df['InternetService'].apply(inter)

    def multi(x):
        if(x=='Yes'):
            return 1
        else:
            return 0
                                                      


    df['is_multi_line_user']=df['MultipleLines'].apply(multi)

    def contract(x):
        if(x=='Month-to-month'):
            return 0
        elif(x=='One year'):
            return 1
        else:
            return 2

    df['contract_type_code']=df['Contract'].apply(contract)

    # --- 3️⃣ Drop unnecessary columns ---
    df.drop(columns=['customerID','gender'], inplace=True, errors="ignore")
 
    # --- 4️⃣ Save transformed data ---
    staged_path = os.path.join(staged_dir, "churn_transformed.csv")
    df.to_csv(staged_path, index=False)
    print(f"✅ Data transformed and saved at: {staged_path}")
    return staged_path
 
 
if __name__ == "__main__":
    from extract import extract_data
    raw_path = extract_data()
    transform_data(raw_path)
 
 