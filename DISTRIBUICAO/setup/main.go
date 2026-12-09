package main
import("os";"os/exec";"path/filepath";"syscall";"unsafe";"fmt";"time";_ "embed")
//go:embed payload.zip
var payload []byte
//go:embed install.ps1
var script []byte
func msg(s string){p,_:=syscall.UTF16PtrFromString(s);t,_:=syscall.UTF16PtrFromString("Mesa 3D - Instalador");syscall.NewLazyDLL("user32.dll").NewProc("MessageBoxW").Call(0,uintptr(unsafe.Pointer(p)),uintptr(unsafe.Pointer(t)),0x10)}
func run() error{data:=filepath.Join(os.Getenv("LOCALAPPDATA"),"Mesa3D");if e:=os.MkdirAll(data,0700);e!=nil{return e};logpath:=filepath.Join(data,"mesa3d-instalacao.log");log,e:=os.OpenFile(logpath,os.O_CREATE|os.O_APPEND|os.O_WRONLY,0600);if e!=nil{return e};defer log.Close();fmt.Fprintln(log,"\n---",time.Now(),"3.3B ---");d,e:=os.MkdirTemp("","Mesa3D-setup-");if e!=nil{return e};defer os.RemoveAll(d);p:=filepath.Join(d,"payload.zip");s:=filepath.Join(d,"install.ps1");if e=os.WriteFile(p,payload,0600);e!=nil{return e};if e=os.WriteFile(s,script,0600);e!=nil{return e};ps:=filepath.Join(os.Getenv("SystemRoot"),"System32","WindowsPowerShell","v1.0","powershell.exe");c:=exec.Command(ps,"-NoProfile","-NonInteractive","-STA","-ExecutionPolicy","Bypass","-File",s,"-Payload",p,"-Work",d);for _,arg:=range os.Args[1:]{if arg=="--silent"{c.Args=append(c.Args,"-Silent")}};if exe,err:=os.Executable();err==nil{c.Env=append(os.Environ(),"MESA3D_SETUP_EXE="+exe)};c.SysProcAttr=&syscall.SysProcAttr{HideWindow:true,CreationFlags:0x08000000};c.Stdout=log;c.Stderr=log;if e=c.Run();e!=nil{fmt.Fprintln(log,e);return fmt.Errorf("Instalacao nao concluida: %v\nAbra o log para localizar a etapa da falha:\n%s",e,logpath)};return nil}
func main(){if e:=run();e!=nil{for _,a:=range os.Args[1:]{if a=="--silent"{os.Exit(1)}};msg(e.Error());os.Exit(1)}}
