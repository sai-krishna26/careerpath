/**
 * Axios instance for all CareerPath API calls.
 *
 * Base URL: http://localhost:5000
 * Interceptors:
 *   - Request: attach Content-Type header (Axios does this for JSON by default;
 *     the interceptor is a convenient hook for adding auth tokens in future phases)
 *   - Response: surface the error message from the Flask JSON error body so callers
 *     can display it directly without destructuring the response object themselves.
 */
import axios from "axios";

const api = axios.create({
  baseURL: "http://localhost:5000",
  timeout: 30000, // 30 s — generous for file uploads
});

// ------------------------------------------------------------------ //
// Request interceptor                                                  //
// ------------------------------------------------------------------ //
api.interceptors.request.use(
  (config) => {
    // Future phases can inject auth headers here (e.g. session tokens).
    return config;
  },
  (error) => Promise.reject(error)
);

// ------------------------------------------------------------------ //
// Response interceptor                                                 //
// ------------------------------------------------------------------ //
api.interceptors.response.use(
  // Pass successful responses straight through.
  (response) => response,
  (error) => {
    // Surface the backend error message when the response body has one.
    const serverMessage =
      error?.response?.data?.error || error?.message || "An unexpected error occurred";
    // Attach it so callers can read error.userMessage without further digging.
    error.userMessage = serverMessage;
    return Promise.reject(error);
  }
);

export default api;
