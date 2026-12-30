"""Mesa3D WinForms chrome. No Python API is exposed to the page."""
MIN_WINDOW = (1180, 700)
DEFAULT_WINDOW = (1400, 900)
TITLE_HEIGHT = 36
CORNER_RADIUS = 12
MODE_BUTTONS = (('simples','Simples',86), ('avancado','Avançado',96), ('especialista','Especializado',120))
NATIVE_BUTTON_WIDTH = 44

def title_strip_width(scale=1):
    """Logical mode group plus the three standard window controls; no extra row."""
    if scale <= 0: raise ValueError('Escala inválida')
    return sum(max(1,round(width*scale)) for _,_,width in MODE_BUTTONS)+3*max(1,round(NATIVE_BUTTON_WIDTH*scale))


def mode_bridge_script(mode=None, smoke=False, release=False):
    """Host-to-page DOM-only bridge. No Python JS API, no printer/API requests."""
    import json
    allowed={key for key,_,_ in MODE_BUTTONS}
    if mode is not None and mode not in allowed:
        raise ValueError('Modo inválido')
    guard='' if smoke else "if(location.origin!=='http://127.0.0.1:8862')return null;"
    if release:
        return "(()=>{"+guard+"document.body?.removeAttribute('data-native-modes');return null;})()"
    requested=json.dumps(mode)
    return ("(()=>{"+guard+
            "const buttons=[...document.querySelectorAll('#modos button[data-modo]')];"+
            "const modes=['simples','avancado','especialista'];"+
            "if(!window.MESA3D_READY||buttons.length!==3||!modes.every(m=>buttons.some(b=>b.dataset.modo===m)))return null;"+
            "const requested="+requested+";"+
            "if(requested){const control=buttons.find(b=>b.dataset.modo===requested);if(!control)return null;control.click();}"+
            "const active=buttons.find(b=>b.classList.contains('ativo'))?.dataset.modo;"+
            "if(!modes.includes(active))return null;"+
            "document.body.dataset.nativeModes='1';return active;})()")


def fit_window(work_width, work_height, scale):
    """Physical-pixel bounds, respecting the usable monitor rather than its full screen.

    On exceptionally small/high-DPI monitors, use every available pixel. The responsive
    content remains responsible for scrolling rather than extending beneath the taskbar.
    """
    if min(work_width, work_height) <= 0 or scale <= 0:
        raise ValueError("Área útil ou escala inválida")
    minimum = tuple(min(max(1, round(v * scale)), available)
                    for v, available in zip(MIN_WINDOW, (work_width, work_height)))
    initial = tuple(min(max(lo, round(v * scale)), available)
                    for v, lo, available in zip(DEFAULT_WINDOW, minimum, (work_width, work_height)))
    return minimum, initial


def install_chrome(form, icon_path, mode_requested=None):
    # Called synchronously by pywebview before_show on the WinForms STA.
    import ctypes
    from System.Drawing import Color, Font, Icon, Point, Region, Size
    from System.Drawing.Drawing2D import GraphicsPath
    from System.Windows.Forms import (
        Button, DockStyle, FlatStyle, FlowDirection, FlowLayoutPanel,
        FormBorderStyle, FormWindowState, Label, MouseButtons, Padding, Panel,
        Screen, Cursor, FormStartPosition, Cursors,
    )
    from System.Drawing import ContentAlignment

    def scale():
        try:
            return (ctypes.windll.user32.GetDpiForWindow(form.Handle.ToInt32()) or 96) / 96
        except (AttributeError, OSError):
            return 1

    def px(n):
        return max(1, round(n * scale()))

    bg = Color.FromArgb(8, 21, 37)
    face = Color.FromArgb(12, 28, 45)
    line = Color.FromArgb(40, 83, 107)
    text = Color.FromArgb(224, 245, 255)
    accent = Color.FromArgb(32, 201, 255)
    hover = Color.FromArgb(23, 51, 74)

    form.SuspendLayout()
    form.FormBorderStyle = getattr(FormBorderStyle, 'None')
    form.BackColor = bg
    form.ShowIcon = True
    if icon_path.is_file():
        form.Icon = Icon(str(icon_path))

    def monitor_bounds():
        return Screen.FromControl(form).WorkingArea

    work = monitor_bounds()
    minimum, initial = fit_window(work.Width, work.Height, scale())
    form.MinimumSize = Size(*minimum)
    form.MaximizedBounds = work
    form.StartPosition = FormStartPosition.Manual
    form.Size = Size(*initial)
    form.Location = Point(work.X + (work.Width - initial[0]) // 2,
                          work.Y + (work.Height - initial[1]) // 2)

    bar = Panel()
    bar.Name = 'mesaNativeTitle'
    bar.Dock = DockStyle.Top
    bar.Height = px(TITLE_HEIGHT)
    bar.BackColor = face
    buttons = FlowLayoutPanel()
    buttons.Name = 'mesaNativeControls'
    buttons.Dock = DockStyle.Right
    buttons.Width = title_strip_width(scale())
    buttons.WrapContents = False
    buttons.FlowDirection = FlowDirection.LeftToRight
    buttons.Margin = Padding(0)
    buttons.Padding = Padding(0)
    buttons.BackColor = face

    title = Label()
    title.Name = 'mesaNativeDragRegion'
    title.Dock = DockStyle.Fill
    title.Padding = Padding(px(14), 0, 0, 0)
    title.Text = 'MESA 3D  ·  Engenharia de impressão'
    title.ForeColor = text
    title.Font = Font('Segoe UI', 10)
    title.TextAlign = ContentAlignment.MiddleLeft
    title.AccessibleName = 'Mover janela Mesa 3D'

    def control(name, glyph, action, danger=False):
        b = Button()
        b.Name = 'mesaNative' + name
        b.AccessibleName = name
        b.Text = glyph
        b.Font = Font('Segoe UI Symbol', 12)
        b.Width = px(NATIVE_BUTTON_WIDTH)
        b.Height = px(TITLE_HEIGHT)
        b.Margin = Padding(0)
        b.FlatStyle = FlatStyle.Flat
        b.FlatAppearance.BorderSize = 0
        b.FlatAppearance.MouseOverBackColor = Color.FromArgb(144, 40, 52) if danger else hover
        b.FlatAppearance.MouseDownBackColor = line
        b.UseVisualStyleBackColor = False
        b.ForeColor = text if danger else accent
        b.BackColor = face
        b.Click += lambda *_: action()
        buttons.Controls.Add(b)
        return b

    def toggle_max():
        form.MaximizedBounds = monitor_bounds()
        form.WindowState = (FormWindowState.Normal
                            if form.WindowState == FormWindowState.Maximized
                            else FormWindowState.Maximized)

    mode_buttons = {}
    mode_colors = {'simples': Color.FromArgb(77,255,156), 'avancado': Color.FromArgb(255,210,85), 'especialista': Color.FromArgb(245,116,105)}
    def refresh_mode(mode=None):
        for key, button in mode_buttons.items():
            button.Enabled = mode in mode_buttons and mode_requested is not None
            button.BackColor = line if key == mode else face
            button.FlatAppearance.BorderSize = 1 if key == mode else 0
            button.FlatAppearance.BorderColor = mode_colors[key]
            button.ForeColor = mode_colors[key] if key == mode else text
            button.AccessibleDescription = 'Modo ativo' if key == mode else 'Selecionar modo'
    for key, label, width in MODE_BUTTONS:
        b = Button()
        b.Name = 'mesaNativeMode' + key
        b.Text = '● ' + label
        b.AccessibleName = label
        b.AccessibleDescription = 'Selecionar modo'
        b.Font = Font('Segoe UI', 9)
        b.Width = px(width)
        b.Height = px(TITLE_HEIGHT)
        b.Margin = Padding(0)
        b.FlatStyle = FlatStyle.Flat
        b.FlatAppearance.BorderSize = 0
        b.FlatAppearance.MouseOverBackColor = hover
        b.FlatAppearance.MouseDownBackColor = line
        b.UseVisualStyleBackColor = False
        b.BackColor = face
        b.ForeColor = text
        b.Enabled = False # Page must confirm readiness before enabling.
        def request_mode(_sender, _event, value=key):
            if mode_requested is not None:
                refresh_mode(None)
                mode_requested(value)
        b.Click += request_mode
        mode_buttons[key] = b
        buttons.Controls.Add(b)

    minimize = control('Minimizar', '—', lambda: setattr(form, 'WindowState', FormWindowState.Minimized))
    maximize = control('Maximizar', '□', toggle_max)
    close = control('Fechar', '×', form.Close, True)
    bar.Controls.Add(title)
    bar.Controls.Add(buttons)
    title.BringToFront()
    form.Controls.Add(bar)

    footer = Panel()
    footer.Name = 'mesaNativeResizeBar'
    footer.Dock = DockStyle.Bottom
    footer.Height = px(9)
    footer.BackColor = face
    grip = Label()
    grip.Name = 'mesaNativeResizeGrip'
    grip.AccessibleName = 'Redimensionar janela'
    grip.Text = '◢'
    grip.ForeColor = accent
    grip.Font = Font('Segoe UI Symbol', 8)
    grip.TextAlign = ContentAlignment.MiddleRight
    grip.Dock = DockStyle.Right
    grip.Width = px(22)
    grip.Cursor = Cursors.SizeNWSE
    footer.Controls.Add(grip)
    form.Controls.Add(footer)
    # WinForms docks in reverse z-order; put the web view first to fill the remainder.
    form.webview.Dock = DockStyle.Fill
    form.webview.BringToFront()

    drag_state, resize_state = {}, {}

    def begin_drag(sender, event):
        if event.Button == MouseButtons.Left and form.WindowState == FormWindowState.Normal:
            drag_state.update(start=Cursor.Position, origin=form.Location)
            sender.Capture = True

    def move_drag(sender, event):
        if drag_state and sender.Capture:
            pos, start, origin = Cursor.Position, drag_state['start'], drag_state['origin']
            form.Location = Point(origin.X + pos.X - start.X, origin.Y + pos.Y - start.Y)

    def end_drag(sender, event):
        drag_state.clear()
        sender.Capture = False

    title.MouseDown += begin_drag
    title.MouseMove += move_drag
    title.MouseUp += end_drag
    title.MouseCaptureChanged += lambda sender, _: drag_state.clear() if not sender.Capture else None
    title.MouseDoubleClick += lambda *_: toggle_max()

    def begin_resize(sender, event):
        if event.Button == MouseButtons.Left and form.WindowState == FormWindowState.Normal:
            resize_state.update(start=Cursor.Position, original=form.Size)
            sender.Capture = True

    def move_resize(sender, event):
        if resize_state and sender.Capture:
            pos, start, original = Cursor.Position, resize_state['start'], resize_state['original']
            area = monitor_bounds()
            low = form.MinimumSize
            width = max(low.Width, min(area.Width, original.Width + pos.X - start.X))
            height = max(low.Height, min(area.Height, original.Height + pos.Y - start.Y))
            form.Size = Size(width, height)

    def end_resize(sender, event):
        resize_state.clear()
        sender.Capture = False

    grip.MouseDown += begin_resize
    grip.MouseMove += move_resize
    grip.MouseUp += end_resize
    grip.MouseCaptureChanged += lambda sender, _: resize_state.clear() if not sender.Capture else None

    def apply_rounding(*_):
        old = form.Region
        if form.WindowState != FormWindowState.Normal:
            if old is not None:
                form.Region = None
                old.Dispose()
            return
        w, h = form.Width, form.Height
        if min(w, h) < 2:
            return
        d = min(px(CORNER_RADIUS * 2), w, h)
        path = GraphicsPath()
        try:
            path.AddArc(0, 0, d, d, 180, 90)
            path.AddArc(w-d, 0, d, d, 270, 90)
            path.AddArc(w-d, h-d, d, d, 0, 90)
            path.AddArc(0, h-d, d, d, 90, 90)
            path.CloseFigure()
            form.Region = Region(path)
        finally:
            path.Dispose()
        if old is not None:
            old.Dispose()

    def on_size(*_):
        maximized = form.WindowState == FormWindowState.Maximized
        maximize.Text = '❐' if maximized else '□'
        maximize.AccessibleName = 'Restaurar' if maximized else 'Maximizar'
        grip.Visible = not maximized
        apply_rounding()

    def adjust_monitor(*_):
        area = monitor_bounds()
        minimum, _initial = fit_window(area.Width, area.Height, scale())
        form.MinimumSize = Size(*minimum)
        form.MaximizedBounds = area

    form.SizeChanged += on_size
    form.LocationChanged += adjust_monitor
    form.ResumeLayout(True)
    form.PerformLayout()
    on_size()
    return {'bar': bar, 'footer': footer, 'title': title, 'minimize': minimize,
            'maximize': maximize, 'close': close, 'toggle_max': toggle_max,
            'grip': grip, 'mode_buttons': mode_buttons, 'set_mode': refresh_mode, 'button_panel':buttons}


def smoke_geometry(form, controls):
    """Assertions run on the real isolated WinForms/WebView2 window, never printing."""
    from System.Drawing import Size
    from System.Windows.Forms import FormBorderStyle, FormWindowState
    assert form.FormBorderStyle == getattr(FormBorderStyle, 'None'), 'moldura não removida'
    assert form.Region is not None, 'região arredondada ausente'
    assert not form.Region.IsVisible(0, 0), 'canto não arredondado'
    assert form.Region.IsVisible(form.Width // 2, form.Height // 2), 'centro recortado'
    form.PerformLayout()
    web = form.webview.Bounds
    assert web.Top >= controls['bar'].Bottom, 'cabeçalho cobre conteúdo'
    assert web.Bottom <= controls['footer'].Top, 'rodapé cobre conteúdo'
    assert all(controls[key].Visible for key in ('minimize', 'maximize', 'close')), 'controle ausente'
    modes=controls['mode_buttons']; panel=controls['button_panel']
    assert len(modes)==3 and all(button.Visible for button in modes.values()), 'modo nativo ausente'
    def controls_fit():
        ordered=[*modes.values(),controls['minimize'],controls['maximize'],controls['close']]
        assert all(b.Left>=0 and b.Right<=panel.Width and b.Top>=0 and b.Bottom<=panel.Height for b in ordered), 'botão recortado'
        assert all(left.Right<=right.Left for left,right in zip(ordered,ordered[1:])), 'botões sobrepostos'
    controls_fit()
    minimum, original = form.MinimumSize, form.Size
    form.Size = Size(max(1, minimum.Width-40), max(1, minimum.Height-40))
    assert form.Width >= minimum.Width and form.Height >= minimum.Height, 'mínimo ignorado'
    form.PerformLayout();controls_fit()
    form.Size = original
    controls['toggle_max']()
    assert form.WindowState == FormWindowState.Maximized, 'maximizar falhou'
    controls['toggle_max']()
    assert form.WindowState == FormWindowState.Normal, 'restaurar falhou'
    assert form.Region is not None and not form.Region.IsVisible(0, 0), 'restauração perdeu cantos'
    return {'minimum': [minimum.Width, minimum.Height], 'initial': [original.Width, original.Height],
            'content': [web.Width, web.Height], 'frameless': True, 'rounded': True,
            'controls': ['Simples','Avançado','Especializado','Minimizar', 'Maximizar/Restaurar', 'Fechar'], 'native_modes_same_row': True, 'min_size_guard': True}
