"""Mesa3D generic UI host test on own synthetic server, no actual Mesa3D server."""
import os,sys,ctypes,time,json,subprocess,threading,http.server,pathlib
from ctypes import wintypes as w
from PIL import Image
import psutil
root=pathlib.Path(__file__).resolve().parent
# Exact loopback, fail closed if already occupied. No other routes or physical devices.
state={'clicks':0,'resize_clicked':0}
HTML="""<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Mesa 3D QA</title><style>body{margin:0;background:#081525;color:#e9ebf2;font:16px Segoe UI,sans-serif}#topo{height:70px;display:flex;align-items:center;gap:12px;padding:0 24px;background:#13283b}#topoDir{margin-left:auto;display:flex;align-items:center}main{padding:28px}button{padding:10px 18px;border-radius:10px;background:#23495c;color:#fff;border:1px solid #56818f}</style><header id="topo"><b>Mesa 3D — fixture local</b><div id="topoDir">QA independente</div></header><main><p>Somente conteúdo sintético. Nenhum dispositivo.</p><button id="click" aria-label="Acao sintetica" onclick="fetch('/qa-click').then(()=>document.getElementById('result').textContent='confirmado')">Acao sintetica</button><p id="result">pronto</p><button id="resize-qa" aria-label="Teste resize sintetico" onclick="if(window.pywebview?.api){window.pywebview.api.redimensionar(48,32).then(()=>fetch('/qa-resize'))}">Teste resize sintetico</button></main></html>"""
class Handler(http.server.BaseHTTPRequestHandler):
 def do_GET(self):
  if self.path=='/api/estado':content=json.dumps({'versao':'3.3B','scan3d':{}}).encode();typ='application/json'
  elif self.path=='/':content=HTML.encode('utf-8');typ='text/html; charset=utf-8'
  elif self.path=='/qa-click':state['clicks']+=1;content=b'ok';typ='text/plain'
  elif self.path=='/qa-resize':state['resize_clicked']+=1;content=b'ok';typ='text/plain'
  else:self.send_error(404);return
  self.send_response(200);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(content)));self.end_headers();self.wfile.write(content)
 def log_message(self,*args):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8862),Handler);threading.Thread(target=srv.serve_forever,daemon=True).start()
u=ctypes.WinDLL('user32',use_last_error=True);g=ctypes.WinDLL('gdi32',use_last_error=True)
u.GetWindowLongW.argtypes=[w.HWND,ctypes.c_int];u.GetWindowLongW.restype=ctypes.c_long
u.GetWindowThreadProcessId.argtypes=[w.HWND,ctypes.POINTER(w.DWORD)]
u.GetWindowRect.argtypes=[w.HWND,ctypes.POINTER(w.RECT)]
u.IsWindow.argtypes=[w.HWND];u.IsWindow.restype=w.BOOL
u.GetWindowRgn.argtypes=[w.HWND,w.HANDLE];u.GetWindowRgn.restype=ctypes.c_int
u.SetWindowPos.argtypes=[w.HWND,w.HWND,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,w.UINT]
g.CreateRectRgn.argtypes=[ctypes.c_int]*4;g.CreateRectRgn.restype=w.HANDLE
g.PtInRegion.argtypes=[w.HANDLE,ctypes.c_int,ctypes.c_int];g.PtInRegion.restype=w.BOOL
g.DeleteObject.argtypes=[w.HANDLE];u.IsIconic.argtypes=[w.HWND];u.IsZoomed.argtypes=[w.HWND];u.PostMessageW.argtypes=[w.HWND,w.UINT,w.WPARAM,w.LPARAM]
u.GetWindowDC.argtypes=[w.HWND];u.GetWindowDC.restype=w.HDC;u.ReleaseDC.argtypes=[w.HWND,w.HDC]
g.CreateCompatibleDC.argtypes=[w.HDC];g.CreateCompatibleDC.restype=w.HDC;g.CreateCompatibleBitmap.argtypes=[w.HDC,ctypes.c_int,ctypes.c_int];g.CreateCompatibleBitmap.restype=w.HBITMAP
g.SelectObject.argtypes=[w.HDC,w.HANDLE];g.SelectObject.restype=w.HANDLE;g.DeleteDC.argtypes=[w.HDC];u.PrintWindow.argtypes=[w.HWND,w.HDC,w.UINT];u.PrintWindow.restype=w.BOOL
class BMI(ctypes.Structure):
 _fields_=[('size',w.DWORD),('width',w.LONG),('height',w.LONG),('planes',w.WORD),('bpp',w.WORD),('compression',w.DWORD),('sizeimage',w.DWORD),('xpels',w.LONG),('ypels',w.LONG),('clrused',w.DWORD),('clrimportant',w.DWORD)]
g.GetDIBits.argtypes=[w.HDC,w.HBITMAP,w.UINT,w.UINT,ctypes.c_void_p,ctypes.POINTER(BMI),w.UINT];g.GetDIBits.restype=ctypes.c_int
def rect(h):
 r=w.RECT();assert u.GetWindowRect(h,ctypes.byref(r));return [r.left,r.top,r.right-r.left,r.bottom-r.top]
def grab(h,path):
 _,_,ww,hh=rect(h);dc=u.GetWindowDC(h);mem=g.CreateCompatibleDC(dc);bm=g.CreateCompatibleBitmap(dc,ww,hh);old=g.SelectObject(mem,bm)
 try:
  assert u.PrintWindow(h,mem,2);g.SelectObject(mem,old);bmi=BMI(40,ww,-hh,1,32,0,0,0,0,0,0);bits=ctypes.create_string_buffer(ww*hh*4);assert g.GetDIBits(mem,bm,0,hh,bits,ctypes.byref(bmi),0)==hh
  im=Image.frombytes('RGB',(ww,hh),bits.raw,'raw','BGRX');im.save(path);return [ww,hh,len(im.getcolors(ww*hh) or [])]
 finally:g.DeleteObject(bm);g.DeleteDC(mem);u.ReleaseDC(h,dc)
def windows(pid):
 try: kids=[pid]+[p.pid for p in psutil.Process(pid).children(recursive=True)]
 except psutil.Error:kids=[pid]
 hs=[]
 @ctypes.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
 def cb(h,_):
  pp=w.DWORD();u.GetWindowThreadProcessId(h,ctypes.byref(pp))
  if pp.value in kids:
   t=ctypes.create_unicode_buffer(256);u.GetWindowTextW(h,t,256)
   if t.value=='Mesa 3D' and u.IsWindowVisible(h):hs.append(h)
  return True
 u.EnumWindows(cb,0);return hs
import clr
clr.AddReference(r'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\WPF\UIAutomationTypes.dll');clr.AddReference(r'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\WPF\UIAutomationClient.dll')
from System import IntPtr
from System.Windows.Automation import AutomationElement,TreeScope,PropertyCondition,InvokePattern
def launch(name,patched):
 env=dict(os.environ);env['MESA3D_DATA']=str(root/(name+'-synthetic-profile'));env['PYTHONDONTWRITEBYTECODE']='1'
 p=subprocess.Popen([sys.executable,'-B',str(root/'PROGRAMA'/name)],cwd=root,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
 h=None;proof={'pid':p.pid};start=state['clicks']
 try:
  for _ in range(60):
   if p.poll() is not None:raise RuntimeError('owned host exited '+str(p.returncode))
   hs=windows(p.pid)
   if hs:h=hs[0];break
   time.sleep(.5)
  assert h,'owned window absent';time.sleep(2)
  ar=AutomationElement.FromHandle(IntPtr(h))
  def button(names):
   for _ in range(25):
    for n in names:
     e=ar.FindFirst(TreeScope.Descendants,PropertyCondition(AutomationElement.NameProperty,n))
     if e is not None:return e
    time.sleep(.3)
   return None
  def invoke(e):
   assert e is not None;e.GetCurrentPattern(InvokePattern.Pattern).Invoke()
  def wait(pred):
   for _ in range(25):
    if pred():return True
    time.sleep(.2)
   return False
  proof['caption_absent']=not bool(u.GetWindowLongW(h,-16)&0x00c00000)
  invoke(button(['Acao sintetica']));proof['fixture_click']=wait(lambda:state['clicks']==start+1)
  proof['capture']=grab(h,root/(name+'.png'))
  if patched:
   rgn=g.CreateRectRgn(0,0,1,1)
   try:
    proof['region_type']=u.GetWindowRgn(h,rgn);proof['round_corner_out']=not bool(g.PtInRegion(rgn,0,0));proof['center_in']=bool(g.PtInRegion(rgn,60,60))
   finally:g.DeleteObject(rgn)
   found={n:button(v) for n,v in [('min',['Minimizar']),('max',['Maximizar','Maximizar ou restaurar']),('close',['Fechar'])]};proof['controls']={k:e is not None for k,e in found.items()}
   before=rect(h);invoke(button(['Teste resize sintetico']));proof['resize_api']=wait(lambda:state['resize_clicked']==1);after=rect(h);proof['resize_geometry']=after[2]==before[2]+48 and after[3]==before[3]+32;proof['resize_rects']=[before,after]
   invoke(found['max']);proof['max']=wait(lambda:bool(u.IsZoomed(h)))
   invoke(button(['Restaurar','Maximizar ou restaurar']));proof['restore']=wait(lambda:not bool(u.IsZoomed(h)))
   invoke(found['min']);proof['min']=wait(lambda:bool(u.IsIconic(h)));u.ShowWindow(h,9);time.sleep(.7)
   invoke(button(['Fechar']));p.wait(timeout=20);proof['close']=p.returncode==0
  else:
   u.PostMessageW(h,0x10,0,0);p.wait(timeout=20);proof['close']=p.returncode==0
  return proof
 finally:
  if p.poll() is None and h and u.IsWindow(h):
   u.PostMessageW(h,0x10,0,0)
   try:p.wait(timeout=15)
   except subprocess.TimeoutExpired:pass
try:
 base=launch('desktop_baseline.py',False);cand=launch('desktop_windows.py',True)
 gates={'baseline_caption':not base['caption_absent'],'synthetic_content_parity':base['fixture_click'] and cand['fixture_click'],'caption_absent':cand['caption_absent'],'rounded_region':cand['round_corner_out'] and cand['center_in'],'controls':all(cand['controls'].values()),'resize_method_actual':cand['resize_api'] and cand['resize_geometry'],'max_restore_min_close':cand['max'] and cand['restore'] and cand['min'] and cand['close'],'baseline_closed':base['close']}
 proof={'gates':gates,'passed':all(gates.values()),'baseline':base,'candidate':cand,'scope':'synthetic loopback only; drag region provided by helper but physical drag not exercised; no real app/backend/profile or shortcut change'}
 (root/'PROOF.json').write_text(json.dumps(proof,indent=2),encoding='utf8');print(json.dumps(proof));assert proof['passed']
finally:srv.shutdown();srv.server_close()

