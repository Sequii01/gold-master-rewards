"""Pequeños recursos de demostración aprobados por tipo y tamaño."""
import base64,hashlib
from economy import require
def save_image(d,encoded):
    if not encoded:return ""
    raw=base64.b64decode(encoded,validate=True);require(len(raw)<=700000 and (raw.startswith(b"\x89PNG\r\n\x1a\n") or raw.startswith(b"\xff\xd8\xff")),"Selecciona PNG o JPEG de hasta 700 KB.")
    ident=hashlib.sha256(raw).hexdigest();d.setdefault("images",{})[ident]=dict(type="image/png" if raw[0]==137 else "image/jpeg",data=encoded)
    return ident
