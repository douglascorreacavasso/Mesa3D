"""Isolated recovery laboratory. Never accesses the live printer connection."""
import hashlib
import math
import re
import tempfile
from pathlib import Path

SCENARIOS = ('nominal', 'power-loss', 'queued-ack', 'journal-lag', 'lost-position', 'silent-slip', 'file-mismatch', 'device-mismatch', 'piece-shift')


def compare_device(recorded, current):
    """Compare OS instance evidence; a matching USB instance is not physical identity."""
    a, b = recorded or {}, current or {}
    def key(info):
        value = info.get('instancia_usb_sha256')
        return value if isinstance(value, str) and re.fullmatch(r'[0-9a-f]{64}', value) else None
    ka, kb = key(a), key(b)
    fields = ('firmware', 'modelo', 'versao')
    differences = [f for f in fields if a.get(f) and b.get(f) and a[f] != b[f]]
    if a.get('mesa_configurada') and b.get('mesa_configurada') and a['mesa_configurada'] != b['mesa_configurada']:
        differences.append('mesa_configurada')
    if differences or (ka and kb and ka != kb):
        status = 'divergente'
    elif ka and kb and ka == kb:
        status = 'instancia-correspondente'
    else:
        status = 'insuficiente'
    return {'estado': status, 'divergencias': differences, 'porta_registrada': a.get('porta'), 'porta_atual': b.get('porta'), 'identidade_fisica_confirmada': False}


def _read_position(virtual):
    virtual.escrever('M114\n')
    lines = virtual.ler_linhas()
    if not any(line.lower().startswith('ok') for line in lines):
        raise RuntimeError('Simulador não confirmou M114.')
    for line in lines:
        m = re.fullmatch(r'X:([-\d.]+) Y:([-\d.]+) Z:([-\d.]+) E:([-\d.]+)', line.strip())
        if m:
            pos = list(map(float, m.groups()))
            if all(math.isfinite(x) for x in pos):
                return pos
    raise RuntimeError('Simulador não retornou coordenadas válidas.')


def run_virtual_recovery(scenario, mesa=(235, 235, 280)):
    from impressoras import Virtual
    from printer_setup import PrintJournal, checked_dimensions
    if scenario not in SCENARIOS:
        raise ValueError('Cenário de laboratório desconhecido.')
    mesa = checked_dimensions(mesa)
    # Fixed synthetic dry-run fixture: no external G-code, heating or extrusion.
    commands = ['G90', 'G28', 'G1 X10 Y10 Z5 F300', 'G1 X12 Y10 Z5 F300', 'G1 X14 Y10 Z5 F300', 'M400']
    text = '\n'.join(commands) + '\n'
    device = {'porta': 'VIRTUAL-LAB', 'firmware': 'Marlin', 'modelo': 'Laboratório isolado', 'mesa_configurada': list(mesa), 'instancia_usb_sha256': 'a'*64}
    events = []
    virtual = Virtual(mesa)
    virtual.ler_linhas()
    def execute(cmd):
        virtual.escrever(cmd + '\n')
        response = virtual.ler_linhas()
        if not any(x.lower().startswith('ok') for x in response) or any(x.lower().startswith('error') for x in response):
            raise RuntimeError('Falha de resposta no laboratório virtual.')
        events.append({'evento': 'comando-virtual', 'comando': cmd, 'resposta': response})
    with tempfile.TemporaryDirectory(prefix='mesa3d-recovery-lab-') as tmp:
        db = Path(tmp) / 'lab.sqlite'
        journal = PrintJournal(db)
        job = journal.start(text, 'trajeto virtual de teste', device, len(commands))
        for i, cmd in enumerate(commands[:4], 1):
            execute(cmd)
            journal.progress(job, i)
        expected = [12., 10., 5., 0.]
        actual = _read_position(virtual)
        physical_simulated = actual[:]
        position_valid = True
        current = dict(device)
        selected = text
        fixed = scenario != 'piece-shift'
        if scenario == 'queued-ack':
            # Explicit fault injection: ACK accepted but queued motion never executed.
            journal.progress(job, 5)
            expected = [14., 10., 5., 0.]
            events.append({'evento': 'ack-sem-execucao-injetado'})
        elif scenario == 'journal-lag':
            execute(commands[4])
            physical_simulated = _read_position(virtual)
            events.append({'evento': 'execucao-sem-persistencia-injetada'})
        elif scenario == 'power-loss':
            virtual = Virtual(mesa)
            virtual.ler_linhas()
            position_valid = False
            physical_simulated = None
            events.append({'evento': 'reinicio-virtual-posicao-desconhecida'})
        elif scenario == 'lost-position':
            virtual.pos[0] += 1.5
            physical_simulated = _read_position(virtual)
            position_valid = False
            events.append({'evento': 'deslocamento-reportado-injetado'})
        elif scenario == 'silent-slip':
            physical_simulated[0] += 1.5
            position_valid = False
            events.append({'evento': 'deslocamento-fisico-nao-reportado-injetado'})
        elif scenario == 'file-mismatch':
            selected += '; arquivo diferente\n'
        elif scenario == 'device-mismatch':
            current['instancia_usb_sha256'] = 'b'*64
        elif scenario == 'piece-shift':
            events.append({'evento': 'fixacao-nao-confirmada-injetada'})
        journal.progress(job, 0, 'interrupted')
        # Reopen SQLite, verify original from disk, and inspect virtual telemetry.
        reopened = PrintJournal(db)
        checkpoint = reopened.latest()['checkpoint']
        original = reopened.original(job)
        reported = _read_position(virtual)
        digest = hashlib.sha256(selected.encode()).hexdigest()
        identity = compare_device(checkpoint['impressora'], current)
        deviations = [round(abs(x-y), 6) for x, y in zip(expected, reported)]
        checks = {'arquivo_correspondente': digest == original['sha256'], 'instancia_correspondente': identity['estado'] == 'instancia-correspondente', 'xyz_e_reportados_correspondentes': max(deviations) <= .02, 'referencial_virtual_valido': position_valid, 'fixacao_virtual_confirmada': fixed}
        return {'cenario': scenario, 'somente_simulacao': True, 'fixture': text, 'checkpoint': checkpoint, 'sha256_original': original['sha256'], 'sha256_selecionado': digest, 'identidade': identity, 'xyz_e_nominal': expected, 'xyz_e_reportado_virtual': reported, 'xyz_e_fisico_injetado': physical_simulated, 'desvios_mm': deviations, 'verificacoes': checks, 'avaliacao_virtual_sem_alertas': all(checks.values()), 'retomada_autorizada': False, 'eventos': events, 'aviso': 'Cenário sintético em instância Virtual isolada e SQLite temporário. Falhas são injetadas; não simula integralmente firmware, fila, motores, impressão ou posição física. Nenhum comando chega à conexão real.'}
