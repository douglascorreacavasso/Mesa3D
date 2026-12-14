"""Deterministic dry-run firmware model. No serial, network, or hardware access."""
import math
import re
from collections import deque


def motion_profile(distance, speed, acceleration=None):
    """Rest-to-rest path profile; no junction blending or hardware model."""
    if acceleration is None:
        return {'duration':max(.0001,distance/speed),'distance':distance,'acceleration':None}
    peak=min(speed,math.sqrt(distance*acceleration))
    ramp=peak/acceleration
    cruise=max(0.,(distance-peak*ramp)/peak)
    return {'duration':2*ramp+cruise,'distance':distance,'acceleration':acceleration,'ramp':ramp,'peak':peak}


def motion_ratio(profile, elapsed):
    duration=profile['duration']
    t=max(0.,min(duration,elapsed))
    if t>=duration:return 1.
    a=profile['acceleration']
    if a is None:return t/duration
    ramp=profile['ramp']
    if t<ramp:distance=.5*a*t*t
    elif t>duration-ramp:distance=profile['distance']-.5*a*(duration-t)**2
    else:distance=profile['peak']*(t-.5*ramp)
    return max(0.,min(1.,distance/profile['distance']))


class VirtualPlanner:
    def __init__(self, mesa=(235, 235, 280), capacity=16, acceleration=None):
        if len(mesa) != 3 or any(not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v) or not 20 <= v <= 2000 for v in mesa):
            raise ValueError('Volume virtual inválido.')
        if type(capacity) is not int or not 1 <= capacity <= 64:
            raise ValueError('Capacidade de fila inválida.')
        if acceleration is not None and (isinstance(acceleration,bool) or not isinstance(acceleration,(int,float)) or not math.isfinite(acceleration) or not .1<=acceleration<=20000):
            raise ValueError('Aceleração virtual inválida.')
        self.acceleration = acceleration
        self.mesa = tuple(mesa)
        self.capacity = capacity
        self.clock = 0.0
        self.boot()

    def boot(self):
        self.queue = deque()
        self.planned = [None, None, None, None]
        self.executed = self.planned[:]
        self.relative = False
        self.e_relative = None
        self.feed = None
        self.homed = False
        self.halted = False
        self.nozzle = self.bed = 22.0
        self.nozzle_target = self.bed_target = 0.0
        self.material = 0.0
        self.retract_debt = 0.0
        self.motion_xyz_mm = 0.0
        self.extrusion_executed_mm = 0.0
        self.retraction_executed_mm = 0.0
        self.jam = False
        self.flow_fault = False

    def _heat(self, seconds):
        for name, target, rate in [('nozzle', self.nozzle_target, 6), ('bed', self.bed_target, 1.5)]:
            value = getattr(self, name)
            goal = target or 22.0
            setattr(self, name, value + max(-rate * seconds, min(rate * seconds, goal - value)))
        self.clock += seconds

    def advance(self, seconds):
        if not isinstance(seconds, (int, float)) or isinstance(seconds, bool) or not math.isfinite(seconds) or not 0 <= seconds <= 86400:
            raise ValueError('Tempo virtual inválido.')
        remaining = float(seconds)
        while self.queue and remaining > 0:
            move = self.queue[0]
            used = min(remaining, move['duration'] - move['elapsed'])
            old = self.executed[:]
            elapsed_before = move['elapsed']
            temperature_before = self.nozzle
            self._heat(used)
            move['elapsed'] += used
            remaining -= used
            ratio = motion_ratio(move['profile'],move['elapsed'])
            self.executed = [a + (b-a)*ratio for a,b in zip(move['start'], move['end'])]
            if move['elapsed'] >= move['duration']:
                self.executed = move['end'][:]
            self.motion_xyz_mm += math.dist(old[:3], self.executed[:3])
            de = self.executed[3] - old[3]
            # Integrate actual virtual progress, not the full queued move.
            if de < 0:
                self.retraction_executed_mm -= de
                self.retract_debt -= de
            elif de > 0:
                self.extrusion_executed_mm += de
                # Linear thermal model: only the warm fraction can deliver material.
                warm = 1.0
                if self.jam or max(temperature_before, self.nozzle) < 170:
                    warm = 0.0
                elif min(temperature_before, self.nozzle) < 170:
                    crossing = abs(170-temperature_before)/6
                    before_ratio=motion_ratio(move['profile'],elapsed_before)
                    crossing_ratio=motion_ratio(move['profile'],elapsed_before+min(used,crossing))
                    span=ratio-before_ratio
                    if span>0:
                        warm=(ratio-crossing_ratio)/span if temperature_before<170 else (crossing_ratio-before_ratio)/span
                    else:
                        warm=0.
                    warm = max(0.,min(1.,warm))
                if warm < 1.0:
                    self.flow_fault = True
                delivered = de*warm
                paid = min(self.retract_debt, delivered)
                self.retract_debt -= paid
                self.material += delivered-paid
            if move['elapsed'] >= move['duration']:
                self.queue.popleft()
        self._heat(remaining)

    def drain(self):
        while self.queue:
            move = self.queue[0]
            self.advance(move['duration']-move['elapsed'])

    def snapshot(self):
        return {'clock_s': round(self.clock, 6), 'planned': self.planned[:], 'executed': self.executed[:], 'pending': len(self.queue), 'homed': self.homed, 'halted': self.halted, 'nozzle': self.nozzle, 'bed': self.bed, 'nozzle_target': self.nozzle_target, 'bed_target': self.bed_target, 'material_mm': self.material, 'retract_debt_mm': self.retract_debt, 'flow_fault': self.flow_fault, 'motion_xyz_mm': self.motion_xyz_mm, 'extrusion_executed_mm': self.extrusion_executed_mm, 'retraction_executed_mm': self.retraction_executed_mm, 'acceleration_mm_s2': self.acceleration}

    def command(self, line):
        if not isinstance(line, str) or len(line) > 256:
            raise ValueError('Comando virtual inválido.')
        parts = line.split(';', 1)[0].upper().split()
        if not parts:
            return {'ok': True}
        cmd = parts[0]
        allowed = {'G28':'', 'G90':'', 'G91':'', 'G92':'E', 'G0':'XYZEF', 'G1':'XYZEF', 'M82':'', 'M83':'', 'M104':'S', 'M109':'S', 'M140':'S', 'M190':'S', 'M400':'', 'M114':'', 'M105':'', 'M112':'', 'M999':''}
        if cmd not in allowed:
            return {'ok': False, 'error': 'unsupported-command'}
        if self.halted and cmd != 'M999':
            return {'ok': False, 'error': 'halted'}
        args = {}
        for part in parts[1:]:
            if not re.fullmatch(r'[A-Z][+-]?(?:\d+(?:\.\d*)?|\.\d+)', part) or part[0] not in allowed[cmd] or part[0] in args:
                return {'ok': False, 'error': 'invalid-argument'}
            value = float(part[1:])
            if not math.isfinite(value):
                return {'ok': False, 'error': 'invalid-argument'}
            args[part[0]] = value
        if cmd == 'M112':
            self.queue.clear()
            self.planned = self.executed[:]
            self.homed = False
            self.halted = True
            self.nozzle_target = self.bed_target = 0.
        elif cmd == 'M999':
            self.boot()
        elif cmd == 'G28':
            self.drain()
            self.planned[:3] = self.executed[:3] = [0., 0., 0.]
            self.homed = True
        elif cmd in ('G90', 'G91'):
            self.relative = cmd == 'G91'
            self.e_relative = None
        elif cmd in ('M82', 'M83'):
            self.e_relative = cmd == 'M83'
        elif cmd == 'G92':
            if 'E' not in args or abs(args['E']) > 1e7:
                return {'ok': False, 'error': 'invalid-E-origin'}
            self.drain()
            self.planned[3] = self.executed[3] = args['E']
        elif cmd in ('M104','M109','M140','M190'):
            nozzle = cmd in ('M104','M109')
            target = args.get('S')
            if target is None or not 0 <= target <= (250 if nozzle else 100):
                return {'ok': False, 'error': 'thermal-limit'}
            self.drain()
            setattr(self, 'nozzle_target' if nozzle else 'bed_target', target)
            if cmd in ('M109','M190'):
                value = self.nozzle if nozzle else self.bed
                self.advance(max(0., (target-value)/(6 if nozzle else 1.5)))
        elif cmd == 'M400':
            self.drain()
        elif cmd == 'M114':
            return {'ok': True, 'reported': self.planned[:], 'executed': self.executed[:]}
        elif cmd == 'M105':
            return {'ok': True, 'nozzle': self.nozzle, 'bed': self.bed, 'nozzle_target': self.nozzle_target, 'bed_target': self.bed_target}
        elif cmd in ('G0','G1'):
            if not self.homed or any(x is None for x in self.planned):
                return {'ok': False, 'error': 'unknown-reference'}
            if not args:
                return {'ok': False, 'error': 'empty-move'}
            feed = args.get('F', self.feed)
            if feed is None or not 1 <= feed <= 30000:
                return {'ok': False, 'error': 'feed-limit'}
            end = self.planned[:]
            for i, axis in enumerate('XYZE'):
                if axis in args:
                    rel = self.relative if i < 3 or self.e_relative is None else self.e_relative
                    end[i] = end[i]+args[axis] if rel else args[axis]
            if any(not 0 <= end[i] <= self.mesa[i] for i in range(3)) or abs(end[3]) > 1e7:
                return {'ok': False, 'error': 'travel-limit'}
            de = end[3]-self.planned[3]
            if abs(de)>100 or (abs(de)>1e-9 and self.nozzle<170):
                return {'ok': False, 'error': 'extrusion-limit-or-cold'}
            distance = math.dist(end[:3], self.planned[:3]) or abs(de)
            if distance:
                if len(self.queue) >= self.capacity:
                    return {'ok': False, 'error': 'queue-full'}
                profile = motion_profile(distance,feed/60,self.acceleration)
                duration = profile['duration']
                if duration > 86400:
                    return {'ok': False, 'error': 'duration-limit'}
                self.queue.append({'start':self.planned[:], 'end':end[:], 'duration':duration, 'elapsed':0., 'profile':profile})
                self.planned = end
            self.feed = feed
        return {'ok': True}


PLANNER_CASES = ('planner-queue', 'planner-heat', 'planner-flow', 'planner-power', 'planner-acceleration')


def run_planner_case(case, mesa):
    if case not in PLANNER_CASES:
        raise ValueError('Cenário de planejador desconhecido.')
    v = VirtualPlanner(mesa, acceleration=100. if case=='planner-acceleration' else None)
    trace = []
    def cmd(line):
        result = v.command(line)
        trace.append({'command': line, 'response': result, 'state': v.snapshot()})
        return result
    def tick(seconds):
        v.advance(seconds)
        trace.append({'advance_s': seconds, 'state': v.snapshot()})
    cmd('G28'); cmd('G92 E0')
    if case == 'planner-queue':
        cmd('G1 X10 F60')
        before = cmd('M114')
        tick(3); cmd('M400')
        checks = {'ack_before_execution': before['reported'] != before['executed'], 'drained': v.executed == v.planned and not v.queue}
    elif case == 'planner-heat':
        cold = cmd('G1 E1 F60')
        cmd('M104 S200'); tick(10); cmd('M109 S200'); cmd('M190 S60')
        checks = {'cold_rejected': not cold['ok'], 'temperature_targets_reached': v.nozzle == 200 and v.bed == 60}
    elif case == 'planner-flow':
        cmd('M109 S200'); cmd('M83'); cmd('G1 E2 F60'); cmd('G1 E-1'); cmd('G1 E1'); cmd('M400')
        before = v.material
        v.jam = True
        trace.append({'fault': 'filament-jam-injected'})
        cmd('G1 E2'); cmd('M400')
        checks = {'retraction_not_counted_as_material': before == 2, 'logical_e_advanced_without_material': v.executed[3] == 4 and v.material == before, 'fault_injected': v.flow_fault}
    elif case=='planner-acceleration':
        cmd('G1 X20 F600')
        tick(.05); early=v.executed[0]
        tick(.05); ramp_end=v.executed[0]
        cmd('M400')
        checks={'starts_from_rest':abs(early-.125)<1e-8,'ramp_distance':abs(ramp_end-.5)<1e-8,'total_time':abs(v.clock-2.1)<1e-8,'target_reached':v.executed[0]==20}
    else:
        cmd('G1 X10 F60'); tick(3)
        v.boot(); trace.append({'fault': 'power-cycle', 'state': v.snapshot()})
        retry = cmd('G1 X10 F60')
        checks = {'queue_lost': not v.queue, 'position_unknown': v.executed == [None]*4, 'unreferenced_move_rejected': not retry['ok']}
    return {'cenario': case, 'somente_simulacao': True, 'verificacoes': checks, 'teste_aprovado': all(checks.values()), 'estado_final': v.snapshot(), 'eventos': trace, 'retomada_autorizada': False, 'aviso': 'Modelo virtual determinístico, não firmware real. A aceleração opcional assume parada entre segmentos, sem lookahead nem dinâmica mecânica. Falhas de fluxo são conhecidas pelo injetor; não há sensor físico nem comando enviado.'}
