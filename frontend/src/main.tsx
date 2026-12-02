import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
// Anek Latin with its width axis. The font files are bundled with the app, so
// the page looks the same with no internet connection.
import "@fontsource-variable/anek-latin/wdth.css";
import App from "./App";
import { AuthProvider } from "./auth";
import "./styles.css";
import { ToastProvider } from "./toast";

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <BrowserRouter>
      <AuthProvider>
        <ToastProvider>
          <App />
        </ToastProvider>
      </AuthProvider>
    </BrowserRouter>
  </React.StrictMode>,
);
