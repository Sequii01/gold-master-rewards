"""Exportación operativa gzip, de uso privado. Nunca se sirve por HTTP."""
import gzip,json,os,sys
from db import transaction
def main(path):
    with transaction() as state:
        data=json.dumps(state,ensure_ascii=False).encode()
    with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"wb") as out:
        out.write(gzip.compress(data))
if __name__=="__main__":main(sys.argv[1])
