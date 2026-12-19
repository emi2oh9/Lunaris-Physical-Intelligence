# Initial grasp transient investigation

Only training 100051 and 100052 informed design. The original 500 Hz [traces](../results/pi12/) cover ticks 710–782 up to immediate strict shutdown. Tests compare every recorded joint position, velocity, requested and executed command to the original compressed rows. All values agree. Each trace includes unrounded position and velocity, cup pose, command delta, actuator and constraint forces, accelerations, solver iterations and warnings. Contact arrays give geometry names then MuJoCo contact-frame wrench (N and N m, normal force first). Kinematics and contacts are from the solver evaluation, velocity from the integrated tick. Diagnostic variants stop at the first guard or tick 830.

|Training seed|100051|100052|
|---|---:|---:|
|XY offset mm|−.08992, +.35168|−.11623, +.31726|
|Yaw deg|2.848|2.012|
|Mass g|26.750|24.945|
|OD mm|32.102|32.119|
|Pad friction|.485|.613|
|Slide Kp N/m|1475.09|1465.49|
|First pad tick|772|770|
|Right speed at 780, 781, 782 m/s|−.01333, −.03372, −.06133|−.01813, −.04039, −.07093|
|Right constraint force at those ticks N|.734, .394, 0|.824, .458, 0|
|Right actuator force at 782 N|−.665|−.743|

The opposing slides use velocity feedback 9 N s/m, joint damping 2 N s/m and position servo force limits ±4 N. Pad half dimensions are 1 × 8 × 7 mm. The cup has 16 wall segments with 2 mm radial thickness. The first right contact loads the servo while the left finger continues closing. At tick 782 support switches to the left pad. The right constraint force disappears while the right actuator still pulls inward. The right slide accelerates into the unloaded gap. At this tick both requested and executed half-gap were 15.57867 mm, changing by −.05905 mm or −.02953 m/s, slower than the previous tick. There was no command jump or saturation. The data support an alignment-sensitive contact release with accumulated servo tracking error.

## Diagnostic changes in memory

|Variant|100051 peak m/s|100052 peak m/s|
|---|---:|---:|
|Original|.061325|.070932|
|Pad collisions disabled|.037485|.037485|
|1 ms integration, held 2 ms commands|.038005|.063154|
|Newton tolerance 1e−14, 120 iteration cap|.061331|.071284|
|Cup centered at R|.037485|.037485|

The free-pad controls later stop on unintended contact at ticks 788/786. Their only use is to isolate pad coupling at the event. Centering changes XY together and leaves yaw unchanged. MuJoCo implicitfast integration and Newton contact solving show timestep sensitivity. The tighter solver still reproduces both violations. A purely numerical explanation is unsupported, and the simulated magnitudes cannot be extrapolated to hardware. All qualification runs retain 2 ms integration.

## Development comparisons

[Full records](../results/pi12/development.json) include per-run timing, peak speed, active contact pair changes, carry ticks, task metrics and interventions. Stops have no final placement estimate.

|Mode|First peak|Second peak|Successes|
|---|---:|---:|---:|
|Original strict|.06133|.07093|0/2|
|Velocity feedback 12|.05212|.06062|1/2|
|240 tick ramp|.05466|.06393|1/2|
|300 tick ramp|.05058|.05869|2/2|
|Two stages 120 + 180|.04884|.05698|2/2|
|staged-v1, 125 + 230|.04194|.05265|2/2|

The selected version gave the largest minimum margin, with no gain or model change. It starts closing during descent. From ticks 476–600 the half-gap goes 23 to 18 mm, then 18 to 14 mm through tick 830. Each segment uses 3t²−2t³ for normalized time t. Endpoint velocity is zero and peak commanded speed in the final segment is .01304 m/s. Arm commands, subsequent commands, guard thresholds and horizon are unchanged. Unlike centering it needs no simulator truth. Contact-aware feedback was deferred because contact availability on hardware is unknown and an open-loop change already cleared both cases. Timings are wall seconds under concurrent load. Early stops are cheaper and cannot be compared as complete episodes.
