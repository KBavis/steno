// Deliberately vague, and the same whatever the cause. Saying that an email is
// already registered would tell a stranger who has an account here.
export const SIGN_UP_FAILED = "We couldn't sign you up with those details.";

export function signUp(db, { email, phone }) {
  const taken = db.members.some((m) => m.email === email);
  if (taken || !email.includes('@')) throw new Error(SIGN_UP_FAILED);
  const member = { id: `m${db.members.length + 1}`, email, phone };
  db.members.push(member);
  return member;
}

export function sendSignInCode(member, code, { sms, log }) {
  log(`Sending a sign-in code to member ${member.id}`);
  sms(member.phone, `Your Tool Shed code is ${code}`);
}
