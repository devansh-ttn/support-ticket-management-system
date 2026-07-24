const TOKEN_KEY = "stms.accessToken";

/** @returns {string} */
export function getStoredToken() {
  return localStorage.getItem(TOKEN_KEY) || "";
}

/** @param {string} token */
export function setStoredToken(token) {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearStoredToken() {
  localStorage.removeItem(TOKEN_KEY);
}
