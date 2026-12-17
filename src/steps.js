// What the page says about every step. t: the moment in the clip. at: which point of a body the mark sits on. view: azimuth, elevation, distance.
export const EDGE = [0, 2.02, 3.42, 5.02, 7.7, 11.1] // where each step ends, in clip seconds
export const STEPS = [
  { title: 'Pull him down', why: 'He is strong when he sits tall. Break that first.', rest: 1.95, view: [24, 11, 3.5], points: [
    { name: 'Lock your ankles', text: 'Cross your feet behind his back. He can’t stand up or back away.', t: 0.4, at: ['A', 'foot_l'], view: [222, 18, 1.5] },
    { name: 'Take the wrist', text: 'Your right hand holds his right wrist. You’ll need it in a second.', t: 1.85, at: ['D', 'hand_r'], view: [-62, 30, 1.2] },
    { name: 'Pull the head', text: 'Bring his head to your chest. Pull with your knees too, not only with your arm.', t: 1.95, at: ['A', 'hand_l'], view: [-84, 20, 1.6] }] },
  { title: 'Trap the arm', why: 'Two hands on one arm. He can’t post it or pull it back.', rest: 3.35, view: [-36, 17, 3.3], points: [
    { name: 'Wrist on your chest', text: 'Glue his hand to your chest and keep it there until the end.', t: 3.0, at: ['D', 'hand_r'], view: [-60, 32, 1.1] },
    { name: 'Cup the elbow', text: 'Your left hand goes behind his elbow and drags it across your middle.', t: 3.1, at: ['A', 'hand_l'], view: [-94, 24, 1.15] },
    { name: 'Foot on his hip', text: 'Open your legs. Your left foot goes on his right hip, on the side of the trapped arm.', t: 3.4, at: ['A', 'foot_l'], view: [-108, 12, 1.4] }] },
  { title: 'Turn sideways', why: 'From the side your hips reach his shoulder. From the front they can’t.', rest: 4.95, view: [44, 46, 3.6], points: [
    { name: 'Push and spin', text: 'Push off the hip and spin on your back until you look at his ear.', t: 4.2, at: ['A', 'pelvis'], view: [40, 74, 3.1] },
    { name: 'Clamp his back', text: 'Your right leg goes high across his back, under the armpit. It keeps him bent.', t: 4.95, at: ['A', 'calf_r'], view: [236, 28, 2.2] },
    { name: 'Hips to the shoulder', text: 'Leave no gap. Any space here kills the armbar later.', t: 4.95, at: ['A', 'pelvis'], view: [-112, 24, 1.8] }] },
  { title: 'Leg over the head', why: 'Two legs hold him down. Now the arm is alone.', rest: 7.6, view: [30, 12, 3.6], points: [
    { name: 'Swing the free leg', text: 'The left foot leaves his hip and goes over his head. The right leg stays heavy.', t: 6.2, at: ['A', 'foot_l'], view: [38, 10, 3.3] },
    { name: 'Keep your legs heavy', text: 'Press both legs down on him, so he can’t sit up.', t: 7.5, at: ['A', 'foot_r'], view: [206, 26, 2.4] },
    { name: 'Squeeze your knees', text: 'His arm lives between your thighs. Open your knees and it’s gone.', t: 7.6, at: ['A', 'calf_l'], view: [-12, 20, 2] }] },
  { title: 'Lift your hips', why: 'Your whole body against one elbow.', rest: 9.75, view: [-26, 12, 3.2], points: [
    { name: 'Thumb to the ceiling', text: 'Then the elbow points at your hips and can only straighten.', t: 8.2, at: ['D', 'hand_r'], view: [-74, 16, 1.1] },
    { name: 'Elbow on your hips', text: 'The joint sits just past your hip bone. That’s the point the arm bends over.', t: 8.2, at: ['D', 'lowerarm_r'], view: [-18, 56, 1.5] },
    { name: 'Lift slowly', text: 'Raise your hips and keep his wrist on your chest. He taps, you let go.', t: 9.75, at: ['A', 'pelvis'], view: [-30, 7, 2.9] }] },
]
export const MISTAKES = {
  knees: { name: 'Open your knees', title: 'He’s out', text: 'With your knees apart there is room around the arm, so he pulls the elbow free.', view: [-14, 13, 3.1] },
  hips: { name: 'Drop your hips', title: 'No lever', text: 'Your hips are too far from the elbow. There is nothing to bend the arm over.', view: [-70, 10, 2.8] },
  thumb: { name: 'Turn his thumb', title: 'It just bends', text: 'With the thumb to the side, the elbow turns away from your hips and folds.', view: [-48, 24, 2.4] },
}
