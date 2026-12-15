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


def time_at_ratio(profile, ratio, low, high):
    """Invert monotonic path progress inside the current time slice."""
    if ratio<=motion_ratio(profile,low):return low
    if ratio>=motion_ratio(profile,high):return high
    for _ in range(60):
        mid=(low+high)/2
        if motion_ratio(profile,mid)<ratio:low=mid
        else:high=mid
    return high


def segment_box_entry(start, end, low, high):
    """First intersection of a closed segment and a closed axis-aligned box."""
    enter,leave=0.,1.
    for p,q,lo,hi in zip(start,end,low,high):
        delta=q-p
        if delta==0:
            if not lo<=p<=hi:return None
            continue
        a,b=sorted(((lo-p)/delta,(hi-p)/delta))
        enter=max(enter,a);leave=min(leave,b)
        if enter>leave:return None
    return enter


def capsule_entry(start,end,a,b,radius,zlo,zhi):
    """First segment entry into a horizontal capsule extruded across a Z interval."""
    dx,dy=b[0]-a[0],b[1]-a[1]
    length=math.hypot(dx,dy)
    ux,uy=(dx/length,dy/length) if length else (1.,0.)
    def local(p):
        x,y=p[0]-a[0],p[1]-a[1]
        return [x*ux+y*uy,-x*uy+y*ux,p[2]]
    p,q=local(start),local(end)
    # Clip to Z slab first, then intersect rectangle and both circular caps.
    dz=q[2]-p[2]
    if dz==0:
        if not zlo<=p[2]<=zhi:return None
        lo,hi=0.,1.
    else:
        lo,hi=sorted(((zlo-p[2])/dz,(zhi-p[2])/dz))
        lo,hi=max(0.,lo),min(1.,hi)
        if lo>hi:return None
    hits=[]
    rect=segment_box_entry(p,q,[0.,-radius,zlo],[length,radius,zhi])
    if rect is not None:hits.append(rect)
    vx,vy=q[0]-p[0],q[1]-p[1]
    aa=vx*vx+vy*vy
    for center in (0.,length):
        x,y=p[0]-center,p[1]
        if aa==0:
            if x*x+y*y<=radius*radius:hits.append(lo)
            continue
        # Projection form is more stable than subtracting large quadratic terms.
        mid=-(x*vx+y*vy)/aa
        cross=x*vy-y*vx
        gap=radius*radius-cross*cross/aa
        if gap < -1e-12:continue
        half=math.sqrt(max(0.,gap)/aa)
        t=max(lo,mid-half)
        if t<=min(hi,mid+half):hits.append(t)
    return min(hits) if hits else None


def checked_box_vector(value, limit=2000):
    if not isinstance(value,(list,tuple)) or len(value)!=3 or any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not 0<=v<=limit for v in value):
        raise ValueError('Vetor de colisão virtual inválido.')
    return tuple(float(v) for v in value)


class VirtualPlanner:
    def __init__(self, mesa=(235, 235, 280), capacity=16, acceleration=None, obstacles=(), head_minus=(0,0,0), head_plus=(0,0,0), vibration=None, deposition=None, cooling=None, shrinkage=None, layer_support=False, fan_cooling=None):
        if len(mesa) != 3 or any(not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v) or not 20 <= v <= 2000 for v in mesa):
            raise ValueError('Volume virtual inválido.')
        if type(capacity) is not int or not 1 <= capacity <= 64:
            raise ValueError('Capacidade de fila inválida.')
        if acceleration is not None and (isinstance(acceleration,bool) or not isinstance(acceleration,(int,float)) or not math.isfinite(acceleration) or not .1<=acceleration<=20000):
            raise ValueError('Aceleração virtual inválida.')
        self.acceleration = acceleration
        if vibration is not None:
            from virtual_vibration import VibrationMode
            if acceleration is None or not isinstance(vibration,(tuple,list)) or len(vibration)!=2:
                raise ValueError('Vibração requer aceleração e par frequência/amortecimento.')
            VibrationMode(*vibration)
        self.vibration_config=None if vibration is None else tuple(vibration)
        if deposition is not None and (not isinstance(deposition,(tuple,list)) or len(deposition)!=2 or any(isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) or not .05<=x<=2 for x in deposition)):
            raise ValueError('Largura e altura virtuais de deposição inválidas.')
        self.deposition_config=None if deposition is None else tuple(deposition)
        if cooling is not None and (deposition is None or isinstance(cooling,bool) or not isinstance(cooling,(int,float)) or not math.isfinite(cooling) or not .1<=cooling<=3600):
            raise ValueError('Resfriamento requer deposição e constante de tempo válida.')
        self.cooling_tau=cooling
        if fan_cooling is not None and (cooling is None or isinstance(fan_cooling,bool) or not isinstance(fan_cooling,(int,float)) or not math.isfinite(fan_cooling) or not 0<=fan_cooling<=10):
            raise ValueError('Ventilação requer resfriamento e ganho válido.')
        self.fan_cooling_gain=fan_cooling
        if shrinkage is not None and (cooling is None or isinstance(shrinkage,bool) or not isinstance(shrinkage,(int,float)) or not math.isfinite(shrinkage) or not 0<=shrinkage<=.001):
            raise ValueError('Contração requer resfriamento e coeficiente linear válido.')
        self.shrinkage_alpha=shrinkage
        if type(layer_support) is not bool or (layer_support and deposition is None):
            raise ValueError('Análise de suporte requer deposição virtual.')
        self.layer_support=layer_support
        self.mesa = tuple(mesa)
        self.capacity = capacity
        self.head_minus=checked_box_vector(head_minus,100)
        self.head_plus=checked_box_vector(head_plus,100)
        if not isinstance(obstacles,(list,tuple)) or len(obstacles)>64:
            raise ValueError('Limite de obstáculos virtuais excedido.')
        boxes=[]
        for item in obstacles:
            if not isinstance(item,dict) or set(item)!={'min','max'}:
                raise ValueError('Obstáculo virtual inválido.')
            lo,hi=checked_box_vector(item['min']),checked_box_vector(item['max'])
            if any(a>=b or b>m for a,b,m in zip(lo,hi,self.mesa)):
                raise ValueError('Limites de obstáculo virtual inválidos.')
            boxes.append((lo,hi))
        self.obstacles=tuple(boxes)
        self.clock = 0.0
        self.boot()

    def boot(self):
        self.queue = deque()
        self.planned = [None, None, None, None]
        self.executed = self.planned[:]
        self.physical_xyz = [None,None,None]
        self.axis_efficiency = [1.,1.,1.]
        self.physical_motion_mm = 0.
        self.max_position_error_mm = 0.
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
        self.collision_rejections = 0
        self.last_collision = None
        self.runtime_collision = None
        self.vibration_clearance_warning=None
        self.deposited_boxes=[]
        self.deposited_roads=[]
        self.road_thermal=[]
        self.fan_pwm=0
        self.cooling_clock=0.
        self.deposition_overflow=False
        self.deposition_warning=None
        self._reset_vibration()

    def _reset_vibration(self):
        self.vibration_modes=[]
        if self.vibration_config is not None:
            from virtual_vibration import VibrationMode
            self.vibration_modes=[VibrationMode(*self.vibration_config) for _ in range(3)]

    def _vibration_interval(self, seconds, acceleration=(0.,0.,0.)):
        if not self.vibration_modes or seconds<=0:return
        # Exact constant-input solution; chunks respect the modal API time limit.
        while seconds>0:
            step=min(60.,seconds)
            for mode,a in zip(self.vibration_modes,acceleration):mode.advance(step,a)
            seconds-=step

    def _vibration_move(self, move, start, end):
        if not self.vibration_modes or end<=start:return
        p=move['profile']
        ramp=p['ramp'];finish=p['duration'];a=p['acceleration']
        direction=[(b-c)/p['distance'] for c,b in zip(move['start'][:3],move['end'][:3])]
        base_ratio=motion_ratio(p,start)
        delta=[(b-c)*gain for c,b,gain in zip(move['start'][:3],move['end'][:3],self.axis_efficiency)]
        for lo,hi,rate in ((0.,ramp,a),(ramp,finish-ramp,0.),(finish-ramp,finish,-a)):
            t0,t1=max(lo,start),min(hi,end)
            if t1<=t0:continue
            acc=[rate*d for d in direction]
            q0=[x+d*(motion_ratio(p,t0)-base_ratio) for x,d in zip(self.physical_xyz,delta)]
            q1=[x+d*(motion_ratio(p,t1)-base_ratio) for x,d in zip(self.physical_xyz,delta)]
            self._check_vibration_clearance(q0,q1,acc,self.clock+t0-start)
            self._vibration_interval(t1-t0,acc)

    def _check_vibration_clearance(self,start,end,acceleration,clock):
        # Expanded envelope is a conservative warning, not an observed collision.
        if not self.obstacles or not self.vibration_modes or self.vibration_clearance_warning is not None:return
        margin=[m.displacement_bound(a) for m,a in zip(self.vibration_modes,acceleration)]
        if max(margin)<=1e-12:return
        hit=self.collision(start,end,margin=margin)
        if hit is not None and self.collision(start,end) is None:
            self.vibration_clearance_warning={'obstacle':hit['obstacle'],
                'interval_start_s':clock,'base_xyz_mm':hit['xyz_mm'],
                'bound_xyz_mm':margin,'confirmed_contact':False}


    def vibration_snapshot(self):
        if not self.vibration_modes:return None
        displacement=[m.x for m in self.vibration_modes]
        return {'frequency_hz':self.vibration_config[0],'damping_ratio':self.vibration_config[1],
                'relative_xyz_mm':displacement,'velocity_xyz_mm_s':[m.v for m in self.vibration_modes],
                'modal_energy_index_mm2':sum(m.snapshot()['modal_energy_index_mm2'] for m in self.vibration_modes),
                'included_in_collision_geometry':False,'clearance_envelope_diagnostic':True,'model':'nominal-base-acceleration'}

    def inject_axis_loss(self, axis, fraction):
        """Synthetic fault only: lose a fraction of subsequent displacement on one axis."""
        if axis not in ('X','Y','Z') or isinstance(fraction,bool) or not isinstance(fraction,(int,float)) or not math.isfinite(fraction) or not 0<=fraction<=1:
            raise ValueError('Falha virtual de eixo inválida.')
        self.axis_efficiency['XYZ'.index(axis)]=1.-fraction

    def position_error(self):
        if any(v is None for v in self.physical_xyz+self.executed[:3]):
            return None
        return [p-l for p,l in zip(self.physical_xyz,self.executed[:3])]

    def collision(self,start,end,margin=(0.,0.,0.)):
        # Minkowski expansion: translate the head envelope into tip coordinates.
        best=None
        for index,(lo,hi) in enumerate(self.obstacles):
            low=[x-d-m for x,d,m in zip(lo,self.head_plus,margin)]
            high=[x+d+m for x,d,m in zip(hi,self.head_minus,margin)]
            t=segment_box_entry(start[:3],end[:3],low,high)
            if t is not None and (best is None or t<best['fraction']):
                best={'obstacle':index+1,'fraction':t,'xyz_mm':[a+(b-a)*t for a,b in zip(start[:3],end[:3])]}
        return best

    def _record_deposition(self,move,old,delivered,end=None,thermal=None):
        end=self.physical_xyz if end is None else end
        # Conservative box around the actually traversed base path of this move.
        # No material geometry is inferred for stationary extrusion.
        if self.deposition_config is None or delivered<=0 or math.dist(old,end)<=1e-12:return
        width,height=self.deposition_config
        low=[min(old[i],end[i])-width/2 for i in range(2)]+[min(old[2],end[2])-height]
        high=[max(old[i],end[i])+width/2 for i in range(2)]+[max(old[2],end[2])]
        # Merge only contiguous, collinear physical spans. A change in axis
        # efficiency or a material gap starts a distinct road.
        index=move.get('deposit_index')
        if index is not None:
            a,b=self.deposited_roads[index]
            u=[y-x for x,y in zip(a,b)]
            v=[y-x for x,y in zip(old,end)]
            cross=math.hypot(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
            if math.dist(b,old)>1e-9 or cross>1e-9*math.hypot(*u)*math.hypot(*v) or sum(x*y for x,y in zip(u,v))<=0:
                index=None
        if index is None:
            if len(self.deposited_boxes)>=4096:
                self.deposition_overflow=True
                return
            index=len(self.deposited_boxes)
            move['deposit_index']=index
            self.deposited_boxes.append((low,high))
            self.deposited_roads.append((old[:],end[:]))
            self.road_thermal.append(thermal)
        else:
            self.deposited_roads[index]=(self.deposited_roads[index][0],end[:])
            self.road_thermal[index]=thermal
            a,b=self.deposited_boxes[index]
            self.deposited_boxes[index]=([min(x,y) for x,y in zip(a,low)],[max(x,y) for x,y in zip(b,high)])

    def cooling_snapshot(self):
        if self.cooling_tau is None:return None
        # Latest deposited point of each road; not a uniform road temperature.
        temperatures=[22.+(temp-22.)*math.exp(-max(0.,self.cooling_clock-t)/self.cooling_tau)
                      for item in self.road_thermal if item is not None for t,temp in [item]]
        return {'ambient_c':22.,'time_constant_s':self.cooling_tau,'fan_pwm':self.fan_pwm,'effective_cooling_rate_multiplier':self.cooling_rate(),'fan_gain':self.fan_cooling_gain,'tracked_endpoints':len(temperatures),
                'min_endpoint_c':min(temperatures,default=None),'max_endpoint_c':max(temperatures,default=None),
                'latest_endpoint_c':temperatures[-1] if temperatures else None,
                'coverage_complete':not self.deposition_overflow,'model':'independent-exponential-endpoint'}

    def shrinkage_snapshot(self):
        """Free longitudinal contraction estimate at each tracked road endpoint.

        The endpoint temperature is a proxy for the entire road; no deformation
        or stress is solved and no geometry is moved.
        """
        if self.shrinkage_alpha is None:return None
        estimates=[]
        for (a,b),thermal in zip(self.deposited_roads,self.road_thermal):
            if thermal is None:continue
            t,temp=thermal
            drop=(temp-22.)*(-math.expm1(-max(0.,self.cooling_clock-t)/self.cooling_tau))
            strain=self.shrinkage_alpha*max(0.,drop)
            length=math.dist(a,b)
            estimates.append((strain,length*strain))
        return {'linear_coefficient_per_c':self.shrinkage_alpha,'tracked_roads':len(estimates),
                'max_free_strain':max((x[0] for x in estimates),default=None),
                'max_free_shortening_mm':max((x[1] for x in estimates),default=None),
                'sum_independent_shortening_mm':math.fsum(x[1] for x in estimates),
                'coverage_complete':not self.deposition_overflow,
                'geometry_modified':False,'model':'free-linear-endpoint-proxy'}

    def layer_support_snapshot(self):
        """Centerline support proxy for the latest horizontal deposited road.

        Merge intersections with the previous-layer XY capsules to avoid
        double-counting overlaps. This is not bonded area or bond strength.
        """
        if not self.layer_support:return None
        result={'road':None,'eligible':False,'supported_fraction':None,
                'supported_centerline_mm':None,'candidate_roads':0,
                'support_endpoint_temperature_range_c':None,
                'coverage_complete':not self.deposition_overflow,
                'model':'latest-horizontal-road-centerline','bond_strength_estimated':False}
        if not self.deposited_roads:return result
        index=len(self.deposited_roads)-1
        a,b=self.deposited_roads[index]
        result['road']=index+1
        length=math.hypot(b[0]-a[0],b[1]-a[1])
        if abs(b[2]-a[2])>1e-6 or length<=1e-9:return result
        result['eligible']=True
        width,height=self.deposition_config
        intervals=[];temperatures=[]
        for j,(c,d) in enumerate(self.deposited_roads[:index]):
            gap=a[2]-c[2]
            if abs(c[2]-d[2])>1e-6 or abs(gap-height)>max(1e-6,.05*height):continue
            first=capsule_entry(a,b,c,d,width/2,a[2],a[2])
            if first is None:continue
            reverse=capsule_entry(b,a,c,d,width/2,a[2],a[2])
            if reverse is None:continue
            intervals.append((first,max(first,1-reverse)))
            thermal=self.road_thermal[j]
            if thermal is not None and self.cooling_tau is not None:
                t,temp=thermal
                temperatures.append(22.+(temp-22.)*math.exp(-max(0.,self.cooling_clock-t)/self.cooling_tau))
        total=0.;right=0.
        for lo,hi in sorted(intervals):
            total+=max(0.,hi-max(lo,right))
            right=max(right,hi)
        total=max(0.,min(1.,total))
        result.update(supported_fraction=total,supported_centerline_mm=length*total,
                      candidate_roads=len(intervals))
        if temperatures:result['support_endpoint_temperature_range_c']=[min(temperatures),max(temperatures)]
        return result

    def _check_deposition_travel(self,start,end):
        # Only warn on travel without positive E. Ignore starting contact with
        # the just-printed road; allow departure vertically or horizontally.
        if self.deposition_config is None or self.deposition_warning is not None or math.dist(start,end)<=1e-12:return
        best=None
        for index,(lo,hi) in enumerate(self.deposited_boxes):
            low=[a-b for a,b in zip(lo,self.head_plus)]
            high=[a+b for a,b in zip(hi,self.head_minus)]
            t=segment_box_entry(start,end,low,high)
            if t is not None:
                a,b=self.deposited_roads[index]
                # A circular bound of the rectangular head is conservative.
                radius=self.deposition_config[0]/2+math.hypot(max(self.head_minus[0],self.head_plus[0]),max(self.head_minus[1],self.head_plus[1]))
                t=capsule_entry(start,end,a,b,radius,low[2],high[2])
            if t is not None and t>1e-9 and (best is None or t<best['fraction']):
                best={'road':index+1,'fraction':t,'base_xyz_mm':[a+(b-a)*t for a,b in zip(start,end)],
                      'confirmed_contact':False}
        if best is not None:
            self.deposition_warning=best

    def physical_limit(self,start,end):
        """First exit of the synthetic nozzle from its configured XYZ travel volume.

        Exact boundary contact alone is allowed; only a path attempting to leave
        the volume triggers a stop. Head clearance is handled by obstacle boxes.
        """
        best=None
        eps=1e-9
        for i,(p,q,limit) in enumerate(zip(start,end,self.mesa)):
            if p < -eps or p > limit+eps:
                t=0.
                boundary=0. if p<0 else limit
            elif q < -eps or q > limit+eps:
                boundary=0. if q<0 else limit
                t=max(0.,min(1.,(boundary-p)/(q-p)))
            else:
                continue
            if best is None or t<best['fraction']:
                best={'kind':'travel-limit','obstacle':None,'axis':'XYZ'[i],
                      'boundary_mm':boundary,'fraction':t,
                      'xyz_mm':[a+(b-a)*t for a,b in zip(start,end)]}
        return best

    def cooling_rate(self):
        return 1.+(self.fan_cooling_gain or 0.)*self.fan_pwm/255.

    def _heat(self, seconds):
        for name, target, rate in [('nozzle', self.nozzle_target, 6), ('bed', self.bed_target, 1.5)]:
            value = getattr(self, name)
            goal = target or 22.0
            setattr(self, name, value + max(-rate * seconds, min(rate * seconds, goal - value)))
        self.cooling_clock += seconds*self.cooling_rate()
        self.clock += seconds

    def advance(self, seconds):
        if not isinstance(seconds, (int, float)) or isinstance(seconds, bool) or not math.isfinite(seconds) or not 0 <= seconds <= 86400:
            raise ValueError('Tempo virtual inválido.')
        remaining = float(seconds)
        while self.queue and remaining > 0:
            move = self.queue[0]
            used = min(remaining, move['duration'] - move['elapsed'])
            old = self.executed[:]
            old_physical=self.physical_xyz[:]
            elapsed_before = move['elapsed']
            temperature_before = self.nozzle
            before_ratio=motion_ratio(move['profile'],elapsed_before)
            end_ratio=motion_ratio(move['profile'],elapsed_before+used)
            physical_end=[p+(b-a)*(end_ratio-before_ratio)*gain for p,a,b,gain in zip(self.physical_xyz,move['start'][:3],move['end'][:3],self.axis_efficiency)]
            hit=self.collision(self.physical_xyz,physical_end)
            if hit is not None:
                hit={**hit,'kind':'obstacle'}
            boundary=self.physical_limit(self.physical_xyz,physical_end)
            if boundary is not None and (hit is None or boundary['fraction']<hit['fraction']):
                hit=boundary
            if hit is not None:
                # Stop at the first contact on the actual synthetic path, not the next tick.
                contact_ratio=before_ratio+(end_ratio-before_ratio)*hit['fraction']
                contact_time=time_at_ratio(move['profile'],contact_ratio,elapsed_before,elapsed_before+used)
                used=max(0.,contact_time-elapsed_before)
            self._vibration_move(move,elapsed_before,elapsed_before+used)
            self._heat(used)
            move['elapsed'] += used
            remaining -= used
            ratio = motion_ratio(move['profile'],move['elapsed'])
            self.executed = [a + (b-a)*ratio for a,b in zip(move['start'], move['end'])]
            if move['elapsed'] >= move['duration']:
                self.executed = move['end'][:]
            self.motion_xyz_mm += math.dist(old[:3], self.executed[:3])
            delta_xyz=[(b-a)*gain for a,b,gain in zip(old[:3],self.executed[:3],self.axis_efficiency)]
            self.physical_xyz=[p+d for p,d in zip(self.physical_xyz,delta_xyz)]
            self.physical_motion_mm+=math.hypot(*delta_xyz)
            self.max_position_error_mm=max(self.max_position_error_mm,math.hypot(*self.position_error()))
            de = self.executed[3] - old[3]
            if move['end'][3]<=move['start'][3]:
                self._check_deposition_travel(old_physical,self.physical_xyz)
            # Integrate actual virtual progress, not the full queued move.
            if de < 0:
                self.retraction_executed_mm -= de
                self.retract_debt -= de
            elif de > 0:
                self.extrusion_executed_mm += de
                # Linear thermal model: only the warm fraction can deliver material.
                warm = 1.0
                warm_start,warm_end=0.,1.
                if self.jam or max(temperature_before, self.nozzle) < 170:
                    warm = 0.0
                elif min(temperature_before, self.nozzle) < 170:
                    crossing = abs(170-temperature_before)/6
                    before_ratio=motion_ratio(move['profile'],elapsed_before)
                    crossing_ratio=motion_ratio(move['profile'],elapsed_before+min(used,crossing))
                    span=ratio-before_ratio
                    if span>0:
                        cut=max(0.,min(1.,(crossing_ratio-before_ratio)/span))
                        if temperature_before<170:warm_start=cut
                        else:warm_end=cut
                        warm=warm_end-warm_start
                    else:
                        warm=0.
                    warm = max(0.,min(1.,warm))
                if warm < 1.0:
                    self.flow_fault = True
                delivered = de*warm
                paid = min(self.retract_debt, delivered)
                self.retract_debt -= paid
                self.material += delivered-paid
                if delivered>paid:
                    # Only the subspan after warming and retraction repayment deposits material.
                    first=warm_start+(warm_end-warm_start)*(paid/delivered)
                    a=[x+(y-x)*first for x,y in zip(old_physical,self.physical_xyz)]
                    b=[x+(y-x)*warm_end for x,y in zip(old_physical,self.physical_xyz)]
                    thermal=None
                    if self.cooling_tau is not None:
                        r0=motion_ratio(move['profile'],elapsed_before)
                        t=time_at_ratio(move['profile'],r0+(ratio-r0)*warm_end,elapsed_before,move['elapsed'])
                        dt=t-elapsed_before
                        goal=self.nozzle_target or 22.
                        temp=temperature_before+max(-6*dt,min(6*dt,goal-temperature_before))
                        thermal=(self.cooling_clock-(used-dt)*self.cooling_rate(),temp)
                    self._record_deposition(move,a,delivered-paid,b,thermal)
            if hit is not None:
                self.runtime_collision={'kind':hit['kind'],'obstacle':hit['obstacle'],'xyz_mm':self.physical_xyz[:],
                    'logical_xyz_mm':self.executed[:3],'clock_s':self.clock,'discarded_moves':len(self.queue)}
                if hit['kind']=='travel-limit':
                    self.runtime_collision.update(axis=hit['axis'],boundary_mm=hit['boundary_mm'])
                self.queue.clear()
                self.planned=self.executed[:]
                self.homed=False
                self.halted=True
                self.nozzle_target=self.bed_target=0.
                self.fan_pwm=0
                break
            if move['elapsed'] >= move['duration']:
                self.queue.popleft()
        if remaining>0 and not self.halted and self.homed:
            self._check_vibration_clearance(self.physical_xyz,self.physical_xyz,(0.,0.,0.),self.clock)
        self._vibration_interval(remaining)
        self._heat(remaining)

    def drain(self):
        while self.queue:
            move = self.queue[0]
            self.advance(move['duration']-move['elapsed'])

    def snapshot(self):
        return {'clock_s': round(self.clock, 6), 'planned': self.planned[:], 'executed': self.executed[:], 'pending': len(self.queue), 'homed': self.homed, 'halted': self.halted, 'nozzle': self.nozzle, 'bed': self.bed, 'nozzle_target': self.nozzle_target, 'bed_target': self.bed_target, 'fan_pwm':self.fan_pwm, 'material_mm': self.material, 'retract_debt_mm': self.retract_debt, 'flow_fault': self.flow_fault, 'motion_xyz_mm': self.motion_xyz_mm, 'extrusion_executed_mm': self.extrusion_executed_mm, 'retraction_executed_mm': self.retraction_executed_mm, 'acceleration_mm_s2': self.acceleration, 'vibration': self.vibration_snapshot(), 'vibration_clearance_warning': None if self.vibration_clearance_warning is None else {**self.vibration_clearance_warning,'base_xyz_mm':self.vibration_clearance_warning['base_xyz_mm'][:],'bound_xyz_mm':self.vibration_clearance_warning['bound_xyz_mm'][:]}, 'physical_xyz_simulated': self.physical_xyz[:], 'position_error_xyz_mm': self.position_error(), 'axis_efficiency_simulated':self.axis_efficiency[:], 'physical_motion_simulated_mm':self.physical_motion_mm, 'max_position_error_mm':self.max_position_error_mm, 'deposition_boxes':len(self.deposited_boxes), 'cooling':self.cooling_snapshot(), 'shrinkage':self.shrinkage_snapshot(), 'layer_support':self.layer_support_snapshot(), 'deposition_geometry':'xy-capsule-z-envelope' if self.deposition_config else None, 'deposition_overflow':self.deposition_overflow, 'deposition_warning':None if self.deposition_warning is None else {**self.deposition_warning,'base_xyz_mm':self.deposition_warning['base_xyz_mm'][:]}, 'obstacle_count': len(self.obstacles), 'collision_rejections': self.collision_rejections, 'runtime_collision': None if self.runtime_collision is None else {**self.runtime_collision,'xyz_mm':self.runtime_collision['xyz_mm'][:],'logical_xyz_mm':self.runtime_collision['logical_xyz_mm'][:]}, 'last_collision': None if self.last_collision is None else {**self.last_collision,'xyz_mm':self.last_collision['xyz_mm'][:]}}

    def command(self, line):
        if not isinstance(line, str) or len(line) > 256:
            raise ValueError('Comando virtual inválido.')
        parts = line.split(';', 1)[0].upper().split()
        if not parts:
            return {'ok': True}
        cmd = parts[0]
        allowed = {'G28':'', 'G90':'', 'G91':'', 'G92':'E', 'G0':'XYZEF', 'G1':'XYZEF', 'M82':'', 'M83':'', 'M104':'S', 'M109':'S', 'M140':'S', 'M190':'S', 'M400':'', 'M114':'', 'M105':'', 'M106':'S', 'M107':'', 'M112':'', 'M999':''}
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
            self.fan_pwm=0
        elif cmd == 'M999':
            self.boot()
        elif cmd == 'G28':
            self.drain()
            if self.halted:return {'ok':False,'error':'virtual-runtime-collision'}
            self.planned[:3] = self.executed[:3] = [0., 0., 0.]
            self.physical_xyz=[0.,0.,0.]
            self._reset_vibration()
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
            if self.halted:return {'ok':False,'error':'virtual-runtime-collision'}
            self.planned[3] = self.executed[3] = args['E']
        elif cmd in ('M104','M109','M140','M190'):
            nozzle = cmd in ('M104','M109')
            target = args.get('S')
            if target is None or not 0 <= target <= (250 if nozzle else 100):
                return {'ok': False, 'error': 'thermal-limit'}
            self.drain()
            if self.halted:return {'ok':False,'error':'virtual-runtime-collision'}
            setattr(self, 'nozzle_target' if nozzle else 'bed_target', target)
            if cmd in ('M109','M190'):
                value = self.nozzle if nozzle else self.bed
                self.advance(max(0., (target-value)/(6 if nozzle else 1.5)))
        elif cmd in ('M106','M107'):
            speed=args.get('S',255.) if cmd=='M106' else 0.
            if not 0<=speed<=255 or not speed.is_integer():return {'ok':False,'error':'fan-limit'}
            self.drain()
            if self.halted:return {'ok':False,'error':'virtual-runtime-collision'}
            self.fan_pwm=int(speed)
        elif cmd == 'M400':
            self.drain()
            if self.halted:return {'ok':False,'error':'virtual-runtime-collision'}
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
                hit=self.collision(self.planned,end)
                if hit is not None:
                    self.collision_rejections+=1
                    self.last_collision=hit
                    return {'ok':False,'error':'virtual-collision','collision':{**hit,'xyz_mm':hit['xyz_mm'][:]}}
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


PLANNER_CASES = ('planner-queue', 'planner-heat', 'planner-flow', 'planner-power', 'planner-acceleration', 'planner-collision', 'planner-axis-loss', 'planner-runtime-collision', 'planner-travel-limit', 'planner-vibration', 'planner-motion-vibration', 'planner-vibration-clearance', 'planner-deposition', 'planner-cooling', 'planner-shrinkage', 'planner-layer-support', 'planner-fan-cooling')


def run_planner_case(case, mesa):
    if case not in PLANNER_CASES:
        raise ValueError('Cenário de planejador desconhecido.')
    if case=='planner-vibration':
        from virtual_vibration import run_vibration_case
        return run_vibration_case()
    obstacles=[{'min':[8,0,0],'max':[12,4,4]}] if case in ('planner-collision','planner-runtime-collision') else []
    if case=='planner-vibration-clearance':obstacles=[{'min':[10.005,0,0],'max':[11,2,2]}]
    modal=case in ('planner-motion-vibration','planner-vibration-clearance')
    envelope=(1,1,1) if case in ('planner-collision','planner-runtime-collision') else (0,0,0)
    v = VirtualPlanner(mesa, acceleration=1000. if modal else 100. if case=='planner-acceleration' else None, vibration=(40.,.05) if modal else None, obstacles=obstacles, head_minus=envelope, head_plus=envelope, deposition=(.4,.2) if case in ('planner-deposition','planner-cooling','planner-shrinkage','planner-layer-support','planner-fan-cooling') else None, cooling=10. if case in ('planner-cooling','planner-shrinkage','planner-layer-support','planner-fan-cooling') else None, shrinkage=.00008 if case=='planner-shrinkage' else None, layer_support=case=='planner-layer-support', fan_cooling=2. if case=='planner-fan-cooling' else None)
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
    elif case=='planner-fan-cooling':
        cmd('M109 S200');cmd('M83');cmd('G1 Z1 F600');cmd('G1 X10 E1');cmd('M400')
        tick(5);passive=v.cooling_snapshot()['latest_endpoint_c']
        cmd('M106 S255');tick(5);forced=v.cooling_snapshot()['latest_endpoint_c']
        cmd('M107');tick(5);after=v.cooling_snapshot()['latest_endpoint_c']
        checks={'passive_decay':abs(passive-(22+178*math.exp(-.5)))<1e-8,
                'forced_decay':abs(forced-(22+178*math.exp(-2)))<1e-8,
                'fan_off_retains_history':abs(after-(22+178*math.exp(-2.5)))<1e-8,
                'material_preserved':abs(v.material-1)<1e-8 and v.fan_pwm==0}
    elif case=='planner-layer-support':
        cmd('M109 S200');cmd('M83');cmd('G1 Z1 F600');cmd('G1 Y5');cmd('G1 X5 E1');cmd('M400')
        tick(10)
        cmd('G1 Z1.2');cmd('G1 X0');cmd('G1 X10 E2');cmd('M400')
        support=v.layer_support_snapshot()
        checks={'previous_layer_identified':support['candidate_roads']==1,
                'partial_support':abs(support['supported_fraction']-.52)<1e-8,
                'temperature_proxy_available':support['support_endpoint_temperature_range_c'] is not None,
                'not_bond_strength':not support['bond_strength_estimated']}
    elif case=='planner-shrinkage':
        cmd('M109 S200');cmd('M83');cmd('G1 Z1 F600');cmd('G1 X10 E1 F600');cmd('M400')
        initial=v.shrinkage_snapshot()
        tick(10);mid=v.shrinkage_snapshot()
        tick(100);final=v.shrinkage_snapshot()
        checks={'zero_initial':abs(initial['max_free_shortening_mm'])<1e-8,
                'analytic_shortening':abs(mid['max_free_shortening_mm']-10*.00008*178*(1-1/math.e))<1e-8,
                'bounded_contraction':mid['max_free_shortening_mm']<final['max_free_shortening_mm']<10*.00008*178,
                'geometry_preserved':v.deposited_roads[0][1]==[10,0,1] and not final['geometry_modified']}
    elif case=='planner-cooling':
        cmd('M109 S200');cmd('M83');cmd('G1 Z1 F600');cmd('G1 X10 E1 F600');cmd('M400')
        hot=v.cooling_snapshot()['latest_endpoint_c']
        tick(10)
        cooled=v.cooling_snapshot()['latest_endpoint_c']
        tick(100)
        settled=v.cooling_snapshot()['latest_endpoint_c']
        checks={'initial_temperature':abs(hot-200)<1e-8,
                'exponential_decay':abs(cooled-(22+178/math.e))<1e-8,
                'ambient_approach':22<settled<22.01,'material_preserved':abs(v.material-1)<1e-8}
    elif case=='planner-deposition':
        cmd('M109 S200');cmd('M83');cmd('G1 Z1 F600');cmd('G1 X5 Y5');cmd('G1 X15 E1');cmd('M400')
        cmd('G1 Z2');cmd('G1 X10 Y0');cmd('G1 Z1');cmd('M400')
        cmd('G1 Y10');cmd('M400')
        warning=v.deposition_warning or {}
        checks={'road_recorded':len(v.deposited_boxes)==1,
                'crossing_warning':warning.get('road')==1,
                'no_confirmed_contact':warning.get('confirmed_contact') is False and v.runtime_collision is None,
                'target_preserved':v.executed[:3]==[10,10,1]}
    elif case=='planner-vibration-clearance':
        accepted=cmd('G1 X10 F6000');completed=cmd('M400')
        warning=v.vibration_clearance_warning or {}
        checks={'nominal_path_accepted':accepted['ok'] and completed['ok'],
                'envelope_warning':warning.get('obstacle')==1,
                'no_confirmed_contact':warning.get('confirmed_contact') is False and v.runtime_collision is None,
                'nominal_target_preserved':v.executed[:3]==[10,0,0]}
    elif case=='planner-motion-vibration':
        cmd('G1 X20 F6000')
        tick(.05)
        during=v.vibration_snapshot()
        cmd('M400')
        after=v.vibration_snapshot()
        tick(.5)
        settled=v.vibration_snapshot()
        checks={'acceleration_excites_x':abs(during['relative_xyz_mm'][0])>1e-6,
                'orthogonal_axes_unexcited':during['relative_xyz_mm'][1:]==[0.,0.],
                'nominal_target_preserved':v.executed[:3]==[20,0,0],
                'residual_decays':settled['modal_energy_index_mm2']<after['modal_energy_index_mm2'],
                'diagnostic_only':not settled['included_in_collision_geometry']}
    elif case=='planner-axis-loss':
        cmd('G1 X10 F60'); tick(4)
        v.inject_axis_loss('X',.5)
        trace.append({'fault':'axis-loss-injected','state':v.snapshot()})
        cmd('M400'); report=cmd('M114')
        first_error=v.position_error()
        v.inject_axis_loss('X',0.)
        cmd('G1 X15 F60'); cmd('M400')
        checks={'logical_position_unchanged_by_fault':report['reported'][0]==10 and report['executed'][0]==10,
                'physical_error_visible_in_simulation':abs(first_error[0]+3)<1e-8,
                'offset_persists_after_fault_clears':abs(v.physical_xyz[0]-12)<1e-8,
                'max_error_recorded':abs(v.max_position_error_mm-3)<1e-8}
    elif case=='planner-travel-limit':
        cmd('G1 X10 F600');cmd('M400')
        v.inject_axis_loss('X',1.)
        cmd('G1 X0 F600');cmd('M400')
        v.inject_axis_loss('X',0.)
        accepted=cmd('G1 X%g F600'%v.mesa[0]);stopped=cmd('M400')
        event=v.runtime_collision or {}
        checks={'nominal_path_accepted':accepted['ok'],
                'physical_limit_detected':stopped.get('error')=='virtual-runtime-collision' and event.get('kind')=='travel-limit',
                'physical_boundary':abs(v.physical_xyz[0]-v.mesa[0])<1e-8,
                'logical_offset':abs(v.executed[0]-(v.mesa[0]-10))<1e-8,
                'queue_discarded':not v.queue and v.halted and not v.homed}
    elif case=='planner-runtime-collision':
        v.inject_axis_loss('Z',.5)
        cmd('G1 Z6 F600'); cmd('M400')
        accepted=cmd('G1 X20 F600')
        cmd('G1 X19 F600')
        stopped=cmd('M400')
        event=v.runtime_collision or {}
        checks={'nominal_path_accepted':accepted['ok'],'physical_contact_detected':stopped.get('error')=='virtual-runtime-collision',
                'first_contact':abs(event.get('xyz_mm',[0])[0]-7)<1e-8,
                'queue_discarded':not v.queue and v.halted and not v.homed,
                'height_divergence':v.physical_xyz[2]==3 and v.executed[2]==6}
    elif case=='planner-collision':
        blocked=cmd('G1 X20 F600')
        preserved=v.planned==[0.,0.,0.,0.] and not v.queue
        raised=cmd('G1 Z6 F600'); crossed=cmd('G1 X20 F600'); cmd('M400')
        checks={'crossing_rejected':blocked.get('error')=='virtual-collision','queue_preserved':preserved,'entry_x':abs(blocked.get('collision',{}).get('xyz_mm',[0])[0]-7)<1e-8,'raised_path_accepted':raised['ok'] and crossed['ok'] and v.executed[:3]==[20,0,6]}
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
    return {'cenario': case, 'somente_simulacao': True, 'verificacoes': checks, 'teste_aprovado': all(checks.values()), 'estado_final': v.snapshot(), 'eventos': trace, 'retomada_autorizada': False, 'aviso': 'Modelo virtual determinístico, não firmware real. A aceleração opcional assume parada entre segmentos, sem lookahead nem dinâmica mecânica. Vibração opcional estima resposta à aceleração nominal e sinaliza possível falta de folga contra obstáculos durante movimento e repouso referenciado; o envelope conservador não confirma contato nem altera a geometria de colisão. Perda de passos é injeção sintética de deslocamento, sem modelo elétrico. Colisões são triadas na trajetória nominal e no deslocamento sintético por caixas estáticas declaradas e segmentos lineares; também se verifica a saída sintética do volume XYZ, sem modelar fins de curso físicos, homing ou geometria real. A deposição opcional registra cápsulas XY com envelope Z de trechos com material entregue e alerta sobre cruzamentos em deslocamentos sem extrusão, sem confirmar contato; não modela aderência ou deformação. Resfriamento opcional estima apenas a temperatura do último ponto de cada cordão, sem transferência entre camadas. Ventilação opcional multiplica a taxa de resfriamento por ganho sintético proporcional ao PWM, sem afetar temperaturas do bico ou mesa e sem modelar escoamento de ar. Contração opcional usa coeficiente linear sintético e temperatura terminal como aproximação de encurtamento livre; não modifica geometria nem calcula tensão ou empenamento. Suporte opcional estima cobertura da linha central do último cordão horizontal por cordões da camada imediatamente anterior; não calcula aderência ou resistência. Falhas de fluxo são conhecidas pelo injetor; não há sensor físico nem comando enviado.'}
