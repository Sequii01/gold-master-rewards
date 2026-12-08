"""Pruebas de integración WSGI en base temporal sin tocar cuentas desplegadas."""
import io,json,os,tempfile,unittest,uuid
from pathlib import Path
os.environ.setdefault("DEMO_KEY","test-only-"+uuid.uuid4().hex)
from app import app,transaction
from economy import seedpass
class DemoTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();os.environ["LOCAL_DB"]=self.temp.name+"/test.sqlite";self.cookie=""
    def tearDown(self):self.temp.cleanup()
    def req(self,path,data=None,cookie=None):
        raw=json.dumps(data or {}).encode();meta={};env=dict(PATH_INFO=path,REQUEST_METHOD="GET" if data is None else "POST",HTTP_COOKIE=self.cookie if cookie is None else cookie,HTTP_X_GMR="1",CONTENT_TYPE="application/json",CONTENT_LENGTH=str(len(raw)),REMOTE_ADDR=str(uuid.uuid4()))
        env["wsgi.input"]=io.BytesIO(raw)
        def start(code,headers):meta.update(code=int(code[:3]),headers=dict(headers))
        body=b"".join(app(env,start));return meta,json.loads(body) if path.startswith("/api") else body
    def login(self,id):
        m,b=self.req("/api/login",dict(email=id+"@gmr.example",password=seedpass(id)));self.assertEqual(m["code"],200,b);self.cookie=m["headers"]["Set-Cookie"].split(";")[0];return self.cookie
    def action(self,a,expect=200,**p):
        m,b=self.req("/api/action",dict(action=a,nonce=str(uuid.uuid4()),**p));self.assertEqual(m["code"],expect,b)
    def state(self):return self.req("/api/state")[1]
    def test_access_registration_recovery(self):
        self.assertEqual(self.req("/")[0]["code"],200);self.assertEqual(self.req("/api/state")[0]["code"],401)
        m,b=self.req("/api/register",dict(name="Prueba",email="qa@example.test",password="una-clave-temporal",terms=True,ref="alma"));self.assertEqual(m["code"],200);self.cookie=m["headers"]["Set-Cookie"].split(";")[0]
        self.assertEqual(self.state()["user"]["ref"],"alma");self.action("settings",400,id="store");self.assertNotIn("backing",self.state());self.assertNotIn("pw",self.state()["user"])
        self.assertEqual(self.req("/api/recover",dict(email="qa@example.test",password="otra-clave-temporal",code=b["recovery"]))[0]["code"],200);self.assertEqual(self.req("/api/state")[0]["code"],401)
    def test_finance(self):
        self.login("direccion");s=self.state();self.assertEqual(sum(float(x["lots"]) for x in s["commissions"]),1500);self.assertEqual([sum(x["amounts"][i] for x in s["commissions"]) for i in range(5)],[37500000,3000000,2250000,750000,1500000])
        self.action("commission",user="alma",ticket="t-1",lots=".25");self.action("commission",400,user="alma",ticket="t-1",lots=".25");self.assertEqual(self.state()["reserve"],1500250)
        self.login("alma");start=self.state()["user"]["balance"];p=dict(action="topup",gt=1000,nonce="same");self.req("/api/action",p);self.req("/api/action",p);self.assertEqual(self.state()["user"]["balance"],start+1000)
        self.action("transfer",400,user="alma",gt=100);self.action("withdraw",400,gt=5,method="USDT");self.action("transfer",400,user="diego",gt=start*10)
        self.action("transfer",user="diego",gt=100000);key=self.state()["requests"][0]["id"];self.login("direccion");self.action("review",id=key,decision="Aprobar",reason="Auditoría");self.action("review",400,id=key,decision="Aprobar",reason="Duplicado");self.login("control");self.action("review",id=key,decision="Aprobar",reason="Control independiente")
        self.login("alma");self.action("withdraw",gt=20000,method="USDT",extra="Sí");key=self.state()["requests"][0]["id"];self.action("cancel",id=key);self.assertEqual(self.state()["user"]["held"],0)
        with transaction() as d:self.assertEqual(d["backing"],sum(v["balance"]+v["held"] for v in d["users"].values()))
    def test_store_academy_mission(self):
        self.login("alma");s=self.state();m,c,p=[next(i for i in s["items"] if i["kind"]==k) for k in ("mission","course","product")]
        self.action("claim",id=m["id"]);self.action("claim",400,id=m["id"]);self.assertEqual(self.state()["user"]["xp"],3000)
        self.action("enroll",id=c["id"]);self.action("exam",id=c["id"],answer="otra");self.action("exam",id=c["id"],answer="XP");self.assertTrue(self.state()["enroll"][0]["cert"])
        self.action("buy",cart={p["id"]:2});self.assertEqual(self.state()["orders"][0]["gt"],p["gt"]*2)
        self.login("docencia");self.action("commission",400,user="alma",ticket="bad",lots=1)
        self.action("publish",kind="course",title="Curso PDF",description="Descripción",category="General",lesson="Contenido",question="Pregunta",answer="Respuesta",gt=0,xp=150,file=dict(data="JVBERi0xLjQK"));self.assertTrue(self.state()["items"][-1]["hasFile"])
    def test_restore_and_session(self):
        self.login("direccion");self.action("settings",id="store");self.assertFalse(self.state()["settings"]["store"])
        self.assertEqual(self.req("/api/restore",dict(confirm="RESTAURAR",password=seedpass("direccion")))[0]["code"],200)
        self.assertEqual(self.req("/api/state")[0]["code"],401);self.login("direccion");self.assertTrue(self.state()["settings"]["store"])
if __name__=="__main__":unittest.main()
