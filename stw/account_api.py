from core.epic import ACCOUNT

def account_url(s, suffix=""):
    return f"{ACCOUNT}/public/account/{s.account_id}{suffix}"


