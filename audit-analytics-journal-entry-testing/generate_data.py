"""
Generates a SYNTHETIC general ledger for audit journal-entry testing practice.
All data is fictional. No real company or client data is used.
Run:  python generate_data.py
Creates: audit_ledger.db (SQLite), CSV copies, and answer_key.csv (planted red flags).
"""
import random, sqlite3, csv, datetime as dt

random.seed(42)
YEAR = 2025
APPROVAL_LIMIT = 5000  # entries >= 5,000 need Finance Manager approval (user09/user10)

# ---------- reference data ----------
users = [(f"user{n:02d}", f"user{n:02d}", role) for n, role in
         [(1,"Accountant"),(2,"Accountant"),(3,"Accountant"),(4,"Accountant"),(5,"Accountant"),(6,"Accountant"),
          (7,"Senior Accountant"),(8,"Senior Accountant"),(9,"Finance Manager"),(10,"Finance Manager")]]
users = [(u[0], u[2]) for u in users]
accountants = [f"user{n:02d}" for n in range(1,7)]
seniors     = ["user07","user08"]
managers    = ["user09","user10"]

accounts = [
 (1100,"Bank","Asset"),(1200,"Trade Receivables","Asset"),(1500,"Fixed Assets","Asset"),
 (2100,"Trade Payables","Liability"),(4000,"Sales Revenue","Revenue"),(5000,"Cost of Sales","Expense"),
 (6100,"Office Expenses","Expense"),(6200,"Professional Fees","Expense"),(6300,"Travel and Entertainment","Expense"),
 (6400,"Marketing","Expense"),(6500,"Rent and Utilities","Expense"),(6600,"Salaries and Wages","Expense"),
 (6700,"IT and Software","Expense"),
]
acct_names = {a[0]:a[1] for a in accounts}
acct_type  = {a[0]:a[2] for a in accounts}
desc = {
 1100:["Bank receipt","Bank transfer","Bank charges"],1200:["Customer invoice","Customer payment applied"],
 1500:["Equipment purchase","Furniture purchase"],2100:["Supplier invoice","Supplier payment"],
 4000:["Sales invoice","Service revenue","Subscription revenue"],5000:["Materials purchase","Freight and handling"],
 6100:["Stationery","Office supplies","Printer toner"],6200:["Consulting fee","Legal fee","Audit fee accrual"],
 6300:["Client lunch","Flight booking","Hotel stay"],6400:["Online ads","Trade fair stand","Print brochures"],
 6500:["Office rent","Electricity","Water and internet"],6600:["Monthly payroll","Overtime payment","Bonus"],
 6700:["Software licence","Cloud hosting","IT support"],
}
holidays = [dt.date(YEAR,1,1),dt.date(YEAR,3,31),dt.date(YEAR,4,18),dt.date(YEAR,5,1),
            dt.date(YEAR,8,15),dt.date(YEAR,9,8),dt.date(YEAR,12,8),dt.date(YEAR,12,25)]
hol_names = ["New Year","Public holiday 1","Good Friday","Labour Day","Public holiday 2","Public holiday 3","Public holiday 4","Christmas"]

all_days = [dt.date(YEAR,1,1)+dt.timedelta(d) for d in range(365)]
workdays = [d for d in all_days if d.weekday()<5 and d not in holidays]
weekends = [d for d in all_days if d.weekday()>=5]
weekday_holidays = [h for h in holidays if h.weekday()<5]

def dr_cr(acct):
    return "Credit" if acct_type[acct] in ("Revenue","Liability") else "Debit"

def normal_amount():
    while True:
        a = round(min(max(random.lognormvariate(6.8,1.0),20),38000),2)
        if 4900 <= a < 5000: continue
        if a % 100 == 0 or a % 1000 == 0: continue
        return a

def approver_for(amount, entered):
    pool = managers if amount >= APPROVAL_LIMIT else seniors+managers
    return random.choice([p for p in pool if p != entered])

def make(date, acct, amount, entered, approved, description=None):
    return dict(posting_date=date, account_code=acct, description=description or
                f"{random.choice(desc[acct])} - REF{random.randint(1000,9999)}",
                amount=amount, dr_cr=dr_cr(acct), entered_by=entered, approved_by=approved, flag=None, note="")

rows = []
# ---------- normal entries ----------
for _ in range(4800):
    acct = random.choice([a[0] for a in accounts])
    amt = normal_amount()
    ent = random.choice(accountants+seniors)
    rows.append(make(random.choice(workdays), acct, amt, ent, approver_for(amt, ent)))

# ---------- planted red flags ----------
def plant(n, flag, builder):
    for _ in range(n):
        r = builder(); r["flag"] = flag; rows.append(r)

def b_weekend():
    amt = normal_amount(); ent = random.choice(accountants)
    return make(random.choice(weekends), random.choice([a[0] for a in accounts]), amt, ent, approver_for(amt, ent))
def b_holiday():
    amt = normal_amount(); ent = random.choice(accountants)
    return make(random.choice(weekday_holidays), random.choice([a[0] for a in accounts]), amt, ent, approver_for(amt, ent))
def b_round():
    amt = float(random.choice([10000,15000,20000,25000,30000,40000,50000,75000,100000])); ent = random.choice(accountants+seniors)
    return make(random.choice(workdays), random.choice([6200,6400,1500,5000,6700]), amt, ent, random.choice([m for m in managers]))
def b_justunder():
    amt = round(random.uniform(4900,4999.99),2); ent = "user04" if random.random()<0.7 else random.choice(accountants)
    return make(random.choice(workdays), random.choice([6100,6200,6300,6400,6700]), amt, ent, random.choice([s for s in seniors]))
def b_self():
    ent = random.choice(seniors+managers); amt = normal_amount()
    return make(random.choice(workdays), random.choice([a[0] for a in accounts]), amt, ent, ent)
def b_period_end():
    amt = round(random.uniform(55000,250000),2); ent = random.choice(seniors)
    return make(random.choice([dt.date(YEAR,6,30),dt.date(YEAR,9,30),dt.date(YEAR,12,31)]),
                random.choice([4000,1200,2100]), amt, ent, approver_for(amt, ent),
                description=random.choice(["Adjustment","Year-end true-up","Manual correction","Misc"]))
plant(40,"weekend_posting",b_weekend); plant(15,"holiday_posting",b_holiday); plant(35,"round_amount",b_round)
plant(40,"just_under_limit",b_justunder); plant(30,"self_approved",b_self); plant(15,"period_end_large",b_period_end)

# duplicates: copy 25 existing normal entries
originals = random.sample([r for r in rows if r["flag"] is None and r["amount"]>500], 25)
for o in originals:
    d = o["posting_date"] + dt.timedelta(random.randint(0,5))
    if d not in workdays: d = o["posting_date"]
    c = dict(o); c["posting_date"]=d; c["flag"]="duplicate"; c["note"]="copy"
    o["flag"]="duplicate"; o["note"]="original"
    rows.append(c)

# ---------- finalise ----------
rows.sort(key=lambda r:(r["posting_date"], random.random()))
for i,r in enumerate(rows,1):
    r["entry_id"]=f"JE-{i:05d}"; r["posting_date"]=r["posting_date"].isoformat()
    r["period"]=r["posting_date"][:7]

conn = sqlite3.connect("audit_ledger.db"); cur = conn.cursor()
cur.executescript("""
DROP TABLE IF EXISTS journal_entries; DROP TABLE IF EXISTS users; DROP TABLE IF EXISTS accounts; DROP TABLE IF EXISTS holidays;
CREATE TABLE users (user_id TEXT PRIMARY KEY, role TEXT);
CREATE TABLE accounts (account_code INTEGER PRIMARY KEY, account_name TEXT, account_type TEXT);
CREATE TABLE holidays (holiday_date TEXT PRIMARY KEY, holiday_name TEXT);
CREATE TABLE journal_entries (
  entry_id TEXT PRIMARY KEY, posting_date TEXT, period TEXT, account_code INTEGER, description TEXT,
  amount REAL, dr_cr TEXT, entered_by TEXT, approved_by TEXT,
  FOREIGN KEY(account_code) REFERENCES accounts(account_code),
  FOREIGN KEY(entered_by) REFERENCES users(user_id), FOREIGN KEY(approved_by) REFERENCES users(user_id));
""")
cur.executemany("INSERT INTO users VALUES (?,?)", users)
cur.executemany("INSERT INTO accounts VALUES (?,?,?)", accounts)
cur.executemany("INSERT INTO holidays VALUES (?,?)", [(h.isoformat(),n) for h,n in zip(holidays,hol_names)])
cols=["entry_id","posting_date","period","account_code","description","amount","dr_cr","entered_by","approved_by"]
cur.executemany(f"INSERT INTO journal_entries VALUES ({','.join('?'*len(cols))})", [[r[c] for c in cols] for r in rows])
conn.commit()

def dump(name, query, header):
    with open(name,"w",newline="") as f:
        w=csv.writer(f); w.writerow(header); w.writerows(cur.execute(query).fetchall())
dump("journal_entries.csv","SELECT * FROM journal_entries",cols)
dump("users.csv","SELECT * FROM users",["user_id","role"])
dump("accounts.csv","SELECT * FROM accounts",["account_code","account_name","account_type"])
dump("holidays.csv","SELECT * FROM holidays",["holiday_date","holiday_name"])
with open("answer_key.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["entry_id","flag_type","note"])
    for r in rows:
        if r["flag"]: w.writerow([r["entry_id"],r["flag"],r["note"]])
conn.close()
print(len(rows),"entries,", sum(1 for r in rows if r["flag"]),"planted flags")
