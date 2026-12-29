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

// CLI/CI contract: diagnostics must finish, not block on invisible message boxes.
func unattended(args []string) bool {
	for _, arg := range args {
		switch arg {
		case "--check", "--no-ui", "--smoke-native":
			return true
		}
	}
	return false
}

func fail(data, detail string, quiet bool) {
	if f, err := os.OpenFile(filepath.Join(data, "mesa3d-launcher.log"), os.O_CREATE|os.O_APPEND|os.O_WRONLY, 0600); err == nil {
		f.WriteString("ERRO: " + detail + "\n")
		f.Close()
	}
	if !quiet { message(detail) }
	os.Exit(1)
}

func main() {
	quiet := unattended(os.Args[1:])
	data := filepath.Join(os.Getenv("LOCALAPPDATA"), "Mesa3D")
	os.MkdirAll(data, 0700)
	exe, err := os.Executable()
	if err != nil { fail(data, err.Error(), quiet); return }
	base := filepath.Dir(exe)
	script := filepath.Join(base, "PROGRAMA", "startup.py")
	if _, err := os.Stat(script); err != nil { fail(data, err.Error(), quiet); return }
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
			fail(data, "Inicializacao falhou: " + err.Error() + ". Consulte " + filepath.Join(data, "mesa3d-launcher.log"), quiet)
			return
		}
		return
	}
	fail(data, "Pythonw 3.10+ nao encontrado. Execute novamente o instalador Mesa3D.exe da raiz.", quiet)
}
