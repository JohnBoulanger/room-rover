# Parts list (draft)

Status: draft of 20 November 2026. Nothing is ordered. Prices are in US dollars.

This list is no longer the plan. Decision 0014 of 21 November 2026 replaces the build from separate parts with a kit. The list stays as a record of the prices that I checked.

- "Checked" means that a seller listed this price in November 2026.
- "Estimate" means that no price was checked yet. Check it before the order.
- Check every price again at the order, and find a Canadian seller (RobotShop, DigiKey, PiShop.ca, BC Robotics, CanaKit).

## Car

| Part | Job on the car | Candidate | Price | Price status |
| --- | --- | --- | --- | --- |
| Computer | Runs ROS 2, the map, navigation, and the agent | Raspberry Pi 5, 8 GB | 175 | Checked |
| Cooler, storage, cable | The Pi 5 slows down when hot. It boots from the card | Active cooler, 64 GB microSD card | 30 | Estimate |
| Lidar | Measures distance in a full circle. Makes the map and finds the position | Slamtec RPLIDAR C1 | 75 | Checked |
| Camera | Images for the object detector and the image check | Raspberry Pi Camera Module 3 Wide, with a Pi 5 cable | 45 | Checked |
| Motors (2) | Turn the wheels. The encoder on each motor measures rotation | 12 V gear motor with a quadrature encoder. Pololu 37D 50:1 with 64 CPR encoder (item 4753), or a generic JGB37-520 | 122 or 40 | Pololu checked. Generic is an estimate |
| Wheels, hubs, brackets, caster | Carry the car. The caster is the third support point | 90 mm wheels, 6 mm hubs, 37D brackets, ball caster | 40 | Estimate |
| Motor driver | The power stage (H-bridge) between the microcontroller and the motors | Cytron MDD3A (3 A per channel) or Cytron MDD10A | 9 to 20 | MDD3A checked |
| Microcontroller | Counts encoder pulses, runs the speed loop, sets the motor power | Raspberry Pi Pico 2 W with headers | 8 | Checked |
| IMU | Measures rotation rate. Improves the heading estimate | MPU6050 or BNO085 breakout | 10 to 25 | Estimate |
| Battery | Energy for everything | 12 V lithium-ion pack with built-in protection and charger, about 6 Ah | 50 | Estimate |
| 5 V converter | Makes 5 V at 5 A for the Pi from the battery | 12 V to 5 V buck converter, 5 A, USB-C output, input range down to 9 V | 15 | Estimate |
| Switch, fuse, wire, connectors | Safe power distribution | Main switch, fuse holder with fuses, lever connectors, wire | 30 | Estimate |
| Microphone array | Hears speech from across the room. Has echo cancel and beamforming | Seeed ReSpeaker XVF3800 USB 4-mic array | 55 | Checked, prices vary by seller |
| Speaker | Speech output | Small USB speaker | 20 | Estimate |
| Fasteners | Hold the printed parts | M3 screws, heat-set inserts | 25 | Estimate |
| Filament | Chassis and shell | 2 kg PLA or PETG | 40 | Estimate |

Subtotal: about 660 with generic motors, about 780 with Pololu motors and the larger options.

## Tools

| Tool | Why | Price | Price status |
| --- | --- | --- | --- |
| 3D printer | Chassis and shell | Bambu Lab A1 (256 mm bed): 259 to 399 | Checked |
| Multimeter | Check voltage, polarity, and continuity before power-on | 25 | Estimate |
| Soldering kit | Motor wires and header pins only | 40 | Estimate |
| Logic analyzer (8 channels, USB) | Shows the PWM and encoder signals on the PC screen | 15 | Estimate |
| Calipers | Measure parts for the chassis design | 20 | Estimate |

## Later, only if needed

| Part | When | Price | Price status |
| --- | --- | --- | --- |
| Depth camera (Luxonis OAK-D Lite) | If the car hits objects below the lidar plane | 269 | Checked |
| Jetson computer | If the object detector must run on the car | Not checked | - |

## Open questions before the order

1. Motors: Pololu (known data, good documentation, about 3 times the price) or generic. The motor choice sets the top speed, the torque, and the encoder resolution.
2. Motor driver: the choice must match a driver type in the linorobot2 firmware. Its types are: PWM plus two direction pins (example: L298), PWM plus one direction pin (example: Pololu MC33926), BTS7960, and ESC. The Cytron boards are not in its list. Check the input scheme of the board against these types.
3. Microcontroller: linorobot2 lists the Pico 2 W as a supported target. Check the plain Pico 2 in its `platformio.ini` if the wireless version is not wanted.
4. Battery: a 12 V lithium-ion pack gives 12.6 V when full and about 9 V when empty. The converter and the motor speed loop must both handle this range.
5. Power budget: add the current of every part, then check the battery, the converter, the fuse, and the wire size against it. This becomes a learning page.
6. The Pi 5 limits USB current when its supply does not announce 5 A. Check the converter and the Pi setting for this.

## Sources

- Raspberry Pi 5 price: https://www.howtogeek.com/raspberry-pi-boards-are-getting-another-price-hike-thanks-to-ram-costs/
- RPLIDAR C1: https://www.waveshare.com/rplidar-c1.htm
- Camera Module 3 Wide: https://www.sparkfun.com/raspberry-pi-camera-module-3-wide-angle.html
- Pololu 37D motor with encoder: https://www.pololu.com/product/4753
- Cytron MDD3A: https://robotshop.com/en/cytron-3a-4-16v-dual-channel-dc-motor-driver.html
- Pico 2 with headers: https://www.sparkfun.com/raspberry-pi-pico-2-with-headers.html
- ReSpeaker XVF3800: https://www.hackster.io/news/seeed-studio-taps-xmos-xvf3800-for-a-new-ai-powered-respeaker-microphone-array-512d822b3962
- OAK-D Lite price: https://shop.luxonis.com/pages/pricing-change-oak-lite-oak-1
- Bambu Lab A1: https://stacksheriff.com/3d-printing/bambu-lab-pricing/
- linorobot2 hardware and supported parts: https://github.com/linorobot/linorobot2_hardware and https://linorobot.github.io/linorobot2/sensors/
