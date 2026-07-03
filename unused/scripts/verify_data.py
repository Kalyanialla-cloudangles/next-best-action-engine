import pandas as pd
import sys

customers = pd.read_csv('dataset/customers.csv')
transactions = pd.read_csv('dataset/transactions.csv')
cust_features = pd.read_csv('dataset/customer_features.csv')

sal = transactions[transactions['mcc_category'] == 'Salary Credit']
print('=== Salary Transaction Stats ===')
print(sal['amount_inr'].describe())
print(f'\nTotal customers: {len(customers)}')
print(f'Total transactions: {len(transactions)}')
print(f'Customers with salary data: {sal["customer_id"].nunique()}')

print('\n=== Sample Customers ===')
for cid in ['CUST000001', 'CUST000010', 'CUST000100', 'CUST000200']:
    c = customers[customers['customer_id'] == cid].iloc[0]
    c_sal = sal[sal['customer_id'] == cid]
    sal_avg = c_sal['amount_inr'].mean()
    print(f'\n{cid}: band={c["income_band"]}, segment={c["segment"]}')
    print(f'  Avg salary: Rs{sal_avg:,.0f}/mo')
    print(f'  Salary amounts: {c_sal["amount_inr"].tolist()}')
    debits = transactions[(transactions['customer_id'] == cid) & (transactions['transaction_type'] == 'DEBIT')]
    total_debit = debits['amount_inr'].sum()
    print(f'  Total debits (all): Rs{total_debit:,.0f}')
    print(f'  Est monthly debit: Rs{total_debit / 3:,.0f} (over ~90d)')

print('\n=== Income Band Distribution ===')
print(customers['income_band'].value_counts())

print('\n=== Segment Distribution ===')
print(customers['segment'].value_counts())

# Verify income > spend for sample
print('\n=== Income vs Spend Check (first 10) ===')
for cid in customers['customer_id'].head(10):
    c = customers[customers['customer_id'] == cid].iloc[0]
    _, lo, hi = [('0-3L', 0, 300000), ('3-6L', 300000, 600000), ('6-10L', 600000, 1000000),
                 ('10-15L', 1000000, 1500000), ('15-25L', 1500000, 2500000), ('25L+', 2500000, 10000000)][
        [b[0] for b in [('0-3L', 0, 300000), ('3-6L', 300000, 600000), ('6-10L', 600000, 1000000),
                        ('10-15L', 1000000, 1500000), ('15-25L', 1500000, 2500000), ('25L+', 2500000, 10000000)]].index(c['income_band'])
    ]
    monthly_income = (lo + hi) / 2 / 12
    debits = transactions[(transactions['customer_id'] == cid) & (transactions['transaction_type'] == 'DEBIT')]
    monthly_spend = debits['amount_inr'].sum() / 3  # approx
    savings = monthly_income - monthly_spend
    print(f'  {cid}: income=Rs{monthly_income:,.0f}, spend=Rs{monthly_spend:,.0f}, savings=Rs{savings:,.0f}')
