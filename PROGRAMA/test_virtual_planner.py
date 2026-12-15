import unittest
from virtual_planner import VirtualPlanner, run_planner_case, PLANNER_CASES


class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.v = VirtualPlanner()
        self.ok('G28', 'G92 E0')

    def ok(self, *lines):
        for line in lines:
            self.assertTrue(self.v.command(line)['ok'], line)

    def test_ack_before_execution(self):
        self.ok('G1 X10 F60')
        self.assertEqual(self.v.command('M114')['reported'], [10,0,0,0])
        self.assertEqual(self.v.executed, [0,0,0,0])
        self.v.advance(3)
        self.assertEqual(self.v.executed, [3,0,0,0])
        self.ok('M400')
        self.assertEqual(self.v.executed, self.v.planned)

    def test_relative_xyz(self):
        self.ok('G1 X10 F60', 'G91', 'G1 X2', 'G90', 'G1 Y3', 'M400')
        self.assertEqual(self.v.executed, [12,3,0,0])

    def test_queue_full_preserves_target(self):
        self.v.capacity=1
        self.ok('G1 X10 F60')
        self.assertEqual(self.v.command('G1 X20')['error'], 'queue-full')
        self.assertEqual(self.v.planned[0],10)
        self.ok('M400','G1 X20','M400')
        self.assertEqual(self.v.executed[0],20)

    def test_limits(self):
        for line in ('G1 X-1 F60','G1 X236 F60','G1 Z281 F60'):
            self.assertEqual(self.v.command(line)['error'],'travel-limit')
        self.assertEqual(self.v.planned,[0,0,0,0])

    def test_modes_and_retraction(self):
        self.ok('M109 S200','M83','G1 E2 F60','G1 E-1','G1 E1','G90','M82','G1 E4','M400')
        self.assertAlmostEqual(self.v.material,4)
        self.assertAlmostEqual(self.v.retract_debt,0)
        self.assertEqual(self.v.executed[3],4)

    def test_cold_extrusion(self):
        self.assertEqual(self.v.command('G1 E1 F60')['error'],'extrusion-limit-or-cold')
        self.assertEqual(self.v.planned[3],0)

    def test_heating_wait(self):
        self.ok('M104 S200')
        self.v.advance(10)
        self.assertAlmostEqual(self.v.nozzle,82)
        self.ok('M109 S200','M190 S60')
        self.assertAlmostEqual(self.v.nozzle,200)
        self.assertAlmostEqual(self.v.bed,60)
        self.assertGreater(self.v.clock,10)

    def test_jam_keeps_logical_e(self):
        self.ok('M109 S200','G1 E2 F60','M400')
        self.v.jam=True
        self.ok('G1 E4','M400')
        self.assertEqual(self.v.executed[3],4)
        self.assertEqual(self.v.material,2)
        self.assertTrue(self.v.flow_fault)

    def test_power_loss(self):
        self.ok('G1 X10 F60')
        self.v.advance(3)
        self.v.boot()
        self.assertEqual(self.v.executed,[None]*4)
        self.assertEqual(len(self.v.queue),0)
        self.assertFalse(self.v.homed)
        self.assertEqual(self.v.command('G1 X10 F60')['error'],'unknown-reference')

    def test_emergency(self):
        self.ok('M104 S200','G1 X10 F60')
        self.v.advance(1)
        self.ok('M112')
        self.assertEqual(self.v.executed[0],1)
        self.assertEqual(len(self.v.queue),0)
        self.assertEqual(self.v.nozzle_target,0)
        self.assertFalse(self.v.command('G1 X20')['ok'])
        self.ok('M999')
        self.assertFalse(self.v.homed)

    def test_invalid(self):
        for line in ('G2 X10','G1 X10 X20','G1 Q1','G92 X0','M104 S300','G1 X1 F0'):
            self.assertFalse(self.v.command(line)['ok'],line)
        self.assertEqual(self.v.planned,[0,0,0,0])

    def test_snapshot_copy(self):
        s=self.v.snapshot();s['planned'][0]=99
        self.assertEqual(self.v.planned[0],0)

    def test_bounded_duration(self):
        v=VirtualPlanner([2000,2000,2000]); v.command('G28'); v.command('G92 E0')
        self.assertEqual(v.command('G1 X2000 F1')['error'],'duration-limit')
        self.assertEqual(v.planned,[0,0,0,0])

    def test_all_lab_cases(self):
        for case in PLANNER_CASES:
            with self.subTest(case=case):
                q=run_planner_case(case,[235,235,280])
                self.assertTrue(q['teste_aprovado'])
                self.assertFalse(q['retomada_autorizada'])

    def test_partial_extrusion_emergency(self):
        self.ok('M109 S200','M83','G1 X10 E4 F60')
        self.v.advance(2.5)
        self.assertAlmostEqual(self.v.material,1)
        self.assertAlmostEqual(self.v.motion_xyz_mm,2.5)
        self.ok('M112')
        self.assertAlmostEqual(self.v.material,1)
        self.assertAlmostEqual(self.v.extrusion_executed_mm,1)
        self.assertEqual(self.v.executed,[2.5,0,0,1])
        self.assertFalse(self.v.queue)

    def test_partial_retraction_and_repayment(self):
        self.ok('M109 S200','M83','G1 E-2 F60')
        self.v.advance(.5)
        self.assertAlmostEqual(self.v.retract_debt,.5)
        self.ok('M400','G1 E3','M400')
        self.assertAlmostEqual(self.v.retraction_executed_mm,2)
        self.assertAlmostEqual(self.v.extrusion_executed_mm,3)
        self.assertAlmostEqual(self.v.material,1)
        self.assertAlmostEqual(self.v.retract_debt,0)

    def test_jam_mid_move(self):
        self.ok('M109 S200','M83','G1 E4 F60')
        self.v.advance(1)
        self.v.jam=True
        self.ok('M400')
        self.assertAlmostEqual(self.v.material,1)
        self.assertAlmostEqual(self.v.extrusion_executed_mm,4)
        self.assertTrue(self.v.flow_fault)

    def test_tick_partition_invariance(self):
        def scenario(parts):
            v=VirtualPlanner()
            for cmd in ('G28','G92 E0','M109 S200','M83','G1 E-1 F60','G1 X10 E3 F60'):
                self.assertTrue(v.command(cmd)['ok'])
            for t in parts:v.advance(t)
            return v.snapshot()
        a,b=scenario([11]),scenario([.25]*44)
        for key in ('motion_xyz_mm','material_mm','extrusion_executed_mm','retraction_executed_mm','clock_s'):
            self.assertAlmostEqual(a[key],b[key])
        self.assertEqual(a['executed'],b['executed'])

    def test_feed_only_with_full_queue(self):
        self.v.capacity=1
        self.ok('G1 X10 F60','G1 F120')
        self.assertEqual(len(self.v.queue),1)
        self.assertEqual(self.v.feed,120)
        self.ok('M400','G1 X20','M400')
        self.assertAlmostEqual(self.v.clock,15)

    def test_acceleration_trapezoid(self):
        v=VirtualPlanner(acceleration=100)
        for c in ('G28','G92 E0','G1 X20 F600'):self.assertTrue(v.command(c)['ok'])
        v.advance(.05);self.assertAlmostEqual(v.executed[0],.125)
        v.advance(.05);self.assertAlmostEqual(v.executed[0],.5)
        v.advance(1.95);self.assertAlmostEqual(v.executed[0],19.875)
        v.drain();self.assertAlmostEqual(v.clock,2.1);self.assertEqual(v.executed[0],20)
    def test_acceleration_triangle(self):
        v=VirtualPlanner(acceleration=100)
        for c in ('G28','G92 E0','G1 X1 F1200'):self.assertTrue(v.command(c)['ok'])
        v.advance(.1);self.assertAlmostEqual(v.executed[0],.5)
        v.drain();self.assertAlmostEqual(v.clock,.2)
    def test_accelerated_extrusion_partial(self):
        v=VirtualPlanner(acceleration=100)
        for c in ('G28','G92 E0','M109 S200','M83','G1 X20 E4 F600'):self.assertTrue(v.command(c)['ok'])
        v.advance(.05);self.assertAlmostEqual(v.material,.025)
        v.command('M112');self.assertAlmostEqual(v.material,.025)
        self.assertAlmostEqual(v.executed[0],.125)
    def test_accelerated_partition(self):
        def simulate(parts):
            v=VirtualPlanner(acceleration=100)
            for c in ('G28','G92 E0','M109 S200','M83','G1 X20 E4 F600'):self.assertTrue(v.command(c)['ok'])
            for t in parts:v.advance(t)
            return v
        a,b=simulate([2.1]),simulate([.1]*21)
        self.assertAlmostEqual(a.material,b.material)
        self.assertAlmostEqual(a.executed[0],b.executed[0])
        self.assertAlmostEqual(a.motion_xyz_mm,b.motion_xyz_mm)
    def test_invalid_acceleration(self):
        for a in (True,0,-1,float('nan'),float('inf'),20001):
            with self.assertRaises(ValueError):VirtualPlanner(acceleration=a)

    def test_collision_crossing_and_queue_atomic(self):
        v=VirtualPlanner(obstacles=[{'min':[8,0,0],'max':[12,4,4]}])
        for c in ('G28','G92 E0','G1 X4 F600'):self.assertTrue(v.command(c)['ok'])
        hit=v.command('G1 X20')
        self.assertEqual(hit['error'],'virtual-collision')
        self.assertEqual(hit['collision']['xyz_mm'],[8,0,0])
        self.assertEqual(v.planned,[4,0,0,0])
        self.assertEqual(len(v.queue),1)
        v.drain();self.assertEqual(v.executed,[4,0,0,0])
    def test_head_envelope_and_clearance(self):
        v=VirtualPlanner(obstacles=[{'min':[8,0,0],'max':[12,4,4]}],head_minus=(1,1,1),head_plus=(2,1,1))
        for c in ('G28','G92 E0'):self.assertTrue(v.command(c)['ok'])
        self.assertEqual(v.command('G1 X20 F600')['collision']['xyz_mm'],[6,0,0])
        for c in ('G1 Z6 F600','G1 X20','M400'):self.assertTrue(v.command(c)['ok'])
        self.assertEqual(v.executed[:3],[20,0,6])
    def test_contact_and_diagonal(self):
        from virtual_planner import segment_box_entry
        self.assertEqual(segment_box_entry([0,0,0],[20,20,0],[10,10,0],[12,12,2]),.5)
        self.assertIsNone(segment_box_entry([0,0,3],[20,20,3],[10,10,0],[12,12,2]))
        self.assertEqual(segment_box_entry([20,10,0],[0,10,0],[8,10,0],[12,12,2]),.4)
        self.assertEqual(segment_box_entry([10,10,1],[20,10,1],[8,10,0],[12,12,2]),0.)
    def test_first_obstacle_and_copy(self):
        v=VirtualPlanner(obstacles=[{'min':[14,0,0],'max':[16,2,2]},{'min':[5,0,0],'max':[6,2,2]}])
        v.command('G28');v.command('G92 E0')
        hit=v.command('G1 X20 F600')
        self.assertEqual(hit['collision']['obstacle'],2)
        hit['collision']['xyz_mm'][0]=99
        self.assertEqual(v.snapshot()['last_collision']['xyz_mm'][0],5)
    def test_invalid_obstacles(self):
        for b in ([{'min':[1,1,1],'max':[1,2,3]}],[{'min':[1,1,1],'max':[236,2,3]}],[{'min':[float('nan'),1,1],'max':[2,2,3]}]):
            with self.assertRaises(ValueError):VirtualPlanner(obstacles=b)
        with self.assertRaises(ValueError):VirtualPlanner(head_plus=(101,0,0))

    def test_axis_loss_midmove_and_report(self):
        self.ok('G1 X10 F60');self.v.advance(4)
        self.v.inject_axis_loss('X',.5)
        self.ok('M400')
        self.assertEqual(self.v.executed,[10,0,0,0])
        self.assertAlmostEqual(self.v.physical_xyz[0],7)
        self.assertEqual(self.v.position_error(),[-3,0,0])
        self.assertEqual(self.v.command('M114')['reported'],[10,0,0,0])
    def test_axis_loss_negative_and_persistent(self):
        self.ok('G1 X10 F60','M400')
        self.v.inject_axis_loss('X',1)
        self.ok('G1 X6','M400')
        self.assertEqual(self.v.position_error(),[4,0,0])
        self.v.inject_axis_loss('X',0)
        self.ok('G1 X8','M400')
        self.assertEqual(self.v.physical_xyz,[12,0,0])
        self.assertEqual(self.v.max_position_error_mm,4)
    def test_loss_only_selected_axis(self):
        self.v.inject_axis_loss('Y',.25)
        self.ok('G1 X8 Y8 F600','M400')
        self.assertEqual(self.v.physical_xyz,[8,6,0])
        self.assertAlmostEqual(self.v.physical_motion_mm,10)
    def test_homing_and_boot(self):
        self.v.inject_axis_loss('X',.5)
        self.ok('G1 X10 F60','M400','G28')
        self.assertEqual(self.v.position_error(),[0,0,0])
        self.assertEqual(self.v.max_position_error_mm,5)
        self.v.boot()
        self.assertIsNone(self.v.position_error())
        self.assertEqual(self.v.snapshot()['physical_xyz_simulated'],[None]*3)
    def test_invalid_loss_and_snapshot_copy(self):
        for axis,frac in [('E',.5),('X',True),('Y',-1),('Z',1.1),('X',float('nan'))]:
            with self.assertRaises(ValueError):self.v.inject_axis_loss(axis,frac)
        state=self.v.snapshot();state['physical_xyz_simulated'][0]=99
        self.assertEqual(self.v.physical_xyz,[0,0,0])

    def runtime_fixture(self, acceleration=None):
        v=VirtualPlanner(acceleration=acceleration, obstacles=[{'min':[8,0,0],'max':[12,4,4]}])
        for c in ('G28','G92 E0'):self.assertTrue(v.command(c)['ok'])
        v.inject_axis_loss('Z',.5)
        for c in ('G1 Z6 F600','M400','G1 X20 F600','G1 X19'):self.assertTrue(v.command(c)['ok'])
        return v
    def test_runtime_collision_after_axis_loss(self):
        v=self.runtime_fixture()
        self.assertEqual(v.command('M400')['error'],'virtual-runtime-collision')
        self.assertAlmostEqual(v.physical_xyz[0],8)
        self.assertEqual(v.physical_xyz[2],3)
        self.assertEqual(v.executed[2],6)
        self.assertFalse(v.queue)
        self.assertTrue(v.halted)
        self.assertFalse(v.homed)
        self.assertEqual(v.runtime_collision['discarded_moves'],2)
        self.assertFalse(v.command('G28')['ok'])
    def test_runtime_collision_partition(self):
        a,b=self.runtime_fixture(100),self.runtime_fixture(100)
        a.drain()
        for _ in range(40):
            if b.halted:break
            b.advance(.05)
        self.assertTrue(b.halted)
        self.assertAlmostEqual(a.runtime_collision['clock_s'],b.runtime_collision['clock_s'])
        self.assertAlmostEqual(a.physical_xyz[0],b.physical_xyz[0])
        self.assertAlmostEqual(a.motion_xyz_mm,b.motion_xyz_mm)
    def test_runtime_collision_interrupts_extrusion(self):
        v=VirtualPlanner(obstacles=[{'min':[8,0,0],'max':[12,4,4]}])
        for c in ('G28','G92 E0','M109 S200','M83'):self.assertTrue(v.command(c)['ok'])
        v.inject_axis_loss('Z',.5)
        for c in ('G1 Z6 F600','M400','G1 X20 E10 F600'):self.assertTrue(v.command(c)['ok'])
        self.assertFalse(v.command('M400')['ok'])
        self.assertAlmostEqual(v.material,4)
        self.assertEqual(v.nozzle_target,0)
    def test_runtime_collision_blocks_implicit_drain(self):
        for command in ('G28','G92 E1','M104 S200'):
            v=self.runtime_fixture()
            self.assertEqual(v.command(command)['error'],'virtual-runtime-collision')
            self.assertTrue(v.halted)
            self.assertFalse(v.homed)
            self.assertEqual(v.nozzle_target,0)
    def test_runtime_collision_snapshot_and_reset(self):
        v=self.runtime_fixture()
        v.drain()
        s=v.snapshot();s['runtime_collision']['xyz_mm'][0]=99
        self.assertAlmostEqual(v.runtime_collision['xyz_mm'][0],8)
        self.assertTrue(v.command('M999')['ok'])
        self.assertIsNone(v.runtime_collision)
        self.assertFalse(v.homed)

    def test_physical_positive_limit_after_loss(self):
        v=VirtualPlanner(mesa=(30,30,30))
        for c in ('G28','G92 E0','G1 X10 F600','M400'):self.assertTrue(v.command(c)['ok'])
        v.inject_axis_loss('X',1.)
        for c in ('G1 X0','M400'):self.assertTrue(v.command(c)['ok'])
        v.inject_axis_loss('X',0.)
        self.assertTrue(v.command('G1 X30')['ok'])
        self.assertEqual(v.command('M400')['error'],'virtual-runtime-collision')
        self.assertAlmostEqual(v.physical_xyz[0],30)
        self.assertAlmostEqual(v.executed[0],20)
        self.assertEqual(v.runtime_collision['kind'],'travel-limit')
        self.assertEqual(v.runtime_collision['axis'],'X')
        self.assertEqual(v.runtime_collision['boundary_mm'],30)
        self.assertFalse(v.homed)
    def test_physical_negative_limit_after_loss(self):
        self.v.inject_axis_loss('Y',1.)
        self.ok('G1 Y10 F600','M400')
        self.v.inject_axis_loss('Y',0.)
        self.ok('G1 Y0')
        self.assertFalse(self.v.command('M400')['ok'])
        self.assertEqual(self.v.runtime_collision['axis'],'Y')
        self.assertAlmostEqual(self.v.physical_xyz[1],0)
        self.assertAlmostEqual(self.v.executed[1],10)
    def test_nominal_boundary_is_allowed(self):
        self.ok('G1 X235 F600','M400','G1 X0','M400')
        self.assertFalse(self.v.halted)
        self.assertIsNone(self.v.runtime_collision)
    def test_earliest_physical_limit(self):
        hit=self.v.physical_limit([230,230,10],[240,250,10])
        self.assertEqual(hit['axis'],'Y')
        self.assertAlmostEqual(hit['fraction'],.25)
        self.assertIsNone(self.v.physical_limit([235,0,0],[234,0,0]))
    def test_accelerated_physical_limit_partition(self):
        def fixture():
            v=VirtualPlanner(mesa=(30,30,30),acceleration=100)
            for c in ('G28','G92 E0','G1 X10 F600','M400'):self.assertTrue(v.command(c)['ok'])
            v.inject_axis_loss('X',1)
            for c in ('G1 X0','M400'):self.assertTrue(v.command(c)['ok'])
            v.inject_axis_loss('X',0)
            self.assertTrue(v.command('G1 X30')['ok'])
            return v
        a,b=fixture(),fixture()
        a.drain()
        for _ in range(80):
            if b.halted:break
            b.advance(.05)
        self.assertTrue(b.halted)
        self.assertAlmostEqual(a.runtime_collision['clock_s'],b.runtime_collision['clock_s'])
        self.assertAlmostEqual(a.physical_xyz[0],b.physical_xyz[0])

    def test_vibration_zero_and_sign(self):
        from virtual_vibration import VibrationMode
        a,b=VibrationMode(),VibrationMode()
        a.advance(1);self.assertEqual(a.x,0)
        a.advance(.025,1000);b.advance(.025,-1000)
        self.assertAlmostEqual(a.x,-b.x)
        self.assertAlmostEqual(a.v,-b.v)
    def test_vibration_partition(self):
        from virtual_vibration import VibrationMode
        a,b=VibrationMode(),VibrationMode()
        a.advance(.1,1000)
        for _ in range(100):b.advance(.001,1000)
        self.assertAlmostEqual(a.x,b.x,places=12)
        self.assertAlmostEqual(a.v,b.v,places=10)
    def test_vibration_free_decay(self):
        from virtual_vibration import VibrationMode
        v=VibrationMode(40,.05);v.advance(.01,1000)
        energy=v.snapshot()['modal_energy_index_mm2']
        for _ in range(50):
            state=v.advance(.01)
            self.assertLessEqual(state['modal_energy_index_mm2'],energy+1e-14)
            energy=state['modal_energy_index_mm2']
        self.assertLess(abs(v.x),.001)
    def test_vibration_resonance(self):
        from virtual_vibration import VibrationMode
        a,b=VibrationMode(40,.05),VibrationMode(40,.25)
        self.assertAlmostEqual(a.harmonic_amplitude(40,100)/b.harmonic_amplitude(40,100),5)
        self.assertEqual(a.harmonic_amplitude(40,0),0)
    def test_vibration_invalid_inputs(self):
        from virtual_vibration import VibrationMode
        for f,d in ((0,.1),(40,0),(40,1),(float('nan'),.1),(True,.1)):
            with self.assertRaises(ValueError):VibrationMode(f,d)
        v=VibrationMode()
        for t,a in ((-1,0),(61,0),(.1,float('inf'))):
            with self.assertRaises(ValueError):v.advance(t,a)

    def motion_vibration_fixture(self):
        v=VirtualPlanner(acceleration=1000,vibration=(40,.05))
        for c in ('G28','G92 E0','G1 X20 F6000'):self.assertTrue(v.command(c)['ok'])
        return v
    def test_motion_vibration_nominal_phase(self):
        from virtual_vibration import VibrationMode
        v=self.motion_vibration_fixture()
        expected=VibrationMode(40,.05);expected.advance(.05,1000)
        v.advance(.05)
        self.assertAlmostEqual(v.vibration_snapshot()['relative_xyz_mm'][0],expected.x)
        self.assertEqual(v.vibration_snapshot()['relative_xyz_mm'][1:],[0,0])
    def test_motion_vibration_partition(self):
        a,b=self.motion_vibration_fixture(),self.motion_vibration_fixture()
        a.advance(.4)
        for _ in range(40):b.advance(.01)
        for x,y in zip(a.vibration_modes,b.vibration_modes):
            self.assertAlmostEqual(x.x,y.x,places=11)
            self.assertAlmostEqual(x.v,y.v,places=9)
        self.assertEqual(a.executed,b.executed)
    def test_motion_vibration_idle_decay(self):
        v=self.motion_vibration_fixture();v.drain()
        before=v.vibration_snapshot()['modal_energy_index_mm2']
        self.assertGreater(before,0)
        v.advance(.5)
        self.assertLess(v.vibration_snapshot()['modal_energy_index_mm2'],before)
        self.assertEqual(v.executed[:3],[20,0,0])
    def test_motion_vibration_reset_and_disabled(self):
        v=self.motion_vibration_fixture();v.advance(.05)
        v.command('M112');v.command('M999')
        self.assertEqual(v.vibration_snapshot()['relative_xyz_mm'],[0,0,0])
        self.assertIsNone(self.v.vibration_snapshot())
    def test_motion_vibration_invalid_config(self):
        for args in ({'vibration':(40,.05)},{'acceleration':100,'vibration':(40,)},{'acceleration':100,'vibration':(40,0)}):
            with self.assertRaises(ValueError):VirtualPlanner(**args)

    def test_modal_bound_covers_samples(self):
        from virtual_vibration import VibrationMode
        v=VibrationMode(40,.05);v.advance(.017,1000)
        bound=v.displacement_bound(-1000)
        for _ in range(200):
            v.advance(.001,-1000)
            self.assertLessEqual(abs(v.x),bound+1e-12)
    def test_vibration_clearance_near_obstacle(self):
        v=VirtualPlanner(acceleration=1000,vibration=(40,.05),obstacles=[{'min':[10.005,0,0],'max':[11,2,2]}])
        for c in ('G28','G92 E0','G1 X10 F6000','M400'):self.assertTrue(v.command(c)['ok'])
        self.assertEqual(v.vibration_clearance_warning['obstacle'],1)
        self.assertFalse(v.vibration_clearance_warning['confirmed_contact'])
        self.assertIsNone(v.runtime_collision)
        self.assertEqual(v.executed[:3],[10,0,0])
    def test_clearance_far_obstacle(self):
        v=VirtualPlanner(acceleration=1000,vibration=(40,.05),obstacles=[{'min':[12,0,0],'max':[13,2,2]}])
        for c in ('G28','G92 E0','G1 X10 F6000','M400'):self.assertTrue(v.command(c)['ok'])
        self.assertIsNone(v.vibration_clearance_warning)
    def test_clearance_disabled_and_real_collision(self):
        for modal in (None,(40,.05)):
            v=VirtualPlanner(acceleration=1000,vibration=modal,obstacles=[{'min':[9,0,0],'max':[11,2,2]}])
            v.command('G28');v.command('G92 E0')
            self.assertEqual(v.command('G1 X10 F6000')['error'],'virtual-collision')
            self.assertIsNone(v.vibration_clearance_warning)
    def test_clearance_warning_snapshot_copy_and_reset(self):
        v=VirtualPlanner(acceleration=1000,vibration=(40,.05),obstacles=[{'min':[10.005,0,0],'max':[11,2,2]}])
        for c in ('G28','G92 E0','G1 X10 F6000','M400'):self.assertTrue(v.command(c)['ok'])
        state=v.snapshot();state['vibration_clearance_warning']['bound_xyz_mm'][0]=99
        self.assertLess(v.vibration_clearance_warning['bound_xyz_mm'][0],1)
        v.command('M999')
        self.assertIsNone(v.vibration_clearance_warning)

    def test_clearance_residual_at_rest(self):
        v=VirtualPlanner(acceleration=1000,vibration=(40,.05),obstacles=[{'min':[.01,0,0],'max':[1,2,2]}])
        v.command('G28');v.command('G92 E0')
        # Synthetic initial modal state; no actual machine measurement.
        v.vibration_modes[0].x=.02
        v.advance(.02)
        self.assertEqual(v.vibration_clearance_warning['obstacle'],1)
        self.assertEqual(v.vibration_clearance_warning['base_xyz_mm'],[0,0,0])
        self.assertFalse(v.vibration_clearance_warning['confirmed_contact'])
        self.assertFalse(v.halted)
    def test_clearance_unknown_reference_no_warning(self):
        v=VirtualPlanner(acceleration=1000,vibration=(40,.05),obstacles=[{'min':[.01,0,0],'max':[1,2,2]}])
        v.vibration_modes[0].x=.02
        v.advance(.02)
        self.assertIsNone(v.vibration_clearance_warning)

    def deposition_fixture(self):
        v=VirtualPlanner(deposition=(.4,.2))
        for c in ('G28','G92 E0','M109 S200','M83','G1 Z1 F600','G1 X5 Y5','G1 X15 E1','M400'):self.assertTrue(v.command(c)['ok'])
        return v
    def test_deposition_crossing(self):
        v=self.deposition_fixture()
        for c in ('G1 Z2','G1 X10 Y0','G1 Z1','M400','G1 Y10','M400'):self.assertTrue(v.command(c)['ok'])
        self.assertEqual(v.deposition_warning['road'],1)
        self.assertFalse(v.deposition_warning['confirmed_contact'])
        self.assertIsNone(v.runtime_collision)
    def test_deposition_raised_travel(self):
        v=self.deposition_fixture()
        for c in ('G1 Z2','G1 X10 Y0','G1 Y10','M400'):self.assertTrue(v.command(c)['ok'])
        self.assertIsNone(v.deposition_warning)
    def test_deposition_partial_and_jam(self):
        v=VirtualPlanner(deposition=(.4,.2))
        for c in ('G28','G92 E0','M109 S200','M83','G1 Z1 F600','M400','G1 X10 E1 F60'):self.assertTrue(v.command(c)['ok'])
        v.advance(2)
        v.jam=True
        v.drain()
        self.assertEqual(len(v.deposited_boxes),1)
        self.assertAlmostEqual(v.deposited_boxes[0][1][0],2.2)
        self.assertAlmostEqual(v.material,.2)
    def test_deposition_partition(self):
        def run(parts):
            v=VirtualPlanner(deposition=(.4,.2))
            for c in ('G28','G92 E0','M109 S200','M83','G1 Z1 F600','M400','G1 X10 E1 F60'):self.assertTrue(v.command(c)['ok'])
            for t in parts:v.advance(t)
            return v
        a,b=run([10]),run([.25]*40)
        self.assertEqual(len(a.deposited_boxes),1)
        self.assertEqual(a.deposited_boxes,b.deposited_boxes)
    def test_deposition_invalid_and_disabled(self):
        for config in ((0,.2),(.4,float('nan')),(.4,),True):
            with self.assertRaises(ValueError):VirtualPlanner(deposition=config)
        self.assertIsNone(self.v.deposition_config)
        v=self.deposition_fixture();v.command('M999')
        self.assertEqual(v.deposited_boxes,[])

    def test_capsule_diagonal_avoids_box_false_positive(self):
        from virtual_planner import capsule_entry
        self.assertIsNone(capsule_entry([2,8,1],[3,8,1],[0,0,1],[10,10,1],.2,.8,1))
    def test_capsule_crossing_and_caps(self):
        from virtual_planner import capsule_entry
        self.assertAlmostEqual(capsule_entry([5,0,1],[5,10,1],[0,5,1],[10,5,1],.2,.8,1),.48)
        self.assertAlmostEqual(capsule_entry([11,5,1],[9,5,1],[0,5,1],[10,5,1],.2,.8,1),.4)
        self.assertIsNone(capsule_entry([5,0,2],[5,10,2],[0,5,1],[10,5,1],.2,.8,1))
    def test_capsule_vertical_and_point(self):
        from virtual_planner import capsule_entry
        self.assertAlmostEqual(capsule_entry([5,5,2],[5,5,0],[0,5,1],[10,5,1],.2,.8,1),.5)
        self.assertAlmostEqual(capsule_entry([0,0,1],[2,0,1],[1,0,1],[1,0,1],.2,.8,1),.4)
    def test_deposition_gap_starts_new_road(self):
        v=VirtualPlanner(deposition=(.4,.2))
        for c in ('G28','G92 E0','M109 S200','M83','G1 Z1 F600','M400','G1 X10 E1 F60'):self.assertTrue(v.command(c)['ok'])
        v.advance(2);v.jam=True;v.advance(2);v.jam=False;v.drain()
        self.assertEqual(len(v.deposited_roads),2)
        self.assertAlmostEqual(v.deposited_roads[0][1][0],2)
        self.assertAlmostEqual(v.deposited_roads[1][0][0],4)
    def test_deposition_diagonal_travel(self):
        v=VirtualPlanner(deposition=(.4,.2))
        for c in ('G28','G92 E0','M109 S200','M83','G1 Z1 F600','G1 X10 Y10 E1','M400','G1 Z2','G1 X2 Y8','G1 Z1','M400','G1 X3','M400'):self.assertTrue(v.command(c)['ok'])
        self.assertIsNone(v.deposition_warning)

    def test_deposition_repayment_clips_start(self):
        v=VirtualPlanner(deposition=(.4,.2))
        for c in ('G28','G92 E0','M109 S200','M83','G1 Z1 F600','G1 E-1 F60','M400','G1 X10 E2 F60','M400'):self.assertTrue(v.command(c)['ok'])
        self.assertAlmostEqual(v.deposited_roads[0][0][0],5)
        self.assertAlmostEqual(v.deposited_roads[0][1][0],10)
        self.assertAlmostEqual(v.material,1)
    def test_deposition_repayment_partition_invariant(self):
        def run(parts):
            v=VirtualPlanner(deposition=(.4,.2))
            for c in ('G28','G92 E0','M109 S200','M83','G1 Z1 F600','G1 E-1 F60','M400','G1 X10 E2 F60'):self.assertTrue(v.command(c)['ok'])
            for t in parts:v.advance(t)
            return v
        a,b=run([10]),run([.25]*40)
        self.assertEqual(len(a.deposited_roads),1)
        self.assertEqual(len(b.deposited_roads),1)
        for x,y in zip(a.deposited_roads[0][0],b.deposited_roads[0][0]):self.assertAlmostEqual(x,y)
        self.assertAlmostEqual(a.material,b.material)
    def test_deposition_cold_tail_clipped(self):
        v=VirtualPlanner(deposition=(.4,.2))
        for c in ('G28','G92 E0','M109 S176','M83','G1 Z1 F600','M400','G1 X10 E2 F60'):self.assertTrue(v.command(c)['ok'])
        # Synthetic temperature fault after queue acceptance; cooling at 6 C/s.
        v.nozzle_target=0
        v.drain()
        self.assertAlmostEqual(v.deposited_roads[0][1][0],1)
        self.assertAlmostEqual(v.material,.2)

    def cooling_fixture(self):
        v=VirtualPlanner(deposition=(.4,.2),cooling=10)
        for c in ('G28','G92 E0','M109 S200','M83','G1 Z1 F600','M400','G1 X10 E1 F60'):self.assertTrue(v.command(c)['ok'])
        return v
    def test_cooling_endpoint_exponential(self):
        import math
        v=self.cooling_fixture();v.drain()
        self.assertAlmostEqual(v.cooling_snapshot()['latest_endpoint_c'],200)
        v.advance(10)
        self.assertAlmostEqual(v.cooling_snapshot()['latest_endpoint_c'],22+178/math.e)
        self.assertAlmostEqual(v.material,1)
    def test_cooling_partition(self):
        a,b=self.cooling_fixture(),self.cooling_fixture()
        a.advance(20)
        for _ in range(80):b.advance(.25)
        self.assertAlmostEqual(a.cooling_snapshot()['latest_endpoint_c'],b.cooling_snapshot()['latest_endpoint_c'])
    def test_cooling_cold_tail_timestamp(self):
        import math
        v=VirtualPlanner(deposition=(.4,.2),cooling=10)
        for c in ('G28','G92 E0','M109 S176','M83','G1 Z1 F600','M400','G1 X10 E2 F60'):self.assertTrue(v.command(c)['ok'])
        v.nozzle_target=0;v.drain()
        self.assertAlmostEqual(v.cooling_snapshot()['latest_endpoint_c'],22+148*math.exp(-.9))
    def test_cooling_invalid_reset_disabled(self):
        for args in ({'cooling':10},{'deposition':(.4,.2),'cooling':0},{'deposition':(.4,.2),'cooling':True}):
            with self.assertRaises(ValueError):VirtualPlanner(**args)
        self.assertIsNone(self.v.cooling_snapshot())
        v=self.cooling_fixture();v.drain();v.command('M999')
        self.assertEqual(v.cooling_snapshot()['tracked_endpoints'],0)

    def shrinkage_fixture(self,alpha=.00008):
        v=VirtualPlanner(deposition=(.4,.2),cooling=10,shrinkage=alpha)
        for c in ('G28','G92 E0','M109 S200','M83','G1 Z1 F600','M400','G1 X10 E1 F60','M400'):self.assertTrue(v.command(c)['ok'])
        return v
    def test_shrinkage_analytic_and_geometry(self):
        import math
        v=self.shrinkage_fixture()
        self.assertAlmostEqual(v.shrinkage_snapshot()['max_free_shortening_mm'],0)
        before=[(a[:],b[:]) for a,b in v.deposited_roads]
        v.advance(10)
        self.assertAlmostEqual(v.shrinkage_snapshot()['max_free_shortening_mm'],10*.00008*178*(1-1/math.e))
        self.assertEqual(v.deposited_roads,before)
        self.assertFalse(v.shrinkage_snapshot()['geometry_modified'])
    def test_shrinkage_partition_and_zero_alpha(self):
        a,b=self.shrinkage_fixture(),self.shrinkage_fixture()
        a.advance(10)
        for _ in range(40):b.advance(.25)
        self.assertAlmostEqual(a.shrinkage_snapshot()['max_free_shortening_mm'],b.shrinkage_snapshot()['max_free_shortening_mm'])
        z=self.shrinkage_fixture(0);z.advance(100)
        self.assertEqual(z.shrinkage_snapshot()['max_free_strain'],0)
    def test_shrinkage_bound_and_reset(self):
        v=self.shrinkage_fixture();v.advance(1000)
        self.assertAlmostEqual(v.shrinkage_snapshot()['max_free_strain'],.00008*178)
        v.command('M999')
        self.assertEqual(v.shrinkage_snapshot()['tracked_roads'],0)
        self.assertIsNone(v.shrinkage_snapshot()['max_free_shortening_mm'])
    def test_shrinkage_validation(self):
        for args in ({'shrinkage':.00008},{'deposition':(.4,.2),'cooling':10,'shrinkage':-1},{'deposition':(.4,.2),'cooling':10,'shrinkage':True},{'deposition':(.4,.2),'cooling':10,'shrinkage':float('nan')}):
            with self.assertRaises(ValueError):VirtualPlanner(**args)
        self.assertIsNone(self.v.shrinkage_snapshot())

    def support_fixture(self,lower='G1 X5 E1',upper_y=5):
        v=VirtualPlanner(deposition=(.4,.2),cooling=10,layer_support=True)
        for c in ('G28','G92 E0','M109 S200','M83','G1 Z1 F600','G1 Y5',lower,'M400','G1 Z1.2','G1 X0 Y'+str(upper_y),'G1 X10 E2','M400'):
            self.assertTrue(v.command(c)['ok'])
        return v
    def test_layer_support_partial_and_temperature(self):
        v=self.support_fixture()
        s=v.layer_support_snapshot()
        self.assertAlmostEqual(s['supported_fraction'],.52)
        self.assertAlmostEqual(s['supported_centerline_mm'],5.2)
        self.assertEqual(s['candidate_roads'],1)
        self.assertFalse(s['bond_strength_estimated'])
        self.assertLess(s['support_endpoint_temperature_range_c'][1],200)
    def test_layer_support_full_and_offset(self):
        self.assertAlmostEqual(self.support_fixture('G1 X10 E1').layer_support_snapshot()['supported_fraction'],1)
        self.assertEqual(self.support_fixture(upper_y=7).layer_support_snapshot()['supported_fraction'],0)
    def test_layer_support_overlapping_roads_not_double_counted(self):
        v=VirtualPlanner(deposition=(.4,.2),layer_support=True)
        for c in ('G28','G92 E0','M109 S200','M83','G1 Z1 F600','G1 X10 E1','G1 X0 E1','M400','G1 Z1.2','G1 X10 E1','M400'):
            self.assertTrue(v.command(c)['ok'])
        s=v.layer_support_snapshot()
        self.assertEqual(s['candidate_roads'],2)
        self.assertAlmostEqual(s['supported_fraction'],1)
    def test_layer_support_excludes_same_layer_and_reset(self):
        v=VirtualPlanner(deposition=(.4,.2),layer_support=True)
        for c in ('G28','G92 E0','M109 S200','M83','G1 Z1 F600','G1 X10 E1','G1 X0 E1','M400'):
            self.assertTrue(v.command(c)['ok'])
        self.assertEqual(v.layer_support_snapshot()['candidate_roads'],0)
        v.command('M999')
        self.assertIsNone(v.layer_support_snapshot()['supported_fraction'])
        self.assertIsNone(self.v.layer_support_snapshot())
        with self.assertRaises(ValueError):VirtualPlanner(layer_support=True)

    def fan_cooling_fixture(self):
        v=VirtualPlanner(deposition=(.4,.2),cooling=10,fan_cooling=2)
        for c in ('G28','G92 E0','M109 S200','M83','G1 Z1 F600','G1 X10 E1','M400'):self.assertTrue(v.command(c)['ok'])
        return v
    def test_fan_cooling_piecewise(self):
        import math
        v=self.fan_cooling_fixture()
        v.advance(5);self.assertTrue(v.command('M106 S255')['ok']);v.advance(5)
        self.assertAlmostEqual(v.cooling_snapshot()['latest_endpoint_c'],22+178*math.exp(-2))
        self.assertTrue(v.command('M107')['ok']);v.advance(5)
        self.assertAlmostEqual(v.cooling_snapshot()['latest_endpoint_c'],22+178*math.exp(-2.5))
        self.assertEqual(v.nozzle,200)
        self.assertAlmostEqual(v.material,1)
    def test_fan_cooling_partition(self):
        a,b=self.fan_cooling_fixture(),self.fan_cooling_fixture()
        for v in (a,b):self.assertTrue(v.command('M106 S128')['ok'])
        a.advance(10)
        for _ in range(40):b.advance(.25)
        self.assertAlmostEqual(a.cooling_snapshot()['latest_endpoint_c'],b.cooling_snapshot()['latest_endpoint_c'])
    def test_fan_cooling_barrier_and_new_road(self):
        v=VirtualPlanner(deposition=(.4,.2),cooling=10,fan_cooling=2)
        for c in ('G28','G92 E0','M109 S200','M83','G1 Z1 F600','G1 X10 E1 F60','M106 S255'):
            self.assertTrue(v.command(c)['ok'])
        self.assertEqual(len(v.queue),0)
        self.assertAlmostEqual(v.cooling_snapshot()['latest_endpoint_c'],200)
        self.assertTrue(v.command('G1 X20 E1')['ok']);v.drain()
        self.assertAlmostEqual(v.cooling_snapshot()['latest_endpoint_c'],200)
        self.assertLess(v.cooling_snapshot()['min_endpoint_c'],40)
    def test_fan_invalid_and_reset(self):
        v=self.fan_cooling_fixture()
        for c in ('M106 S256','M106 S-1','M106 S2.5','M107 S0'):
            self.assertFalse(v.command(c)['ok'])
        self.assertEqual(v.fan_pwm,0)
        self.assertTrue(v.command('M106')['ok'])
        self.assertEqual(v.fan_pwm,255)
        v.command('M112');self.assertEqual(v.fan_pwm,0)
        v.command('M999');self.assertEqual(v.cooling_clock,0)
        with self.assertRaises(ValueError):VirtualPlanner(fan_cooling=2)
        with self.assertRaises(ValueError):VirtualPlanner(deposition=(.4,.2),cooling=10,fan_cooling=-1)

    def test_unknown_lab_case(self):
        with self.assertRaises(ValueError):run_planner_case('custom-gcode',[235,235,280])

if __name__ == '__main__': unittest.main()
