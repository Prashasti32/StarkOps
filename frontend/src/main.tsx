import { createRoot } from "react-dom/client";
import Admin from "./Admin";
import Store from "./Store";
import "./index.css";

createRoot(document.getElementById("root")!).render(
  window.location.pathname.startsWith("/admin") ? <Admin /> : <Store />,
);
