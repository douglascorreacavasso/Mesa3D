"""Isolated single-mode vibration estimates, never used to authorize real motion."""
import math


def bounded(value, lo, hi, label):
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or not lo<=value<=hi:
        raise ValueError('Parâmetro virtual inválido: '+label)
    return float(value)


class VibrationMode:
    """Relative displacement of an underdamped mass-spring-damper driven by base acceleration."""
    def __init__(self, frequency_hz=40., damping_ratio=.05):
        self.frequency_hz=bounded(frequency_hz,1,500,'frequência')
        self.damping_ratio=bounded(damping_ratio,.001,.99,'amortecimento')
        self.omega=2*math.pi*self.frequency_hz
        self.decay=self.omega*self.damping_ratio
        self.wd=self.omega*math.sqrt(1-self.damping_ratio**2)
        self.x=0.
        self.v=0.
        self.clock=0.

    def advance(self,seconds,acceleration=0.):
        t=bounded(seconds,0,60,'tempo')
        a=bounded(acceleration,-20000,20000,'aceleração')
        equilibrium=-a/self.omega**2
        y=self.x-equilibrium
        b=(self.v+self.decay*y)/self.wd
        c=math.cos(self.wd*t);s=math.sin(self.wd*t);e=math.exp(-self.decay*t)
        oscillation=y*c+b*s
        self.x=equilibrium+e*oscillation
        self.v=e*(self.wd*(-y*s+b*c)-self.decay*oscillation)
        self.clock+=t
        return self.snapshot()

    def displacement_bound(self, acceleration=0.):
        """Conservative absolute displacement bound for a constant-input phase."""
        a=bounded(acceleration,-20000,20000,'aceleração')
        equilibrium=-a/self.omega**2
        y=self.x-equilibrium
        b=(self.v+self.decay*y)/self.wd
        return abs(equilibrium)+math.hypot(y,b)

    def snapshot(self):
        return {'time_s':self.clock,'relative_mm':self.x,'velocity_mm_s':self.v,
                'modal_energy_index_mm2':self.x**2+(self.v/self.omega)**2}

    def harmonic_amplitude(self, excitation_hz, acceleration_amplitude):
        f=bounded(excitation_hz,0,1000,'frequência de excitação')
        a=bounded(acceleration_amplitude,0,20000,'amplitude de aceleração')
        w=2*math.pi*f
        return a/math.hypot(self.omega**2-w**2,2*self.decay*w)


def run_vibration_case():
    # Fixed synthetic move: 20 mm, 100 mm/s, 1000 mm/s².
    # Acceleration 0.1 s, cruise 0.1 s, deceleration 0.1 s, then free decay.
    modes=[VibrationMode(40,.05),VibrationMode(40,.25)]
    trace=[]
    peaks=[0.,0.]
    for phase,acc,steps in [('accel',1000,80),('cruise',0,80),('decel',-1000,80),('settle',0,240)]:
        for i in range(steps):
            for j,mode in enumerate(modes):
                state=mode.advance(.00125,acc)
                peaks[j]=max(peaks[j],abs(state['relative_mm']))
            if (i+1)%10==0:
                trace.append({'phase':phase,'time_s':modes[0].clock,
                    'relative_mm':[m.x for m in modes]})
    # Analytical steady-state response to the same acceleration amplitude.
    sweep=[{'frequency_hz':f,'relative_amplitude_mm':[m.harmonic_amplitude(f,100) for m in modes]} for f in (10,20,30,40,50,60,80,100)]
    checks={'resonance_visible':sweep[3]['relative_amplitude_mm'][0]>sweep[0]['relative_amplitude_mm'][0],
            'damping_reduces_resonance':sweep[3]['relative_amplitude_mm'][1]<sweep[3]['relative_amplitude_mm'][0],
            'free_decay_bounded':all(m.snapshot()['modal_energy_index_mm2']<peaks[i]**2 for i,m in enumerate(modes)),
            'finite_trace':all(math.isfinite(x) for row in trace for x in row['relative_mm'])}
    return {'cenario':'planner-vibration','somente_simulacao':True,'verificacoes':checks,
            'teste_aprovado':all(checks.values()),'retomada_autorizada':False,
            'parametros':{'frequency_hz':40,'damping_ratios':[.05,.25],'acceleration_mm_s2':1000,'sample_interval_s':.00125},
            'estado_final':{'sampled_peak_mm':peaks,'modes':[m.snapshot() for m in modes]},
            'eventos':trace,'resposta_harmonica':sweep,
            'aviso':'Modelo analítico de um modo mecânico linear, sem medições, correias, torque, geometria ou acoplamento com colisões. Frequência e amortecimento são exemplos sintéticos; picos amostrados não garantem o máximo contínuo. Não calcula ajustes reais de firmware.'}
