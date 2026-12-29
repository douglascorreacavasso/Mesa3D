package main

import (
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"syscall"
	"unsafe"
)

func message(s string) {
	p, _ := syscall.UTF16PtrFromString(s)
	t, _ := syscall.UTF16PtrFromString("Mesa 3D")
	syscall.NewLazyDLL("user32.dll").NewProc("MessageBoxW").Call(0, uintptr(unsafe.Pointer(p)), uintptr(unsafe.Pointer(t)), 16)
}

func hidden(c *exec.Cmd) {
	c.SysProcAttr = &syscall.SysProcAttr{HideWindow: true, CreationFlags: 0x08000000}
}

// The console-subsystem venv redirector can create a second console in a nested
// process. Use only the GUI-subsystem interpreter/launcher throughout startup.
func guiPython(path string) (string, []string) {
	switch strings.ToLower(filepath.Base(path)) {
	case "py.exe", "pyw.exe":
		return filepath.Join(filepath.Dir(path), "pyw.exe"), []string{"-3"}
	default:
		return filepath.Join(filepath.Dir(path), "pythonw.exe"), nil
	}
}

func main() {
	exe, err := os.Executable()
	if err != nil { message(err.Error()); os.Exit(1) }
	base := filepath.Dir(exe)
	data := filepath.Join(os.Getenv("LOCALAPPDATA"), "Mesa3D")
	os.MkdirAll(data, 0700)
	script := filepath.Join(base, "PROGRAMA", "startup.py")
	if _, err := os.Stat(script); err != nil { message(err.Error()); os.Exit(1) }
	smoke := false
	for _, arg := range os.Args[1:] { if arg == "--smoke-native" { smoke = true } }
	candidates := []string{filepath.Join(data, "runtime", "pythonw.exe")}
	if b, err := os.ReadFile(filepath.Join(data, "python-path.txt")); err == nil {
		p := strings.TrimSpace(string(b))
		if filepath.IsAbs(p) { candidates = append([]string{p}, candidates...) }
	}
	for _, name := range []string{"pythonw.exe", "python.exe", "pyw.exe", "py.exe"} {
		if p, err := exec.LookPath(name); err == nil && !strings.Contains(strings.ToLower(p), "\\windowsapps\\") {
			candidates = append(candidates, p)
		}
	}
	seen := map[string]bool{}
	for _, candidate := range candidates {
		p, prefix := guiPython(candidate)
		if seen[strings.ToLower(p)] { continue }
		seen[strings.ToLower(p)] = true
		if _, err := os.Stat(p); err != nil { continue }
		args := append(append([]string{}, prefix...), "-c", "import sys,ssl,sqlite3,ctypes;assert sys.version_info >= (3,10)")
		check := exec.Command(p, args...)
		hidden(check)
		if check.Run() != nil { continue }
		args = append(append([]string{}, prefix...), "-X", "utf8", script)
		args = append(args, os.Args[1:]...)
		c := exec.Command(p, args...)
		c.Dir = base
		c.Env = append(os.Environ(), "MESA3D_DATA="+data)
		hidden(c)
		if f, err := os.OpenFile(filepath.Join(data, "mesa3d-launcher.log"), os.O_CREATE|os.O_APPEND|os.O_WRONLY, 0600); err == nil {
			c.Stdout, c.Stderr = f, f
			defer f.Close()
		}
		if err := c.Run(); err != nil {
			if !smoke { message("Inicializacao falhou. Consulte " + filepath.Join(data, "mesa3d-launcher.log")) }
			os.Exit(1)
		}
		return
	}
	if !smoke { message("Pythonw 3.10+ nao encontrado. Execute novamente o instalador Mesa3D.exe da raiz.") }
	os.Exit(1)
}
