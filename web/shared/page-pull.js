// Keep the patient portal's existing async import usable until its caller is removed.
export async function pullPage(change) {
  return change();
}
