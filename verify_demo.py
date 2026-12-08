"""Pruebas de integración WSGI en base temporal sin tocar cuentas desplegadas."""
import io,json,os,tempfile,unittest,uuid
from pathlib import Path
if os.environ.get("DATABASE_URL") or os.environ.get("RENDER"):
    raise RuntimeError("Ejecuta las pruebas en una base temporal local.")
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
    def test_withdrawal_lifecycle_and_stock_reservation(self):
        self.login("alma");self.action("withdraw",gt=25000,method="USDT",extra="Sí");key=self.state()["requests"][0]["id"]
        self.login("direccion");self.action("review",id=key,decision="Aprobar",reason="Ensayo")
        self.assertEqual(self.state()["requests"][0]["status"],"Aprobado")
        self.action("advanceWithdrawal",id=key);self.action("advanceWithdrawal",id=key);self.action("advanceWithdrawal",400,id=key)
        product=next(i for i in self.state()["items"] if i["kind"]=="product")
        self.action("productOptions",id=product["id"],approval="Manual",featured="Sí",promo=10)
        self.login("alma");balance=self.state()["user"]["balance"];self.action("buy",cart={product["id"]:1});order=self.state()["orders"][0];self.assertEqual(order["status"],"En revisión")
        self.login("direccion");self.action("orderReview",id=order["id"],decision="Rechazar",reason="Prueba de devolución")
        self.login("alma");self.assertEqual(self.state()["user"]["balance"],balance);self.assertEqual(self.state()["user"]["held"],0)
    def test_commission_stages_and_agreements(self):
        self.login("direccion");before=self.state()["backing"];params=dict(user="alma",ticket="demo-staged",lots=1)
        self.action("stage",stage="Estimada",**params);self.action("stage",stage="Pendiente",**params);self.assertEqual(self.state()["backing"],before)
        self.action("stage",stage="Pagada",**params);self.action("stage",400,stage="Pagada",**params)
        self.action("legal",title="Gold Tokens",text="Revisión ficticia 2")
        self.login("alma");self.action("topup",400,gt=50);self.action("acceptLegal");self.action("topup",gt=50)
    def test_protected_reserve_and_campaign(self):
        self.login("direccion");start=self.state()["reserve"];self.action("protect",gt=1000,reason="Ensayo",plan="Reponer el próximo mes")
        r=self.state()["reservePending"][-1];self.action("protectReview",400,id=r["id"],decision="Aprobar")
        self.login("control");self.action("protectReview",id=r["id"],decision="Aprobar");self.assertEqual(self.state()["reserve"],start-1000)
        self.login("alma");self.action("joinCampaign",id="founders");m=next(i for i in self.state()["items"] if i["kind"]=="mission");self.action("claim",id=m["id"]);self.assertEqual(self.state()["user"]["xp"],3150)
    def test_security_and_education(self):
        import time
        from security import code
        self.login("alma");pw=seedpass("alma");_,r=self.req("/api/mfa",dict(action="mfaStart",password=pw));otp=code(r["secret"],int(time.time())//30)
        self.assertEqual(self.req("/api/mfa",dict(action="mfaEnable",password=pw,otp=otp))[0]["code"],200)
        self.assertEqual(self.req("/api/login",dict(email="alma@gmr.example",password=pw))[0]["code"],400)
        self.assertEqual(self.req("/api/login",dict(email="alma@gmr.example",password=pw,otp=otp))[0]["code"],200)
        self.login("direccion");course=next(i for i in self.state()["items"] if i["kind"]=="course")
        self.action("courseFunds",id=course["id"],gt=250,stock=2)
        self.action("quizSetup",id=course["id"],lines="Unidad de aprendizaje|XP\nMoneda|GT",score=100)
        self.login("valeria");self.action("exam",id=course["id"],answer="XP",answer1="GT")
        self.assertEqual(self.state()["enroll"][0]["score"],100);self.assertEqual(self.state()["quizAttempts"][-1]["score"],100)
        self.assertTrue(any(x["kind"]=="Recompensa educativa" and x["gt"]==250 for x in self.state()["ledger"]))

if __name__=="__main__":unittest.main()
