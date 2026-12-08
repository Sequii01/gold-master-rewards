"""Autenticación TOTP voluntaria, límites y segundo factor de demostración."""
import base64,hashlib,hmac,secrets,struct,time
from economy import require,verify,audit,now
def code(secret,counter):
    raw=hmac.new(base64.b32decode(secret),struct.pack(">Q",counter),hashlib.sha1).digest();offset=raw[-1]&15
    return str((struct.unpack(">I",raw[offset:offset+4])[0]&0x7fffffff)%1000000).zfill(6)
def check(secret,value):
    return any(hmac.compare_digest(code(secret,int(time.time())//30+delta),str(value)) for delta in (-1,0,1))
def manage(d,u,action,p):
    if action not in ["mfaStart","mfaEnable","mfaDisable"]:return None
    require(verify(p.get("password",""),u["pw"]),"Contraseña incorrecta.")
    if action=="mfaStart":
        require(not u.get("totp"),"El segundo factor ya está habilitado.")
        key=base64.b32encode(secrets.token_bytes(20)).decode();u["pendingTotp"]=key;return {"secret":key}
    if action=="mfaEnable":
        require(u.get("pendingTotp") and check(u["pendingTotp"],p.get("otp")),"Código de autenticador inválido.");u["totp"]=u.pop("pendingTotp")
    else:
        require(u.get("totp") and check(u["totp"],p.get("otp")),"Código de autenticador inválido.");u.pop("totp")
    audit(d,u["id"],action,"Cambio de segundo factor");return {"ok":True}
