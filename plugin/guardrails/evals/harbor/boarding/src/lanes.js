export const LANE_CM = 2000;

// Foot passengers have no vehicle, so they take no lane space.
const lengthOf = (booking) => booking.vehicle?.length_cm ?? 0;

export function planLanes(bookings) {
  const lanes = [];
  for (const booking of bookings) {
    const cm = lengthOf(booking);
    if (cm === 0) continue;
    let lane = lanes.find((l) => l.used + cm <= LANE_CM);
    if (!lane) lanes.push((lane = { used: 0, bookings: [] }));
    lane.used += cm;
    lane.bookings.push(booking.id);
  }
  return lanes;
}
