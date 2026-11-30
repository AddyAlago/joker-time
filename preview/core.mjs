// Shared behavior: keep this integer arithmetic identical to tools/model.py.
export function randomWord(eventMinute, salt, channel, prime = 2147483647) {
  let value = (eventMinute + salt * 104729 + channel * 15485863) % prime;
  value = (value * 48271 + 12820163) % prime;
  return (value * 48271 + 12820163) % prime;
}

export function eventMinute(date, slot) {
  const minute = Math.floor(date.getTime() / 60000);
  if (slot === 'hour') return minute - date.getMinutes();
  if (slot === 'tens') return minute - date.getMinutes() % 10;
  return minute;
}

export function selectCard(date, index, design, chance = design.modifierChance) {
  const slot = design.slots[index];
  const value = [date.getHours() % 12 || 12, Math.floor(date.getMinutes()/10), date.getMinutes()%10][index];
  const event = eventMinute(date, slot.id);
  if (value === 0) {
    const zero = design.zeroPool[randomWord(event, slot.salt, 2) % design.zeroPool.length];
    return { value, treatment: 'standard', resource: `zero_${zero}`, name: zero.replaceAll('_', ' ') };
  }
  let treatment = 'standard';
  if (randomWord(event, slot.salt, 0) % 100 < chance) {
    treatment = design.treatments[1 + randomWord(event, slot.salt, 1) % (design.treatments.length - 1)];
  }
  return { value, treatment, resource: `card_${slot.suit}_${value}_${treatment}`, name: treatment.replaceAll('_', ' ') };
}

export function displayTime(date) {
  return `${date.getHours()%12 || 12}:${String(date.getMinutes()).padStart(2,'0')}`;
}

export function blindPeriod(date) {
  return date.getHours()<12?'am':'pm';
}
