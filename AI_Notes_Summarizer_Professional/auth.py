"""Small local-demo authentication module using PBKDF2 password hashing."""
import hashlib, hmac, os, re
from database import create_user, get_user

def hash_password(password, salt=None):
    salt = salt or os.urandom(16)
    digest=hashlib.pbkdf2_hmac('sha256',password.encode('utf-8'),salt,260000)
    return salt.hex()+':'+digest.hex()

def verify_password(password, stored):
    try:
        salt_hex,digest_hex=stored.split(':',1)
        candidate=hash_password(password,bytes.fromhex(salt_hex)).split(':',1)[1]
        return hmac.compare_digest(candidate,digest_hex)
    except Exception: return False

def register(name,email,password):
    if not name.strip(): return False,'Please enter your name.'
    if not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$',email): return False,'Enter a valid email address.'
    if len(password)<8: return False,'Password must contain at least 8 characters.'
    user_id=create_user(name.strip(),email,hash_password(password))
    if not user_id: return False,'An account with this email already exists.'
    return True,'Account created. You can now log in.'

def login(email,password):
    user=get_user(email.strip())
    if user and verify_password(password,user['password_hash']):
        return {'id':user['id'],'name':user['name'],'email':user['email']}
    return None
