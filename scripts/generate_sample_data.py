"""
Generate Sample Bank Loan Data for Testing Training Pipeline
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random

# Set random seed for reproducibility
np.random.seed(42)
random.seed(42)

def generate_sample_loan_data(n_samples=1000, default_rate=0.20):
    """
    Generate synthetic bank loan data for testing
    
    Args:
        n_samples: Number of loan records to generate
        default_rate: Proportion of loans that default (0-1)
    
    Returns:
        DataFrame with synthetic loan data
    """
    
    print(f"Generating {n_samples} loan records...")
    
    # Loan purposes
    purposes = ['debt_consolidation', 'credit_card', 'home_improvement', 
                'small_business', 'major_purchase', 'car', 'medical', 'other']
    
    # Employment length categories
    emp_lengths = ['< 1 year', '1 year', '2 years', '3 years', '4 years', 
                   '5 years', '6 years', '7 years', '8 years', '9 years', '10+ years']
    
    # Home ownership
    home_ownership = ['RENT', 'OWN', 'MORTGAGE', 'OTHER']
    
    # Verification status
    verification_status = ['Verified', 'Source Verified', 'Not Verified']
    
    # Loan grades
    grades = ['A', 'B', 'C', 'D', 'E', 'F', 'G']
    sub_grades = []
    for grade in grades:
        for num in range(1, 6):
            sub_grades.append(f"{grade}{num}")
    
    # Generate data
    data = []
    
    for i in range(n_samples):
        # Determine if this loan will default
        will_default = np.random.random() < default_rate
        
        # Generate features with some correlation to default
        if will_default:
            # Defaulted loans tend to have worse characteristics
            loan_amnt = np.random.randint(5000, 35000)
            int_rate = np.random.uniform(12.0, 25.0)
            annual_inc = np.random.uniform(20000, 80000)
            dti = np.random.uniform(20.0, 40.0)
            credit_score = np.random.randint(580, 700)
            delinq_2yrs = np.random.choice([0, 1, 2, 3], p=[0.3, 0.3, 0.2, 0.2])
            pub_rec = np.random.choice([0, 1, 2], p=[0.5, 0.3, 0.2])
            grade = np.random.choice(['D', 'E', 'F', 'G'])
        else:
            # Good loans have better characteristics
            loan_amnt = np.random.randint(3000, 30000)
            int_rate = np.random.uniform(5.0, 15.0)
            annual_inc = np.random.uniform(40000, 150000)
            dti = np.random.uniform(5.0, 25.0)
            credit_score = np.random.randint(650, 850)
            delinq_2yrs = np.random.choice([0, 1], p=[0.8, 0.2])
            pub_rec = np.random.choice([0, 1], p=[0.9, 0.1])
            grade = np.random.choice(['A', 'B', 'C'])
        
        # Calculate some derived fields
        installment = loan_amnt * (int_rate/100/12) / (1 - (1 + int_rate/100/12)**(-36))
        
        # Generate subgrade based on grade
        sub_grade_options = [sg for sg in sub_grades if sg.startswith(grade)]
        sub_grade = random.choice(sub_grade_options)
        
        # Generate term (36 or 60 months)
        term = random.choice([36, 60])
        
        # Generate loan status
        if will_default:
            loan_status = random.choice(['Charged Off', 'Default', 'Late (31-120 days)'])
        else:
            loan_status = random.choice(['Fully Paid', 'Current'])
        
        # Generate issue date (within last 3 years)
        days_ago = random.randint(0, 1095)
        issue_date = (datetime.now() - timedelta(days=days_ago)).strftime('%Y-%m-%d')
        
        record = {
            'loan_id': f'LOAN{i+1:06d}',
            'loan_amnt': round(loan_amnt, 2),
            'funded_amnt': round(loan_amnt * 0.98, 2),  # Slightly less than requested
            'term': f' {term} months',
            'int_rate': round(int_rate, 2),
            'installment': round(installment, 2),
            'grade': grade,
            'sub_grade': sub_grade,
            'emp_length': random.choice(emp_lengths),
            'home_ownership': random.choice(home_ownership),
            'annual_inc': round(annual_inc, 2),
            'verification_status': random.choice(verification_status),
            'issue_date': issue_date,
            'loan_status': loan_status,
            'purpose': random.choice(purposes),
            'dti': round(dti, 2),
            'delinq_2yrs': delinq_2yrs,
            'fico_range_low': credit_score,
            'fico_range_high': credit_score + 20,
            'open_acc': random.randint(3, 20),
            'pub_rec': pub_rec,
            'revol_bal': random.randint(0, 50000),
            'revol_util': round(random.uniform(0, 100), 1),
            'total_acc': random.randint(5, 40),
            'initial_list_status': random.choice(['w', 'f']),
            'application_type': random.choice(['Individual', 'Joint App']),
        }
        
        data.append(record)
    
    df = pd.DataFrame(data)
    
    # Add some missing values to make it realistic
    missing_rate = 0.05
    for col in ['emp_length', 'annual_inc', 'dti', 'revol_util']:
        missing_mask = np.random.random(len(df)) < missing_rate
        df.loc[missing_mask, col] = np.nan
    
    print(f"✓ Generated {len(df)} records")
    print(f"✓ Default rate: {df['loan_status'].isin(['Charged Off', 'Default', 'Late (31-120 days)']).mean():.2%}")
    print(f"✓ Features: {len(df.columns)}")
    
    return df

def main():
    """Generate and save sample data"""
    
    print("=" * 60)
    print("Sample Bank Loan Data Generator")
    print("=" * 60)
    
    # Generate data
    df = generate_sample_loan_data(n_samples=1000, default_rate=0.20)
    
    # Save to CSV
    output_file = 'sample_loan_data.csv'
    df.to_csv(output_file, index=False)
    print(f"\n✓ Saved to: {output_file}")
    
    # Display sample
    print("\n" + "=" * 60)
    print("Sample Records (first 5):")
    print("=" * 60)
    print(df.head())
    
    # Display statistics
    print("\n" + "=" * 60)
    print("Dataset Statistics:")
    print("=" * 60)
    print(f"Total records: {len(df)}")
    print(f"Total features: {len(df.columns)}")
    print(f"\nLoan Status Distribution:")
    print(df['loan_status'].value_counts())
    print(f"\nGrade Distribution:")
    print(df['grade'].value_counts().sort_index())
    print(f"\nMissing Values:")
    print(df.isnull().sum()[df.isnull().sum() > 0])
    
    # Display quality metrics
    print("\n" + "=" * 60)
    print("Quality Checks:")
    print("=" * 60)
    print(f"✓ Minimum rows (>= 100): {len(df) >= 100}")
    print(f"✓ Has loan_status: {'loan_status' in df.columns}")
    print(f"✓ Has loan_amnt: {'loan_amnt' in df.columns}")
    print(f"✓ Has int_rate: {'int_rate' in df.columns}")
    print(f"✓ Has annual_inc: {'annual_inc' in df.columns}")
    print(f"✓ No completely empty columns: {df.isnull().all().sum() == 0}")
    print(f"✓ Max missing per column: {df.isnull().mean().max():.1%} (should be < 80%)")
    
    print("\n" + "=" * 60)
    print("🎉 Sample data generation complete!")
    print("=" * 60)
    print("\nNext steps:")
    print("1. Upload to S3:")
    print(f"   aws s3 cp {output_file} s3://YOUR-BUCKET/banks/test_bank/raw/sample.csv")
    print("2. Run the training pipeline:")
    print("   argo submit -n argo --from workflowtemplate/universal-bank-training ...")

if __name__ == '__main__':
    main()
