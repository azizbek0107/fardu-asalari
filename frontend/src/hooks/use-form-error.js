/** Shows backend validation messages next to the matching inputs; returns text for the rest. */
export function applyApiError(error, setError, fields) {
  let matched = false;
  for (const { field, message } of error.fieldErrors) {
    const name = field.split(".")[0] ?? "";
    if (fields.includes(name)) {
      setError(name, { message });
      matched = true;
    }
  }
  if (!matched) setError("root", { message: error.message });
}
